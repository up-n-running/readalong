# Media keys: moved onto readalong 0.4.0 and 0.4.1, and tested again

One of the reports listed in [README.md](README.md). The other reports were written on 0.2.3. This one says what is different on 0.4.0
(`18967f0`), and what was run again there, on 31 December 2026. The last part is about 0.4.1.

## What is different

- **A pause by key ends the sound as `paused`,** and no longer as `taken`. On 0.4.0, `taken` also ends an update read while Claude works, for good.
  A pause by key should hold it, as the player's button does. Only a session that asks for the keys ever meets `paused`, so a session on plain 0.4.0 is not
  affected.
- **While a name or an alert is said between two sentences,** next and previous move the reading and play/pause pauses it. An alert that had not begun to
  sound is said later.
- **While an alert is said over a paused reading,** the reading keeps the keys. Play/pause resumes it, which ends the alert, as pressing play does. The alert says
  so as it takes the voice, with a new field, `keeps_keys`. The voice's sample sentence does the same.
- **A failure of the keys is logged** and never told: the reading goes on without them. The problem report says "media keys on" or "off".
- **The setting is kept through `hooks/picks.ts`,** as the others are.
- **Windows gives the keys back at once.** The thread that has them looked only every 0.2 seconds ([the-keys.md](the-keys.md), 4.7, G). It is now woken. If a reading starts
  just as they are given back, it has them again at once, and not half a second later.

## What was run

| | |
| --- | --- |
| Voice tests, macOS | 120, all pass, 9 skipped there (for other systems, or that stop a real reading) |
| Plugin tests | 440, all pass, on Claude Code 2.1.358. Before the last fixes, also on 2.1.337, the oldest supported |
| `claude plugin validate --strict`, and `tsc` | Clean |
| Voice tests, Linux container | 118, all pass, 2 skipped, before the last fixes. The 30 key tests again after them |
| `check_linux.py`, Cinnamon's own key handler | ALL OK |
| Key tests under Wine, real key presses included | 30, all pass, 1 skipped (Linux's) |
| `check_win.py` under Wine | All pass up to Wine's own crash at the last press, as before |
| `random_presses.py` | 6,400 runs, half of them with a microphone coming and going. None wrong |
| `music_mac.py` | ALL OK, with a new part: music that starts a new track takes the keys, and pausing and playing the reading in its player brings them back |
| `check_mac.py` | ALL OK, below, with a new part: a pretend microphone |

```
  6.02s ok   before reading, the key is not ours
  7.05s ok   reading ('OURS', 'playing')
  7.06s memory 797 -> 812 MB
  7.12s press toggle
  7.12s ok   the sound ends as paused
  8.14s ok   paused ('OURS', 'not playing')
  8.21s press toggle
  8.21s ok   the session is told resume
  9.04s press pause
  9.04s ok   the sound ends as paused
 10.03s ok   paused ('OURS', 'not playing')
 10.09s press play
 10.10s ok   the session is told resume
 10.92s press next
 10.92s ok   while reading, moved ('stepped', [1])
 11.75s press previous
 11.75s ok   while reading, moved ('stepped', [-1])
 12.58s press toggle
 13.40s press next
 13.41s ok   while paused, moved {'state': 'stepped', 'steps': [1]}
 13.47s ok   still paused ('OURS', 'not playing')
 13.54s press toggle
 13.54s ok   while something records, the session is told {'state': 'mic', 'steps': []}
 14.36s ok   still paused, still ours ('OURS', 'not playing')
 15.86s ok   it does not go on by itself {'state': 'paused', 'steps': []}
 15.93s press toggle
 15.93s ok   once nothing records, the key resumes it {'state': 'resume', 'steps': []}
 16.79s ok   reading again ('OURS', 'playing')
 18.41s ok   reading over, the key is not ours
 19.42s ok   a session with the key off not ours
ALL OK
```

An earlier run had two presses in it that the script had not sent. The contributor was at the keyboard then, with a reading of their own paused, so they
were probably theirs. The run above waited until no reading was playing or paused.

**A review** by a reader who had not seen the work found four faults. All are fixed, each with a test that failed before: an alert that gave a paused reading's
keys away; a reading heard over a call that its button had paused, and that the key then refused to resume; a reading paused while the voice still started, which
never got the keys; and an alert that counted as said, though play/pause came just before it.

## Not tested on 0.4.0

1. Real keys pressed by a person, on any system. On 0.2.3 that was done on the Mac.
2. The whole plugin on Windows, and on Linux with a desktop.
3. Real dictation.
4. Headsets, and GNOME, KDE and MATE desktops.

## On real Windows and Linux computers

On 1 January 2027 the repository's own workflows ran on the contributor's copy, still on 0.4.0. The plugin's tests passed on the oldest and the newest Claude
Code, and every voice test passed on both Linux runners. On Windows one of 120 failed: `test_a_reading_left_paused_gives_the_keys_back_in_the_end`. Windows'
clock moves 64 times a second, so a wait as long as a paused reading still kept the keys could end just before the clock said so. The session was told "paused"
once more, asked again, and then had the right answer. The last question now waits 0.05 seconds longer (`KEPT_MARGIN_S`), and a test has such a clock on every
system. The next run passed on Windows: the tests, with pretend presses of the keys, then the installed voice speaking, an update and the removal.

In that run the Intel Mac failed a test that had passed there before: it looked at a paused reading 0.2 seconds into the 0.3 it kept the keys for, and the
runner was slower than that. It now has 2 seconds, and a similar test 1. The other Mac's job never got a runner.

The same day the terminal's panel was made one row taller, for the new setting, as it is for each setting added.

## Moved again, onto 0.4.1

On 1 January 2027, onto `19a37de`, before its release. What met:

- **A reading goes on by itself when a microphone was open for a moment.** It then has the keys again. Play/pause pressed while the microphone still records
  resumes nothing, as before, and the reading goes on by itself all the same; pressed once it is free, it resumes the reading at once, which is not asked for
  twice. A reading moved just as it asks for the voice stays paused, and keeps the keys.
- **A voice that stopped in the middle of a reading is started again.** The reading then has the keys again. In between, they are with the music.
- **Alerts** claim the voice in one place now, `claimFor`, which leaves the keys with a paused reading. So does the look at the microphone as a turn begins.
- **The voice stops after 10 quiet minutes,** and no longer 30. A paused reading keeps the keys for as long as an idle voice stays up, so for 10 too (`KEPT_S`).

| | |
| --- | --- |
| Voice tests, macOS | 143, all pass, 9 skipped there. The 31 key tests also 24 times on the Mac's slow cores, six at once: all pass |
| Plugin tests | 527, all pass, on Claude Code 2.1.358. The first two commits alone, on `0ecf3e0`: 503 and 508, all pass |
| `claude plugin validate --strict`, and `tsc` | Clean |
| `random_presses.py` | 6,400 runs, half of them with a microphone coming and going. None wrong |
| The three new tests for the above | With the keys left out of the claim after a microphone, one fails. With the keys not waited for after a late claim, another does |

Not run again on 0.4.1 yet: `check_mac.py`, `music_mac.py`, `check_linux.py`, Wine, and the workflows.
