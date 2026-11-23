# Platforms

Researched 2026-11-22. The numbers the tools enforce live in `scripts/platforms.json`; this file explains them. List them any time with `python studio.py platforms`.

How much to trust a row:

- **official**: read from the platform's own help pages. Limits here are `FAIL` in `check_specs.py`.
- **third-party**: agency and tool guides, which disagree with each other on pixels and seconds. Limits here only `WARN`. Before a paid campaign, open the platform's ad specs page and its in-app preview, then update the row and the date.
- **house**: this skill's own working rule.

Do not quote a third-party number to the user as a platform rule. Say "commonly recommended".

## Pick formats from the request

One render per format; platforms that share a size share the render. Ask only when the request names no destination.

| The user says | Platform ids | Formats rendered |
|---|---|---|
| TikTok, Reels, Shorts, "vertical", "for socials" | `tiktok,reels,shorts` | vertical 1080x1920 |
| Instagram | `reels` (add `feed` for a feed post, `stories` for Stories) | vertical, feed 1080x1350 |
| Facebook, Meta ads | `reels,feed` | vertical, feed |
| X or Twitter, LinkedIn | `x` or `linkedin` (add `square` for a feed-first cut) | landscape 1920x1080, square 1080x1080 |
| YouTube video, pre-roll | `youtube` | landscape |
| Product Hunt, launch day | `producthunt` plus the socials they post on | landscape |
| Landing page, hero, website loop | `web-loop` | landscape, no audio, seamless |
| Play Store, Google Play | `play-video,play-feature-graphic` | landscape, 1024x500 still |
| App Store, iOS listing | `appstore-iphone` (add `appstore-ipad`, `appstore-mac` when the app ships there) | 886x1920, 1200x1600, 1920x1080 |
| "everywhere" | `tiktok,reels,shorts,feed,youtube` plus the stores the app is in | vertical, feed, landscape, store sizes |

A Google Play video and a YouTube ad are both 1920x1080 but not the same film: Play forbids a call to action and ranking words, an ad wants one. When both are asked for, make two videos (`studio.py new ... --from <first>`), not one file for both.

## The table

| id | Size | Length | Confidence | What matters |
|---|---|---|---|---|
| `tiktok` | 1080x1920 | best 9 to 30 s | third-party | Frame 0 is the thumbnail. Value inside 3 s. Up to 500 MB. |
| `reels` | 1080x1920 | best 7 to 30 s | third-party | The feed preview crops to 4:5: keep the hook readable in the centre 1080x1350. |
| `shorts` | 1080x1920 | 180 s max, best 15 to 35 s | official | Over 3 minutes it stops being a Short. |
| `stories` | 1080x1920 | best 5 to 15 s | third-party | One idea per 15 s segment. |
| `feed` | 1080x1350 | best 6 to 30 s | third-party | Meta prefers 4:5 in feed. Same shape as its 1440x1800 master. |
| `square` | 1080x1080 | best 6 to 30 s | third-party | The safe shape when one file must serve several feeds. |
| `x` | 1920x1080 | best 6 to 45 s, many accounts capped near 140 s | third-party | Autoplays muted in the timeline. |
| `linkedin` | 1920x1080 | best 15 to 45 s | third-party | Muted autoplay; business claims need a source. |
| `youtube` | 1920x1080 | best 15 to 60 s | third-party | A skippable ad can be skipped at 5 s: promise first. |
| `producthunt` | 1920x1080 | best 20 to 60 s | third-party | The gallery takes a video link, not a file. Confirm accepted hosts on the launch form. |
| `web-loop` | 1920x1080 | best 4 to 12 s | house | Seamless, no audio, muted with `playsinline` and a poster frame. |
| `play-video` | 1920x1080 | first 30 s autoplay | official | See [store-rules.md](store-rules.md). No call to action, no ranking words. |
| `play-feature-graphic` | 1024x500 still | | official | See [store-rules.md](store-rules.md). |
| `appstore-iphone` | 886x1920 | 15 to 30 s | official | See [store-rules.md](store-rules.md). 30 fps, no device frame, captured footage only. |
| `appstore-ipad` | 1200x1600 | 15 to 30 s | official | Same rules. |
| `appstore-mac` | 1920x1080 | 15 to 30 s | official | Same rules, landscape only. |

All video is H.264 MP4 at 30 fps unless a row says otherwise.

## Safe areas

Each platform draws its own interface over the frame. The scenes receive the safe margins as variables (`safeTop`, `safeBottom`, `safeLeft`, `safeRight`) and lay themselves out inside them.

| Format | Top | Bottom | Left | Right | Source |
|---|---|---|---|---|---|
| vertical 1080x1920 | 288 | 672 | 120 | 192 | The area TikTok, Reels and Shorts all leave clear, the same one `hyperframes check` enforces as `outside_safe_zone`. |
| feed, square | 54 to 68 | 54 to 68 | 54 | 54 | Title-safe margin (house). |
| landscape | 54 | 54 | 96 | 96 | Title-safe margin (house). |
| App Store sizes | 80 to 96 | 80 to 96 | 44 to 60 | 44 to 60 | Clear of the listing's rounded corners (house). |
| feature graphic | 60 | 60 | 60 | 60 | Play shows cutoff zones without pixel sizes; 60 px is a working margin. |

What the vertical numbers mean in practice:

- Every word, and the part of the product the headline is about, sits between y 288 and y 1248 and between x 120 and x 888.
- Outside that band only texture or decoration: the device body may run off the bottom, the ground fills the frame. The template does exactly this, and each punch-in parks its point of interest inside the band.
- A video made for one platform may use that platform's larger area: `studio.py check` passes `--safe-zone tiktok`, `reels` or `shorts` on its own when the vertical format has a single platform.
- Third-party guides give other boxes (900x1400 centred, y 220 to 1440, a 96 px right margin). They do not agree. The band above is the strictest of them, so it is safe everywhere.

## Adding a platform

Add a row to `platforms.json` (`format`, `mode` of `social`, `play`, `appstore` or `loop`, `best_s`, `confidence`, `notes`), give it a line in the table above with the page you read, and, if it needs a new size, a format and a safe area. Then `studio.py init <studio> --update-tools` so the studio's copy picks it up.
