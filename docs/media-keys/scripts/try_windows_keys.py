"""
Tries Read Along's media keys on Windows. It needs Python 3.10 or later and nothing else, makes no
sound, changes no setting, and gives the keys back when it ends.

    python try_windows_keys.py          presses the keys itself, in about 5 seconds
    python try_windows_keys.py --hand   you press them, for 60 seconds
"""
from __future__ import annotations

import subprocess
import sys
import threading
import time
from typing import Callable


class SystemKeys:
    """How one system hands out the media keys. This one never does."""

    def show(self, state: str) -> None:
        """Says what plays, `playing`, `paused` or `none`; called often, mostly with nothing new."""


class WindowsKeys(SystemKeys):
    """
    Windows's, as hot keys: they reach the one thread that has them, and no other app, while there
    is a reading. Being the system's media player instead would take packages of its own; what is
    missed is a Bluetooth headset's buttons, which are no keys to Windows.
    """

    # VK_MEDIA_NEXT_TRACK, VK_MEDIA_PREV_TRACK, VK_MEDIA_STOP and VK_MEDIA_PLAY_PAUSE.
    KEYS = {0xB0: 'next', 0xB1: 'previous', 0xB2: 'pause', 0xB3: 'toggle'}
    NO_REPEAT = 0x4000  # MOD_NOREPEAT: a key held down is one press
    WM_HOTKEY = 0x0312
    ANY_INPUT = 0x04FF  # QS_ALLINPUT
    TURN_MS = 200

    def __init__(self, press: Callable[[str], None]) -> None:
        self.press = press
        self.state = 'none'
        self.thread: threading.Thread | None = None
        self.error: Exception | None = None

    def show(self, state: str) -> None:
        if self.error is not None:
            raise self.error
        self.state = state
        if state != 'none' and (self.thread is None or not self.thread.is_alive()):
            self.thread = threading.Thread(target=self._have_the_keys, daemon=True)
            self.thread.start()

    def _have_the_keys(self) -> None:
        """Has the keys until there is no reading; one that another app has as a hot key stays that app's."""
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.WinDLL('user32', use_last_error=True)  # type: ignore[attr-defined]
            user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
            user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
            user32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, *[wintypes.UINT] * 3]
            user32.MsgWaitForMultipleObjects.argtypes = [wintypes.DWORD, ctypes.c_void_p, wintypes.BOOL, *[wintypes.DWORD] * 2]
            had = [key for key in self.KEYS if user32.RegisterHotKey(None, key, self.NO_REPEAT, key)]
            if not had:
                raise ctypes.WinError(ctypes.get_last_error())  # type: ignore[attr-defined]
            try:
                said = wintypes.MSG()
                while self.state != 'none':
                    user32.MsgWaitForMultipleObjects(0, None, False, self.TURN_MS, self.ANY_INPUT)
                    while user32.PeekMessageW(ctypes.byref(said), None, 0, 0, 1):  # 1: PM_REMOVE
                        if said.message == self.WM_HOTKEY and said.wParam in self.KEYS:
                            self.press(self.KEYS[said.wParam])
            finally:
                for key in had:
                    user32.UnregisterHotKey(None, key)
        except Exception as err:
            self.error = err


def main() -> int:
    import ctypes
    import os

    # Not the platform module, which starts another program to ask Windows its version.
    on = sys.getwindowsversion()
    print(f'Windows {on.major}.{on.minor}.{on.build}, Python {sys.version.split()[0]}, {os.environ.get("PROCESSOR_ARCHITECTURE")}')
    user32 = ctypes.windll.user32
    pressed: list[str] = []

    def heard(key: str) -> None:
        pressed.append(key)
        print(f'   heard: {key}', flush=True)

    def is_free(code: int) -> bool:
        if not user32.RegisterHotKey(None, 99, 0x4000, code):
            return False
        user32.UnregisterHotKey(None, 99)
        return True

    # A key another app has is never pressed here: it would work that app. A program of its own looks
    # first, so that this one has touched no key before the plugin's part does.
    look = 'import ctypes\nfor code in %r: print(ctypes.windll.user32.RegisterHotKey(None, 99, 0x4000, code))' % list(WindowsKeys.KEYS)
    seen = subprocess.run([sys.executable, '-c', look], capture_output=True, text=True, timeout=20).stdout.split()
    if len(seen) != len(WindowsKeys.KEYS):
        print('FAILED: could not see which keys are free, so nothing was pressed')
        return 1
    others = [code for code, got in zip(WindowsKeys.KEYS, seen) if got == '0']
    if others:
        print('another app already has:', [WindowsKeys.KEYS[code] for code in others])
    keys = WindowsKeys(heard)
    keys.show('playing')
    time.sleep(0.6)
    if keys.error is not None:
        print('FAILED: Windows gave none of the keys:', repr(keys.error))
        return 1
    ours = [code for code in WindowsKeys.KEYS if code not in others and not is_free(code)]
    print('the plugin has:', [WindowsKeys.KEYS[code] for code in ours])
    to_press = [code for code in (0xB3, 0xB1, 0xB0) if code in ours]
    try:
        if '--hand' in sys.argv:
            print('Press previous, play/pause and next on the keyboard, with music playing too if you like. 60 seconds.')
            time.sleep(60)
            print('heard in all:', pressed)
            return 0 if pressed else 1
        for code in to_press:
            user32.keybd_event(code, 0, 0, 0)
            user32.keybd_event(code, 0, 2, 0)
            time.sleep(0.5)
    finally:
        keys.show('none')
        if keys.thread is not None:
            keys.thread.join(3)
    back = [code for code in ours if is_free(code)]
    print('given back:', [WindowsKeys.KEYS[code] for code in back])
    good = bool(to_press) and pressed == [WindowsKeys.KEYS[code] for code in to_press] and back == ours and len(ours) + len(others) == 4
    print('ALL OK' if good else f'FAILED: heard {pressed}')
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main())
