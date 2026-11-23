# Ad craft

What makes a short app ad work, and what makes it look generated. Sources are vendor and agency write-ups unless marked; treat their percentages as direction, not law, and never quote one to the user as a platform fact.

## Start from the viewer, not the feature list

Before any beat, write three lines in the video's README:

1. **What they want.** In their words, from the store keywords, the landing page, or the user.
2. **What they doubt.** The reason they have not installed something like this already.
3. **The one promise.** The single thing this film proves on a real screen.

The film answers the doubt by showing, not claiming. A companion app that says "it remembers you" proves nothing; the memory screen, editable, on a real phone, does.

## The first three seconds

- Frame 0 is the thumbnail and the hook. Real UI already on screen, or one bold line. Never black, never a logo, never a slow fade.
- The promise is readable inside 3 s. TikTok's own guidance, as agencies relay it: value in the first 3 s, hook inside the first 6. A viewer who learns what the app does at second 8 has already left.
- A hook that buys attention but not relevance fails: the opening must be about this app's promise, not a generic pattern interrupt.

Hooks that fit a code-built app ad:

| Hook | Opening frame | Good for |
|---|---|---|
| Result first | The finished thing on the real screen | Tools with a visible output |
| The doubt, answered | The line they are thinking, then the screen that answers it | Crowded categories |
| Mid-action | The app already doing the thing | Fast, tactile apps |
| Before and after | The old way for one beat, then the app | Replacing a chore |
| The question | A real prompt or search typed in, then the answer | AI and search products |
| One number | A sourced number on a designed card, then the proof | Only with a source in the ledger |

## Structures

Pick one and fill the beat table. Lengths are for a 15 to 30 s social cut.

| Structure | Beats |
|---|---|
| **Demo** (default) | Hook on the best screen, 3 benefits each shown working, payoff, end card |
| **Problem to solution** | The pain in one beat (a designed scene is fine), the app solving it, 2 benefits, end card |
| **One feature, deep** | One flow start to finish with punch-ins, the result, end card. Best for a feature launch |
| **Listicle** | "3 things it does": numbered beats, one screen each, end card |
| **Loop** | No end card. The last beat flows into the first. Landing pages and hero sections |
| **Store preview** | Captured footage in the order a new user meets it. Small captions. No hook tricks |

Something happens on every beat: a tap, a screen change, a punch-in, a headline swap, a value updating. A beat with nothing moving reads as a stall. A camera move over a frozen screenshot is not the product doing something; let a result populate or a panel open.

## Sound off, by default

Feeds autoplay muted and Google Play's preview autoplays muted. The headlines alone must tell the story.

- One headline per beat, 5 words or fewer, in the app's own vocabulary.
- One accent word at most.
- A reading line holds about 0.5 s plus 0.3 s per word; the last line holds 2 s or more.
- No reading size under 28 px at 1080p. Cut words, never shrink.
- Music supports the cut; it never carries meaning the picture lacks.

## The call to action

| Destination | End card |
|---|---|
| Social ad | App icon, name, the promise, one plain action ("Get it on Google Play" as text, or the URL). Official store badges only when the user supplies the artwork |
| Google Play video | No call to action at all. Icon, name, promise. `studio.py` empties `cta` for Play formats |
| App Store preview | The app's own last screen, or a quiet end frame. Disclose purchases or logins the footage showed |
| Landing page loop | None. The page is the call to action |

The mark lands in the last 5 to 10 percent of the film and is performed (the icon arrives, the wordmark wipes in), then everything holds still.

## Designed scenes

This skill allows scenes that are not captures: kinetic type, a brand graphic, a number card, an abstract opener. They widen what a social ad can do. They also carry the risk that a viewer takes a drawing for the product. So:

- A designed scene never imitates app UI. No invented dashboards, buttons, chat bubbles, notifications, charts with made-up data, or anything a user would look for in the app and not find. If it looks like a screen, it must be a capture.
- Every word in it is in `claims.json` like any other line. A number needs a source.
- Each designed scene is listed in `video.json` `designed_scenes` and in the README's "Designed scenes" table with why it is not a capture.
- Product truth still leads: on a social ad the real app is on screen within the first 3 s and for most of the film. Google Play wants at least 80% real app and core features inside 10 s. App Store previews take no designed scenes beyond small captions and an end frame.
- Build them from the brand's own colours and fonts and from HyperFrames' registry (`npx hyperframes catalog`), not from stock looks.

## Variants to test

The common finding across ad guides: test hooks, not whole ads. Keep the body, swap the first 3 s.

- Offer a second cut with a different hook as the natural next step after delivery: `studio.py new <slug-b> --from <slug>` and change beat 1 only.
- Change one thing per variant (hook line, hook screen, or first shot) so a result can be read.
- Hook rate is counted differently per platform (3 s plays on Meta, 2 s on TikTok), so compare variants inside one platform only.

## What makes it look generated

Refuse these by default; they are the tells of a template:

- Spinning 3D phones, floating device stacks, product UI tilted in 3D.
- Particles, sparkles, confetti, light leaks, lens flares, glows.
- Every element fading and sliding up the same way; breathing or pulsing loops standing in for motion.
- A title over a dimmed screenshot; a feature list as three cards; the logo docked in a corner.
- Fake hands, fingers, or people holding the device.
- Typing into a prompt box as the opener when the product is not a prompt box.
- Invented stats, reviews, star ratings, rankings, download counts, prices, or awards. These are not style problems; they are false claims.
