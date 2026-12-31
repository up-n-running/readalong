# Media keys: how they were built and tested

One of the reports listed in [README.md](README.md), which says who wrote them and how to read them. This one is about
the commit "Work the reading with the keyboard's media keys".

## 1. In short

| Claim | How it was checked | Sure? |
| --- | --- | --- |
| All the plugin's and the voice's tests pass | Whole suite on macOS, final code | Yes |
| macOS gives readalong the keys during a reading and takes them back after | Real voice, silent player, presses sent through the system; then real keys beside Spotify | Yes |
| Linux (Cinnamon) does too | Cinnamon's own key handler in a container | Yes, for simulated presses |
| Windows does too | Windows 11 laptop, with Spotify | Yes for the Windows part alone, with simulated presses |
| Music playing at the same time never disturbs this | | **No.** On macOS, Firefox and VLC take the keys at each new track. Spotify and Chrome do not: [music-taking-the-keys.md](music-taking-the-keys.md) |

**Nearly every press here was simulated.** The exception is 4.8, where a person pressed the real keys on the Mac.

## 2. What was tested, and on what

The code is the commit "Work the reading with the keyboard's media keys", on top of readalong 0.2.3
(`95c0832`). Where a log is from an earlier state of the code, it says so.
A later commit, "Give a new reading the media keys as play is pressed", has a report of its own, with the tests
that were run again on it: [keys-from-the-moment-of-play.md](keys-from-the-moment-of-play.md).

| | |
| --- | --- |
| Mac | macOS 27.2.1 (26B131), Apple M1 |
| Claude Code on the Mac | 2.1.358, in the desktop app |
| Voice's Python on the Mac | 3.12.16 |
| Spotify on the Mac | 1.1.98.691.gf759311c, an old version |
| Chrome, Firefox, VLC on the Mac | 159.0.8154.113, 143.0.1, 3.0.23 |
| Windows laptop | Windows 11, build 26200, x64, Python 3.13.5 |
| Spotify on the laptop | 1.3.5.3058, the desktop version |
| Linux | Debian trixie container (arm64), `cinnamon-settings-daemon` 6.4.3, `playerctl` 2.4.1, `jeepney` 0.9.0, Python 3.13.5 |
| Wine | Debian trixie container (arm64), Windows Python 3.12.10, reports Windows 10.0.19043 |
| Docker | 29.10.2 |

The laptop had neither readalong nor uv installed. There, the class `WindowsKeys` ran on its own,
copied word for word from `serve.py` by `scripts/make_try_windows.py`.

## 3. How each system hands out the keys

**macOS.** The service becomes a media player to the system, through `MPRemoteCommandCenter` and
`MPNowPlayingInfoCenter`, called with ctypes on the main thread's run loop. It needs no permission.

- To give the keys back, the command handlers must be removed *before* the state is set to stopped.
  In the other order, the service kept the keys.
- There is no `NSApplication`. Some projects report that macOS then ignores the handlers. Here,
  presses sent through MediaRemote arrived without one, and so did the real keys (4.8).

**Linux.** MPRIS over D-Bus, with `jeepney`. Cinnamon and MATE give the keys to the player that opened
first, so the service also calls `GrabMediaPlayerKeys` there.

- The bus name is `org.gnome.SettingsDaemon`, and only the interface ends in `.MediaKeys`. The first
  version used the longer name for both, and got nothing.
- MATE broadcasts the signal, so an `AddMatch` comes first. This has not been
  run on MATE.

**Windows.** `RegisterHotKey` for the four media keys, in a thread of its own. A key that another app
has registered stays with that app, and the others still work. The other way, being the system's
media player (SMTC), would have needed about five packages.

## 4. Tests of each system

### 4.1 The test suites (macOS, final code)

```
74 service tests
Ran 3 tests in 20.860s OK
Ran 2 tests in 11.726s OK
Ran 2 tests in 13.601s OK
Ran 2 tests in 26.951s OK
Ran 2 tests in 13.113s OK
Ran 2 tests in 17.751s OK
Ran 17 tests in 16.220s OK
Ran 44 tests in 2.539s OK (skipped=2)
 173 pass
 0 fail
Ran 173 tests across 7 files. [18.58s]
```

The two skipped tests are the Linux-only and Windows-only ones. The 20 key tests ran on those systems
too, each skipping only the other system's:

```
Linux:  Ran 20 tests in 1.370s   OK (skipped=1)
Wine:   Ran 20 tests in 1.875s   OK (skipped=1)
```

`claude plugin validate` passed, and `tsc` was clean.

**Do the tests catch faults?** 14 deliberate faults were put into the final code, one at a time, and
the tests caught all 14. Unbroken copies passed. An earlier round of this was thrown away: its copies
lacked the `assets` folder, so every test failed whatever was broken.

