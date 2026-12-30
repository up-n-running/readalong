"""The real service, silent, and presses sent the way Control Center sends them."""
import ctypes, json, os, secrets, subprocess, sys, threading, time, urllib.error, urllib.request
from pathlib import Path
K = Path(__file__).parent; SERVE = sys.argv[1]; PORT = 8896; TOKEN = secrets.token_urlsafe(16); T0 = time.monotonic()
def note(*s): print(f'{time.monotonic()-T0:6.2f}s', *s, flush=True)
def ask(route, body=None):
    r = urllib.request.Request(f'http://127.0.0.1:{PORT}{route}', data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'X-Readalong-Token': TOKEN})
    try:
        with urllib.request.urlopen(r, timeout=30) as a: return json.loads(a.read())
    except urllib.error.HTTPError as e: return json.loads(e.read())
def who(): 
    w = json.loads(subprocess.run(['osascript', '-l', 'JavaScript', str(K / 'who.js')], capture_output=True, text=True).stdout or '{}')
    return ('OURS' if w.get('pid') == svc.pid else w.get('pid', 'nobody')), 'playing' if w.get('playing') else 'not playing'
def others(): return 'OURS' if who()[0] == 'OURS' else 'not ours'  # nobody's, or a music app's that is open
mr = ctypes.CDLL('/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote'); mr.MRMediaRemoteSendCommand.argtypes = [ctypes.c_int, ctypes.c_void_p]
def press(n=2):
    if who()[0] != 'OURS': note('NOT OURS, nothing sent', who()); return
    note('press', {2: 'toggle', 0: 'play', 1: 'pause', 4: 'next', 5: 'previous'}[n]); mr.MRMediaRemoteSendCommand(n, None)
mic = K / 'recording'; mic.unlink(missing_ok=True)  # a pretend microphone: it records while this file exists
env = {**os.environ, 'READALONG_TOKEN': TOKEN, 'READALONG_PLAYER': 'null', 'READALONG_MIC': f'file:{mic}'}
svc = subprocess.Popen([sys.executable, '-I', SERVE, 'run', '--data', str(K / 'data'), '--port', str(PORT)], env=env, stdout=open(K / 'service.log', 'w'), stderr=subprocess.STDOUT)
rss = lambda: int(subprocess.run(['ps', '-o', 'rss=', '-p', str(svc.pid)], capture_output=True, text=True).stdout) // 1024
SAY = {'input': 'The canal was still that morning, and a coal boat came slowly round the bend towards the lock, while the heron stood and watched it go.', 'voice': 'af_heart', 'speed': 0.6}
ok = True
def expect(what, got, want):
    global ok; good = got == want; ok = ok and good; note('ok  ' if good else 'FAIL', what, got, '' if good else f'(wanted {want})')
try:
    while True:
        try: c = ask('/v1/clips', SAY)
        except OSError: c = {}
        if 'clip' in c: break
        time.sleep(0.2)
    m0 = rss(); expect('before reading, the key is', others(), 'not ours')
    def read(owner):
        ask('/v1/claim', {'owner': owner, 'yields': False, 'takes_keys': True}); return ask('/v1/play', {'clip': c['clip'], 'owner': owner})['play']
    p = read('a'); time.sleep(0.9); expect('reading', who(), ('OURS', 'playing')); note(f'memory {m0} -> {rss()} MB')
    for n in (2, 1):
        press(n); expect('the sound ends as', ask('/v1/wait', {'play': p, 'owner': 'a', 'seconds': 3})['state'], 'paused')
        got = {}; t = threading.Thread(target=lambda: got.update(ask('/v1/paused', {'owner': 'a', 'seconds': 6}))); t.start(); time.sleep(0.9)
        expect('paused', who(), ('OURS', 'not playing')); press(2 if n == 2 else 0); t.join(); expect('the session is told', got.get('state'), 'resume')
        p = read('a'); time.sleep(0.7)
    for n, by in ((4, 1), (5, -1)):
        press(n); w = ask('/v1/wait', {'play': p, 'owner': 'a', 'seconds': 3}); expect('while reading, moved', (w['state'], w.get('steps')), ('stepped', [by]))
        p = read('a'); time.sleep(0.7)
    press(2); ask('/v1/wait', {'play': p, 'owner': 'a', 'seconds': 3}); time.sleep(0.7)
    press(4); expect('while paused, moved', ask('/v1/paused', {'owner': 'a', 'seconds': 3}), {'state': 'stepped', 'steps': [1]}); expect('still paused', who(), ('OURS', 'not playing'))
    mic.touch()  # someone dictates: the key resumes nothing, and is still ours, so it starts no music
    press(2); expect('while something records, the session is told', ask('/v1/paused', {'owner': 'a', 'seconds': 3}), {'state': 'mic', 'steps': []}); time.sleep(0.7); expect('still paused, still ours', who(), ('OURS', 'not playing'))
    mic.unlink(); expect('it does not go on by itself', ask('/v1/paused', {'owner': 'a', 'seconds': 1.5}), {'state': 'paused', 'steps': []})
    press(2); expect('once nothing records, the key resumes it', ask('/v1/paused', {'owner': 'a', 'seconds': 3}), {'state': 'resume', 'steps': []})
    p = read('a'); time.sleep(0.7)
    expect('reading again', who(), ('OURS', 'playing')); ask('/v1/release', {'owner': 'a'}); time.sleep(1.5); expect('reading over, the key is', others(), 'not ours')
    ask('/v1/claim', {'owner': 'b', 'yields': False}); ask('/v1/play', {'clip': c['clip'], 'owner': 'b'}); time.sleep(0.9); expect('a session with the key off', others(), 'not ours')
finally:
    try: ask('/v1/shutdown', {})
    except Exception: pass
    try: svc.wait(10)
    except Exception: svc.terminate()
    mic.unlink(missing_ok=True)
print('ALL OK' if ok else 'SOMETHING FAILED'); print((K / 'service.log').read_text()[-600:])
