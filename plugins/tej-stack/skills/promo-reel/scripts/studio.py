"""Promo Reel studio: one command line for every promo video of an app, rendered with HyperFrames.

A studio is a folder in the app's repo (default ./video-studio). Each video lives in
videos/<YYYY-MM-DD-slug>/ and is described by its video.json. One set of scene files serves every
format: this script fills root.html per format into a throwaway HyperFrames project under .build/
and runs the pinned HyperFrames CLI against it.

  python studio.py init [DIR] --app "App name"            create the studio (copies these tools into DIR/tools)
  python studio.py platforms                               list platform ids, sizes and limits
  python studio.py new <slug> --platforms tiktok,reels,play-video [--from <slug>] [--title "..."]
  python studio.py prepare  <slug>                         run recipes/prepare.py (capture/ -> assets/screens/)
  python studio.py check    <slug> [--format F]            lint, layout, safe zones, contrast, craft
  python studio.py snapshot <slug> [--format F] [--at 0,2.5,6]   stills (no --at: the review set)
  python studio.py preview  <slug> --format F
  python studio.py render   <slug> [--format F] [--silent]
  python studio.py verify   <slug>                         delivery gate: specs, claims, placeholders, license, frozen stretches
  python studio.py catalog                                 regenerate CATALOG.md

After `init`, run the studio's own copy: python <studio>/tools/studio.py ...
F is a format in the video's video.json (vertical, feed, square, landscape, appstore-iphone, ...) or "all".
Needs Python 3.9+, Node.js 22+ (npx), ffmpeg and ffprobe on PATH. Stills also need Pillow.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLE = json.loads((HERE / "platforms.json").read_text(encoding="utf-8"))
TEMPLATE = HERE / "video-template" if (HERE / "video-template").exists() else HERE.parent / "assets" / "video-template"
TOOL_FILES = ("studio.py", "platforms.json", "check_specs.py", "capture.py", "patchlib.py", "seamcheck.py", "motioncheck.py", "requirements.txt")
HYPERFRAMES_VERSION = "0.9.83"
SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)*$")
REQUIRED_KEYS = ("slug", "title", "status", "app", "platforms", "formats", "duration_s", "music", "deliverables")
STUDIO: Path = Path()
CONFIG: dict = {}


def die(msg: str) -> None:
    sys.exit(f"studio: {msg}")


def say(msg: str) -> None:
    print(f"studio: {msg}", flush=True)


# ------------------------------------------------------------------------------- studio lookup
def find_studio(explicit: str | None) -> Path:
    if explicit:
        p = Path(explicit).resolve()
        if not (p / "studio.json").exists():
            die(f"{p} has no studio.json. Create one with: python {Path(__file__).name} init {explicit} --app \"App name\"")
        return p
    if (HERE.parent / "studio.json").exists():          # running the studio's own tools/studio.py
        return HERE.parent
    for base in [Path.cwd(), *Path.cwd().parents]:
        for cand in (base, base / "video-studio"):
            f = cand / "studio.json"
            if f.exists() and "promo_reel" in f.read_text(encoding="utf-8"):
                return cand
    die("no studio found from here. Create one with: python studio.py init video-studio --app \"App name\", "
        "or pass --studio <dir>")
    return Path()


def use_studio(explicit: str | None) -> None:
    global STUDIO, CONFIG
    STUDIO = find_studio(explicit)
    CONFIG = json.loads((STUDIO / "studio.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------- platforms
def resolve_platforms(spec: str) -> list[str]:
    out = []
    for raw in [s.strip().lower() for s in spec.split(",") if s.strip()]:
        pid = TABLE["aliases"].get(raw, raw)
        if pid not in TABLE["platforms"]:
            die(f"unknown platform '{raw}'. Known: {', '.join(sorted(TABLE['platforms']))} "
                f"(aliases: {', '.join(sorted(TABLE['aliases']))})")
        if pid not in out:
            out.append(pid)
    if not out:
        die("give at least one platform, e.g. --platforms tiktok,reels")
    return out


def formats_for(platforms: list[str]) -> dict:
    """Group the chosen platforms by render format. Platforms that share a size share one render."""
    formats: dict = {}
    for pid in platforms:
        plat = TABLE["platforms"][pid]
        name = plat["format"]
        base = TABLE["formats"][name]
        fmt = formats.setdefault(name, {
            "size": base["size"], "layout": base["layout"], "safe": TABLE["safe_areas"][name],
            "frame": base.get("frame", "phone"), "platforms": [],
        })
        fmt["platforms"].append(pid)
        if base.get("kind") == "still":
            fmt.update(kind="still", root=f"stills/{name}.html", output=f"{name}-{base['size'][0]}x{base['size'][1]}")
            fmt.pop("frame", None)
        else:
            fmt["output"] = f"{name}-{base['size'][0]}x{base['size'][1]}.mp4"
            if base.get("fps"):
                fmt["fps"] = base["fps"]
            if base.get("encode"):
                fmt["encode"] = base["encode"]
            if plat.get("audio") == "none":
                fmt["audio"] = "none"
            if plat["mode"] == "play":
                fmt["cta"] = ""       # Google Play asks for no call to action
    return formats


def cmd_platforms(_a):
    print(f"Platform table researched {TABLE['researched']}. 'third-party' limits only warn; re-check before a paid campaign.\n")
    print(f"{'id':22} {'format':16} {'size':10} {'best length':12} {'hard length':12} source")
    for pid, p in TABLE["platforms"].items():
        w, h = TABLE["formats"][p["format"]]["size"]
        best = "{}-{} s".format(*p["best_s"]) if p.get("best_s") else "-"
        hard = "{}-{} s".format(*p["hard_s"]) if p.get("hard_s") else "-"
        print(f"{pid:22} {p['format']:16} {f'{w}x{h}':10} {best:12} {hard:12} {p['confidence']}   {p['label']}")
    print("\nAliases: " + ", ".join(f"{k}={v}" for k, v in sorted(TABLE["aliases"].items())))


# ------------------------------------------------------------------------------- video.json
def videos_dir() -> Path:
    return STUDIO / "videos"


def list_slugs() -> list[str]:
    v = videos_dir()
    return sorted(p.name for p in v.iterdir() if (p / "video.json").exists()) if v.exists() else []


def load_video(slug: str) -> tuple[Path, dict]:
    vdir = videos_dir() / slug
    meta_path = vdir / "video.json"
    if not meta_path.exists():
        die(f"no video at {vdir} (expected video.json). Existing: {', '.join(list_slugs()) or 'none'}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED_KEYS if k not in meta]
    if missing:
        die(f"{meta_path} is missing {missing}")
    if meta["slug"] != slug:
        die(f"{meta_path}: slug '{meta['slug']}' does not match its folder '{slug}'")
    for name, fmt in meta["formats"].items():
        if not (vdir / fmt.get("root", "root.html")).exists():
            die(f"format '{name}' needs {fmt.get('root', 'root.html')}, which does not exist in {vdir}")
    return vdir, meta


def save_video(vdir: Path, meta: dict) -> None:
    (vdir / "video.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def pick_formats(meta: dict, fmt: str | None) -> list[str]:
    names = list(meta["formats"])
    if fmt in (None, "all"):
        return names
    if fmt not in names:
        die(f"unknown format '{fmt}'. This video has: {', '.join(names)}")
    return [fmt]


def root_duration(vdir: Path, fmt: dict) -> float | None:
    html = (vdir / fmt.get("root", "root.html")).read_text(encoding="utf-8")
    m = re.search(r'data-composition-id="main"[^>]*?data-duration="([\d.]+)"', html, re.S)
    return float(m.group(1)) if m else None


# ------------------------------------------------------------------------------- build
def reset_dir(path: Path) -> None:
    """Empty a build folder. On Windows a just-finished Chrome can hold the folder for a moment,
    so retry, then fall back to clearing its contents in place."""
    for _ in range(6):
        try:
            if path.exists():
                shutil.rmtree(path)
            path.mkdir(parents=True)
            return
        except PermissionError:
            time.sleep(0.5)
    for child in path.iterdir():
        shutil.rmtree(child) if child.is_dir() else child.unlink()


def build(slug: str, name: str, silent: bool = False) -> Path:
    """Assemble .build/<slug>-<format>/: root.html with its tokens filled, plus scenes and assets."""
    vdir, meta = load_video(slug)
    fmt = meta["formats"][name]
    still = fmt.get("kind") == "still"
    out = STUDIO / ".build" / f"{slug}-{name}"
    reset_dir(out)

    w, h = fmt["size"]
    safe = fmt.get("safe", {"top": 0, "bottom": 0, "left": 0, "right": 0})
    variables = {
        "layout": fmt.get("layout", "landscape"), "frame": fmt.get("frame", "phone"), "w": w, "h": h,
        "safeTop": safe["top"], "safeBottom": safe["bottom"], "safeLeft": safe["left"], "safeRight": safe["right"],
        "cta": fmt["cta"] if "cta" in fmt else meta.get("cta", ""),
    }
    html = (vdir / fmt.get("root", "root.html")).read_text(encoding="utf-8")

    assets = out / "assets"
    if (vdir / "assets").exists():
        shutil.copytree(vdir / "assets", assets, ignore=shutil.ignore_patterns("music"))
    else:
        assets.mkdir()
    if (STUDIO / "shared" / "fonts").exists():
        shutil.copytree(STUDIO / "shared" / "fonts", assets / "fonts", dirs_exist_ok=True)
    if (STUDIO / "shared" / "brand").exists():
        for f in (STUDIO / "shared" / "brand").iterdir():
            if f.is_file() and f.name != ".gitkeep":
                shutil.copy2(f, assets / f.name)
    if (vdir / "compositions").exists() and not still:
        shutil.copytree(vdir / "compositions", out / "compositions")

    music_tag = ""
    music = meta.get("music") or {}
    if not still and fmt.get("audio") != "none" and music.get("file"):
        src = vdir / music["file"]
        if src.exists():
            dst = "music" + src.suffix.lower()
            shutil.copy2(src, assets / dst)
            dur = root_duration(vdir, fmt) or meta["duration_s"]
            music_tag = (f'<audio id="music" class="clip" src="assets/{dst}" data-start="0" data-duration="{dur:g}" '
                         f'data-media-start="{float(music.get("start_s", 0)):g}" data-track-index="9" '
                         f'data-volume="{float(music.get("volume", 0.8)):g}" data-fade-in="0.2" data-fade-out="1.5"></audio>')
        elif silent:
            say(f"building {name} WITHOUT music (--silent)")
        else:
            die(f"music file '{music['file']}' is missing. Music is never committed (license per track); "
                f"put the track at {src} or pass --silent.")

    tokens = {
        "{{WIDTH}}": str(w), "{{HEIGHT}}": str(h), "{{FPS}}": str(fmt.get("fps", meta.get("fps", CONFIG.get("fps", 30)))),
        "{{VARS}}": json.dumps(variables).replace("&", "&amp;").replace("'", "&#39;"), "{{MUSIC}}": music_tag,
    }
    for key, val in tokens.items():
        html = html.replace(key, val)
    left = re.findall(r"\{\{[A-Z_]+\}\}", html)
    if left:
        die(f"{fmt.get('root', 'root.html')} has unknown tokens {sorted(set(left))}; known: {', '.join(tokens)}")

    (out / "index.html").write_text(html, encoding="utf-8")
    (out / "hyperframes.json").write_text(json.dumps({
        "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
        "media": {"autoProxy": True},
    }, indent=2), encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({"id": f"{slug}-{name}", "name": f"{slug}-{name}"}), encoding="utf-8")
    (out / "package.json").write_text(json.dumps({"name": f"{slug}-{name}", "private": True, "type": "module"}),
                                      encoding="utf-8")
    return out


def hyperframes(project: Path, *args: str) -> int:
    npx = shutil.which("npx") or die("npx not found; install Node.js 22 or newer")
    version = CONFIG.get("hyperframes_version", HYPERFRAMES_VERSION)
    cmd = [npx, "--yes", f"hyperframes@{version}", *args]
    say("$ " + " ".join(cmd[1:]) + f"   (in {project})")
    return subprocess.call(cmd, cwd=project)


def ffmpeg(*args: str) -> None:
    exe = shutil.which("ffmpeg") or die("ffmpeg is not on PATH (winget install Gyan.FFmpeg, brew install ffmpeg, apt install ffmpeg)")
    r = subprocess.run([exe, "-y", "-v", "error", *args])
    if r.returncode:
        die(f"ffmpeg failed ({r.returncode}): {' '.join(args)}")


def has_audio(path: Path) -> bool:
    exe = shutil.which("ffprobe")
    if not exe:
        return False
    r = subprocess.run([exe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def finish(master: Path, out: Path, fmt: dict) -> None:
    """Encode the HyperFrames master for its destination."""
    audio = has_audio(master)
    if fmt.get("encode") == "appstore":
        # Apple app preview: H.264 High 4.0, 30 fps max, about 11 Mbps, AAC 256k stereo; a silent
        # stereo track when the film has no sound (Apple lists a stereo audio track).
        ins = ["-i", str(master)] + ([] if audio else ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"])
        ffmpeg(*ins, "-map", "0:v:0", "-map", "0:a:0" if audio else "1:a:0", "-shortest",
               "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.0", "-pix_fmt", "yuv420p", "-r", str(min(int(fmt.get("fps", 30)), 30)),
               "-b:v", "11M", "-maxrate", "12M", "-bufsize", "24M", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
               "-movflags", "+faststart", str(out))
    elif fmt.get("audio") == "none":
        ffmpeg("-i", str(master), "-map", "0:v:0", "-an", "-c:v", "copy", "-movflags", "+faststart", str(out))
    else:
        ffmpeg("-i", str(master), "-c", "copy", "-movflags", "+faststart", str(out))


# ------------------------------------------------------------------------------- commands
STUDIO_README = """# {app} video studio