**Random presses.** `scripts/random_presses.py` sends random presses and compares the result with a
model of what a person would expect.

```
keys only 1600 runs, wrong: 0 10s
buttons too 1600 runs, wrong: 0 23s
buttons too 1600 runs, wrong: 0 23s
```

These are with a human-sized gap between a click on the player and a key. Without it, a key within
about 30 ms of a click was sometimes judged against the state before the click: 25 of 2,400 runs, then
11 of 2,400. That was left as it is.

**Reviews.** Two separate review passes found 12 faults, and all were fixed with tests. Among them:
MATE keeping dead keys, a paused reading holding the keys all day, presses lost while resuming, and the
wrong one of two paused readings resuming.

### 4.2 macOS: `scripts/check_mac.py`

The real voice on a port of its own, with a silent player. Presses go through
`MRMediaRemoteSendCommand`, and only while the system says that the test's own process has the keys.
This log is from 12:36, before the review fixes. The script ran again on the final code at 13:02, and
printed `ALL OK`.

```
  6.04s ok   before reading, the key is nobody
  7.06s ok   reading ('OURS', 'playing')
  7.07s memory 788 -> 804 MB
  7.13s press toggle
  7.14s ok   the sound ends as taken
  8.10s ok   paused ('OURS', 'not playing')
  8.17s press toggle
  8.17s ok   the session is told resume
  8.99s press pause
  9.00s ok   the sound ends as taken
 10.00s ok   paused ('OURS', 'not playing')
 10.06s press play
 10.07s ok   the session is told resume
 10.87s press next
 10.87s ok   while reading, moved ('stepped', 1)
 11.69s press previous
 11.69s ok   while reading, moved ('stepped', -1)
 12.51s press toggle
 13.28s press next
 13.28s ok   while paused, moved {'state': 'stepped', 'steps': 1}
 13.35s ok   still paused ('OURS', 'not playing')
 14.16s ok   reading again ('OURS', 'playing')
 15.17s ok   reading over, the key is nobody
 16.15s ok   a session with the key off nobody
ALL OK
```

### 4.3 macOS beside a stand-in music app: `scripts/music_mac.py` (final code)

```
ok   music is playing, the keys are with music
ok   a reply is read, they are with readalong
ok   it is paused, they are with readalong
ok   it is over, they are with music
ok   a reply is read, they are with readalong
ok   it is paused, they are with readalong
ok   it is over, they are with music
ALL OK
```

**This test was too kind.** Its music app never changes track, so it could not show the fault in
[music-taking-the-keys.md](music-taking-the-keys.md).

### 4.4 Linux: `scripts/check_linux.py` with `scripts/Dockerfile.linux`

Cinnamon's own handler, `csd-media-keys`, decides who gets each press. The run on the final code:

```
cinnamon-settings-daemon 6.4.3-1
playerctl 2.4.1-3
python3 3.13.5-1
python3-jeepney 0.9.0-1
  0.22s one sentence lasts 500 ms
  0.23s ok   before reading, players 'No players found'
  1.44s ok   playerctl: while reading 'Playing'
  1.44s ok   playerctl: the sound ends as ['taken']
  2.46s ok   playerctl: paused 'Paused'
  2.46s ok   playerctl: the session is told 'resume'
  3.48s metadata: readalong mpris:trackid             '/readalong/reply' | readalong xesam:title               Claude's reply | readalong xesam:artist
  3.48s ok   introspection reads 0
  5.29s ok   reading over, players 'No players found'
  7.33s Cinnamon handler /usr/bin/csd-media-keys running ['Get(in  s interface_name,', 'GetAll(in  s interface_name,', 'Set(in  s interface_name,', 'P
  7.34s one call says '()'
  8.55s ok   Cinnamon key: while reading 'Playing'
  8.55s ok   Cinnamon key: the sound ends as ['taken']
  9.56s ok   Cinnamon key: paused 'Paused'
  9.57s ok   Cinnamon key: the session is told 'resume'
 12.29s ok   Cinnamon next ('stepped', [1])
 13.21s ok   Cinnamon previous ('stepped', [-1])
 17.02s ok   music alone gets the key ['toggle']
 18.24s ok   Cinnamon key, music also open: while reading 'Playing'
 18.25s ok   Cinnamon key, music also open: the sound ends as ['taken']
 19.26s ok   Cinnamon key, music also open: paused 'Paused'
 19.27s ok   Cinnamon key, music also open: the session is told 'resume'
 19.27s ok   music pressed meanwhile ['toggle']
 21.59s ok   reading over, music has the key again ['toggle', 'toggle']
ALL OK
```

### 4.5 Wine: `scripts/check_win.py` with `scripts/Dockerfile.windows`

