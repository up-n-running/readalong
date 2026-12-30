"""Writes try_windows_keys.py: the plugin's own Windows part, cut out of serve.py word for word, with a small test round it."""
import ast, sys
from pathlib import Path
src = Path(sys.argv[1]).read_text(); parts = {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.ClassDef)}
HEAD = '''"""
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


'''
TAIL = '''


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
    look = 'import ctypes\\nfor code in %r: print(ctypes.windll.user32.RegisterHotKey(None, 99, 0x4000, code))' % list(WindowsKeys.KEYS)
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
'''
Path(sys.argv[2]).write_text(HEAD + parts['SystemKeys'] + '\n\n\n' + parts['WindowsKeys'] + TAIL)
