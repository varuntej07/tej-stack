# HyperFrames in this studio

[HyperFrames](https://github.com/heygen-com/hyperframes) (HeyGen, Apache 2.0) renders HTML to video by seeking a paused GSAP timeline frame by frame in headless Chrome and encoding with ffmpeg. Same input, same frames. Checked against CLI 0.9.83; the studio pins its version in `studio.json`.

## Use the official skill for authoring

HyperFrames ships its own agent skills: `hyperframes` (the render contract, motion, review), `hyperframes-cli`, `hyperframes-registry` (ready-made blocks), `media-use` (music, voice, sound). This skill owns the ad: brief, truth, platforms, formats, delivery. That one owns how a scene is written. Before writing or changing scene HTML, load it:

- Claude Code plugin: `claude plugin marketplace add heygen-com/hyperframes`, then `claude plugin install hyperframes@hyperframes`.
- Any agent: `npx hyperframes skills update` (installs the core skills).

In it, read `references/types/launch.md`, `references/types/vertical.md` and `references/motion.md` for a promo. If it cannot be installed, the contract below is enough to work from, and `npx hyperframes docs <topic>` prints the rest (`data-attributes`, `compositions`, `gsap`, `rendering`, `audio`, `motion-blur`, `troubleshooting`).

HyperFrames sends usage telemetry by default. Tell the user once; `npx hyperframes telemetry disable` turns it off.

## The contract, short

`studio.py check` reports most violations with a `Fix:` line.

1. Every timed element has `class="clip"`, `data-start` and `data-duration` in seconds. Clip windows of consecutive screens never overlap.
2. The film's length is the root's `data-duration`. Keep `video.json` `duration_s` equal to it.
3. Each composition builds one paused timeline and registers it after its tweens: `window.__timelines["<data-composition-id>"] = tl`.
4. Nothing nondeterministic: no `Date.now()`, unseeded `Math.random()`, network fetches, timers, or `repeat: -1`. Everything visible is a function of timeline time.
5. Never tween `display`, `visibility` or `autoAlpha` on a `.clip`; animate opacity on it or on a child.
6. No CSS `transform` on an element GSAP transforms. Animate transforms, not `left`, `top`, `width`, `height`.
7. Never `play()`, `pause()` or seek media. A `<video>` of a screen recording is `muted playsinline`; music is a separate `<audio id="music">`, which `studio.py` adds from `video.json`.
8. Fonts: Inter, Outfit, Montserrat, Poppins, Roboto, JetBrains Mono and a few more resolve by name. Any other family needs `@font-face` pointing at a file in `assets/fonts/` (put the files in the studio's `shared/fonts/`).
9. Asset paths are `assets/...` with no leading slash, in scenes too.
10. A scene file wraps its styles, markup and script in `<template>` and styles its root as `#root`. Intended overflow: `data-layout-allow-overflow`. Text meant to sit outside the safe area: `data-layout-allow-safe-zone`.
11. A `fromTo` that must hide something before its start keeps `immediateRender` on (the default). Later tweens on the same element use `immediateRender: false` so stacked tweens do not fight on seek.

## How this studio uses it

```
videos/<slug>/root.html  --studio.py fills {{WIDTH}} {{HEIGHT}} {{FPS}} {{VARS}} {{MUSIC}} per format-->  .build/<slug>-<format>/index.html
        mounts                                                                                              + compositions/, assets/
compositions/ground.html    the ground every scene sits on                                                  + shared fonts and brand files
compositions/product.html   the device and the real screens, camera punch-ins
compositions/copy.html      one headline per beat
compositions/endcard.html   icon, name, promise, call to action
```

- **One scene set, every format.** Each host passes `data-variable-values` with `layout` (`portrait`, `tall`, `square`, `landscape`), `frame` (`phone` or `none`), `w`, `h`, the four safe margins and `cta`. A scene reads them once with `window.__hyperframes.getVariables()` and positions its own wrapper. Never copy a scene per format, and never put `data-width` or `data-height` on a scene's `#root`: a scene that declares 1920x1080 stays 1920x1080 inside a 1080x1920 host.
- **The split between headline and device** is the `COPY` constant at the top of both `product.html` and `copy.html`. Change both together.
- **`frame: "none"`** (App Store formats) draws no device, fills the frame with the footage, never zooms, and shows the headline as one small caption plate.
- **Placeholders.** A screen or icon that does not exist yet is a labelled block with `data-placeholder="<the file it stands for>"`. `studio.py verify` fails until each one is replaced, so a stand-in can never ship.
- **Each format is its own throwaway project** under `.build/`, because a HyperFrames project has one root. Never edit `.build/`.

## Commands the studio runs for you

| `studio.py` | Runs | Use |
|---|---|---|
| `check <slug>` | `hyperframes check` per format | Lint, runtime errors, layout overflow, safe zones, contrast, dead stretches. Fix every error, weigh every warning |
| `snapshot <slug> --at 0,2.5,6` | `hyperframes snapshot --at` | Stills at exact times. With no `--at`: the review set (each scene's start and middle, a strip around every cut, the frames at phone width) |
| `preview <slug> --format F` | `hyperframes preview` | The live studio in a browser. Long-running: tell the user the command instead of running it |
| `render <slug>` | `hyperframes render -q delivery --video-frame-format png`, then an ffmpeg pass | Final files in `renders/`. App Store formats are re-encoded to Apple's spec |
| `verify <slug>` | `check_specs.py` and `motioncheck.py` per rendered file | The delivery gate: specs, claims, placeholders, frozen stretches |

Useful directly, from inside a `.build/<slug>-<format>/` folder after a `check`:

- `npx hyperframes beats <song>`: tempo and beat times of the music, written to `beats/<audio>.json`. Put cuts on beats.
- `npx hyperframes audio --at <t>`: what is sounding at a film second.
- `npx hyperframes keyframes --shot motion.png --selector '#pr-cam'`: draw one element's motion path.
- `npx hyperframes catalog --tag transition --json`: ready-made transitions and blocks.
- `npx hyperframes capture <url> --json`: a website as editable components, for a web product.

## Motion blur

Opt in with `data-motion-blur="on"` on the root when moves are fast and the user wants a filmic look, then run `check` again. Not for App Store previews.
