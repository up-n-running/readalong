"""A page with one button for a person's own browser: it goes through short, near-silent tracks by itself, while a stand-in reading has the keys. Args: scratch, plugin, python, port, seconds to wait for the click, seconds to watch."""
import http.server, json, os, random, struct, subprocess, sys, threading, time, wave
S, T, PY = sys.argv[1:4]; PORT, WAIT, WATCH = map(int, sys.argv[4:7]); W = S + '/players'; t0 = time.monotonic(); now = lambda: f'{time.monotonic()-t0:5.1f}s'; clicked = threading.Event(); done = threading.Event()
for i in range(8):
    with wave.open(f'{W}/click{i}.wav', 'wb') as f: f.setparams((1, 2, 22050, 0, 'NONE', '')); f.writeframes(b''.join(struct.pack('<h', random.randint(-60, 60)) for _ in range(int(22050 * 8))))
PAGE = '''<!doctype html><meta charset=utf-8><title>Media key test</title><style>body{font:20px system-ui;max-width:34em;margin:15vh auto;padding:0 1em}button{font:inherit;font-size:28px;padding:.6em 1.2em}</style>
<p>This plays a very faint hiss for about a minute, in short tracks.</p><button id=b>Start</button><p id=s></p><audio id=a></audio><script>
let i=0;const $=x=>document.getElementById(x),a=$('a');function go(){fetch('/log?track '+i);navigator.mediaSession.metadata=new MediaMetadata({title:'Test track '+i});a.src='/click'+(i++%8)+'.wav';a.play().catch(e=>fetch('/log?failed: '+e))}
a.onended=go;$('b').onclick=()=>{$('b').disabled=true;$('s').textContent='Running. Please leave it alone.';fetch('/log?clicked '+navigator.userAgent.split(' ').pop());go();const t=setInterval(async()=>{if(await(await fetch('/done')).text()=='yes'){clearInterval(t);a.onended=null;a.pause();$('s').textContent='Done, thank you. You can close this tab.'}},1000)};if(location.search=='?auto')$('b').click()</script>'''
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a): super().__init__(*a, directory=W)
    def say(s, b, kind='text/html'): s.send_response(200); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(b))); s.send_header('Cache-Control', 'no-store'); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        if s.path.startswith('/log'):
            print(now(), '   ', s.path[5:].replace('%20', ' '), flush=True); s.say(b'')
            if 'clicked' in s.path: clicked.set()
        elif s.path == '/done': s.say(b'yes' if done.is_set() else b'no')
        elif s.path.split('?')[0] == '/': s.say(PAGE.encode())
        elif s.path.startswith('/click'): super().do_GET()
        else: s.send_error(404)
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); print('page ready', flush=True)
if not clicked.wait(WAIT): sys.exit('nobody pressed Start')
reads = lambda: subprocess.run(['pgrep', '-x', 'afplay'], capture_output=True).returncode == 0
R = subprocess.Popen([PY, '-I', S + '/player.py', T + '/server', 'reading'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); R.stdout.readline()
def tell(w): R.stdin.write(w + '\n'); R.stdin.flush()
def who():
    d = json.loads(subprocess.run(['osascript', '-l', 'JavaScript', S + '/who.js'], capture_output=True, text=True).stdout or '{}'); return 'stand-in reading' if d.get('pid') == R.pid else 'real reading' if d.get('title') == "Claude's reply" else f"{d.get('name') or d.get('pid')} ({d.get('title')}, playing {d.get('playing')})"
last = None
def look():
    global last; w = who()
    if w != last: print(now(), 'keys:', w, flush=True); last = w
    return w
try:
    until = time.monotonic() + 240; quiet = time.monotonic()
    while time.monotonic() < until and time.monotonic() - quiet < 6:   # its own start, and any real reading, first
        look(); quiet = time.monotonic() if reads() else quiet; time.sleep(.15)
    tell('play'); time.sleep(.5); print(now(), '== the stand-in reading starts; keys:', look(), flush=True); taken = 0; end = time.monotonic() + WATCH
    while time.monotonic() < end:
        if 'reading' not in look(): taken += 1; tell('pauseplay0'); time.sleep(.4)
        time.sleep(.12)
    print('taken', taken, 'times' + (' (a real reading was on for part of it)' if reads() else ''))
finally:
    R.stdin.close(); done.set(); time.sleep(3)
