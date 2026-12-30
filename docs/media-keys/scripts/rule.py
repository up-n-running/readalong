import json, os, subprocess, sys, time
S, T, PY = sys.argv[1:4]
def start(name): p = subprocess.Popen([PY, '-I', S + '/player.py', T + '/server', name], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True); p.stdout.readline(); return p
def tell(p, w, wait=.7): p.stdin.write(w + '\n'); p.stdin.flush(); time.sleep(wait)
def who():
    d = json.loads(subprocess.run(['osascript', '-l', 'JavaScript', S + '/who.js'], capture_output=True, text=True).stdout or '{}'); return {R.pid: 'reading', M.pid: 'music'}.get(d.get('pid'), d.get('name') or d.get('pid'))
def busy(): return subprocess.run(['pgrep', '-x', 'afplay'], capture_output=True).returncode == 0
if busy(): sys.exit('something is being read; not started')
R, M = start('reading'), start('music'); t0 = time.monotonic()
try:
    for what, steps in [('title changes only', ['title']), ('says "playing" again', ['again']), ('title, then "playing" again', ['title+again']), ('pause and play at once', ['pauseplay0']),
                        ('pause, 0.4 s, play', ['raw_pause', 'again']), ('stop, 0.4 s, play', ['raw_stop', 'again']), ('info cleared, new title', ['noinfo', 'title']), ('info cleared, stop, title, play', ['noinfo', 'raw_stop', 'title', 'again'])]:
        if busy(): print('a reading began; stopped here'); break
        tell(M, 'play'); tell(R, 'play'); before = who()
        for s in steps: tell(M, s, .4)
        time.sleep(.5); after = who(); line = f'{what:34} before: {before:8} after: {after}'
        if after == 'music':
            tell(R, 'again'); a = who(); tell(R, 'pauseplay0'); b = who(); line += f'   | reading says playing again: {a}; pause+play: {b}'
        print(line, flush=True); tell(R, 'none', .2); tell(M, 'none', .3)
finally:
    for p in (R, M): p.stdin.close(); p.wait(5)
print(f'{time.monotonic()-t0:.0f}s')
