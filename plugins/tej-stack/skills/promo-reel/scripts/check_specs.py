"""Check a rendered file against the platform it is going to, before delivery. Standard library plus
ffprobe (falls back to parsing `ffmpeg -i` when ffprobe is missing).
Usage:
  python check_specs.py out/vertical-1080x1920.mp4 --platform tiktok [--claims claims.json]
  python check_specs.py out/appstore-iphone-886x1920.mp4 --platform appstore-iphone --claims claims.json
  python check_specs.py out/landscape-1920x1080.mp4 --platform play-video --claims claims.json [--text onscreen.txt]
  python check_specs.py out/feature-graphic-1024x500.png --platform play-feature-graphic
Platform ids and aliases come from platforms.json (list them with: python studio.py platforms).
Exit code 0 = no FAIL lines, 1 = at least one FAIL. FAIL is a limit from the platform's own pages.
WARN needs a human decision (recommendations, and limits that only third-party guides state).
MANUAL lines are rules a file check cannot see; confirm each one yourself.
Rule sources are in references/platforms.md and references/store-rules.md."""
import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path

TABLE = json.loads((Path(__file__).resolve().parent / 'platforms.json').read_text(encoding='utf-8'))
# Apple app preview accepted resolutions (App Store Connect Help, fetched 2026-10-15).
APPSTORE_RES = {(886, 1920), (1920, 886), (1080, 1920), (1920, 1080), (750, 1334), (1334, 750),
                (1200, 1600), (1600, 1200), (900, 1200), (1200, 900), (3840, 2160)}
# Google Play preview copy rules (Play Console Help, fetched 2026-10-15). "Free" is listed for screenshots and the
# short description; it is checked here too because the same listing shows all assets side by side.
PLAY_BANNED = [r'\bbest\b', r'#\s*1\b', r'\bnumber one\b', r'\btop\b', r'\bnew\b', r'\bfree\b', r'\bdiscount\b', r'\bsale\b',
               r'\bmillion downloads\b', r'\b\d+(\.\d+)?\s*[mk]\+?\s*downloads\b']
PLAY_CTA = [r'\bdownload now\b', r'\binstall now\b', r'\bplay now\b', r'\btry now\b', r'\bget it now\b']
SOURCED_KINDS = {'feature', 'stat', 'review', 'rating', 'price', 'award', 'comparison', 'testimonial'}
OLD_PROFILES = {'social-9x16': 'tiktok', 'social-1x1': 'square', 'social-16x9': 'youtube', 'appstore': 'appstore-iphone',
                'play': 'play-video', 'loop': 'web-loop'}
MANUAL = {
    'appstore': ['Footage was captured from the app on a device (Apple: "footage captured on device"); no rebuilt or mocked screens.',
                 'No device frame, hands, fingers, or over-the-shoulder shots. Touch hotspots drawn as graphics are allowed.',
                 'Features that need an in-app purchase, a subscription, or a login are disclosed in the footage or end frame.',
                 'Transitions do not imply functionality the app does not have.',
                 'A poster frame is chosen (Apple defaults to 5 seconds in).',
                 'Music, film, characters, and brands shown are licensed for marketing use in every territory.'],
    'play': ['The YouTube video has ads (monetization) off, is public or unlisted, embeddable, and not age restricted.',
             'Core features appear within the first 10 seconds and at least 80% of the video shows the real app.',
             'No people interacting with the device; portrait video has no black bars at the sides.',
             'On-screen text is readable on a phone and stays up long enough to read.'],
    'social': ['Frame 0 works as the thumbnail: real UI or one bold line, never black and never a logo.',
               'The promise is on screen within 3 seconds and the story reads with the sound off.',
               'Text and the product stay inside the safe area (studio.py check reports outside_safe_zone).',
               'The end card holds for 2 seconds or more.',
               'Preview the upload inside the app itself before paying for placement: overlays change without notice.'],
    'loop': ['Run seamcheck.py: the seam difference should be close to the first and last pair differences.',
             'Embed it muted, with playsinline and a poster frame.'],
}
MANUAL_STILL = ['No device imagery, store badges, or the words "Best", "#1", "Top", "New", "Free".',
                'Not a pure white, black or dark gray ground; key content centred and clear of the edges.',
                'The exact centre is free of text (Play puts a play button there when a preview video is attached).']

