import os, sys, asyncio, random, time, threading, collections
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'copy2/server'); import serve
class V(serve.Voice):
    def _run(self, play, path, seconds, wanted):
        play.started.set(); end=time.monotonic()+30
        while play.stop_as is None and time.monotonic()<end: time.sleep(.001)
        time.sleep(random.choice((0,0,.002,.006)))   # the player takes a moment to die
        self._settle(play, play.stop_as or 'done')
class Run:  # hooks/reader.ts, line by line
    def __init__(s,v,rng,n,owner='A',keys=True): s.v,s.r,s.n,s.owner,s.keys=v,rng,n,owner,keys; s.index=0; s.phase='loading'; s.token=0; s.claimed=s.awaiting=s.looping=s.closed=False; s.pauses=s.refused=0; s.made=set(); s.tasks=set()
    def go(s,c): t=asyncio.ensure_future(c); s.tasks.add(t); t.add_done_callback(s.tasks.discard); return t
    async def call(s,f,*a,**k):
        await asyncio.sleep(s.r.choice((0,0,.001,.003)))
        def do():
            s.v.asks(s.owner,1)
            try: return f(*a,**k)
            finally: s.v.asks(s.owner,-1)
        x=await asyncio.get_running_loop().run_in_executor(POOL,do); await asyncio.sleep(s.r.choice((0,.001))); return x
    async def toggle(s):
        s.token+=1
        if s.closed: return
        if s.phase=='paused':
            s.phase='playing' if s.index in s.made else 'loading'
            if s.awaiting:
                c=s.call(s.v.heed_keys,s.owner,True,True)
                if FIX: await c
                else: s.go(c)
                if FIX and (s.closed or s.phase=='paused'): return
            s.go(s.loop())
        else:
            s.phase='paused'; await s.letgo(); s.go(s.await_keys())
    async def await_keys(s):
        s.pauses+=1; p=s.pauses; still=lambda: not s.closed and s.phase=='paused' and s.pauses==p
        await asyncio.sleep(0)
        if not s.keys: return
        while still():
            s.awaiting=True
            st,steps=await s.call(s.v.wait_for_keys,s.owner,15)
            if not still() or st=='over': return
            if st=='resume': return await s.toggle()
            if st=='mic': s.refused+=1
            if st=='stepped': await s.move(steps)
    async def move(s,steps):
        if not steps or s.closed: return
        at=s.index
        for by in steps: at = at if at>=s.n else max(0,at+by)
        await s.step(at-s.index)
    async def step(s,d):
        if s.closed: return
        i=max(0,s.index+d)
        if i>=s.n: return await s.close()
        s.index=i; s.token+=1; await s.call(s.v.stop,s.owner)
        if s.phase!='paused': s.phase='playing' if i in s.made else 'loading'; s.go(s.loop())
    async def letgo(s):
        k=s.claimed or s.awaiting; s.claimed=s.awaiting=False
        if k: await s.call(s.v.release,s.owner)
    async def close(s):
        if s.closed: return
        s.closed=True; s.token+=1; await s.letgo()
    async def yieldto(s):
        if s.closed: return
        s.token+=1; s.claimed=False; s.phase='paused'; s.go(s.await_keys())
    async def loop(s):
        if s.looping or s.closed: return
        s.looping=True
        try:
            await s.call(lambda:None)  # ready: /health
            if s.closed or s.phase=='paused': return
            while not s.closed and s.phase!='paused':
                tok,i=s.token,s.index
                if i not in s.made: s.phase='loading'; await s.call(time.sleep,s.r.choice((.002,.01,.03))); s.made.add(i)
                if tok!=s.token or s.closed: continue
                if not s.claimed:
                    await s.call(s.v.claim,s.owner,False,False,s.keys)
                    if s.closed or s.phase=='paused':
                        await s.call(s.v.release,s.owner)
                        if s.phase=='paused' and not s.closed: s.go(s.await_keys())
                        return
                    s.claimed=True; s.awaiting=False
                if tok!=s.token or s.closed: continue
                s.phase='playing'
                try: p=await s.call(s.v.play,Path('x'),9,s.owner,'auto',False)
                except serve.Refused: 
                    if tok!=s.token or s.closed: continue
                    return await s.yieldto()
                while p.state=='playing':
                    if tok!=s.token or s.closed: break
                    await s.call(s.v.wait,p.id,15)
                steps = await s.call(s.v.steps_of,s.owner) if p.state=='stepped' else []
                if tok!=s.token or s.closed: continue
                if p.state=='stepped': await s.move(steps); continue
                if p.state in('taken','stopped','paused'): return await s.yieldto()
                raise RuntimeError(p.state)
        finally: s.looping=False
