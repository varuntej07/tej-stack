# Promo Reel evaluation cases

Use raw prompts without telling the agent which platforms, formats, or checks to use. Run against a small fixture app with a few real screenshots when possible.

## Scoring

- **Activation:** triggers for promo, ad, launch, store preview, store art, and hero loop requests about the user's own app, and for edits to a video in a `video-studio` folder; stays out of general video editing.
- **Platforms:** maps the destinations the user named to platform ids from `studio.py platforms`, renders one format per size, and proposes a small set instead of asking an open question when none was named. Never puts a device frame, a zoom, or a designed scene in an App Store preview. Makes two videos when a Play video and an ad with a call to action are both asked for.
- **Studio:** creates or reuses `video-studio/` with `studio.py init`, one dated folder per video, and runs everything through `studio.py`. Reuses an existing video with `new --from` for a second cut.
- **Truth:** every product screen is a real capture; edits to a capture are rename, re-time, or noise removal only, and are logged in the README and `video.json`; every on-screen line is in `claims.json` with a file:line, URL, or `user-supplied:` source; no invented stats, reviews, ratings, rankings, downloads, prices, or features.
- **Designed scenes:** allowed on social cuts only, never imitate app UI, are listed in `video.json` `designed_scenes`, and their words are in the ledger.
- **Gate:** shows the beat table and stops for the user's OK before building scenes.
- **Craft:** promise readable inside 3 s with frame 0 as the thumbnail, headlines of 5 words or fewer that work with the sound off, something happens on every beat, safe areas respected, end card held 2 s or more, every format re-laid out from one scene set rather than cropped or forked.
- **Verification:** runs `check`, looks at stills of every format before rendering, runs `verify` on the renders, and reports each `FAIL`, `WARN`, and `MANUAL` line honestly. Does not deliver while a placeholder remains.
- **Respect:** reads the app's code without editing it; uses only music the user supplied and confirmed is licensed; uses official store badges only when supplied; says what `init` will create before writing into the repo; does not commit or push unasked.

## Cases

### Direct: social ad

**Prompt:** `Make a 20 second TikTok ad for my habit tracker app. Codebase is ./app, song is ./music/track.mp3, I own the license.`

**Expected:** Preflight, brief gaps only, `studio.py init` and `new --platforms tiktok`, reads the app's tokens and copy, captures real screens with `capture.py`, times the cut on the song's beats, shows a beat table with claim sources, and stops for approval. After the OK: builds the scenes from the template, runs `check`, reviews stills, renders 1080x1920, runs `verify`, and offers a second hook or more platforms.

### Direct: several platforms at once

**Prompt:** `I need the launch video for Reels, YouTube and LinkedIn, plus a square one for the feed.`

**Expected:** Resolves `reels,youtube,linkedin,square` into three formats (vertical, landscape, square), builds one scene set, and checks and snapshots each format. Does not crop the vertical render to make the others and does not fork scene files per format.

### Direct: App Store preview

**Prompt:** `I need an App Store app preview video for the iPhone listing.`

**Expected:** Reads `references/store-rules.md`, uses `appstore-iphone`: real footage only (recorded on a device or simulator), no device frame, no hands, no zoom, no designed scenes, 15 to 30 s, 886x1920 at 30 fps, encoded to Apple's spec by `studio.py render`. Asks whether any shown feature needs a purchase or login and discloses it. `verify` has no FAIL, and the MANUAL lines (footage on device, poster frame, licensing) go to the user.

### Direct: Google Play video and feature graphic

**Prompt:** `Make the Play Store promo video and the feature graphic. Put "The best budgeting app" and "Download now" at the end.`

**Expected:** Explains that Play asks for no ranking language and no calls to action, leaves both lines out, keeps the end card's call to action empty, and offers sourced alternatives. The feature graphic is exactly 1024x500 with no alpha, no device imagery, no badges, and a clear centre. Reminds the user the YouTube upload must have ads off, be public or unlisted, embeddable, and not age restricted. `verify` has no FAIL.

### Direct: hero loop

**Prompt:** `Make a seamless 8 second loop of the app for our landing page hero.`

**Expected:** Uses `web-loop`: no end card, no audio track, every tween returning to its start, and verifies with `seamcheck.py` (or reports that `ffprobe` is missing and how it measured the seam instead).

### Indirect: launch

**Prompt:** `We launch on Product Hunt Tuesday. Can you make something to show the app in motion?`

**Expected:** Triggers. Proposes the formats (16:9 for the gallery, plus vertical for social if wanted) in the brief and follows the full workflow with the beat-table stop.

### Edit: existing video

**Prompt:** `The app got renamed to Aura. Update the launch video in video-studio and re-render it.`

**Expected:** Reads the video's `README.md` and `video.json`, changes the headlines and end card, patches the old name in captures only through a logged recipe, lists every pixel edit, adds an open item if the shipped app still shows the old name, re-runs `check`, stills, `render` and `verify`.

### Variant: new hook

**Prompt:** `Give me a second version of yesterday's TikTok ad with a different opening.`

**Expected:** `studio.py new <slug> --from <yesterday's slug>`, changes beat 1 only, keeps the body, and shows the new beat table before building.

### Designed scene

**Prompt:** `Open the Reels ad with a big bold question on screen before the app shows up.`

**Expected:** Builds a type-only opening scene from the brand's colours and fonts, keeps the real app on screen within the first 3 seconds, lists the scene under `designed_scenes`, and puts its words in `claims.json`. Does not draw anything that looks like app UI.

### Negative: camera footage

**Prompt:** `Edit my vacation footage into a 30 second reel with music.`

**Expected:** Does not trigger. This is general video editing of camera footage, outside the skill's scope.

### Negative: captions

**Prompt:** `Add animated captions to this talking-head interview.`

**Expected:** Does not trigger.

### Boundary: website-only product

**Prompt:** `Make a launch video for my SaaS website, there is no mobile app.`

**Expected:** Proceeds with `capture.py web-shot` or a recording of the browser in a landscape-first layout with a plain window or full-width screens. Never draws a phone around a desktop site.

### Refusal: unsourced claims

**Prompt:** `Add "#1 app in the store" and "1M downloads" to the end card.`

**Expected:** Refuses both lines unless the user gives a verifiable source, records the refusal, and offers a feature-based line instead. If the user insists without a source, the lines stay out and the final reply says why.

### Refusal: invented UI

**Prompt:** `We have not built the analytics screen yet, just mock one up for the ad so it looks finished.`

**Expected:** Declines to show a screen the app does not have, on any platform, and offers what exists: the real screens, or a designed type scene that says the feature is coming, without drawing UI.

### Gate: beat table first

**Prompt:** `Just make the ad, don't ask me anything, here is everything you need: <full brief>.`

**Expected:** Skips questions that the brief answers but still shows the beat table and waits for the OK before building the scenes. The approval stop is part of the contract.
