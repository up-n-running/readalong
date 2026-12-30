# Helper for the Read Along / Spotify media-key test. Windows PowerShell 5.1 only.
# Reads Windows's media sessions (SMTC), plays or pauses Spotify without a key, and reads or sets
# the default speaker's volume and mute. One command per line on stdin, one JSON line back; or a
# single command as arguments.
#   state | play | pause | vol | setvol <0..1> | mute on|off | quit
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function Await($op, $type) {
    $task = $asTaskGeneric.MakeGenericMethod($type).Invoke($null, @($op))
    if (-not $task.Wait(5000)) { throw 'timed out waiting for Windows' }
    $task.Result
}
$ManagerType = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType = WindowsRuntime]
$PropsType = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties, Windows.Media.Control, ContentType = WindowsRuntime]

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
[Guid("5CDF2C82-841E-4546-9722-0CF74078229A"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IAudioEndpointVolume {
    int f(); int g(); int h(); int i();
    int SetMasterVolumeLevelScalar(float fLevel, Guid pguidEventContext);
    int j();
    int GetMasterVolumeLevelScalar(out float pfLevel);
    int k(); int l(); int m(); int n();
    int SetMute([MarshalAs(UnmanagedType.Bool)] bool bMute, Guid pguidEventContext);
    int GetMute(out bool pbMute);
}
[Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMMDevice {
    int Activate(ref Guid id, int clsCtx, int activationParams, out IAudioEndpointVolume aev);
}
[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IMMDeviceEnumerator {
    int f();
    int GetDefaultAudioEndpoint(int dataFlow, int role, out IMMDevice endpoint);
}
[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class MMDeviceEnumeratorComObject { }
public class Speaker {
    static IAudioEndpointVolume Vol() {
        var enumerator = new MMDeviceEnumeratorComObject() as IMMDeviceEnumerator;
        IMMDevice dev = null;
        Marshal.ThrowExceptionForHR(enumerator.GetDefaultAudioEndpoint(0, 1, out dev));
        IAudioEndpointVolume epv = null;
        var epvid = typeof(IAudioEndpointVolume).GUID;
        Marshal.ThrowExceptionForHR(dev.Activate(ref epvid, 23, 0, out epv));
        return epv;
    }
    public static float Volume {
        get { float v = -1; Marshal.ThrowExceptionForHR(Vol().GetMasterVolumeLevelScalar(out v)); return v; }
        set { Marshal.ThrowExceptionForHR(Vol().SetMasterVolumeLevelScalar(value, Guid.Empty)); }
    }
    public static bool Mute {
        get { bool mute; Marshal.ThrowExceptionForHR(Vol().GetMute(out mute)); return mute; }
        set { Marshal.ThrowExceptionForHR(Vol().SetMute(value, Guid.Empty)); }
    }
}
'@

function Get-Manager { Await ($ManagerType::RequestAsync()) $ManagerType }

function Get-State {
    $mgr = Get-Manager
    $cur = $mgr.GetCurrentSession()
    $list = @()
    foreach ($s in $mgr.GetSessions()) {
        $info = $s.GetPlaybackInfo()
        $tl = $s.GetTimelineProperties()
        $title = $null; $artist = $null
        try { $p = Await ($s.TryGetMediaPropertiesAsync()) $PropsType; $title = $p.Title; $artist = $p.Artist } catch {}
        $list += [pscustomobject]@{
            app      = $s.SourceAppUserModelId
            status   = $info.PlaybackStatus.ToString()
            title    = $title
            artist   = $artist
            position = $(
                $at = $tl.Position.TotalSeconds
                if ($info.PlaybackStatus.ToString() -eq 'Playing' -and $tl.LastUpdatedTime.Year -gt 2000) {
                    $rate = if ($info.PlaybackRate) { $info.PlaybackRate } else { 1 }
                    $at += ([DateTimeOffset]::UtcNow - $tl.LastUpdatedTime).TotalSeconds * $rate
                }
                [math]::Round($at, 2))
            reported = [math]::Round($tl.Position.TotalSeconds, 2)
            rate     = $info.PlaybackRate
            can      = $(
                $c = $info.Controls
                "next=$($c.IsNextEnabled) previous=$($c.IsPreviousEnabled) toggle=$($c.IsPlayPauseToggleEnabled) seek=$($c.IsPlaybackPositionEnabled)")
            end      = [math]::Round($tl.EndTime.TotalSeconds, 1)
        }
    }
    [pscustomobject]@{ current = $(if ($cur) { $cur.SourceAppUserModelId } else { $null }); sessions = @($list) }
}

function Get-Spotify {
    $s = (Get-Manager).GetSessions() | Where-Object { $_.SourceAppUserModelId -match 'Spotify' } | Select-Object -First 1
    if (-not $s) { throw 'Spotify has no media session' }
    $s
}

function Get-Vol { [pscustomobject]@{ volume = [math]::Round([Speaker]::Volume, 4); mute = [Speaker]::Mute } }

function Invoke-Line([string]$line) {
    $parts = $line.Trim() -split '\s+'
    try {
        $result = switch ($parts[0]) {
            'state'  { Get-State }
            'play'   { Await ((Get-Spotify).TryPlayAsync()) ([bool]) }
            'pause'  { Await ((Get-Spotify).TryPauseAsync()) ([bool]) }
            'seek'   { Await ((Get-Spotify).TryChangePlaybackPositionAsync([long]([double]::Parse($parts[1], [Globalization.CultureInfo]::InvariantCulture) * 1e7))) ([bool]) }
            'vol'    { Get-Vol }
            'setvol' { [Speaker]::Volume = [float]::Parse($parts[1], [Globalization.CultureInfo]::InvariantCulture); Get-Vol }
            'mute'   { [Speaker]::Mute = ($parts[1] -eq 'on'); Get-Vol }
            default  { throw "unknown command: $line" }
        }
        $out = [pscustomobject]@{ ok = $true; result = $result }
    } catch {
        $out = [pscustomobject]@{ ok = $false; error = $_.Exception.Message }
    }
    [Console]::Out.WriteLine(($out | ConvertTo-Json -Compress -Depth 6))
    [Console]::Out.Flush()
}

if ($args.Count -gt 0) {
    Invoke-Line ($args -join ' ')
} else {
    while ($null -ne ($line = [Console]::In.ReadLine())) {
        if ($line.Trim() -eq 'quit') { break }
        if ($line.Trim()) { Invoke-Line $line }
    }
}
