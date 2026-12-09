"""Cuts the raw screen recording into a video from a clip list: trims, speed-ups (always labelled on screen),
caption strip, title cards. Uses only ffmpeg. Usage: python3 edit.py clips.json out.mp4"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

FONT = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf"
FONT_B = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
BG = "0x16161e"
W, H, FW, FH = 1920, 1080, 1728, 972  # canvas, footage (90 %), caption strip below
FPS = 24


def esc(text):
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def run(args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def card(out, lines, seconds):
    """A title card: lines = [(text, size, bold, color)]."""
    total = sum(s * 1.5 for _, s, _, _ in lines)
    y = (H - total) / 2
    draws = []
    for text, size, bold, color in lines:
        draws.append(f"drawtext=fontfile={SANS_B if bold else SANS}:text='{esc(text)}':fontsize={size}:"
                      f"fontcolor={color}:x=(w-text_w)/2:y={y:.0f}")
        y += size * 1.5
    vf = ",".join(draws) + f",fade=t=in:st=0:d=0.4,fade=t=out:st={seconds - 0.4}:d=0.4"
    run(["-f", "lavfi", "-i", f"color=c={BG}:s={W}x{H}:r={FPS}:d={seconds}", "-vf", vf,
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(out)])


MASKS = []


def clip(raw, out, c):
    start, end, speed = c["start"], c["end"], c.get("speed", 1)
    caption = c.get("caption", "")
    vf = []
    for a, b, (x, y, w, h) in MASKS:  # hide account information shown by Claude Code itself (usage-limit banner)
        if a - 0.5 < end and b + 0.5 > start:
            vf.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color={BG}:t=fill:"
                      f"enable='between(t,{max(0, a - 0.5 - start):.2f},{b + 0.5 - start:.2f})'")
    vf += [f"setpts=(PTS-STARTPTS)/{speed}", f"scale={FW}:{FH}:flags=lanczos",
          f"pad={W}:{H}:{(W - FW) // 2}:0:color={BG}"]
    if caption:
        vf.append(f"drawtext=fontfile={SANS}:text='{esc(caption)}':fontsize=38:fontcolor=0xf0f0f0:"
                  f"x=(w-text_w)/2:y={FH}+(({H}-{FH})-text_h)/2")
    if speed > 1.01:
        vf.append(f"drawtext=fontfile={FONT_B}:text='{speed:g}× speed':fontsize=28:fontcolor=0x16161e:"
                  f"box=1:boxcolor=0xf5c26b@0.95:boxborderw=10:x=w-text_w-40:y={FH}+(({H}-{FH})-text_h)/2")
    if c.get("label"):
        vf.append(f"drawtext=fontfile={FONT_B}:text='{esc(c['label'])}':fontsize=28:fontcolor=0x16161e:"
                  f"box=1:boxcolor=0x8fd3ff@0.95:boxborderw=10:x=40:y={FH}+(({H}-{FH})-text_h)/2")
    if c.get("hold"):  # freeze the last frame so the proof can be read
        vf.append(f"tpad=stop_mode=clone:stop_duration={c['hold']}")
    run(["-ss", f"{start:.2f}", "-to", f"{end:.2f}", "-i", str(raw), "-vf", ",".join(vf), "-r", str(FPS), "-an",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(out)])


def main():
    spec = json.loads(Path(sys.argv[1]).read_text())
    MASKS.extend(spec.get("masks", []))
    out = Path(sys.argv[2])
    raw = Path(spec["raw"])
    tmp = Path(tempfile.mkdtemp(prefix="edit-"))
    parts = []
    for i, c in enumerate(spec["clips"]):
        part = tmp / f"{i:03d}.mp4"
        if c.get("card"):
            card(part, [tuple(x) for x in c["card"]], c["seconds"])
        else:
            clip(raw, part, c)
        parts.append(part)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out)])
    print(out)


if __name__ == "__main__":
    main()
