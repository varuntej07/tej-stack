---
name: promo-reel
description: Make a promo or ad video for the app the user is working on, for any platform they name, built in code with HyperFrames from the app's own screens, colors, fonts, and copy. Use whenever the user asks for a promo video, an app ad, a launch video, a TikTok, Reels, Shorts, Stories, Instagram, Facebook, X, LinkedIn or YouTube ad, an App Store app preview, a Google Play or Play Store video or feature graphic, store listing art, a Product Hunt video, a landing page hero loop, a second cut or new hook for an existing ad, or to edit, re-time, re-brand or re-render a video in a video-studio folder, even if they only say "make something to show the app" or mention ad-kit. Also triggers on speech-to-text forms like promo reel, pro mo reel, or promo real. Sets up a video studio in the repo, captures real screens over adb, the iOS simulator, or a browser, renders one scene set into every format the platforms need, checks each file against platform and store rules, and refuses invented stats, reviews, rankings, and features. Not for editing camera footage, captioning talking-head videos, AI-generated footage, or general video editing.
---

# Promo Reel

> **Update check (run silently first):** run `bash "<this skill's directory>/../../bin/check-update.sh"` and read its single `TEJ_STACK:` status line. If it reports `UPGRADE_AVAILABLE`, tell the user once, in one line, that a newer Tej Stack is available and they can upgrade with `/plugin update tej-stack@tej-stack` (changes listed in the repo's CHANGELOG.md), then continue this task normally. On `UP_TO_DATE` or `CHECK_SKIPPED`, or if the script is missing or errors, say nothing and continue. The check must never block, delay, or fail the task.

Promo Reel makes a short film of the user's app, in code. Scenes are HTML with paused GSAP timelines, rendered by [HyperFrames](https://github.com/heygen-com/hyperframes) frame by frame, so the same source gives the same video every time and one set of scenes renders every size a campaign needs. The work lives in a `video-studio/` folder inside the user's repo, so the next video starts from the last one.

**Evidence contract.** Everything on camera that claims to be the app is a real capture of the app. Captures may be renamed, re-timed, or cleaned of noise, never given a feature, number, or result the app does not have, and every such edit is logged. Scenes that are not captures (type, brand graphics) are allowed where the platform allows them, never imitate app UI, and are listed as designed. Every line on screen is in the claims ledger with its source: a file and line, a URL, or the user's own words. Never invent stats, reviews, ratings, rankings, download counts, prices, or awards. If the user asks for one without a source, leave that line out, say why, and offer a sourced alternative. One invented button loses every viewer who then opens the app, and a store can reject the listing for it.

## Files in this skill

| Path | Use |
|---|---|
| `scripts/studio.py` | The one entry point: `init`, `platforms`, `new`, `prepare`, `check`, `snapshot`, `preview`, `render`, `verify`, `catalog`. `init` copies every script into the studio's `tools/`. |
| `scripts/platforms.json` | Sizes, safe areas, lengths and limits per platform, with how far each row can be trusted. |
| `scripts/capture.py` | Real screens: `android-shot`, `android-record`, `ios-shot`, `ios-record`, `web-shot`, `trim`, `sheet`, `devices`. |
| `scripts/patchlib.py` | Erase and redraw text inside real captures, for honest edits only. |
| `scripts/check_specs.py` | Delivery gate per file and platform: size, length, codec, audio, claims, store copy rules. |
| `scripts/motioncheck.py` | Frozen stretches, motion per second, and the loop seam of a rendered file. Stills cannot show a frozen film. |
| `scripts/seamcheck.py` | Frame-exact seam check for loops. |
| `assets/video-template/` | A working video: `root.html`, scenes in `compositions/`, store art in `stills/`, `claims.json`. |
| [references/platforms.md](references/platforms.md) | Which formats a request needs, per-platform limits, safe areas. |
| [references/store-rules.md](references/store-rules.md) | App Store and Google Play rules with sources. |
| [references/ad-craft.md](references/ad-craft.md) | Hooks, structures, sound-off copy, calls to action, designed scenes, variants, the tells of a generated ad. |
| [references/beat-structure.md](references/beat-structure.md) | Timing on the music's beat grid and the beat table format. |
| [references/hyperframes.md](references/hyperframes.md) | The render contract, how one scene set serves every format, the commands. |
| [references/motion-rules.md](references/motion-rules.md) | Eases, punch-ins, transitions, and what motion is banned. |
| [references/motion-playbook.md](references/motion-playbook.md) | Directing rules: timing first, numbers instead of adjectives, damping ratios, measuring motion, what "done" means. |
| [references/capture.md](references/capture.md) | Capturing from Android, iOS, web and desktop apps without leaking personal data. |
| [references/pixel-edits.md](references/pixel-edits.md) | What may be edited in a capture, how, and how to log it. |
| [references/device-frames.md](references/device-frames.md) | The drawn device, real screen shapes, non-phone products. |
| [references/claims-ledger.md](references/claims-ledger.md) | The `claims.json` format. |

`SKILL_DIR` is the folder that contains this file. `STUDIO` is the studio folder in the user's repo (default `video-studio`). Use `python3`, or `python` on Windows, and give Windows users PowerShell syntax.

## Workflow

### 0. New video, edit, or new cut

- **A studio already exists** (`STUDIO/studio.json`): read `STUDIO/README.md` and `STUDIO/CATALOG.md`. To change an existing video, read its `README.md` and `video.json` first and work inside its folder. For another cut or a new hook, `python STUDIO/tools/studio.py new <slug> --from <closest slug> --platforms <ids>`.
- **No studio yet**: create one in step 3. If the repo already has a promo pipeline of its own with its own skill or README, follow that one instead of adding a second.

### 1. Preflight

Check what the job needs and stop with install commands for anything missing: Node.js 22+ (`npx`), Python 3.9+, `ffmpeg` and `ffprobe` on `PATH`, and for capture `adb` with one authorized device, macOS with Xcode, or Playwright (`pip install -r STUDIO/tools/requirements.txt`, `python -m playwright install chromium`). `npx hyperframes doctor` reports the render side. Load the official `hyperframes` skill before writing scene HTML ([references/hyperframes.md](references/hyperframes.md) says how, and is the fallback if it cannot be installed).

### 2. Brief

Collect in one message, asking only for what is missing: the app and where its code is, which platform the app runs on (phone, web, desktop), where the video will be posted, the goal (installs, signups, launch day), the audience, the call to action or link, and the music. Map the destinations to platform ids with [references/platforms.md](references/platforms.md); when the user named none, propose the smallest set that fits the goal instead of asking an open question. The user supplies the song and confirms its license allows ad use. Do not pick or generate music for them unless they ask. For a store video or store art, read [references/store-rules.md](references/store-rules.md) before going further.

### 3. Studio and video folder

```bash
python SKILL_DIR/scripts/studio.py init video-studio --app "App name"        # once per repo; add --lfs if the repo uses Git LFS
python video-studio/tools/studio.py platforms                                  # ids, sizes, limits
python video-studio/tools/studio.py new 2026-12-03-launch --platforms tiktok,reels,play-video,play-feature-graphic --title "Launch"
```

The studio goes at the root of the repo the user is working in, beside the app's code, not inside the app's source folder. `init` writes into the user's repo: say what it creates before running it. The slug is `YYYY-MM-DD-kebab-name` and never changes.

### 4. Learn the app, read-only

Read at most about 40 files. Pull the exact colors, font files, radii, icon, and real UI copy: tokens go in `root.html` (`:root`), font files in `STUDIO/shared/fonts/`, the icon at `STUDIO/shared/brand/app-icon.png`. Write the brief in the video's README: what the viewer wants, what they doubt, the one promise ([references/ad-craft.md](references/ad-craft.md)). Pick the 3 or 4 moments that prove the promise. Start `claims.json` now. If the app has no icon file, the end card and store art carry the name alone: delete the icon placeholder, never draw a stand-in logo, and tell the user. Lead with what the app really does on the platform being advertised; check the code or the device, never memory. Do not edit the user's app code.

### 5. Capture real screens

Follow [references/capture.md](references/capture.md): demo account, Do Not Disturb, the build being promoted. Raw files go in the video's `capture/`, prepared ones in `assets/screens/`. Edits to a capture follow [references/pixel-edits.md](references/pixel-edits.md) and are logged in the README and `video.json`. If a needed screen cannot be captured from here (no device attached, a login you do not have), ask the user for that file by name and keep its labelled placeholder until it arrives.

### 6. Beat table, then stop for approval

Choose a structure, time it ([references/beat-structure.md](references/beat-structure.md)), and write the beat table in the video's README before any scene is touched: time, screen, action, headline of 5 words or fewer, claim source. Above it, fill in the direction block from [references/motion-playbook.md](references/motion-playbook.md) so every adjective in the brief has become a number. The table is the clock every scene reads from, so it comes first even when nobody is there to approve it.

**Show the beat table and wait for the user's OK before building scenes.** A brief that says "do not ask me anything" skips questions it answers, not this stop: it is the one moment the user can catch a wrong story before an hour of rendering. Only an explicit "the beat plan is approved in advance" from the user lifts it, and then the table still goes in the final reply.

### 7. Build the scenes

Edit `root.html` (tokens, scene windows, total length) and the files in `compositions/`: swap each placeholder in `product.html` for its capture, set `SCREEN.h` from the capture's shape, set the punch-ins to the part of the screen each headline names, write the headlines in `copy.html` and the end card in `endcard.html`. Keep `video.json` `duration_s` equal to the root's `data-duration`. One scene set serves every format through the variables `studio.py` passes; never copy a scene per format. Follow [references/motion-rules.md](references/motion-rules.md) and [references/device-frames.md](references/device-frames.md). A loop drops the end card and returns every tween to where it started.

### 8. Check and look, every format

```bash
python video-studio/tools/studio.py check <slug>
python video-studio/tools/studio.py snapshot <slug> --at <one time per beat, plus one inside each transition gap>
```

`check` must pass for every format. Fix on stills, not on renders: a still costs seconds and a render costs minutes, and first stills nearly always frame the product too small. Then open the stills of every format and look: nothing cramped, cut off, overlapping or unreadable, no ghosting in the gaps, no leftover placeholder or old brand text, the thing each headline names inside the safe area. Fix and repeat. Show the stills to the user. `preview` and other long-running commands are for the user to run; give them the command. Never report done from reasoning alone.

### 9. Render and verify

```bash
python video-studio/tools/studio.py render <slug>            # --silent when the music file is absent
python video-studio/tools/studio.py verify <slug>
python video-studio/tools/studio.py catalog
```

A render can take several minutes per format: run it in the background or with a long timeout, and wait for it rather than giving up. Fix every `FAIL`. Report each `WARN` and every `MANUAL` line to the user; those are rules a file check cannot see. `verify` also measures motion in each file: read the `FREEZE` and `MOTION` lines against the beat table. A frozen stretch that is not a planned hold, or a beat that shows no motion, is a bug even when every still looked right; a punch-in over a still screenshot is the usual cause, and a real recording of the app doing the thing is the usual cure. Then sample each rendered MP4 (an ffmpeg contact sheet at 2 frames per second) and look at it, and run `seamcheck.py` on a loop. Update the video's README and `video.json` (`status`, `open_items`).

The video is done when every format is rendered, `verify` has no `FAIL`, and the motion lines have been read. A failed render, a timeout or a missing font is an ordinary obstacle: fix it and carry on.

### 10. Reply

Give the output paths with their platform, size and length, the `verify` result per file, any line refused and why, every pixel edit and designed scene, and what the user must still confirm (music license, store disclosures, a rename that has not shipped). Say plainly that no tool watched the film play, and ask them to press play on each file before publishing. Offer one next step: a second cut with a different hook, or another platform. Commit or push only when the user asks; music never goes into git.
