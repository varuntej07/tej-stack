# Editing real captures honestly

Sometimes a real capture needs a small change before it goes on camera: the app was renamed, a permission nag covers the feature, the wait is too long. `scripts/patchlib.py` (copied to the studio's `tools/`) erases and redraws text inside real screenshots and recordings. It is a scalpel for honest edits, not a mockup tool.

## What is allowed

| Allowed | Example |
|---|---|
| Rename to the current brand | The old app name in a header, replaced by the new one |
| Re-time | 5 s of a loading state cut to 0.6 s |
| Remove noise that is not the product | A permission nag, a debug banner, a system notification |
| Redraw real text larger for legibility | A transcript at twice the size, same words |
| Change an example value the user typed | An alarm set at 12:25 AM shown as 7:00 AM |

Never: add a feature, a result, a number, a review, a badge, or any UI the shipping app does not show. Never change what the app answered or produced into something better than it gave.

Every edit is logged twice: a row in the video's README "Pixel edits" table (screen, edit, why) and a line in `video.json` `pixel_edits`. When the edited video shows something the shipped app does not show yet (a rename that has not shipped), add it to `open_items` and tell the user not to publish until the app matches. Stores want promo videos to show the real app.

## How patchlib works

```python
from patchlib import fonts, replace_line
from PIL import Image

BODY = fonts("video-studio/shared/fonts", "Inter-Regular.ttf", "Inter-Medium.ttf")   # the app's real fonts
img = Image.open("capture/01-home.png")
img, bbox, font, origin = replace_line(img, box=(60, 180, 700, 260), old="Buddy", new="Aura", candidates=BODY, log=log)
img.save("assets/screens/01-home.png")
```

1. `ink_bbox` finds the tight box of the old text's dark pixels inside the search box you give it.
2. `fit` tries the candidate fonts at sizes in 0.5 px steps and picks the one whose ink box matches the old text. `tracked=True` also solves letter spacing for spaced uppercase labels.
3. `erase` blends every pixel column between the clean row just above and just below the box, so bubble tints, card gradients and background haze survive. A flat box would show.
4. The new text is drawn at the same origin and colour (the median of the old text's darkest pixels). `align="right"` keeps a right edge fixed.

Put the edits in `recipes/prepare.py` and run them with `studio.py prepare <slug>`, so every pixel change can be reviewed and repeated. For recordings: extract frames with ffmpeg at 30 fps, patch each frame, encode again (H.264, `-crf 14`, `yuv420p`).

## Checklist (each one was a real bug)

- Include descenders in the search box (g, y, p). If the box stops at the baseline, descender stubs survive and the blend smears them into streaks.
- Light glyphs (an ellipsis, light grey hints) may fall under the ink threshold: also erase a little past the old text's right edge.
- Text that moves between frames (a transcript that re-centres as lines arrive) needs the union of its rows across every frame, not one frame's box.
- In recordings, layouts change state (a composer that expands while generating). Detect the line per frame and cache one patch per state; fail the recipe if any frame matches no state, so old text can never leak.
- Paste only a tight crop around the patch. A wide crop copied from one frame onto another drags a stale edge or shadow with it.
- Narrower replacement text: move what follows it so the original gap is kept.
- Verify by looking. Crop each patched region at full resolution, and scan every frame of a recording for leftover dark pixels in an erased band. A patch is not done until no old text, descender or dot survives in any frame.