results = []
def emit(level, msg): results.append((level, msg)); print(f'{level:6} {msg}')

def probe(path):
    if shutil.which('ffprobe'):
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', path], capture_output=True, text=True)
        if r.returncode == 0:
            d = json.loads(r.stdout); v = next((s for s in d['streams'] if s['codec_type'] == 'video'), None)
            au = next((s for s in d['streams'] if s['codec_type'] == 'audio'), None)
            num, den = ((v or {}).get('avg_frame_rate') or '0/1').split('/')
            return dict(duration=float(d['format'].get('duration') or 0), vcodec=(v or {}).get('codec_name'), w=(v or {}).get('width'),
                        h=(v or {}).get('height'), fps=float(num) / float(den or 1) if float(den or 1) else 0, profile=(v or {}).get('profile'),
                        level=(v or {}).get('level'), pix_fmt=(v or {}).get('pix_fmt') or '',
                        acodec=(au or {}).get('codec_name'), channels=(au or {}).get('channels'), rate=int((au or {}).get('sample_rate') or 0),
                        bitrate=int(d['format'].get('bit_rate') or 0), source='ffprobe')
    if not shutil.which('ffmpeg'):
        sys.exit('ERROR: neither ffprobe nor ffmpeg is on PATH. Install ffmpeg (winget install Gyan.FFmpeg, brew install ffmpeg, or apt install ffmpeg).')
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', path], capture_output=True, text=True, errors='ignore').stderr
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', err); dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0
    br = re.search(r'bitrate: (\d+) kb/s', err)
    vl = re.search(r'Stream #\S+.*?Video: (\w+)(?: \(([^)]*)\))?.*?, (\d{2,5})x(\d{2,5})[ ,\[].*?([\d.]+) fps', err)
    al = re.search(r'Stream #\S+.*?Audio: (\w+).*?, (\d+) Hz, (\w+)', err)
    ch = {'mono': 1, 'stereo': 2}.get(al[3], 0) if al else None
    return dict(duration=dur, vcodec=vl[1] if vl else None, profile=vl[2] if vl else None, level=None, pix_fmt='', w=int(vl[3]) if vl else None,
                h=int(vl[4]) if vl else None, fps=float(vl[5]) if vl else 0, acodec=al[1] if al else None, channels=ch,
                rate=int(al[2]) if al else 0, bitrate=int(br[1]) * 1000 if br else 0, source='ffmpeg -i (ffprobe not found)')

def check_text(strings, mode):
    for s in strings:
        low = s.lower()
        if mode == 'play':
            for pat in PLAY_BANNED:
                if re.search(pat, low): emit('FAIL', f'Play copy rule: "{s}" matches {pat!r} (ranking, price, or promo language)')
            for pat in PLAY_CTA:
                if re.search(pat, low): emit('FAIL', f'Play copy rule: "{s}" is a call to action Play asks you not to use')
        if mode == 'appstore' and re.search(r'#\s*1\b|\bbest\b|\bmillion\b', low):
            emit('WARN', f'App Store: "{s}" makes a ranking or popularity claim; it needs a source you can show App Review')

