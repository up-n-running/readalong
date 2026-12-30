"""A silent stand-in for a music app takes the keys, the real service borrows them for a reading, and the music has them back."""
import json, os, secrets, signal, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path
K = Path(__file__).parent; SERVE = sys.argv[1]; PORT = 8894; TOKEN = secrets.token_urlsafe(16); ok = True
def ask(route, body):
    r = urllib.request.Request(f'http://127.0.0.1:{PORT}{route}', data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'X-Readalong-Token': TOKEN})
    try:
        with urllib.request.urlopen(r, timeout=30) as a: return json.loads(a.read())
    except urllib.error.HTTPError as e: return json.loads(e.read())
MUSIC = "import sys,ctypes; sys.dont_write_bytecode=True; sys.path.insert(0, sys.argv[1]); import serve,signal,time\nk = serve.MacKeys(lambda key: print(key, flush=True)); k.show('playing'); new = []; signal.signal(signal.SIGUSR1, lambda *_: new.append(1)); cf = ctypes.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation'); m = ctypes.c_void_p.in_dll(cf, 'kCFRunLoopDefaultMode'); cf.CFRunLoopRunInMode.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_bool]\nwhile True:\n    cf.CFRunLoopRunInMode(m, .2, False); time.sleep(.05)\n    if new: new.clear(); k.show('paused'); cf.CFRunLoopRunInMode(m, .4, False); k.show('playing')"
def who():
    w = json.loads(subprocess.run(['osascript', '-l', 'JavaScript', str(K / 'who.js')], capture_output=True, text=True).stdout or '{}'); p = w.get('pid')
    return {svc.pid: 'readalong', music.pid: 'music'}.get(p, p or 'nobody')
def expect(what, got, want):
    global ok; ok = ok and got == want; print('ok  ' if got == want else 'FAIL', what, got, flush=True)
svc = subprocess.Popen([sys.executable, '-I', '-B', SERVE, 'run', '--data', str(K / 'data'), '--port', str(PORT)], env={**os.environ, 'READALONG_TOKEN': TOKEN, 'READALONG_PLAYER': 'null'}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
music = subprocess.Popen([sys.executable, '-c', MUSIC, str(Path(SERVE).parent)], stdout=subprocess.PIPE, text=True)
try:
    while True:
        try:
            c = ask('/v1/clips', {'input': 'The canal was still that morning, and a coal boat came slowly round the bend.', 'voice': 'af_heart', 'speed': 0.5})
            if 'clip' in c: break
        except OSError: pass
        time.sleep(.2)
    expect('music is playing, the keys are with', who(), 'music')
    for turn in (1, 2):
        ask('/v1/claim', {'owner': 'a', 'yields': False, 'takes_keys': True}); ask('/v1/play', {'clip': c['clip'], 'owner': 'a'}); time.sleep(1); expect('a reply is read, they are with', who(), 'readalong')
        ask('/v1/release', {'owner': 'a'}); ask('/v1/paused', {'owner': 'a', 'seconds': 1}); expect('it is paused, they are with', who(), 'readalong')
        ask('/v1/release', {'owner': 'a'}); time.sleep(1.6); expect('it is over, they are with', who(), 'music')
    # As Firefox and VLC do at each new track: the music stops and starts again, and takes the keys from the reading.
    ask('/v1/claim', {'owner': 'b', 'yields': False, 'takes_keys': True}); ask('/v1/play', {'clip': c['clip'], 'owner': 'b'}); time.sleep(1); expect('a reply is read, they are with', who(), 'readalong')
    music.send_signal(signal.SIGUSR1); time.sleep(1.2); expect('the music starts a new track, they are with', who(), 'music')
    ask('/v1/release', {'owner': 'b'}); ask('/v1/paused', {'owner': 'b', 'seconds': 1}); expect('the reading is paused by its button, they are with', who(), 'music')
    ask('/v1/keys', {'owner': 'b', 'takes_keys': True, 'resumes': True}); ask('/v1/claim', {'owner': 'b', 'yields': False, 'takes_keys': True}); ask('/v1/play', {'clip': c['clip'], 'owner': 'b'}); time.sleep(1); expect('and played again, they are with', who(), 'readalong')
    ask('/v1/release', {'owner': 'b'}); time.sleep(1.6); expect('it is over, they are with', who(), 'music')
finally:
    try: ask('/v1/shutdown', {})
    except Exception: pass
    svc.wait(10); music.kill()
print('ALL OK' if ok else 'SOMETHING FAILED')
