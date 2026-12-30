# How long after play is pressed the media keys are the reading's, against how long until its first sentence is made.
# Asks a real voice of its own (another port, nothing played) as the plugin does. `real` takes the Mac's own keys for a moment, and presses none.
import json, os, subprocess, sys, time, urllib.request
S, serve, data, port, how = sys.argv[1:6]; U = f'http://127.0.0.1:{port}'; mark = f'{data}/keys-{port}'; TEXT = 'This is the first sentence of a long reply, of a usual length for one.'
env = {**os.environ, 'READALONG_MIC': 'off', **({} if how == 'real' else {'READALONG_KEYS': 'file:' + mark})}
if os.path.exists(mark): os.unlink(mark)
def post(route, body):
    r = urllib.request.Request(U + route, json.dumps(body).encode(), {'Content-Type': 'application/json', 'X-Readalong-Token': open(data + '/token').read().strip()}); return json.loads(urllib.request.urlopen(r, timeout=30).read() or '{}')
def up():
    try: return json.loads(urllib.request.urlopen(U + '/health', timeout=2).read())['status'] == 'healthy'
    except Exception: return False
def ours():
    if how != 'real': return os.path.exists(mark) and open(mark).read() == 'playing'
    return json.loads(subprocess.run(['osascript', '-l', 'JavaScript', S + '/who.js'], capture_output=True, text=True).stdout or '{}').get('pid') == P.pid
def pressed(owner, t0):
    """As the plugin does: told every 250 ms until it answers, while the first sentence is made beside it."""
    import threading
    got = {}
    def tell():
        while 'sentence' not in got:
            try: post('/v1/keys', {'owner': owner, 'takes_keys': True, 'resumes': True}); return
            except Exception: time.sleep(.25)
    def make():
        while not up(): time.sleep(.05)
        c = post('/v1/clips', {'input': TEXT + owner, 'voice': 'af_heart', 'speed': 1.2}); got['sentence'] = time.monotonic() - t0
        post('/v1/claim', {'owner': owner, 'yields': False, 'takes_keys': True})
    ts = [threading.Thread(target=f) for f in (tell, make)]; [t.start() for t in ts]
    while 'keys' not in got and time.monotonic() - t0 < 25:
        if ours(): got['keys'] = time.monotonic() - t0
        else: time.sleep(.02)
    [t.join() for t in ts]; post('/v1/release', {'owner': owner}); time.sleep(1.5); return f"keys after {got.get('keys', 99):.2f} s, first sentence made after {got['sentence']:.2f} s"
t0 = time.monotonic(); P = subprocess.Popen([sys.executable, '-I', serve, 'run', '--data', data, '--port', port, '--idle-minutes', '5'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    print('voice asleep:', pressed('a', t0)); print('voice up:    ', pressed('b', time.monotonic())); print('voice up:    ', pressed('c', time.monotonic()))
finally: P.terminate(); P.wait(10)