Code-built promo videos for {app}, rendered deterministically with
[HyperFrames](https://github.com/heygen-com/hyperframes) (HTML in, MP4 out). One set of scenes per
video renders every format it needs. Made with the `promo-reel` skill.

Every video and its deliverables: [`CATALOG.md`](CATALOG.md).

## Folder structure (fixed; `tools/studio.py` refuses a video that does not follow it)

```
{dir}/
  studio.json                  pinned HyperFrames version, fps, type floor
  CATALOG.md                   generated list of every video (studio.py catalog), never hand-edited
  tools/                       studio.py (the only entry point), capture.py, patchlib.py, check_specs.py, platforms.json
  shared/fonts/                the app's own font files (+ license texts), copied into every build
  shared/brand/                app-icon.png, logo files, copied into every build's assets/
  videos/
    YYYY-MM-DD-kebab-name/     one folder per video, dated by creation day
      video.json               REQUIRED. platforms, formats, length, music, deliverables, pixel edits
      README.md                REQUIRED. brief, beat table, pixel edits, decisions
      claims.json              every line on screen and where it comes from
      root.html                the one root for every format ({{{{TOKENS}}}} filled per format)
      compositions/            scene files shared by every format
      stills/                  store art (for example the Play feature graphic)
      capture/                 raw screenshots and recordings, exactly as captured
      recipes/prepare.py       turns capture/ into assets/screens/ (every pixel edit is logged)
      assets/screens/          prepared screens the scenes play
      assets/music/            licensed music, NEVER committed
      renders/                 final deliverables
  .build/                      generated HyperFrames projects (gitignored)
```

## Commands

```
python {dir}/tools/studio.py platforms
python {dir}/tools/studio.py new 2026-01-15-launch --platforms tiktok,reels,play-video --title "Launch"
python {dir}/tools/studio.py check    <slug>
python {dir}/tools/studio.py snapshot <slug> --format vertical --at 0,2.5,6
python {dir}/tools/studio.py preview  <slug> --format vertical
python {dir}/tools/studio.py render   <slug>            # add --silent when the music file is absent
python {dir}/tools/studio.py verify   <slug>
python {dir}/tools/studio.py catalog
```

Requirements: Node.js 22+, Python 3.9+, ffmpeg and ffprobe on PATH; `pip install -r {dir}/tools/requirements.txt`
for stills, pixel edits and web capture; `adb` (Android) or Xcode (iOS simulator) for device capture.

## Rules

- Real app only. Every product screen is a real capture. Edits may rename, re-time or remove UI the app really shows; they never draw a feature, number, review or claim the app does not have.
- Designed scenes (type, brand graphics) are allowed where the platform allows them, never dressed up as the app, and are listed in `video.json` `designed_scenes`.
- Every line on screen is in `claims.json` with its source.
- Music is never committed. `video.json` records its source and license status.
- No personal data in a capture: demo account, Do Not Disturb on.
"""

GITIGNORE = ".build/\nvideos/*/assets/music/\nvideos/*/.snapshots/\n__pycache__/\n*.pyc\n"
GITATTRIBUTES = ("videos/*/renders/** filter=lfs diff=lfs merge=lfs -text\n"
                 "videos/*/capture/** filter=lfs diff=lfs merge=lfs -text\n"
                 "videos/*/assets/screens/** filter=lfs diff=lfs merge=lfs -text\n"
                 "shared/fonts/*.ttf filter=lfs diff=lfs merge=lfs -text\n"
                 "shared/fonts/*.otf filter=lfs diff=lfs merge=lfs -text\n"
                 "shared/fonts/*.woff2 filter=lfs diff=lfs merge=lfs -text\n")


def copy_tools(dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for name in TOOL_FILES:
        if (HERE / name).exists() and (HERE / name).resolve() != (dst / name).resolve():
            shutil.copy2(HERE / name, dst / name)
    if TEMPLATE.resolve() != (dst / "video-template").resolve():
        shutil.copytree(TEMPLATE, dst / "video-template", dirs_exist_ok=True)


def cmd_init(a):
    root = Path(a.dir).resolve()
    cfg_path = root / "studio.json"
    if cfg_path.exists():
        if not a.update_tools:
            die(f"{root} is already a studio. Pass --update-tools to refresh its tools/ from this skill.")
        copy_tools(root / "tools")
        say(f"refreshed {root / 'tools'}")
        return
    if not a.app:
        die("--app \"App name\" is required for a new studio")
    for d in ("videos", "shared/fonts", "shared/brand"):
        (root / d).mkdir(parents=True, exist_ok=True)
    for d in ("shared/fonts", "shared/brand"):
        (root / d / ".gitkeep").touch()
    cfg_path.write_text(json.dumps({"promo_reel": 1, "app": {"name": a.app}, "hyperframes_version": HYPERFRAMES_VERSION,
                                    "fps": 30, "type_floor_px": 28}, indent=2) + "\n", encoding="utf-8")
    (root / "README.md").write_text(STUDIO_README.format(app=a.app, dir=root.name), encoding="utf-8")
    (root / ".gitignore").write_text(GITIGNORE, encoding="utf-8")
    if a.lfs:
        (root / ".gitattributes").write_text(GITATTRIBUTES, encoding="utf-8")
    copy_tools(root / "tools")
    global STUDIO, CONFIG
    STUDIO, CONFIG = root, json.loads(cfg_path.read_text(encoding="utf-8"))
    cmd_catalog(a)
    say(f"created {root}\n  next: put the app's fonts in shared/fonts and its icon at shared/brand/app-icon.png, then\n"
        f"  python {root.name}/tools/studio.py new {date.today().isoformat()}-<name> --platforms <ids>   (ids: studio.py platforms)")


def cmd_new(a):
    if not SLUG_RE.match(a.slug):
        die("slug must be YYYY-MM-DD-kebab-name, e.g. 2026-12-03-reels-memory")
    dst = videos_dir() / a.slug
    if dst.exists():
        die(f"{dst} already exists")
    platforms = resolve_platforms(a.platforms)
    formats = formats_for(platforms)
    if a.from_slug:
        src_dir, src_meta = load_video(a.from_slug)
        keep = ["root.html", "compositions", "recipes", "claims.json"]
        base = {k: src_meta[k] for k in ("app", "duration_s", "fps", "cta", "goal", "audience") if k in src_meta}
    else:
        src_dir, src_meta = TEMPLATE, {}
        keep = ["root.html", "compositions", "claims.json"]
        base = {"app": {"name": CONFIG.get("app", {}).get("name", ""), "version": "", "device": ""}, "duration_s": 12.5,
                "fps": CONFIG.get("fps", 30), "cta": "", "goal": "", "audience": ""}
    dst.mkdir(parents=True)
    for name in keep:
        p = src_dir / name
        if p.is_dir():
            shutil.copytree(p, dst / name)
        elif p.exists():
            shutil.copy2(p, dst / name)
    for d in ("capture", "recipes", "assets/screens", "assets/music", "renders"):
        (dst / d).mkdir(parents=True, exist_ok=True)
    for name, fmt in formats.items():               # store art: only the stills this video asked for
        if fmt.get("kind") != "still":
            continue
        src = next((c for c in (src_dir / fmt["root"], TEMPLATE / fmt["root"]) if c.exists()), None)
        if not src:
            shutil.rmtree(dst)
            die(f"format '{name}' needs {fmt['root']}; neither the source video nor the template has it.")
        (dst / fmt["root"]).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst / fmt["root"])
    meta = {"slug": a.slug, "title": a.title or a.slug, "status": "draft", "created": date.today().isoformat(), **base,
            "platforms": platforms, "formats": formats,
            "music": {"file": "", "source": "", "license": "UNVERIFIED: confirm the license allows ad use", "start_s": 0, "committed": False},
            "deliverables": {}, "pixel_edits": [], "designed_scenes": [], "open_items": []}
    save_video(dst, meta)
    rows = "\n".join(f"| {n} | {'x'.join(map(str, f['size']))} | {', '.join(f['platforms'])} |" for n, f in formats.items())
    (dst / "README.md").write_text(
        f"# {meta['title']}\n\nStatus: draft." + (f" Copied from `{a.from_slug}`." if a.from_slug else "") + "\n\n"
        "## Brief\n\nApp, goal, audience, what they want, what they doubt, the one promise, the call to action.\n\n"
        f"## Formats\n\n| Format | Size | Platforms |\n|---|---|---|\n{rows}\n\n"
        "## Beat table\n\n| Time (s) | Beat | Screen (capture file) | Action on screen | Headline (5 words max) | Claim source |\n|---|---|---|---|---|---|\n\n"
        "## Pixel edits\n\n| Screen | Edit | Why |\n|---|---|---|\n\n"
        "## Designed scenes\n\n| Time (s) | What is drawn | Why it is not a capture |\n|---|---|---|\n\n"
        "## Decisions\n\n## Open items\n", encoding="utf-8")
    say(f"created {dst}\n  formats: " + ", ".join(f"{n} {'x'.join(map(str, f['size']))}" for n, f in formats.items()) +
        "\n  next: write the brief and beat table in its README, capture into capture/, then check and snapshot")


def cmd_prepare(a):
    vdir, _ = load_video(a.slug)
    recipe = vdir / "recipes" / "prepare.py"
    if not recipe.exists():
        die(f"{recipe} not found. Write it to turn capture/ into assets/screens/ (see the skill's references/pixel-edits.md)")
    env = dict(os.environ, PROMO_STUDIO=str(STUDIO), PYTHONPATH=os.pathsep.join(filter(None, [str(STUDIO / "tools"), os.environ.get("PYTHONPATH", "")])))
    sys.exit(subprocess.call([sys.executable, str(recipe)], env=env))


def safe_zone_args(fmt: dict) -> list[str]:
    zones = [TABLE["platforms"][p].get("hf_safe_zone") for p in fmt.get("platforms", []) if p in TABLE["platforms"]]
    zones = [z for z in zones if z]
    return ["--safe-zone", zones[0]] if len(zones) == 1 and len(fmt.get("platforms", [])) == 1 else []


def cmd_check(a):
    vdir, meta = load_video(a.slug)
    worst = 0
    for name in pick_formats(meta, a.format):
        fmt = meta["formats"][name]
        dur = root_duration(vdir, fmt)
        if dur is not None and fmt.get("kind") != "still" and abs(dur - float(meta["duration_s"])) > 0.01:
            say(f"WARN {name}: root data-duration is {dur:g} s but video.json duration_s is {meta['duration_s']}; make them match")
        worst = max(worst, hyperframes(build(a.slug, name, silent=True), "check", *safe_zone_args(fmt)))
    sys.exit(worst)


def cmd_snapshot(a):
    vdir, meta = load_video(a.slug)
    for name in pick_formats(meta, a.format):
        out = vdir / ".snapshots" / name
        project = build(a.slug, name, silent=True)
        still = meta["formats"][name].get("kind") == "still"
        args = ["snapshot", "--no-end", "-o", str(out)] + (["--at", "0"] if still else ["--at", a.at] if a.at else ["--review"])
        hyperframes(project, *args)
        say(f"stills in {out}")


def cmd_preview(a):
    _, meta = load_video(a.slug)
    name = pick_formats(meta, a.format)[0]
    sys.exit(hyperframes(build(a.slug, name, silent=a.silent), "preview"))


def cmd_render(a):
    vdir, meta = load_video(a.slug)
    renders = vdir / "renders"
    renders.mkdir(exist_ok=True)
    for name in pick_formats(meta, a.format):
        fmt = meta["formats"][name]
        project = build(a.slug, name, silent=a.silent)
        if fmt.get("kind") == "still":
            shot = project / "_still"
            if hyperframes(project, "snapshot", "--at", "0", "--no-end", "-o", str(shot)):
                die(f"{name}: snapshot failed")
            pngs = sorted(shot.glob("*.png"))
            if not pngs:
                die(f"{name}: snapshot wrote no PNG")
            try:
                from PIL import Image
            except ImportError:
                die("stills need Pillow: pip install -r tools/requirements.txt")
            im = Image.open(pngs[0]).convert("RGB")      # store art must be 24-bit, no alpha
            w, h = fmt["size"]
            if im.size != (w, h):
                die(f"{name}: rendered {im.size}, expected {w}x{h}")
            stem = renders / fmt["output"]
            im.save(stem.with_suffix(".png"))
            im.save(stem.with_suffix(".jpg"), quality=95)
            meta["deliverables"][name] = f"renders/{stem.with_suffix('.png').name}"
            say(f"wrote {stem.with_suffix('.png').name} and .jpg")
        else:
            master = project / "_master.mp4"
            fps = str(fmt.get("fps", meta.get("fps", CONFIG.get("fps", 30))))
            if hyperframes(project, "render", "-q", "delivery", "--video-frame-format", "png", "-f", fps, "-o", str(master)):
                die(f"{name}: render failed")
            out = renders / fmt["output"]
            finish(master, out, fmt)
            meta["deliverables"][name] = f"renders/{out.name}"
            say(f"wrote {out}")
    meta["status"] = "rendered" if meta.get("status") == "draft" else meta.get("status", "rendered")
    save_video(vdir, meta)
    say(f"done. Next: python {Path(__file__).name} verify {a.slug}, then look at the files before calling it delivered.")


def cmd_verify(a):
    """Delivery gate. Exit 1 on any FAIL."""
    vdir, meta = load_video(a.slug)
    fails = warns = 0

    def note(level: str, msg: str) -> None:
        nonlocal fails, warns
        fails += level == "FAIL"
        warns += level == "WARN"
        print(f"{level:6} {msg}", flush=True)

    files = [vdir / "root.html", *sorted((vdir / "compositions").glob("*.html")),
             *[vdir / f["root"] for f in meta["formats"].values() if f.get("kind") == "still"]]
    mounted = "\n".join(f.read_text(encoding="utf-8") for f in files if f.exists() and f.name == "root.html")
    for f in files:
        if not f.exists():
            continue
        if f.parent.name == "compositions" and f"compositions/{f.name}" not in mounted:
            continue                                      # a scene the root never mounts is not in the film
        text = re.sub(r"<!--.*?-->", "", f.read_text(encoding="utf-8"), flags=re.S)
        for m in re.finditer(r'data-placeholder="([^"]*)"', text):
            note("FAIL", f"{f.relative_to(vdir)} still shows a placeholder for {m.group(1)}; replace it with the real capture or asset")
    claims = vdir / "claims.json"
    if not claims.exists():
        note("FAIL", "claims.json is missing: every line on screen needs an entry with its source")
    music = meta.get("music") or {}
    if music.get("file") and "UNVERIFIED" in str(music.get("license", "")).upper():
        note("WARN", "music license is UNVERIFIED: do not publish until the license is confirmed for ad use")
    if not music.get("file") and any(f.get("kind") != "still" and f.get("audio") != "none" for f in meta["formats"].values()):
        note("WARN", "no music set: fine for a store preview or a loop, unusual for a social ad over 15 s")
    for item in meta.get("open_items", []):
        note("WARN", f"open item: {item}")

    checker = HERE / "check_specs.py"
    for name, fmt in meta["formats"].items():
        rel = meta["deliverables"].get(name)
        path = vdir / rel if rel else None
        if not path or not path.exists():
            note("FAIL", f"{name}: not rendered yet (run render)")
            continue
        for pid in fmt.get("platforms", []):
            cmd = [sys.executable, str(checker), str(path), "--platform", pid]
            if claims.exists():
                cmd += ["--claims", str(claims)]
            r = subprocess.run(cmd, capture_output=True, text=True)
            print(r.stdout.rstrip(), flush=True)
            if r.returncode and "RESULT" not in r.stdout:
                print(r.stderr.rstrip())
            fails += len(re.findall(r"^FAIL ", r.stdout, re.M)) + (1 if r.returncode and "RESULT" not in r.stdout else 0)
            warns += len(re.findall(r"^WARN ", r.stdout, re.M))
        if fmt.get("kind") != "still" and (HERE / "motioncheck.py").exists():
            # stills cannot show a frozen film: measure motion on the rendered file
            loop = ["--loop"] if any(TABLE["platforms"].get(p, {}).get("mode") == "loop" for p in fmt.get("platforms", [])) else []
            r = subprocess.run([sys.executable, str(HERE / "motioncheck.py"), str(path), *loop], capture_output=True, text=True)
            print((r.stdout or r.stderr).rstrip(), flush=True)
            for line in re.findall(r"^FREEZE +[\d.]+s to.*$", r.stdout, re.M):
                note("WARN", f"{name}: {line.split('(')[0].strip()} is frozen. Confirm it is a planned hold (end card, a line being read)")
            if "visibly jump" in r.stdout:
                note("FAIL", f"{name}: the loop seam jumps (see the SEAM line above)")
    print(f"VERIFY {'FAIL' if fails else 'PASS'}: {fails} fail, {warns} warn. MANUAL lines are rules a file check cannot see; confirm each one.\n"
          "       No tool watched this play. Ask the user to press play on every file before it is published.")
    sys.exit(1 if fails else 0)


def cmd_catalog(_a):
    rows = []
    for slug in list_slugs():
        _, m = load_video(slug)
        fmts = ", ".join(f"{n} {'x'.join(map(str, s['size']))}" for n, s in m["formats"].items())
        files = "<br>".join(f"[`{Path(p).name}`](videos/{slug}/{p})" for p in m["deliverables"].values()) or "none yet"
        app = " ".join(str(x) for x in (m["app"].get("name", ""), m["app"].get("version", "")) if x)
        rows.append(f"| [`{slug}`](videos/{slug}/README.md) | {m['title']} | {m['status']} | {app} | "
                    f"{m['duration_s']} s | {', '.join(m['platforms'])} | {fmts} | {files} |")
    text = ("# Video catalog\n\nGenerated by `studio.py catalog` from each `videos/*/video.json`. Do not edit by hand.\n\n"
            "| Video | Title | Status | App build | Length | Platforms | Formats | Deliverables |\n"
            "|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + ("\n" if rows else ""))
    (STUDIO / "CATALOG.md").write_text(text, encoding="utf-8")
    say(f"CATALOG.md lists {len(rows)} video(s)")


def main():
    ap = argparse.ArgumentParser(prog="studio.py", description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--studio", help="studio folder (default: found from the current folder, or ./video-studio)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("dir", nargs="?", default="video-studio"); p.add_argument("--app")
    p.add_argument("--lfs", action="store_true", help="also write a .gitattributes that sends media through Git LFS")
    p.add_argument("--update-tools", action="store_true", help="refresh an existing studio's tools/ from this skill")
    p.set_defaults(fn=cmd_init, needs_studio=False)
    p = sub.add_parser("platforms"); p.set_defaults(fn=cmd_platforms, needs_studio=False)
    p = sub.add_parser("new"); p.add_argument("slug"); p.add_argument("--platforms", required=True)
    p.add_argument("--from", dest="from_slug"); p.add_argument("--title"); p.set_defaults(fn=cmd_new)
    p = sub.add_parser("prepare"); p.add_argument("slug"); p.set_defaults(fn=cmd_prepare)
    p = sub.add_parser("check"); p.add_argument("slug"); p.add_argument("--format"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("snapshot"); p.add_argument("slug"); p.add_argument("--format"); p.add_argument("--at")
    p.set_defaults(fn=cmd_snapshot)
    p = sub.add_parser("preview"); p.add_argument("slug"); p.add_argument("--format")
    p.add_argument("--silent", action="store_true"); p.set_defaults(fn=cmd_preview)
    p = sub.add_parser("render"); p.add_argument("slug"); p.add_argument("--format")
    p.add_argument("--silent", action="store_true", help="render without music when the track is absent")
    p.set_defaults(fn=cmd_render)
    p = sub.add_parser("verify"); p.add_argument("slug"); p.set_defaults(fn=cmd_verify)
    p = sub.add_parser("catalog"); p.set_defaults(fn=cmd_catalog)
    a = ap.parse_args()
    if getattr(a, "needs_studio", True):
        use_studio(a.studio)
    a.fn(a)


if __name__ == "__main__":
    main()