```
3.12.10 (tags/v3.12.10:0cc8128, Apr  8 2025, 12:31:18) [MSC v.1943 64 bit (ARM64)] nt win32
  0.0s ok   chosen WindowsKeys
  0.2s ok   before reading, play/pause is free True
  0.8s ok   error None
  0.9s ok   while reading, it is ours False
  2.9s ok   pressed (and space left alone) ['toggle', 'previous', 'next', 'pause']
  3.7s ok   paused, still ours ['toggle']
  3.7s ok   thread ended False
  3.8s ok   given back [True, True, True, True]
  4.2s ok   no more presses 5
another app has play/pause: 1
  5.1s ok   the others are still had (None, [False, False])
wineserver crashed, please enable coredumps (ulimit -c unlimited) and restart.
```

(`it is ours False` means that another program could not register the key.)

**Wine's server crashes at the last press.** It does so on a press after a key has been registered,
unregistered and registered again, and also after Python's `platform.version()`, which starts another
program. The first was worked out from several runs, not from Wine's source. On real
Windows, keys were registered again and pressed many times without trouble (4.7). `platform.version()`
was not tried there.

### 4.6 A real Windows 11 laptop: `scripts/try_windows_keys.py`

The Windows part alone, with presses from `keybd_event`:

```
Windows 10.0.26200, Python 3.13.5, AMD64
the plugin has: ['next', 'previous', 'pause', 'toggle']
   heard: toggle
   heard: previous
   heard: next
given back: ['next', 'previous', 'pause', 'toggle']
ALL OK
```

Under Wine, the same script fails when two keys are mixed up on purpose, and when the keys are never
given back.

### 4.7 Windows beside Spotify

A second agent ran this on the laptop, with `scripts/windows_spotify.py`, `scripts/windows_spotify_trace.py` and
`scripts/windows_media.ps1`. Its output is in [logs/windows-beside-spotify.txt](logs/windows-beside-spotify.txt), with the
podcast's names left out. Spotify played a podcast at 2% volume, not muted. Its state was read from Windows
(`GlobalSystemMediaTransportControlsSessionManager`), before and after each press. "Us" is
`WindowsKeys`.

| Check | Expected | Seen |
| --- | --- | --- |
| A. Without our keys | Play/pause works Spotify | Paused in 0.26 s, resumed in 0.13 s. Next went to another episode. Previous restarted the episode, or went back one |
| B. Reading, Spotify playing | All three keys reach us, Spotify untouched | 3 of 3. Position 1338.8 to 1343.4 s, no jumps |
| C. Paused reading, Spotify playing | The same | 3 of 3. Position 1343.9 to 1348.4 s, no jumps |
| D. Reading over, after 1 s | Play/pause works Spotify, we hear nothing | 2 of 2, in 0.12 s and 0.06 s |
| E. Spotify starts during a reading | The keys stay with us, then go to Spotify | 5 of 5 |
| F. Ten quick rounds, play/pause | None lost, doubled or misdirected | 30 of 30: 10 to us, 20 to Spotify |

G. How soon after a reading ends a press reaches Spotify, with two tries for each delay:

```
delay     try 1     try 2
  0 ms    ours      ours
 50 ms    Spotify   ours
100 ms    ours      Spotify
150 ms    ours      Spotify
200 ms    Spotify   Spotify
250 ms    Spotify   Spotify
300 ms    Spotify   Spotify
```

So a press in about the first 0.2 seconds after a reading can still go to readalong, which has nothing
to do with it. That fits `TURN_MS = 200`, the longest the thread waits before it looks again.

**One thing unexplained:** after A, the script left Spotify paused, and a little later it was playing.
Spotify was also open on the Mac, on the same account. It did not happen again in B to G.

**Not checked there:** next and previous reaching Spotify after a reading, the stop key, and songs
instead of a podcast.

### 4.8 Real keys on the Mac, beside Spotify

At about 15:16, the contributor listened to a real reply in the desktop app, with the whole plugin
installed and a song playing in Spotify on the same Mac. They were asked to press F8, F9 and F7 during
the reading, and F8 again once it was over. Their report, in short:

- It passed "perfectly".
- Before the last sentence ended, F8 paused the reading. After it, F8 paused the song.
- The last sentence ended in "README", and its last syllable was not heard.

**The missing syllable is not from the media keys.** `speak`, `to_wav`, `phonemes_of`, `player_command` and
the code that runs the player are word for word those of 0.2.3. The sound file of that sentence was
still there:

- Making the sentence again gave an identical file, and the last vowel is in it.
- That vowel is very quiet: 23.9 dB below the sentence as a whole. In 13 other sentences the last vowel
  was 11.4 to 22.4 dB below, and in 8 of them 14 dB or less. The second quietest also ends in "README".
