"""Three real players, near silent, each going through short tracks by itself, while a stand-in reading has the keys."""
import http.server, json, os, random, struct, subprocess, sys, threading, time, wave
S, T, PY = sys.argv[1:4]; W = S + '/players'; t0 = time.monotonic(); now = lambda: f'{time.monotonic()-t0:5.1f}s'
LEN = {'chrome': 7, 'firefox': 8.5, 'vlc': 10}
for name, secs in LEN.items():
    for i in range(6):
        with wave.open(f'{W}/{name}{i}.wav', 'wb') as f: f.setparams((1, 2, 22050, 0, 'NONE', '')); f.writeframes(b''.join(struct.pack('<h', random.randint(-6, 6)) for _ in range(int(22050 * secs))))
PAGE = '''<title>%(n)s</title><audio id=a></audio><script>let i=0;const a=document.getElementById('a');function go(){fetch('/log?%(n)s track '+i);navigator.mediaSession.metadata=new MediaMetadata({title:'%(n)s track '+i});a.src='/%(n)s'+(i++ %% 6)+'.wav';a.play().catch(e=>fetch('/log?%(n)s '+e))}a.onended=go;go()</script>'''
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a): super().__init__(*a, directory=W)
    def do_GET(s):
        if s.path.startswith('/log'): print(now(), '   ', s.path[5:].replace('%20', ' '), flush=True); s.send_response(204); s.end_headers(); return
        if s.path.startswith('/page/'): b = (PAGE % {'n': s.path[6:]}).encode(); s.send_response(200); s.send_header('Content-Type', 'text/html'); s.end_headers(); s.wfile.write(b); return
        super().do_GET()
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); port = srv.server_port; threading.Thread(target=srv.serve_forever, daemon=True).start()
if subprocess.run(['pgrep', '-x', 'afplay'], capture_output=True).returncode == 0: sys.exit('something is being read; not started')
os.makedirs(W + '/ff', exist_ok=True); open(W + '/ff/user.js', 'w').write('user_pref("media.autoplay.default",0);user_pref("media.autoplay.blocking_policy",0);user_pref("browser.shell.checkDefaultBrowser",false);user_pref("browser.aboutwelcome.enabled",false);user_pref("datareporting.policy.dataSubmissionEnabled",false);user_pref("browser.startup.homepage_override.mstone","ignore");')
q = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
ps = {'Chrome': subprocess.Popen(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', f'--user-data-dir={W}/cr', '--use-mock-keychain', '--no-first-run', '--no-default-browser-check', '--autoplay-policy=no-user-gesture-required', '--disable-sync', '--window-size=400,300', f'http://127.0.0.1:{port}/page/chrome'], **q),
      'Firefox': subprocess.Popen(['/Applications/Firefox.app/Contents/MacOS/firefox', '-no-remote', '-profile', W + '/ff', f'http://127.0.0.1:{port}/page/firefox'], **q),
      'VLC': subprocess.Popen(['/Applications/VLC.app/Contents/MacOS/VLC', '--ignore-config', '--no-macosx-recentitems', '--loop', *[f'{W}/vlc{i}.wav' for i in range(6)]], **q)}
R = subprocess.Popen([PY, '-I', S + '/player.py', T + '/server', 'reading'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); R.stdout.readline()
def tell(w): R.stdin.write(w + '\n'); R.stdin.flush()
def who():
    d = json.loads(subprocess.run(['osascript', '-l', 'JavaScript', S + '/who.js'], capture_output=True, text=True).stdout or '{}'); return 'reading' if d.get('pid') == R.pid else f"{d.get('name') or d.get('pid')} ({d.get('title')}, playing {d.get('playing')})"
try:
    last = None; seen = set()
    while time.monotonic() - t0 < 14:   # who comes forward while they start
        w = who()
        if w != last: print(now(), 'keys:', w, flush=True); last = w
        time.sleep(.2)
    tell('play'); time.sleep(.5); print(now(), '== the reading starts; keys:', who(), flush=True); last = 'reading'; takes = {}
    while time.monotonic() - t0 < 55:
        w = who()
        if w != 'reading': print(now(), '** TAKEN by', w, flush=True); takes[w.split(' (')[0]] = takes.get(w.split(' (')[0], 0) + 1; tell('pauseplay0'); time.sleep(.4)
        time.sleep(.12)
    print('taken:', takes)
finally:
    R.stdin.close()
    for n, p in ps.items(): print(n, 'was running' if p.poll() is None else f'had ended ({p.returncode})'); p.terminate()
    time.sleep(1.5); [p.kill() for p in ps.values() if p.poll() is None]
