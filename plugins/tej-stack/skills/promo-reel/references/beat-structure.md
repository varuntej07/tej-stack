# Beat structure

A promo is a short argument told on a beat grid. The headlines alone, with the sound off, must tell the story. Choose the structure in [ad-craft.md](ad-craft.md) first; this file is how to time it and write it down.

## The shape

| Part | Time | Job |
|---|---|---|
| Hook | 0 to 3 s, readable from frame 0 | The most striking real UI moment plus a bold headline. No logo intro, no fade from black. |
| Benefit beats | 2 to 4 beats | One benefit each, shown working in the real app. Headline of 5 words or fewer. |
| Payoff | 1 beat | The outcome: the finished thing, the saved time, the result screen. |
| End card | last 2 s or more | Icon, name, one-line promise, call to action where the platform allows one. Held still. |

Length follows the platform (`studio.py platforms` shows the recommended range). App Store previews are 15 to 30 s by rule. A loop has no end card.

## Timing

Without music, or before the song is chosen: beats of 2.5 to 4 s, shots of 1 to 2 s inside them on vertical, a little slower on landscape.

With music:

1. Put the track at the path in `video.json` `music.file`, run `studio.py check <slug>` once so the build exists, then from `.build/<slug>-<format>/` run `npx hyperframes beats assets/music.mp3`. It writes the tempo and every beat time to `beats/`.
2. Pick where the film starts in the song (a downbeat where the drums are fully in) and set `music.start_s`. Listen to confirm.
3. Make the film a whole number of bars: `T = bars * 4 * 60 / BPM`. At 120 BPM, 8 bars is 16 s and 10 bars is 20 s.
4. Put every cut and tap on a beat. Compute each beat time from its index (`n * 60 / BPM`), never by adding a rounded beat over and over: that drifts by frames. Cut on the beat, change the layout on the bar.
5. For a loop, start the first beat half a beat in, so no cut lands on the seam.

Transitions between screens are sequential, never a crossfade: the current screen leaves in about 150 ms, the frame stays empty about 50 ms, the next arrives in about 300 ms. Snapshot a frame inside each gap to prove nothing ghosts.

## Beat table

Write it in the video's README, show it to the user, and wait for their OK before building scenes. One row per beat change.

| Time (s) | Beat | Screen (capture file) | Action on screen | Headline (5 words max) | Claim source |
|---|---|---|---|---|---|
| 0.00 | 1 | `capture/01-home.png` | Device already in frame, punch into today's list | Your day, *sorted* | `lib/home/home_screen.dart:48` |
| 3.35 | 2 | `capture/02-timer.mp4` from 3.0 s | Tap "Start session", countdown runs | One tap to focus | `lib/timer/timer_screen.dart:112` |
| 6.65 | 3 | `capture/03-week.png` | Punch into the weekly chart | See your *week* | `lib/stats/week_view.dart:31` |
| 9.55 | 4 | end card | Icon lands, name wipes in | Plan the day. Protect your focus. | user-supplied: "Focusly helps you plan and focus" |

A designed scene (see [ad-craft.md](ad-craft.md)) is written `designed: <what is drawn>` in the Screen column.

Under the table state: the structure chosen, total length, the platforms and formats, the song with its start time and BPM (or "no music yet"), and anything the user must supply (a screen you cannot capture, the icon file, the license).

## Headline rules

- 5 words or fewer. Concrete verbs and nouns from the app's own vocabulary.
- One accent word at most, wrapped in `<em>` in `copy.html`.
- No claim the claims ledger cannot source. "Saves 2 hours a day" needs a measured source; "Plan your day" needs only the feature.
- Store previews: captions are optional and small. Google Play: no "Best", "#1", "Top", "New", "Free", "Sale", or "Download now".
