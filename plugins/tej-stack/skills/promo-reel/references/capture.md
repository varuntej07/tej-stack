# Capturing real screens

Every product screen in the film is a capture of the running app. Raw files go into the video's `capture/` folder with names that say what they show (`02-chat-reply.mp4`) and are never edited by hand. `TOOLS` below is the studio's `tools/` folder.

## Before any capture

- **Film the build being promoted.** Note its version in `video.json` `app.version`. A store may not have rolled the new build out to the device yet.
- **Demo account only.** No real names, messages, contacts, photos, notifications, or a personal wallpaper. Do Not Disturb on.
- **Believable content.** Seed the demo account with data a real user would have. Example values the user typed may be changed later (see [pixel-edits.md](pixel-edits.md)); features may not.
- Delete any capture that shows personal data before anything is committed.

## Android (adb)

```bash
python TOOLS/capture.py devices
python TOOLS/capture.py android-shot capture/01-home.png
python TOOLS/capture.py android-record capture/02-flow.mp4 --seconds 20
adb shell input tap 540 1200                      # coordinates in physical pixels (adb shell wm size)
adb shell input text "What%sshould%sI%sfocus%son?"   # %s is a space
adb shell cmd notification set_dnd priority       # Do Not Disturb on (set_dnd off afterwards)
```

Clean status bar: `adb shell settings put global sysui_demo_allowed 1`, then the `com.android.systemui.demo` broadcasts (clock, full battery, no notifications).

Seen in practice:

- `offline` in `adb devices` that survives `adb reconnect offline`: toggle Wireless debugging off and on, then `adb connect` to the newly advertised port (`adb mdns services`). If only `_adb-tls-pairing` shows, run `adb pair <ip>:<port>` first.
- Pulling a recording before `screenrecord` has finished gives a file with no moov atom. `capture.py android-record` waits for you; with raw adb, wait for the time limit.
- `uiautomator dump` fails with "could not get idle state" while something animates. Navigate by screenshot coordinates instead.
- The keyboard moves buttons: take a new screenshot after typing before tapping Send.
- In Git Bash on Windows set `MSYS_NO_PATHCONV=1`, or `/sdcard/...` is rewritten to a Windows path.

## iOS

```bash
python TOOLS/capture.py ios-shot capture/01-home.png              # booted simulator, macOS with Xcode
python TOOLS/capture.py ios-record capture/02-flow.mov --seconds 20
```

Physical iPhone: QuickTime Player, File, New Movie Recording, pick the iPhone. For an App Store preview prefer the real device: Apple's wording is "footage captured on device".

## Web apps

```bash
python TOOLS/capture.py web-shot http://localhost:3000/dashboard capture/01-dashboard.png --w 1440 --h 900 --scale 2
python TOOLS/capture.py web-shot http://localhost:3000 capture/01-mobile.png --w 390 --h 844 --scale 3 --mobile
```

For motion, record the browser window with the OS recorder, or drive the page with Playwright's `record_video_dir`. `npx hyperframes capture <url> --json` turns a public page into editable components when the page itself is the subject. A desktop site never goes inside a phone frame: use the landscape layout with the screen full width, or a plain browser window drawn around it.

## Desktop apps

Record the app window only, at 100% display scale or an exact multiple, with the OS tool:

| OS | Tool |
|---|---|
| Windows | Xbox Game Bar (Win+Alt+R), or `ffmpeg -f gdigrab -framerate 30 -i title="Window title" capture/01.mp4` |
| macOS | Cmd+Shift+5, or QuickTime screen recording |
| Linux | OBS, or `ffmpeg -f x11grab` |

Hide the taskbar or dock, other windows, and the real user name.

## From capture to screen

```bash
python TOOLS/capture.py sheet capture/02-flow.mp4 sheet.jpg                    # timestamped contact sheet: find the moment
python TOOLS/capture.py trim capture/02-flow.mp4 assets/screens/02-flow.mp4 --ss 3.2 --t 4
```

- Phone recordings are variable frame rate and start with dead time. `trim` cuts to the moment and resamples to 30 fps H.264, which is what scenes need. Cutting waiting time is a re-time: log it under "Pixel edits".
- Stills go to `assets/screens/` unchanged unless a logged edit is needed.
- When more than one or two files need work, write `recipes/prepare.py` so `studio.py prepare <slug>` rebuilds `assets/screens/` from `capture/` and every change is reviewable and repeatable.
- Set `SCREEN.h` in `compositions/product.html` to `420 * captureHeight / captureWidth` so a capture is never stretched.

## When a screen cannot be captured

Ask the user for it, naming the screen and the beat it is for. Until it arrives the beat keeps its labelled placeholder, and the reply says so. Never rebuild a screen from memory to fill the gap.
