# Media keys: having them from the moment play is pressed

One of the reports listed in [README.md](README.md). This one is about the commit "Give a new reading the media keys as play is
pressed", which needs "Work the reading with the keyboard's media keys".

## What was wrong

The contributor wanted a reply read, and in "the usual 3-second pause" before the voice talks pressed F9
several times to skip ahead. Spotify skipped songs instead. The voice's log and memory show that it had
made no sentence since it started, so it may be that no reading had begun: F8 was pressed, which does not
start one. But looking into it showed a real gap:

- A reading started by hand claimed the voice, and with it the keys, only once its first sentence was made.
  Until then the keys were with the music, though the player's own buttons already worked.
- A voice that had stopped after half an hour loaded its model on the main thread, the one that takes the keys.

## What changed

Now the service is told of a reading as play is pressed (`/v1/keys` with `resumes`), and the model loads on a thread
of its own. Previous and next move the place at once, as the buttons do. Play/pause in that time takes effect
when the first sentence is made. Skipped sentences are not made: after two quick presses of next, only the
sentence under way and the one landed on are.

## How soon the keys come

`wait_keys.py`, a real voice asked as the plugin asks it, seconds after play is pressed:

| | Keys, before | Keys, now | First sentence made, now |
| --- | --- | --- | --- |
| Voice asleep | 5.89 | 2.43 | 5.06 |
| Voice up | 3.04, 3.55 | 0.44, 0.10 | 2.93, 3.00 |
| Voice asleep, the Mac's own keys | not measured | 3.13 | 5.08 |
| Voice up, the Mac's own keys | not measured | 1.04, 0.76 | 2.88, 3.30 |

The last two rows include the time `who.js` takes to answer. With the voice asleep, a press in the first two to
three seconds still goes to the music: nothing of readalong runs yet that could take it.

## Tests

Run again on this code: every test (76 for the service, 2 skipped, and 177 for the plugin), `music_mac.py` and
`check_linux.py` (both ALL OK), and `check_mac.py`, now with Spotify open, paused, and unchanged after it:

```
 10.96s ok   before reading, the key is not ours 
 12.01s ok   reading ('OURS', 'playing') 
 12.01s memory 794 -> 810 MB
 12.11s press toggle
 12.12s ok   the sound ends as taken 
 13.15s ok   paused ('OURS', 'not playing') 
 13.25s press toggle
 13.25s ok   the session is told resume 
 14.08s press pause
 14.09s ok   the sound ends as taken 
 15.11s ok   paused ('OURS', 'not playing') 
 15.21s press play
 15.21s ok   the session is told resume 
 16.04s press next
 16.04s ok   while reading, moved ('stepped', [1]) 
 16.88s press previous
 16.88s ok   while reading, moved ('stepped', [-1]) 
 17.70s press toggle
 18.51s press next
 18.52s ok   while paused, moved {'state': 'stepped', 'steps': [1]} 
 18.63s ok   still paused ('OURS', 'not playing') 
 19.44s ok   reading again ('OURS', 'playing') 
 21.07s ok   reading over, the key is not ours 
 22.10s ok   a session with the key off not ours 
ALL OK
```

The contributor then tried it with real keys on the Mac: F9 moved the highlight before the voice began to talk.

Not run again: Wine and the Windows laptop. `WindowsKeys` has not changed, but how the voice starts has, and
the whole voice has not been run on Windows.

Four of the new tests were written before the change. Two of the plugin's and one of the service's failed on the old code, as they should.

## Open

1. **The first press after the voice has gone to sleep.** For two to three seconds the keys are still with the music. Nothing of readalong is running
   yet, so only a service that never sleeps would close this gap.
2. **Play/pause does not start a reading.** It resumes a paused one. The README says so, but the contributor, used to the keys by then,
   expected it to start one: starting to dictate pauses a reading, so pressing the key afterwards feels like starting it.
3. The Windows part after this change.