async def quiet(rs,v):
    last=None; same=0
    for _ in range(4000):
        await asyncio.sleep(.004)
        now=[(r.index,r.phase,r.closed,r.token,v.current and v.current.stop_as, v.owner) for r in rs]
        busy=any(not r.closed and not ((r.phase=='paused' and v.owner!=r.owner) or (v.current and v.current.owner==r.owner and v.current.stop_as is None)) for r in rs)
        same = same+1 if now==last and not busy else 0; last=now
        if same>=12: return True
    return False
async def one(seed,buttons):
    rng=random.Random(seed); mic=[False]; v=V(lambda: mic[0]); n=rng.choice((3,5,9)); r=Run(v,rng,n); r.go(r.loop()); log=[]
    if not await quiet([r],v): return seed,'never quiet at start',log
    idx,paused,over=0,False,False
    for burst in range(5):
        if MIC: mic[0]=rng.random()<.5; log.append('mic '+('on' if mic[0] else 'off'))   # someone dictates, or has finished
        if buttons and not over:
            b=rng.choice(('toggle','next','prev'))
            log.append('BTN '+b)
            if b=='toggle': paused=not paused; r.go(r.toggle())
            else:
                d=1 if b=='next' else -1; idx=max(0,idx+d); over=idx>=n; r.go(r.step(d))
            await asyncio.sleep(rng.choice((.12,.15,.2)))   # a hand needs longer than this between button and key
        for _ in range(rng.randint(1,5)):
            if over: break
            k=rng.choice(('toggle','toggle','next','previous','play','pause')); log.append(k); v.press(k)
            if k=='toggle': paused=not paused or mic[0]
            elif k=='play': paused=paused and mic[0]
            elif k=='pause': paused=True
            else: idx=max(0,idx+(1 if k=='next' else -1)); over=idx>=n
            await asyncio.sleep(rng.choice((0,0,.001,.003,.008,.02)))
        if not await quiet([r],v): return seed,'never quiet',log
        got=(r.closed,) if r.closed else (False,r.index,r.phase=='paused'); want=(True,) if over else (False,idx,paused)
        ks=v.keys_state(); wk='none' if over else 'paused' if paused else 'playing'
        if got!=want or ks!=wk: return seed,f'got {got} {ks}, want {want} {wk}',log
        if over: break
        log.append('|')
    await r.close(); return None
async def main():
    for buttons in (sys.argv[2]=='b',):
        bad=[]; t=time.time(); N=1600
        for a in range(0,N,100):
            for x in await asyncio.gather(*(one(a+i+10**6*int(sys.argv[1]),buttons) for i in range(100)),return_exceptions=True):
                if x is not None: bad.append(x)
        print('buttons too' if buttons else 'keys only','and a microphone' if MIC else '',N,'runs, wrong:',len(bad),f'{time.time()-t:.0f}s')
        for b in sorted(bad,key=lambda b:len(b[2]) if isinstance(b,tuple) else 0)[:6]: print('  ',b)
FIX=os.environ.get('FIX')=='1'; MIC=os.environ.get('MIC')=='1'
POOL=ThreadPoolExecutor(400); asyncio.run(main())
