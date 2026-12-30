# Media keys: play/pause while dictating

One of the reports listed in [README.md](README.md). This one is about the commit "Resume no reading by key while a microphone
records", which needs the two before it.

## What was wrong

The contributor was dictating into Claude Code's desktop app with its own microphone button, and pressed play/pause (F8). The paused
reading went on, and the dictation wrote down what the voice said, in their message.

- Starting to dictate pauses a reading, as it should. That leaves a paused reading, which has the media keys.
- A press on a paused reading did not look at the microphone.
- A silent run of the service with a pretend microphone did the same: `mic` stopped the reading, and the key resumed it.

Pressing play in the player during a dictation does the same, but nobody does that by accident.

## What happens now

While something records, play/pause does not resume a paused reading.

- **A short note says so:** "Still paused: something is using your microphone. Press play here to hear it anyway". Without it, the key would seem broken.
- **The reading keeps the keys.** Otherwise the press would start the music in the middle of the dictation.
- **It does not start by itself when the recording ends.** The person is often about to send the message, or has just left a call. They press the key again.
- **Pressing play in the player still resumes it,** as that is clearly on purpose. A reading started that way, during a call for example, can be paused and
  resumed by key until that recording ends.
- **Previous and next still move the place,** in silence.
- **With Microphone on Ignore,** the key works as before. Picked while a reading is paused, it counts at once.
- **It is the same for** Apple's dictation, a call, or any other app that records. Apple's counts for a minute at most, as it does for answers read automatically.
- **Where the microphone cannot be looked at,** the key works as before.

The voice service decides this, as it has both the keys and the microphone. It tells the session with a new state, `mic`, in the answer to `/v1/paused`,
a route that came with the media keys, so no released version has to understand it.

## What the contributor would have liked best, and why it cannot be done

The first press would stop the dictation, and the second start the reading. No way was found (desktop app 20.3155.2):

- Nothing in the plugin interface touches dictation.
- The app opens no link that does.
- The app has a keyboard shortcut for it, Command and D by default. A user can change it, but it must include Command or Control, so it cannot be F8.
- Having the service press that shortcut needs macOS's Accessibility permission. And people switch to another app while they dictate:
  in Chrome, Command and D bookmarks the page.

## Tests

- **Written before the change,** and failing on the old code: the key while a program or Apple's dictation records, and after it; Ignore, picked before
  and during the pause; and in the plugin, the note, the button and Ignore.
- **Also tested:** a reading started by hand during a call, the next recording after that call, and a microphone that cannot be looked at.
- **With the Mac's own keys:** `check_mac.py` now has a pretend microphone. See [on-0.4.0.md](on-0.4.0.md).
- **Random presses with a microphone coming and going:** 3,200 runs, none wrong. With the new rule taken out, 1,122 of 1,600 were wrong, so the
  test does see it.

## Open

1. **It needs apps to let go of the microphone after dictation.** Claude's desktop app does: it was seen taking it from 19:29:30 to 19:30:20
   without a break, and at 19:30:32 nothing was. How soon after the end of dictation it lets go was not measured. An app that never lets go
   keeps the key from resuming anything. The player's button, and Ignore, still work.
2. Real dictation, with real keys.
