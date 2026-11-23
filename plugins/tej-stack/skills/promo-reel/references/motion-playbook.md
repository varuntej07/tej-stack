# Motion playbook

Working rules for directing a code-built film, adapted for app promos from "The Fable 5.2 Motion Playbook: One Prompt, One Film" by Florence (@flxrnc, https://x.com/flxrnc/status/2120207374250049675, Nov 2026), which reports lessons from 40 finished films. That article is about one-file three.js character loops; what follows is the part that carries over to a HyperFrames promo of a real app. Its figures on model effort and cost are the author's reports, not measurements made here.

## 1. The clock comes first

Write the timing before any motion, and make every event read from it.

- The beat table is the master clock. Every screen swap, punch-in, headline and sound is a time taken from it; nothing is nudged by eye afterwards.
- With music, the song's beat grid is the clock: frames per beat = fps x 60 / BPM (120 BPM at 30 fps is 15 frames). Compute each beat from its index.
- Something new every 2 to 4 s.
- A sound that marks a picture event lands 1 frame after it: the eye sees the tap, the ear confirms it.
- When picture and music are both computed from one list of times they cannot drift, and no timing is ever fixed by hand.

## 2. Replace every adjective with a number

"Premium", "smooth", "modern", "bouncy" cannot be built, so a default gets built instead. Before writing a scene, turn the brief's adjectives into numbers in the video's README:

| The brief says | Write instead |
|---|---|
| smooth | the ease by name: `expo.out` for arrivals, `power3.inOut` for camera moves |
| snappy | durations: UI feedback 100 to 200 ms, a hero reveal 600 to 900 ms, exits 40 to 50 percent shorter than entrances |
| bouncy | a damping ratio (below) |
| fast cuts | cut on the beat: frames per beat = fps x 60 / BPM |
| readable | a hold: 0.3 s per word plus 0.5 s |
| on brand | exact hex values, the font file, weight, size and tracking |
| big enough | a minimum size in pixels (section 4) |

A direction block for the top of a video's README, filled in before building:

```
SUBJECT   one idea per beat, in one sentence each
TIME      length, fps, frames; BPM and frames per beat when there is music
PALETTE   exact hex: ground, ink, one accent
TYPE      face, weight, size, tracking for headline and body
SHOTS     per beat: what moves, from which second to which second
EASING    named eases per role, not adjectives
HOLDS     0.3 s per word + 0.5 s; the last line 2 s or more
BANS      the defaults to keep out, by name
QA        the still times to check, the minimum sizes, the motion checks
LOOP      (loops only) the last frame flows into frame 0: pose, velocity, camera, light
```

Name the bans. A default leaves when it is named: glow orbs, purple gradients, fade-in on everything, lens flares, zooms used to fake energy, labels and subheaders nobody asked for. "Only the text listed here appears on screen."

## 3. Springs: one number decides the landing

The damping ratio says how a landing feels. Write the ratio, never "bouncy".

| Ratio | Behaviour | Use for |
|---|---|---|
| 1.0 | no overshoot | UI, text, anything people read |
| 0.8 | one small bounce | product, cards, the logo |
| 0.5 | two bounces | characters and mascots only |

An app promo lives at 1.0 and 0.8. GSAP's `back.out(1.4)` is close to one small bounce; `elastic.out` is for mascots, not for UI.

Every motion is a closed-form function of timeline time. A spring that adds velocity frame by frame gives a different landing when the renderer jumps to a frame; GSAP tweens on a paused timeline are already closed-form, so keep it that way: no per-frame accumulation, no timers, no unseeded random.

Other numbers that make motion read as designed: stagger letters 1 frame, words 60 to 120 ms, list items 40 to 80 ms; the next move starts at 30 to 50 percent of the last one.

## 4. The hero must not be a dot

First stills always come out too wide. In an app promo the hero is the part of the screen the headline is talking about, so give it a minimum size and measure it:

- After a punch-in, text inside the capture that the viewer is meant to read is at least 26 px tall at 1080p.
- The device is at least 55 percent of the frame width on vertical, and the thing named by the headline sits inside the safe area.
- Check it at phone size: if the still does not read at 50 percent scale, it does not read.
- Energy comes from cuts on the beat, not from zooms. A good framing holds for a whole beat.
- Text is fully in frame or fully out, never half cut.

Measure with a crop: `npx hyperframes snapshot --at <t> --zoom '#pr-screen'` from the build folder.

## 5. Stills lie. Measure motion

A reviewer that only looks at stills will pass a frozen film: every still is perfect and nothing moves. The article reports a build with about 100 of 160 seconds frozen that passed five checking sessions. So motion is measured, not assumed:

```bash
python STUDIO/tools/motioncheck.py renders/vertical-1080x1920.mp4          # freezes, motion per second, loop seam
```

`studio.py verify` runs it on every rendered video and reports:

- **Freezes**: every stretch of 0.5 s or more where nothing changes. Any freeze that is not a planned hold (the end card, a headline being read) is a bug.
- **Motion per second**: every beat in the beat table must show up as a bump. A flat second inside a beat that was meant to move is a bug.
- **Seam** (loops): the last frame to the first must differ by no more than a normal frame step.

Rules that save the most time:

- **One fix round on stills before any full render.** Stills cost seconds, a render costs minutes. Fix framing, size and focus there.
- **Design collisions out instead of fixing them.** Give moving things paths that cannot meet: the headline has its own zone and the device its own, and a zoomed device slides under a mask, not into the copy.
- **Report each check with its number**, not "looks good".
- **Press play.** No tool replaces watching anything that moves or makes sound. The agent cannot do this; tell the user plainly that playback was not watched and ask them to.

## 6. Define done, and finish

A video is done only when every format is rendered, `studio.py verify` has no `FAIL`, the motion check has been read, and the README lists what changed. A failed render, a timeout, a missing font or a locked file is an ordinary obstacle: fix it and continue. Stop only for something only the user can supply (a capture, the icon, the license), and say exactly what is needed.

## 7. Fewer, better rules

Precise models follow rules to the letter, so a brief full of "never" and capital letters gets a stiff film. State what the film is for, give the numbers, name the bans once, and say what may be changed without asking (camera, light and timing inside the approved beats) and what may not (the story beats, the claims, the length).

## 8. Loops and export

- A loop renders frames 0 to N-1, never frame N: frame N is frame 0 again and the double frame shows as a stutter. Every tween returns to its start value; check with `seamcheck.py`.
- Sound: aim for about -14 LUFS integrated with true peak at or below -2 dBTP, measured on the final encoded file, because AAC encoding raises the peak. `ffmpeg -i final.mp4 -af ebur128=peak=true -f null -` prints both.
- X accepts H.264 High, `yuv420p`, up to 60 fps, AAC audio, with `faststart`. For a GIF on X the article gives 15 MB, 1280x1080 and 350 frames as the limits: a 6 s loop fits at 50 fps, not at 60.

## When it goes wrong

| Symptom | Fix |
|---|---|
| The thing the headline names is tiny | Punch in to it; set a minimum pixel size and measure it per beat |
| Checks pass but the film is frozen | Read `motioncheck.py`; fix every freeze that is not a planned hold |
| Sound feels early or late | Every sound time comes from the beat table and lands 1 frame after its picture event |
| The loop stutters at the seam | Frames 0 to N-1 only; the last frame flows into frame 0 |
| A landing differs between preview and render | Something carries state between frames; make it a function of time |
| Things overlap mid-move | Give them separate zones or a mask; do not tune the timing to dodge it |
| The camera zooms to fake energy | Cut on the beat; hold a good framing for a whole beat |
| Text is cut at the edge | Fully in frame or fully out |
| Labels and extras nobody asked for | "Only the text listed here appears on screen" |
| Glows, gradients, flares | Name them in the bans |
