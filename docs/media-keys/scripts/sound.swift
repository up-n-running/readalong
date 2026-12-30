import CoreAudio
import Foundation
func addr(_ s: AudioObjectPropertySelector) -> AudioObjectPropertyAddress { AudioObjectPropertyAddress(mSelector: s, mScope: kAudioObjectPropertyScopeGlobal, mElement: kAudioObjectPropertyElementMain) }
func num(_ o: AudioObjectID, _ s: AudioObjectPropertySelector) -> UInt32 { var a = addr(s), v: UInt32 = 0, n: UInt32 = 4; AudioObjectGetPropertyData(o, &a, 0, nil, &n, &v); return v }
var a = addr(kAudioHardwarePropertyProcessObjectList), n: UInt32 = 0
let sys = AudioObjectID(kAudioObjectSystemObject)
AudioObjectGetPropertyDataSize(sys, &a, 0, nil, &n)
var l = [AudioObjectID](repeating: 0, count: Int(n) / 4)
AudioObjectGetPropertyData(sys, &a, 0, nil, &n, &l)
for o in l { let out = num(o, kAudioProcessPropertyIsRunningOutput), inn = num(o, kAudioProcessPropertyIsRunningInput); if out + inn > 0 { let pid = Int32(bitPattern: num(o, kAudioProcessPropertyPID)); var b = [CChar](repeating: 0, count: 4096); proc_name(pid, &b, 4096); print(pid, String(cString: b), "sound out:", out, "microphone:", inn) } }
