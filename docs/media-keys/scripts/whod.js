ObjC.import("Foundation"); $.NSBundle.bundleWithPath("/System/Library/PrivateFrameworks/MediaRemote.framework/").load;
const R=$.NSClassFromString("MRNowPlayingRequest"), u=x=>{try{return ObjC.unwrap(x)}catch(e){return undefined}}; let o={};
try{const c=R.localNowPlayingPlayerPath.client; o.pid=c.processIdentifier; o.name=u(c.displayName); o.playing=R.localIsPlaying; const i=R.localNowPlayingItem; if(i&&i.nowPlayingInfo){const d=ObjC.deepUnwrap(i.nowPlayingInfo); const p="kMRMediaRemoteNowPlayingInfo"; o.title=d[p+"Title"]; o.length=d[p+"Duration"]; o.at=d[p+"ElapsedTime"]; const t=d[p+"Timestamp"]; o.now=o.at+(o.playing&&t?(Date.now()-t.getTime())/1000*(d[p+"PlaybackRate"]||1):0)}}catch(e){o.err=String(e).slice(0,60)}
JSON.stringify(o)
