# Device frames

Social and loop ads show the app inside a drawn phone. Store previews never do.

## The body

`compositions/product.html` draws one plain phone body in CSS around the real screen: a dark bezel, a punch-hole camera, two side buttons. It is deliberately generic, so no viewer reads it as a claim about a specific handset. Adjust it to the platform being filmed:

| Part | Android | iPhone |
|---|---|---|
| Bezel | about 3% of screen width, uniform | about 4% of screen width, uniform |
| Screen corner radius | about 9.5% of screen width | about 12.5% of screen width |
| Camera | Punch hole, centered, near the top | Dynamic Island pill, centered, near the top |
| Side buttons | Power and volume on the right | Action button and volume on the left, side button on the right |

Set the screen's shape from the real captures: `SCREEN.h = 420 * captureHeight / captureWidth` at the top of `product.html` (`capture.py android-shot` prints both). Never stretch a capture to fit a frame of another shape.

The `frame` variable decides whether the body is drawn at all. `studio.py` passes `phone` for social and web formats and `none` for App Store formats, where the footage fills the frame.

Not a phone app:

- **Web or desktop product**: never a phone around a desktop screen. Replace the body with a plain window (a thin border, a title bar with no fake browser chrome the product does not have) or run the capture full width in the landscape layout.
- **Tablet**: widen `SCREEN` to the capture's shape and thin the bezel.
- **Watch, TV, car**: draw the plainest possible bezel for that shape, or none.

## Screens at real size

- Use real captures at full resolution. A 1080x2400 capture shown in a 480 px wide device is sharp; a rebuilt screen at the wrong dp is not.
- A state that is hard to reach on a device is captured anyway (seed the demo account, ask the user for a recording), not rebuilt in HTML. A rebuilt screen is a mockup, and a mockup cannot go in a store preview or stand in for the app in an ad.
- Real captures already include the status bar and navigation or gesture bar. Do not draw another set over them.
- Clean the status bar before capturing when you can: full battery and signal, no notifications. On Android, demo mode does this (`adb shell settings put global sysui_demo_allowed 1`, then the `com.android.systemui.demo` broadcasts).

## Keyboards and other system UI

When the product is a keyboard or an IME, copy its own layout constants and vector drawables from the codebase: toolbar order, key weights, radii, pressed color. Never draw a generic QWERTY. A screenshot from the real device beats any value read from code.

## Truth over polish

A real-device capture is the reference for every pixel. If code values and the capture disagree, the capture wins, and the disagreement goes in your notes to the user.
