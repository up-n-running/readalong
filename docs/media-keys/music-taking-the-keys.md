# Media keys on macOS: music can take them in the middle of a reading

One of the reports listed in [README.md](README.md). **Nothing in the plugin has been changed for this.** The idea at the end was tried in parts, with
stand-ins, and is not built.

## In short

- macOS gives the keys to the app that last went from paused or stopped to playing.
- Between tracks, Spotify and Chrome say "playing" all the way through, so the reading keeps the keys.
- Firefox and VLC stop and start again, so they take the keys with nobody touching them. From then on, play/pause pauses the music while the
  voice reads on. The next reading gets the keys back.
- With four-minute songs and one-minute readings, that would be about one reading in four. This is an estimate, not a measurement.
- On Windows this did not happen: the keys stayed with the reading even when Spotify started in the middle of it.

## What was seen, and measured

**Seen.** At 14:13:20 a real reading was playing on the Mac, with the keys. Spotify on the laptop was
paused and resumed by the test in [the-keys.md](the-keys.md), 4.7. Spotify on the Mac follows the same account, so it showed that
too, and the Mac gave it the keys. The reading went on for at least 44 seconds without getting them
back. (`who.js` prints who has the keys. `pid 30146` is the voice.)

```
14:13:17 {"pid":30146,"bundle":"-","playing":true,"title":"Claude's reply"}
14:13:20 {"pid":22909,"bundle":"com.spotify.client","name":"Spotify","playing":true,"title":"(episode A)"}
14:13:23 {"pid":22909,"bundle":"com.spotify.client","name":"Spotify","playing":false,"title":"(episode B)"}
14:13:27 {"pid":22909,"bundle":"com.spotify.client","name":"Spotify","playing":true,"title":"(episode B)"}
```

**macOS's rule, measured: `scripts/rule.py`.** Two silent stand-in players. The music plays, a reading
takes the keys, and then the music does one thing:

```
title changes only                 before: reading  after: reading
says "playing" again               before: reading  after: reading
title, then "playing" again        before: reading  after: reading
pause and play at once             before: reading  after: music   | reading says playing again: music; pause+play: reading
pause, 0.4 s, play                 before: reading  after: music   | reading says playing again: music; pause+play: reading
stop, 0.4 s, play                  before: reading  after: music   | reading says playing again: music; pause+play: reading
info cleared, new title            before: reading  after: reading
info cleared, stop, title, play    before: reading  after: music   | reading says playing again: music; pause+play: reading
```

So an app gets the keys when it goes from paused or stopped to playing, even for an instant. Saying
"playing" again does nothing, for the music or for the reading. No Apple page was found that states
this rule. Apple does say to set `playbackState` every time playback begins or halts.

**What real players do between tracks.** Near-silent tracks of 7 to 10 seconds follow each other, while a
stand-in reading has the keys. After each loss, the reading takes them back, so every track change is
a new try.

| Player | Took the keys | Script |
| --- | --- | --- |
| Chrome 159, a page with one `<audio>` | 0 of 9 track changes | `tracks.py`, `click.py` |
| Firefox 143, the same page | 6 of 6 | `click.py` |
| VLC 3.0.23, a playlist | 4 times in 40 s, about every 10 s, the length of its tracks | `tracks.py` |
| Spotify 1.1.98 on the Mac, songs ending by themselves | 0 of 4 | `songs.py` |

Spotify's run, in full. Real songs were playing on the Mac's own speakers. Each was moved to 9 seconds
before its end, and then ended by itself. The first ending is without a reading: Spotify said
"playing" all the way through, with only the title changing. That is why it does not take the keys.

```
15:11:33 watching
15:11:33 keys: Spotify True
15:11:37 song moved near its end: 317 of 325
15:11:39 ends in 6.8 s; a song | keys: Spotify
15:11:39     Spotify True same track
15:11:44     Spotify True other track
15:11:55 without a reading: seen above
15:11:55 keys: Spotify True
15:12:00 song moved near its end: 373 of 381
15:12:01 ends in 6.8 s; a song | keys: stand-in reading
15:12:02     stand-in reading True
15:12:18 kept through the change; Spotify makes sound: True
15:12:18 keys: Spotify True
15:12:23 song moved near its end: 217 of 225
15:12:24 ends in 6.8 s; a song | keys: stand-in reading
15:12:25     stand-in reading True
15:12:41 kept through the change; Spotify makes sound: True
15:12:41 keys: Spotify True
15:12:46 song moved near its end: 464 of 472
15:12:47 ends in 6.8 s; a song | keys: stand-in reading
15:12:48     stand-in reading True
15:13:04 kept through the change; Spotify makes sound: True
15:13:04 keys: Spotify True
15:13:09 song moved near its end: 221 of 229
15:13:11 ends in 6.8 s; a song | keys: stand-in reading
15:13:11     stand-in reading True
15:13:27 kept through the change; Spotify makes sound: True
taken 0, kept 4
```

