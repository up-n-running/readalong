ObjC.import("Foundation");
$.NSBundle.bundleWithPath("/System/Library/PrivateFrameworks/MediaRemote.framework/").load;
const R=$.NSClassFromString("MRNowPlayingRequest"); const u=x=>{try{return ObjC.unwrap(x)}catch(e){return undefined}};
let out={}; try{const c=R.localNowPlayingPlayerPath.client; out.pid=c.processIdentifier; out.bundle=u(c.bundleIdentifier); out.name=u(c.displayName); out.playing=R.localIsPlaying; const i=R.localNowPlayingItem; if(i&&i.nowPlayingInfo){const d=ObjC.deepUnwrap(i.nowPlayingInfo); out.title=d.kMRMediaRemoteNowPlayingInfoTitle}}catch(e){out.err=String(e).slice(0,80)}
JSON.stringify(out)