def check_claims(path):
    try: data = json.load(open(path, encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as e: emit('FAIL', f'claims file unreadable: {e}'); return []
    claims = data.get('claims', data if isinstance(data, list) else [])
    for c in claims:
        text, kind, src = c.get('text', ''), c.get('kind', 'copy'), (c.get('source') or '').strip()
        if kind in SOURCED_KINDS and not src: emit('FAIL', f'unsourced {kind} claim on screen: "{text}"')
        elif kind in SOURCED_KINDS and not (re.search(r'\S+:\d+', src) or src.startswith('user-supplied:') or src.startswith('http')):
            emit('WARN', f'{kind} claim "{text}" has a source that is not file:line, a URL, or "user-supplied: <quote>": {src}')
        elif not src: emit('INFO', f'copy without a source (fine for neutral copy): "{text}"')
    if not claims: emit('WARN', 'claims file has no claims; every headline and end-card line should be listed')
    return [c.get('text', '') for c in claims]

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('file'); ap.add_argument('--platform', '--profile', dest='platform', required=True)
ap.add_argument('--claims', default='', help='claims.json from the claims ledger (references/claims-ledger.md)')
ap.add_argument('--text', default='', help='file with one on-screen string per line (scanned with the platform copy rules)')
a = ap.parse_args()
pid = a.platform.lower(); pid = OLD_PROFILES.get(pid, pid); pid = TABLE['aliases'].get(pid, pid)
if pid not in TABLE['platforms']: sys.exit(f'ERROR: unknown platform {a.platform!r}. Known: ' + ', '.join(sorted(TABLE['platforms'])))
if not os.path.isfile(a.file): sys.exit(f'ERROR: no such file: {a.file}')
P = TABLE['platforms'][pid]; F = TABLE['formats'][P['format']]; mode = P['mode']; official = P['confidence'] == 'official'
info = probe(a.file); ext = os.path.splitext(a.file)[1].lower(); mb = os.path.getsize(a.file) / 1e6
want = tuple(F['size'])
print(f'CHECK {a.file} platform={pid} ({P["label"]}; limits: {P["confidence"]}, table of {TABLE["researched"]}) via {info["source"]}')

if F.get('kind') == 'still':
    emit('PASS' if ext in ('.png', '.jpg', '.jpeg') else 'FAIL', f'file type {ext} (allowed: .png, .jpg)')
    emit('PASS' if (info['w'], info['h']) == want else 'FAIL', f'size {info["w"]}x{info["h"]} (must be exactly {want[0]}x{want[1]})')
    alpha = 'a' in info['pix_fmt'].replace('gray', '') and ext == '.png'
    emit('FAIL' if alpha else 'PASS', f'pixel format {info["pix_fmt"] or "unknown"} (' + ('has an alpha channel; save as 24-bit' if alpha else 'no alpha') + ')')
    if P.get('max_mb'): emit('PASS' if mb <= P['max_mb'] else 'FAIL', f'file size {mb:.1f} MB (max {P["max_mb"]} MB)')
    strings = check_claims(a.claims) if a.claims else []
    if strings: check_text(strings, mode)
    for m in MANUAL_STILL: emit('MANUAL', m)
else:
    print(f'      {info["w"]}x{info["h"]} {info["fps"]:.2f} fps {info["vcodec"]} {info["profile"] or ""} | audio {info["acodec"]} '
          f'{info["channels"]}ch {info["rate"]} Hz | {info["duration"]:.2f}s | {mb:.1f} MB | {info["bitrate"]/1e6:.1f} Mbps')
    exts = {'.mov', '.m4v', '.mp4'} if mode == 'appstore' else {'.mp4', '.mov', '.webm'} if mode in ('play', 'loop') else {'.mp4', '.mov'}
    codecs = {'h264', 'prores'} if mode == 'appstore' else {'h264', 'vp9', 'av1'} if mode in ('play', 'loop') else {'h264'}
    emit('PASS' if ext in exts else 'FAIL', f'container {ext} (allowed: {", ".join(sorted(exts))})')
    emit('PASS' if info['vcodec'] in codecs else 'FAIL', f'video codec {info["vcodec"]} (allowed: {", ".join(sorted(codecs))})')
    size = (info['w'], info['h'])
    if mode == 'appstore':
        ok = size in APPSTORE_RES
        emit('PASS' if ok else 'FAIL', f'resolution {size[0]}x{size[1]}' + ('' if ok else ' (Apple accepts: ' + ', '.join(f'{w}x{h}' for w, h in sorted(APPSTORE_RES)) + ')'))
        if ok and size != want: emit('WARN', f'{size[0]}x{size[1]} is an accepted size but {pid} expects {want[0]}x{want[1]}')
    elif mode in ('play', 'loop'):
        emit('PASS' if size == want else 'WARN', f'resolution {size[0]}x{size[1]}' + ('' if size == want else f' (this studio renders {want[0]}x{want[1]} for {pid})'))
    else:
        emit('PASS' if size == want else 'FAIL', f'resolution {size[0]}x{size[1]}' + ('' if size == want else f' (expected {want[0]}x{want[1]} for {pid}; re-lay out, never crop)'))
    d = info['duration']
    if P.get('hard_s'):
        lo, hi = P['hard_s']; emit('PASS' if lo <= d <= hi + 0.05 else 'FAIL', f'duration {d:.2f}s (allowed {lo} to {hi}s)')
    if P.get('soft_max_s') and d > P['soft_max_s'] + 0.05: emit('WARN', f'duration {d:.2f}s is over the {P["soft_max_s"]}s many accounts are capped at')
    if P.get('best_s') and not (P['best_s'][0] <= d <= P['best_s'][1] + 0.05):
        emit('WARN', f'duration {d:.2f}s is outside the recommended {P["best_s"][0]} to {P["best_s"][1]}s')
    fps_max = P.get('fps_max', 60)
    emit('PASS' if info['fps'] <= fps_max + 0.01 else 'FAIL', f'frame rate {info["fps"]:.2f} (max {fps_max})')
    if P.get('max_mb'):
        emit('PASS' if mb <= P['max_mb'] else ('FAIL' if official else 'WARN'), f'file size {mb:.1f} MB (max {P["max_mb"]} MB)')
    audio = P.get('audio', 'wanted')
    if audio == 'none':
        if info['acodec']: emit('WARN', 'a loop should ship without an audio track (browsers block autoplay with sound)')
    elif not info['acodec']:
        emit('FAIL' if audio == 'required' else 'WARN', 'no audio track' + (' (Apple lists a stereo audio track; studio.py render adds a silent one)' if audio == 'required' else ''))
    else:
        emit('PASS' if info['channels'] == 2 else 'WARN', f'audio {info["acodec"]} {info["channels"]} channel(s)')
    if mode == 'appstore':
        if info['acodec'] and info['acodec'] not in ('aac', 'pcm_s16le', 'pcm_s24le', 'pcm_s32le'): emit('FAIL', f'audio codec {info["acodec"]} (Apple: AAC 256 kbps, or PCM for ProRes)')
        if info['rate'] and info['rate'] not in (44100, 48000): emit('FAIL', f'audio sample rate {info["rate"]} (Apple: 44.1 or 48 kHz)')
        if info['vcodec'] == 'h264':
            if info['level'] and int(info['level']) > 40: emit('FAIL', f'H.264 level {info["level"]/10:.1f} is above Apple\'s 4.0')
            if info['profile'] and info['profile'].lower() not in ('high', 'main', 'baseline', 'constrained baseline'): emit('WARN', f'H.264 profile {info["profile"]} (Apple: up to High)')
            if info['level'] is None: emit('WARN', 'H.264 level not read (install ffprobe to verify level 4.0 or lower)')
            mbps = info['bitrate'] / 1e6
            if mbps and not 6 <= mbps <= 14: emit('WARN', f'bit rate {mbps:.1f} Mbps (Apple target: 10 to 12 Mbps)')
        if ext != '.mov' and info['vcodec'] == 'prores': emit('FAIL', 'ProRes must be in a .mov container')
    strings = check_claims(a.claims) if a.claims else []
    if a.text: strings += [l.strip() for l in open(a.text, encoding='utf-8') if l.strip()]
    if mode in ('play', 'appstore'):
        if strings: check_text(strings, mode)
        else: emit('WARN', f'no on-screen text given; pass --claims or --text to scan copy against {mode} rules')
    elif not a.claims: emit('WARN', 'no claims file given; pass --claims so unsourced claims are caught')
    for n in P.get('notes', []): emit('NOTE', n)
    for m in MANUAL.get(mode, []): emit('MANUAL', m)

fails = sum(1 for l, _ in results if l == 'FAIL'); warns = sum(1 for l, _ in results if l == 'WARN')
print(f'RESULT {"FAIL" if fails else "PASS"}: {fails} fail, {warns} warn, {sum(1 for l, _ in results if l == "MANUAL")} manual')
sys.exit(1 if fails else 0)
