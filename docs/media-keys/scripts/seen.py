# What a plain program (not Apple's) can see by itself: who holds the keys (private), which app is in front, who makes sound.
import ctypes as C, struct, time
P=C.c_void_p; o=C.CDLL('/usr/lib/libobjc.A.dylib'); o.objc_getClass.restype=P; o.objc_getClass.argtypes=[C.c_char_p]; o.sel_registerName.restype=P; o.sel_registerName.argtypes=[C.c_char_p]
def m(t,n,res=P): return C.CFUNCTYPE(res,P,P)(('objc_msgSend',o))(t,o.sel_registerName(n.encode())) if t else None
def text(x): 
    s=m(x,'UTF8String',C.c_char_p) if x else None; return s.decode() if s else None
C.CDLL('/System/Library/Frameworks/AppKit.framework/AppKit'); C.CDLL('/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote')
def holder():
    c=m(m(o.objc_getClass(b'MRNowPlayingRequest'),'localNowPlayingPlayerPath'),'client'); return (m(c,'processIdentifier',C.c_int),text(m(c,'bundleIdentifier'))) if c else None
def front():
    a=m(m(o.objc_getClass(b'NSWorkspace'),'sharedWorkspace'),'frontmostApplication'); return (m(a,'processIdentifier',C.c_int),text(m(a,'bundleIdentifier'))) if a else None
ca=C.CDLL('/System/Library/Frameworks/CoreAudio.framework/CoreAudio'); cf=C.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
class A(C.Structure): _fields_=[('s',C.c_uint32),('c',C.c_uint32),('e',C.c_uint32)]
cc=lambda t: struct.unpack('>I',t.encode())[0]
def get(ob,sel,buf):
    n=C.c_uint32(C.sizeof(buf)); r=ca.AudioObjectGetPropertyData(C.c_uint32(ob),C.byref(A(cc(sel),cc('glob'),0)),0,None,C.byref(n),C.byref(buf)); return r,n.value
def sounding():
    b=(C.c_uint32*512)(); r,n=get(1,'prs#',b); out=[]
    for ob in b[:n//4]:
        v=C.c_uint32(); get(ob,'piro',v)
        if v.value:
            p=C.c_int32(); get(ob,'ppid',p); s=P(); get(ob,'pbid',s); out.append((p.value,text(s.value) if s.value else None))
    return r,out
if __name__=='__main__':
    t=time.monotonic(); h=holder(); t1=time.monotonic(); f=front(); t2=time.monotonic(); s=sounding(); t3=time.monotonic()
    print('holder of the keys, asked in our own process:',h,f'{(t1-t)*1000:.1f} ms'); print('front app:',f,f'{(t2-t1)*1000:.1f} ms'); print('making sound (status, list):',s,f'{(t3-t2)*1000:.1f} ms')