In the case seen at 14:13:20, then, it was not a new track that took the keys. It was Spotify being
paused and resumed from the laptop.

Firefox's run, in full:

```
 18.4s     clicked Firefox/143.0
 18.4s     track 0
 18.9s keys: Firefox (, playing True)
 19.4s keys: Firefox (Test track 0, playing True)
 25.2s keys: stand-in reading
 25.1s == the stand-in reading starts; keys: stand-in reading
 26.9s     track 1
 27.1s keys: Firefox (Test track 0, playing True)
 27.7s keys: stand-in reading
 34.9s     track 2
 35.2s keys: Firefox (Test track 1, playing True)
 35.8s keys: stand-in reading
 43.0s     track 3
 43.1s keys: Firefox (Test track 2, playing True)
 43.7s keys: stand-in reading
 51.1s     track 4
 51.2s keys: Firefox (Test track 3, playing True)
 51.8s keys: stand-in reading
 59.2s     track 5
 59.4s keys: Firefox (Test track 4, playing True)
 60.0s keys: stand-in reading
 67.2s     track 6
 67.4s keys: Firefox (Test track 5, playing True)
 68.0s keys: stand-in reading
taken 6 times
```

Chrome and VLC, from the run with both:

```
 14.8s == the reading starts; keys: reading
 17.4s     chrome track 2
 23.9s ** TAKEN by VLC (vlc1.wav, playing True)
 24.5s     chrome track 3
 31.6s     chrome track 4
 34.0s ** TAKEN by VLC (vlc2.wav, playing True)
 38.7s     chrome track 5
 44.2s ** TAKEN by VLC (vlc4.wav, playing True)
 45.8s     chrome track 6
 52.9s     chrome track 7
 54.3s ** TAKEN by VLC (vlc4.wav, playing True)
```

Players therefore do not share one habit. A site that builds its player another way may behave
differently in the same browser.

**What this means.** Someone who starts or resumes music during a reading gets the keys for it, which
the contributor finds right. What is left is Firefox and VLC, which take them with nobody touching
them. Taking the keys back at the start of every sentence would work, by the rule above, but would also
take them from someone who started music on purpose. Until something is done, pausing and playing the
reading in its player should bring the keys back, by the same rule. That has not been tried with the
whole plugin.

**A way to tell the two apart, tried with stand-ins and not built.** The contributor's idea: at the start of a
sentence, look whether another app has the keys. If it has, take them back, unless that app is the one
in front. No list of apps is needed. What it rests on:

- **Which app is in front:** `NSWorkspace.frontmostApplication` answers a plain Python program, with no
  permission asked, in about 1 ms (`seen.py`).
- **Which app has the keys:** Apple's private MediaRemote framework answers a plain Python program too.
  No public way was found. The reading's own process is no use for this: it never saw the music take
  the keys, in 16 tries (`regrab.py`). A program started for each look was right every time, and one kept
  running was not (`ways.py`, the same in two runs):

```
python, kept running           right 8/16   0 to 5 ms
python, started each time      right 16/16   28 to 77 ms
Apple's osascript, each time   right 16/16   74 to 104 ms
```

- **Taking them back:** paused and at once playing gave the reading the keys 16 times out of 16.
- **Why look first:** done while the reading still has the keys, it is not quite unseen. A watcher looking about every
  5 ms saw a "paused" of about 6 ms in 2 of 12 tries, in each of two runs. Whether a person would see it
  in macOS's own playback controls was not tried.

If Apple closes MediaRemote to other programs, the look would answer nothing, and the reading should then
do as it does now. Not tried yet: that the app that has the keys and the app in front carry the same
process number in real browsers and players.

## How it would work

Worked out with the contributor, who asked for it not to be built yet:

1. Look once at the start of each sentence, never in between, and only while reading, not while paused.
2. If another app has the keys and is not the app in front, pause and play at once in macOS's eyes, which takes them back.
3. If the same app takes them again twice running, leave them with it for the rest of that reading. So two programs with the same rule
   cannot fight: at worst they swap once a sentence, twice.
4. No new setting. "Media keys" can already be turned off.
5. If the look answers nothing, do as now.

**Considered and dropped:**

- Taking the keys back at every sentence without looking. It would take them from someone who has just started music on purpose, and shows a short "paused".
- Only while Claude or its terminal is in front. Someone listening while reading their email would still lose the keys.
- A list of apps that do this. It would need upkeep.
- A switch in Advanced. It would be for one system and two apps, and hard to explain.

## Open

1. Whether to do this at all, as it rests on a private framework. Leaving it, with a line in the README, is the other choice.
2. A real Firefox, VLC and browser: whether the app with the keys and the app in front have the same process number.
3. Whether a person can see the 6 ms "paused".
4. Whether pausing and playing the reading in its player brings the keys back.
5. A newer Spotify on the Mac, and Spotify with crossfade on.
