"""In a D-Bus session: the real service with a silent player, pressed with playerctl and with Cinnamon's own key handler."""
import json, os, secrets, subprocess, sys, threading, time, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, '/repo/server'); sys.dont_write_bytecode = True
from test_serve import Upstream
DATA = Path('/tmp/data'); DATA.mkdir(exist_ok=True); PORT = 8895; TOKEN = secrets.token_urlsafe(16); T0 = time.monotonic(); ok = True
def note(*s): print(f'{time.monotonic()-T0:6.2f}s', *s, flush=True)
def expect(what, got, want):
    global ok; good = got == want; ok = ok and good; note('ok  ' if good else 'FAIL', what, repr(got), '' if good else f'(wanted {want!r})')
def ask(route, body=None):
    r = urllib.request.Request(f'http://127.0.0.1:{PORT}{route}', data=None if body is None else json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'X-Readalong-Token': TOKEN})
    try:
        with urllib.request.urlopen(r, timeout=30) as a: return json.loads(a.read())
    except urllib.error.HTTPError as e: return json.loads(e.read())
def ctl(*a): r = subprocess.run(['playerctl', *a], capture_output=True, text=True); return (r.stdout + r.stderr).strip()
up = ThreadingHTTPServer(('127.0.0.1', 0), Upstream); threading.Thread(target=up.serve_forever, daemon=True).start()
env = {**os.environ, 'READALONG_TOKEN': TOKEN, 'READALONG_PLAYER': 'null', 'READALONG_MIC': 'off'}
svc = subprocess.Popen([sys.executable, '-B', '/repo/server/serve.py', 'run', '--data', str(DATA), '--port', str(PORT)], env=env, stdout=open('/tmp/service.log', 'w'), stderr=subprocess.STDOUT)
MUSIC = '''
import sys, time; sys.path.insert(0, "/repo/server"); sys.dont_write_bytecode = True
import serve
class Music(serve.LinuxKeys): NAME = "org.mpris.MediaPlayer2.music"; KEEPERS = ()
k = Music(lambda key: open("/tmp/music", "a").write(key + "\\n")); k.show("playing")
while True: time.sleep(.5); k.show("playing")
'''
def pressed_music(): p = Path('/tmp/music'); return p.read_text().split() if p.exists() else []
try:
    while True:
        try:
            c = ask('/v1/clips', {'input': 'word ' * 60, 'voice': 'x', 'speed': 1, 'upstream': f'http://127.0.0.1:{up.server_address[1]}'})
            if 'clip' in c: break
        except OSError: pass
        time.sleep(0.2)
    note('one sentence lasts', c['ms'], 'ms'); long = []
    def read():
        ask('/v1/claim', {'owner': 'a', 'yields': False, 'takes_keys': True}); return ask('/v1/play', {'clip': c['clip'], 'owner': 'a'})['play']
    def cycle(name, press, status):
        """A reading that keeps going (sentence after sentence), paused by a press and resumed by another."""
        stop = threading.Event(); ended = []
        def session():
            while not stop.is_set():
                s = ask('/v1/wait', {'play': read(), 'owner': 'a', 'seconds': 5})['state']
                if s != 'done': ended.append(s); return
        t = threading.Thread(target=session); t.start(); time.sleep(1.2); expect(f'{name}: while reading', status(), 'Playing')
        press(); t.join(3); stop.set(); expect(f'{name}: the sound ends as', ended, ['paused'])
        got = {}; w = threading.Thread(target=lambda: got.update(ask('/v1/paused', {'owner': 'a', 'seconds': 5}))); w.start(); time.sleep(1); expect(f'{name}: paused', status(), 'Paused')
        press(); w.join(); expect(f'{name}: the session is told', got.get('state'), 'resume')
    expect('before reading, players', ctl('-l'), 'No players found')
    st = lambda: ctl('-p', 'readalong', 'status')
    cycle('playerctl', lambda: ctl('-p', 'readalong', 'play-pause'), st)
    read(); time.sleep(1); note('metadata:', ctl('-p', 'readalong', 'metadata').replace('\n', ' | '))
    r = subprocess.run(['gdbus', 'introspect', '--session', '-d', 'org.mpris.MediaPlayer2.readalong', '-o', '/org/mpris/MediaPlayer2'], capture_output=True, text=True); expect('introspection reads', 'PlayPause' in r.stdout and r.returncode, 0)
    ask('/v1/release', {'owner': 'a'}); time.sleep(1.8); expect('reading over, players', ctl('-l'), 'No players found')
    # Cinnamon's own handler of the media keys, asked as Cinnamon asks it when the key is pressed.
    csd = next(p for p in (*Path('/usr/bin').glob('csd-media-keys'), *Path('/usr').glob('lib*/**/csd-media-keys')) if p.exists())
    h = subprocess.Popen([str(csd)], stdout=open('/tmp/csd.log', 'w'), stderr=subprocess.STDOUT); time.sleep(2)
    x = subprocess.run(['gdbus', 'introspect', '--session', '-d', 'org.cinnamon.SettingsDaemon.KeybindingHandler', '-o', '/org/cinnamon/SettingsDaemon/KeybindingHandler'], capture_output=True, text=True); note('Cinnamon handler', csd, 'running' if h.poll() is None else 'ENDED', [l.strip() for l in x.stdout.splitlines() if '(' in l and 'signals' not in l][:6], x.stderr[:200])
    if h.poll() is not None: ok = False; raise SystemExit('no handler: ' + Path('/tmp/csd.log').read_text()[-500:])
    PLAY = int(os.environ.get('PLAY_ACTION', '0'))
    if PLAY:
        key = lambda PLAY=PLAY: subprocess.run(['gdbus', 'call', '--session', '-d', 'org.cinnamon.SettingsDaemon.KeybindingHandler', '-o', '/org/cinnamon/SettingsDaemon/KeybindingHandler', '-m', 'org.cinnamon.SettingsDaemon.KeybindingHandler.HandleKeybinding', str(PLAY)], capture_output=True, text=True)
        note('one call says', repr((lambda r: (r.stdout + r.stderr).strip())(key())))
        cycle('Cinnamon key', key, st); ask('/v1/release', {'owner': 'a'}); time.sleep(1.8)
        for name, n, by in (('next', 4, 1), ('previous', 3, -1)):
            p = read(); time.sleep(.9); q = threading.Thread(target=key, args=(PLAY + n,)); p = read(); q.start(); w = ask('/v1/wait', {'play': p, 'owner': 'a', 'seconds': 3}); q.join()
            if w['state'] == 'done': w = ask('/v1/play', {'clip': c['clip'], 'owner': 'a'})
            expect(f'Cinnamon {name}', (w['state'], w.get('steps')), ('stepped', [by]))
        ask('/v1/release', {'owner': 'a'}); time.sleep(1.8)
        m = subprocess.Popen([sys.executable, '-c', MUSIC]); time.sleep(1.5); key(); time.sleep(.5); expect('music alone gets the key', pressed_music(), ['toggle'])
        cycle('Cinnamon key, music also open', key, st); expect('music pressed meanwhile', pressed_music(), ['toggle'])
        ask('/v1/release', {'owner': 'a'}); time.sleep(1.8); key(); time.sleep(.5); expect('reading over, music has the key again', pressed_music(), ['toggle', 'toggle']); m.kill()
    h.kill()
finally:
    try: ask('/v1/shutdown', {})
    except Exception: pass
    svc.wait(10)
print('ALL OK' if ok else 'SOMETHING FAILED'); print(Path('/tmp/service.log').read_text()[-900:]); print('csd:', Path('/tmp/csd.log').read_text()[-600:] if Path('/tmp/csd.log').exists() else '')
