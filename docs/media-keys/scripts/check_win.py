"""Under Wine: WindowsKeys on real Win32 calls, with keys pressed as a keyboard sends them; and beside a program that has one already."""
import ctypes, os, subprocess, sys, time
sys.path.insert(0, 'Z:\\repo\\server'); sys.dont_write_bytecode = True
import serve
ok = True; T0 = time.monotonic()
def expect(what, got, want):
    global ok; good = got == want; ok = ok and good; print(f'{time.monotonic()-T0:5.1f}s', 'ok  ' if good else 'FAIL', what, got, '' if good else f'(wanted {want})', flush=True)
u = ctypes.windll.user32
def press(k): u.keybd_event(k, 0, 0, 0); u.keybd_event(k, 0, 2, 0); time.sleep(0.4)
print(sys.version, os.name, sys.platform)
pressed = []; keys = serve.system_keys(pressed.append); expect('chosen', type(keys).__name__, 'WindowsKeys')
free = lambda *ks: (lambda r: r[0] if len(r) == 1 else r)([l == '1' for l in subprocess.run([sys.executable, '-c', f'import ctypes\nfor k in {ks}: print(int(bool(ctypes.windll.user32.RegisterHotKey(None, 1, 0, k))))'], capture_output=True, text=True).stdout.split()])
expect('before reading, play/pause is free', free(0xB3), True)
keys.show('playing'); time.sleep(.6); expect('error', keys.error, None); expect('while reading, it is ours', free(0xB3), False)
for k in (0xB3, 0xB1, 0xB0, 0xB2, 0x20): press(k)
expect('pressed (and space left alone)', pressed, ['toggle', 'previous', 'next', 'pause'])
keys.show('paused'); time.sleep(.4); press(0xB3); expect('paused, still ours', pressed[4:], ['toggle'])
keys.show('none'); keys.thread.join(3); expect('thread ended', keys.thread.is_alive(), False); expect('given back', free(*keys.KEYS), [True] * 4)
press(0xB3); expect('no more presses', len(pressed), 5)
h = subprocess.Popen([sys.executable, '-c', 'import ctypes,time; print(ctypes.windll.user32.RegisterHotKey(None,1,0,0xB3),flush=True); time.sleep(5)'], stdout=subprocess.PIPE, text=True); print('another app has play/pause:', h.stdout.readline().strip())
keys.show('playing'); time.sleep(.6); expect('the others are still had', (keys.error, free(0xB0, 0xB1)), (None, [False, False])); press(0xB0); expect('next works', pressed[5:], ['next'])
keys.show('none'); keys.thread.join(3); h.wait()
print('ALL OK' if ok else 'SOMETHING FAILED')
