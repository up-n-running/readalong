# Media keys: an error in Spotify after some tests

One of the reports listed in [README.md](README.md). **The cause was not found. A test made for it did Spotify no harm.**

## What happened, on 30 December

- The Mac had restarted at about 00:33, and Spotify at 00:34.
- Between about 01:13 and 01:15, tests on the Mac borrowed the media keys from Spotify several times: `check_mac.py`, `music_mac.py`
  and `wait_keys.py`.
- Docker was opened at 01:12:55, by the same command that then ran the first of those tests, and closed at about 01:18. So the two
  possible causes overlap.
- Spotify was last seen playing at 00:59:29, and first seen not playing at 01:13:57, after the first tests. When it stopped is not known.
- By 01:18, Spotify had begun to say "Spotify can't play this right now" each time play was pressed in it.
- Spotify stayed open until the Mac was restarted again, shortly before 08:43. It has played since then.

## What was looked at

| | |
| --- | --- |
| Spotify | 1.1.98.691.gf759311c, installed in November 2022 |
| Crash or hang reports naming Spotify, three days | None |
| At 01:18:49 | Spotify had the media keys, not playing, with no title. No test program was running |
| Sound output, disk, network | The output worked, 59 GB free, Spotify's servers reachable |

## For and against readalong being the cause

- **For:** the timing.
- **Against:** the day before, Spotify played on each time a reading took the keys, through four songs' ends (`songs.py`), and after a real reading with
  real keys. On Windows, ten quick rounds did it no harm. The media keys are only messages from the system: readalong sends nothing to Spotify.
- **Others that could be:** Docker starting, which changes the network; the old version; Spotify itself. Users have reported this message for years.

## The test, on 30 December in the evening

With the contributor's agreement, and a podcast playing in the same Spotify on the same Mac:

- **The keys were taken and given back 50 times.** Spotify made sound at every look, and its place moved 77 seconds in 77 seconds. The stand-in player was
  silent and used the plugin's own key code. It was not a whole reading.
- **Docker was closed, opened and closed again.** In 74 looks, Spotify was never seen not playing.
- **Afterwards** play/pause and next worked Spotify from the keyboard, and it could start something else.

So neither of the two suspects brought the error back. Spotify had played normally since the restart that morning.
