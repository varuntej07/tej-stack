# Motion rules

Scenes are HyperFrames compositions: HTML plus one paused GSAP timeline each. The contract is in [hyperframes.md](hyperframes.md); the official `hyperframes` skill's `references/motion.md` has the full craft notes, measured from real launch films. This file is the short version for an app promo, and what this skill bans.

## Defaults for a promo

- **One clear motion per beat.** A tap, a screen swap, a punch into the area that matters, a value changing.
- **The product moves, not the decoration.** The best continuous motion is the app's own UI working: a recording playing, a result populating, a panel opening.
- **Punch in to make small UI readable.** `shot(o, s)` in `product.html` scales the device around the point `o` percent down the screen and parks that point in the clear part of the frame. A move takes 0.4 to 0.6 s, then the framing holds about 2 s while the viewer reads. Never on a store preview (`frame: "none"` ignores it).
- **Ease by role.** Arrivals land on a long tail (`expo.out`, `power4.out`). Camera moves ease both ways (`power2.inOut`, `power3.inOut`). Exits accelerate (`power1.in`, `power3.in`) and are 40 to 50 percent shorter than entrances. The same `power2.out` at 0.5 s on everything is what makes a film feel generated.
- **Stagger with intent.** Words 60 to 120 ms apart, list items 40 to 80 ms. The next element starts when the previous one is a third to a half done.
- **Titles land, then hold dead still.** Vary how they arrive across the film (per word rise, a blur-in of the whole line, grey to ink) instead of one fade and slide-up for every beat.
- **Cut on the beat** when there is music; change the layout on the bar.
- **Hold to read.** About 0.5 s plus 0.3 s per word; the last line at least 2 s.

## Transitions

- Between screens inside the device: sequential (out 150 ms, 50 ms empty, in 300 ms). No crossfades: two screens blended look like a feature that does not exist.
- Between worlds (product to end card, designed scene to product): enter through something on screen where you can. A button that grows into the next frame, a colour flood of the ground, an iris from the tap point. Use two or three kinds in a film, each caused by something visible. `npx hyperframes catalog --tag transition --json` lists ready-made ones.
- A transition never implies an interaction the app does not have (an App Store rule, and a truth rule everywhere).

## Taps

A tap is a graphic: a small dot with one press ring at the tap point, timed so the app's response starts on the same frame. Never a hand or a finger. Leave taps out entirely when the recording already shows the app reacting.

## Banned

- Bouncy or elastic easing on UI, overshoot you can see.
- Particles, sparkles, confetti, light leaks, lens flares, glows.
- Gradients on UI chrome that the app does not have.
- Stock-template looks: spinning 3D phones, floating device stacks, product UI tilted in 3D, generic "app mockup" scenes.
- Breathing, floating or pulsing loops standing in for motion; titles that keep drifting after they land.
- Fake hands, fingers, or people holding the device.
- Store badges drawn by hand. Use the official artwork only when the user supplies it; otherwise a plain text call to action.
- Any screen, state, or transition that implies a feature the app does not have.

## Layout

- The scenes lay themselves out from the variables `studio.py` passes. Check the result, do not assume it: snapshot every format.
- Portrait and 4:5: headline at the top of the safe area, device below it, running off the bottom. Square and landscape: headline in a left column, device on the right. Store previews: footage fills the frame, one small caption plate.
- Re-lay out every format. Never crop one render to make another.
- Every reading size is at least 28 px at 1080p.

## Seeing motion

Stills prove layout, not motion. For a move that matters, from the `.build/<slug>-<format>/` folder: `npx hyperframes keyframes --shot motion.png --selector '#pr-cam'` draws the element's path, and `npx hyperframes snapshot --range 3,4.5 --frames 8` samples one stretch. After a render, a 2 frames per second contact sheet of the MP4 shows what the viewer will really get.
