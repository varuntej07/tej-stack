"""Measure motion in a rendered video, because stills cannot show a frozen film.
Usage:
  python motioncheck.py renders/vertical-1080x1920.mp4 [--loop] [--freeze 0.5] [--json]
Prints:
  FREEZE lines  every stretch of --freeze seconds or more where nothing changes (ffmpeg freezedetect).
                A freeze that is not a planned hold (end card, a line being read) is a bug.
  MOTION lines  mean frame-to-frame change per second of film, as a bar. Every beat in the beat table
                should show up as a bump; a flat second inside a beat that was meant to move is a bug.
  SEAM line     with --loop: last frame against first frame, next to a normal frame step.
Exit code is always 0: this reports, a person decides. Standard library plus ffmpeg and ffprobe on PATH."""
import argparse, json, re, shutil, subprocess, sys

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('video'); ap.add_argument('--loop', action='store_true', help='also compare the last frame with the first')
ap.add_argument('--freeze', type=float, default=0.5, help='shortest freeze to report, seconds')
ap.add_argument('--json', action='store_true')
a = ap.parse_args()
for tool in ('ffmpeg', 'ffprobe'):
    if not shutil.which(tool):
        sys.exit(f'ERROR: {tool} is not on PATH. Install a full ffmpeg build (winget install Gyan.FFmpeg, brew install ffmpeg, or apt install ffmpeg).')

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, errors='ignore')

dur = float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.video]).stdout.strip() or 0)
if not dur: sys.exit(f'ERROR: could not read {a.video}')

# 1. freezes
err = run(['ffmpeg', '-hide_banner', '-i', a.video, '-vf', f'freezedetect=n=-60dB:d={a.freeze}', '-map', '0:v:0', '-f', 'null', '-']).stderr
starts = [float(x) for x in re.findall(r'freeze_start: ([\d.]+)', err)]
ends = [float(x) for x in re.findall(r'freeze_end: ([\d.]+)', err)]
freezes = [(s, ends[i] if i < len(ends) else dur) for i, s in enumerate(starts)]

# 2. frame-to-frame change: difference of neighbouring frames, mean luma per frame, at 160 px wide
out = run(['ffmpeg', '-hide_banner', '-i', a.video, '-vf', 'scale=160:-2,format=gray,tblend=all_mode=difference,signalstats,metadata=print:file=-',
           '-map', '0:v:0', '-f', 'null', '-']).stdout
times = [float(x) for x in re.findall(r'pts_time:([\d.]+)', out)]
yavg = [float(x) for x in re.findall(r'lavfi\.signalstats\.YAVG=([\d.]+)', out)]
per_second = {}
for t, y in zip(times, yavg):
    per_second.setdefault(int(t), []).append(y)
motion = [(s, sum(v) / len(v)) for s, v in sorted(per_second.items())]

# 3. loop seam
seam = None
if a.loop:
    def frame(args):
        r = subprocess.run(['ffmpeg', '-v', 'error', *args, '-i', a.video, '-frames:v', '1', '-vf', 'scale=160:-2,format=gray', '-f', 'rawvideo', '-'], capture_output=True)
        return r.stdout
    first, last = frame([]), frame(['-sseof', '-0.05'])
    second = frame(['-ss', '0.04'])
    diff = lambda x, y: sum(abs(p - q) for p, q in zip(x, y)) / max(1, min(len(x), len(y)))
    if first and last and second: seam = dict(seam=diff(last, first), step=diff(first, second))

if a.json:
    print(json.dumps(dict(duration=dur, freezes=freezes, motion=motion, seam=seam))); sys.exit(0)
print(f'MOTIONCHECK {a.video} {dur:.2f}s')
if not freezes: print(f'FREEZE none of {a.freeze}s or longer')
for s, e in freezes:
    print(f'FREEZE {s:6.2f}s to {e:6.2f}s  ({e - s:.2f}s with no change): planned hold, or a bug?')
peak = max((v for _, v in motion), default=0) or 1
for s, v in motion:
    flat = '  <- almost nothing moves' if v < 0.02 * peak or v < 0.01 else ''
    print(f'MOTION {s:3d}s to {s + 1:3d}s  {v:6.3f}  ' + '#' * int(round(30 * v / peak)) + flat)
if seam:
    ok = seam['seam'] <= max(2 * seam['step'], 0.5)
    print(f'SEAM   last to first {seam["seam"]:.3f}  against a normal step of {seam["step"]:.3f}  ' + ('ok' if ok else '<- the loop will visibly jump'))
