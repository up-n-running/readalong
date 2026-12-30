import os, subprocess, sys, tempfile, time
sys.dont_write_bytecode=True; N,T,PY=sys.argv[1:4]; D=N; sys.path[:0]=[N,T+'/server']; import serve, seen
if subprocess.run(['pgrep','-x','afplay'],capture_output=True).returncode==0: sys.exit('something is being read; not started')
serve.SHOWN_AS={'title':'reading'}; R=serve.MacKeys(lambda k:print('PRESS',k)); me=os.getpid()
def run(s):
    e=time.monotonic()+s
    while time.monotonic()<e: R.foundation.CFRunLoopRunInMode(R.mode,0.02,0)
def st(n): R._send(R.playing,'setPlaybackState:',serve.Number(n))
M=subprocess.Popen([PY,'-I',D+'/player.py',T+'/server','music'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True); M.stdout.readline()
def tell(w): M.stdin.write(w+'\n'); M.stdin.flush()
name=lambda h:{me:'reading',M.pid:'music'}.get(h[0],h[1]) if h else 'nobody'
def until(who,limit=0.5):
    t=time.monotonic()
    while time.monotonic()-t<limit:
        if name(seen.holder())==who: return f'{(time.monotonic()-t)*1000:.0f} ms'
        run(.005)
    return f'NEVER in {limit}s'
W=subprocess.Popen(['osascript','-l','JavaScript',N+'/watch.js'],stdout=(seen_by:=tempfile.TemporaryFile('w+')),env={**os.environ,'SECS':'12'}); mark=lambda s:print(int(time.time()*1000),s,flush=True)
try:
    run(1); mark('start; held by '+name(seen.holder())); tell('play'); run(.6); R.show('playing'); print('  reading has the keys after',until('reading')); run(.6)
    mark('A: taking them back 12 times while still holding them')
    for i in range(12): st(2); st(1); run(.25)
    mark('A over; held by '+name(seen.holder())); lost=back=0; L=[]
    mark('B: music takes them 8 times, the reading looks and takes them back')
    for i in range(8):
        tell('pauseplay0'); a=until('music'); st(2); st(1); b=until('reading'); L.append(f'{a}/{b}'); run(.3)
    print('  seen lost after / back after:',', '.join(L)); mark('B over; held by '+name(seen.holder()))
finally:
    R.show('none'); run(.4); tell('none'); time.sleep(.3); M.stdin.close(); M.wait(5); run(.5); mark('end; held by '+name(seen.holder())); W.wait(20); seen_by.seek(0); print('what the watcher saw:'); print(seen_by.read())
