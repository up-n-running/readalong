"""Spotify on this Mac: does it take the keys from a reading when one track ends by itself and the next begins?
Songs are moved to 9 s before their end, to save time. Anything of 20 minutes or more is never moved: its own end is waited for.
Args: scratch, plugin, python, seconds in all, tries wanted."""
import ctypes, json, subprocess, sys, time
S, T, PY = sys.argv[1:4]; ALL, TRIES = map(int, sys.argv[4:6]); t0 = time.monotonic(); note = lambda *a: print(time.strftime('%H:%M:%S'), *a, flush=True)
mr = ctypes.CDLL('/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote'); mr.MRMediaRemoteSetElapsedTime.argtypes = [ctypes.c_double]; mr.MRMediaRemoteSetElapsedTime.restype = None
def who(): return json.loads(subprocess.run(['osascript', '-l', 'JavaScript', S + '/whod.js'], capture_output=True, text=True).stdout or '{}')
def here(): return any(l.split(' ', 1)[1].startswith('Spotify') and 'out: 1' in l for l in subprocess.run([S + '/sound'], capture_output=True, text=True).stdout.splitlines())
reads = lambda: subprocess.run(['pgrep', '-x', 'afplay'], capture_output=True).returncode == 0
R = subprocess.Popen([PY, '-I', S + '/player.py', T + '/server', 'reading'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); R.stdout.readline()
def tell(w): R.stdin.write(w + '\n'); R.stdin.flush()
name = lambda w: 'stand-in reading' if w.get('pid') == R.pid else 'real reading' if w.get('title') == "Claude's reply" else w.get('name') or str(w.get('pid'))
taken = kept = plain = 0; last = None; moved = set(); note('watching')
try:
    while time.monotonic() - t0 < ALL and taken + kept < TRIES:
        w = who(); k = (name(w), w.get('playing'))
        if k != last: note('keys:', *k); last = k
        if name(w) != 'Spotify' or not w.get('playing') or not w.get('length') or not here(): time.sleep(1.5); continue
        left = w['length'] - w['now']; title = w['title']; song = w['length'] < 1200
        if song and left > 14 and title not in moved and not reads():
            time.sleep(3)   # let it play a moment first
            v = who()
            if name(v) == 'Spotify' and v.get('title') == title and v.get('playing'): moved.add(title); mr.MRMediaRemoteSetElapsedTime(v['length'] - 9); time.sleep(1); v = who(); note('song moved near its end:', round(v.get('now') or -1), 'of', round(v.get('length') or -1))
            continue
        if left > 7: time.sleep(min(1.5, max(.2, left - 7))); continue
        first = song and plain == 0
        if not first and not reads(): tell('play'); time.sleep(.4)
        note('ends in', round(left, 1), 's;', 'a song' if song else 'an episode of %d min' % (w['length'] / 60), '| keys:', name(who())); end = time.monotonic() + max(left, 0) + 9; got = None; seen = None
        while time.monotonic() < end:
            x = who(); y = (name(x), x.get('playing'), 'same track' if x.get('title') == title else 'other track' if name(x) == 'Spotify' else '')
            if y != seen: note('   ', *y); seen = y
            if not first and y[0] == 'Spotify': got = y; end = min(end, time.monotonic() + 3)
        on = here(); tell('none'); time.sleep(.8); x = who(); changed = x.get('title') != title and name(x) == 'Spotify'
        if first: plain += 1; note('without a reading: seen above')
        elif not changed: note('no next track began; does not count')
        elif got: taken += 1; note('** TAKEN by Spotify')
        else: kept += 1; note('kept through the change; Spotify makes sound:', on)
        last = None
    print(f'taken {taken}, kept {kept}', flush=True)
finally: R.stdin.close()