- Trimming does not cut it: the untrimmed sound has nothing more above -50 dB after it.
- `afplay` does not stop early: over six silent runs, it ran 0.53 to 1.07 s longer than the 3.69 s file.

Then the contributor played that same sound file with the music paused, and heard the whole word. So the
likely cause is a quiet ending under a song, and nothing was changed for it. The file was played on its
own, not through the plugin.

## 5. How it came to be like this

What was considered, tried and dropped, so that nobody has to try it again.

**Why the media keys, and not space.** The contributor first wanted space to pause and play.

- Claude Code (2.1.358) does not let a plugin use space as a button's shortcut, and never passes keys typed in the message box
  to a plugin's buttons. Space works only while the play button is selected.
- The service could ask macOS for space, but would then get it in every app, and nobody could type one. Taking it only in Claude with
  an empty box needs the Accessibility permission, which lets a program see every key.
- The media keys type nothing, need no permission, and already mean this. The fallback would have been a combination such as
  Control, Option and Space.
- The letters `p`, `b` and `n`, sent alone, already do the same from the message box.

**One service, not each session, takes the keys.** So it works the same in a terminal, VS Code and the desktop app, but only on the computer
that runs Claude Code.

**Giving the keys back on macOS.** At first the service kept them after a reading, for as long as it ran. Four ways were tried with two
silent programs:

| Way of letting go | Does the music get the keys back? |
| --- | --- |
| Remove the command handlers, then say stopped | Yes. This one is used |
| Only disable the commands | No |
| Remove and disable, with an `NSApplication` | Yes, but it needs an `NSApplication` |
| End the process | Yes, but it needs a helper program |

**Presses without an `NSApplication`.** 8 of 8 simulated presses were heard with one, and 8 of 8 without. One was missed in the very first try,
probably because the script that pressed had ended too soon.

**A pause by key ends the sound as `taken`** (`paused` on 0.4.0: [on-0.4.0.md](on-0.4.0.md)), the state an older session already knows from another session taking the voice. So a session
still on an older version copes with a newer service. `PROTOCOL` stays 6: only routes and fields were added.

**Linux: `GrabMediaPlayerKeys`.** Cinnamon gives the keys to the player that opened first, and leaves them there. Its source showed this call.

**Windows: hot keys, not the system's media player.** `SystemMediaTransportControls` would need about five `winrt` packages.
Hot keys need none. The price is that a Bluetooth headset's buttons, which do not arrive as keys, stay with the music.

**Presses while a reading resumes** are kept and applied in order once it is heard. In the first version they were lost.

**Choices the owner may want to change:**

1. The setting is on by default, and called "Media keys".
2. A paused reading keeps the keys for half an hour at most, as long as an idle voice stayed up (ten minutes since 0.4.1).
3. With two paused readings, play/pause resumes the one paused last, whichever session it is in.
4. Play/pause resumes a paused reading, and never starts a new one. To do that, the service would have to hold the keys all the time.
5. macOS's playback controls show "Claude's reply", by "readalong".
6. The voice's sample sentence, when a voice is picked, leaves the keys alone.
7. The version number is unchanged.

**The first review's findings, all fixed:** MATE's dead keys; a paused reading holding the keys all day, as any other session's
reading put off the idle limit; presses lost between resuming and the sound; a second waiter swallowing a press when the setting is turned on again
while paused; a second press lost while the old sound ends; opposite presses summed before they were clamped, unlike the buttons; two small leaks.

**The second review's findings, all fixed:** a late "resumes" message leaving a paused reading deaf to the keys; the wrong one of two paused readings
resuming; a reading that is only going to pause cutting off another; the Pause button during a claim losing the keys; pausing a
sentence that takes over 5 seconds to make losing them. The reviewer drove the real `Voice` with random presses: 153 of 2,400 runs were wrong
before, with delays larger than in real use, and none after.

## 6. Open

1. Real presses of the keys on Windows and Linux.
2. The whole plugin on Windows and Linux. Only its key parts ran there.
3. GNOME, KDE and MATE desktops. What the README says about them comes from reading, not from running them.
4. Headset buttons.
5. How the new row in Advanced looks in VS Code and in a terminal.
6. Random presses with several sessions at once. The reviewer found two faults of that kind by hand, and says more could exist.
7. macOS over SSH, and whether a player that drops out for a moment and comes back paused gets the keys back.
8. Whether a reading stopped by a microphone should let go of the keys sooner. It keeps them for up to half an hour (ten minutes since 0.4.1), like any
   paused reading, so after dictating, play/pause resumes the reading and not the music.
9. Music that takes the keys during a reading: [music-taking-the-keys.md](music-taking-the-keys.md).
10. Resuming a reading by key while dictating: since built, see [f8-while-dictating.md](f8-while-dictating.md).
11. An error Spotify showed after some of these tests: [spotify-error.md](spotify-error.md).
