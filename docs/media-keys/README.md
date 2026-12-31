# Media keys: the reports

How the media keys were built and tested, with raw output, so that a maintainer, or a maintainer's agent, can check each claim instead of
trusting it. They are a record of one piece of work, not documentation of the plugin. They can be left out when merging: nothing refers
to them.

Written by Claude Code (Opus 5.6) during the work, on 29 and 30 December 2026, on readalong 0.2.3, and
on 31 December and 1 January on 0.4.0 and 0.4.1. Times are UK time. **Start with [on-0.4.0.md](on-0.4.0.md):** where it differs from the others, it is right.

| Report | Its subject | State of the code |
| --- | --- | --- |
| [on-0.4.0.md](on-0.4.0.md) | What changed for 0.4.0 and 0.4.1, and the tests run again | Built |
| [the-keys.md](the-keys.md) | The keys on macOS, Linux and Windows: tests, design, what was tried and dropped | Built |
| [keys-from-the-moment-of-play.md](keys-from-the-moment-of-play.md) | Having the keys before the voice begins to talk | Built, a commit of its own |
| [music-taking-the-keys.md](music-taking-the-keys.md) | Firefox and VLC taking the keys from a reading on macOS | An idea, tried in parts |
| [f8-while-dictating.md](f8-while-dictating.md) | Play/pause resuming a reading into someone's dictation | Built, a commit of its own |
| [spotify-error.md](spotify-error.md) | An error in Spotify after some of these tests | Not explained. A test for it did no harm |

Each has a commit of its own, so one that is missing was left out. `scripts/` has the test programs, and `logs/` a longer output.

## Beware when repeating this

- **The voice's own tests can pause a real reading.** `test_serve.py` posts
  `DictationIMNotificationWillStartListening` to the whole Mac, and a running voice hears it too. That
  stopped a real reading at 13:02:02, logged as "a microphone started recording; the reading stopped".
  This was so before the media keys, in 0.2.3. On 0.4.0 that test runs only where `CI` is set.
- **Never press a key that is not the test's own.** It could start someone's music. The scripts check
  first who has the keys.
- **Two Spotifys on one account disturb each other,** as in
  [music-taking-the-keys.md](music-taking-the-keys.md).
- `windows_spotify.py` needs `try_windows_keys.py` beside it, and leaves Spotify paused at another place than it was.
- `check_mac.py` and `music_mac.py` need the voice's model files in `data/` beside them. `random_presses.py`
  wants a copy of `server/` in `copy2/server`.
- The Firefox part of `tracks.py` does not start, because Firefox refused the temporary profile. Use
  `click.py`, which needs one click on its page.
- `who.js`, `whod.js`, `spot.js`, `watch.js` and `seen.py` use Apple's private MediaRemote framework, for the tests alone. The
  plugin does not.
