import json, os, subprocess, sys, time
sys.dont_write_bytecode=True; N,T,PY=sys.argv[1:4]; D=N; sys.path[:0]=[N,T+'/server']; import serve
if subprocess.run(['pgrep','-x','afplay'],capture_output=True).returncode==0: sys.exit('something is being read; not started')
serve.SHOWN_AS={'title':'reading'}; R=serve.MacKeys(lambda k:print('PRESS',k)); me=os.getpid()
def run(s):
    e=time.monotonic()+s
    while time.monotonic()<e: R.foundation.CFRunLoopRunInMode(R.mode,0.02,0)
def st(n): R._send(R.playing,'setPlaybackState:',serve.Number(n))
pipe=dict(stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True); M=subprocess.Popen([PY,'-I',D+'/player.py',T+'/server','music'],**pipe); M.stdout.readline(); L=subprocess.Popen([PY,'-I',N+'/ask.py',N,'stay'],**pipe)
def tell(w): M.stdin.write(w+'\n'); M.stdin.flush()
def stay(): L.stdin.write('\n'); L.stdin.flush(); return int(L.stdout.readline())
def fresh(): return int(subprocess.run([PY,'-I',N+'/ask.py',N],capture_output=True,text=True).stdout or 0)
def apple(): return json.loads(subprocess.run(['osascript','-l','JavaScript',D+'/who.js'],capture_output=True,text=True).stdout or '{}').get('pid',0)
W={'python, kept running':stay,'python, started each time':fresh,"Apple's osascript, each time":apple}; ok={w:0 for w in W}; ms={w:[] for w in W}; bad=[]
def ask(want):
    for w,f in W.items():
        t=time.monotonic(); g=f(); ms[w].append((time.monotonic()-t)*1000); ok[w]+=g==want
        if g!=want: bad.append((w,'said',{me:'reading',M.pid:'music'}.get(g,g),'not',{me:'reading',M.pid:'music'}[want]))
try:
    tell('play'); run(.5); R.show('playing'); run(.3)
    for i in range(8):
        ask(me); tell('pauseplay0'); run(.15); ask(M.pid); st(2); st(1); run(.1)
finally:
    R.show('none'); run(.4); tell('none'); time.sleep(.3); [p.stdin.close() or p.wait(5) for p in (M,L)]
for w in W: print(f'{w:30} right {ok[w]}/16   {min(ms[w]):.0f} to {max(ms[w]):.0f} ms')
print(bad[:6])
