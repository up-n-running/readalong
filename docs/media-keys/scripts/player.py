"""A silent stand-in player: takes one word a line and does it to macOS's Now Playing."""
import os, select, sys, time
sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); import serve
serve.SHOWN_AS = {'title': sys.argv[2]}; m = serve.MacKeys(lambda k: print('PRESS', k, flush=True))
def info(title):
    i = m._send(m.objc.objc_getClass(b'NSMutableDictionary'), 'dictionary'); m._send(i, 'setObject:forKey:', m._text(title), m._text('title')); m._send(m.playing, 'setNowPlayingInfo:', i)
def state(n): m._send(m.playing, 'setPlaybackState:', serve.Number(n))
do = {'play': lambda: m.show('playing'), 'pause': lambda: m.show('paused'), 'none': lambda: m.show('none'),
 'title': lambda: info(sys.argv[2] + ' next song'), 'again': lambda: state(1), 'title+again': lambda: (info(sys.argv[2] + ' song 3'), state(1)),
 'pauseplay0': lambda: (state(2), state(1)), 'raw_pause': lambda: state(2), 'raw_stop': lambda: state(3), 'noinfo': lambda: m._send(m.playing, 'setNowPlayingInfo:', None)}
print('ready', flush=True)
while True:
    m.foundation.CFRunLoopRunInMode(m.mode, 0.03, 0)
    if select.select([sys.stdin], [], [], 0)[0]:
        w = os.read(0, 200).decode().split()
        if not w: break
        for x in w: do[x]()
