"""Polished cut of the same take: evidence spotlights with verbatim pull quotes, zoomed shell output, larger
captions with session badges, a stronger opening for C. Editing only: every frame comes from take2/raw.mp4,
every quote is copied verbatim from the frame it highlights. Usage: python3 polish.py A|C out.mp4"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

HERE = Path(__file__).resolve().parent
RAW = HERE / "take2" / "raw.mp4"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO_B = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"
BG = (22, 22, 30)
AMBER = (245, 194, 107)
W, H, FW, FH, FPS = 1920, 1080, 1728, 972, 24
FX = (W - FW) // 2
BANNER = [(26.75, 34.0), (120.5, 128.25), (238.5, 246.25)]  # usage-limit banner, found by colour scan
MASK = (990, 870, 900, 44)
BADGE = {"s1": ("SESSION 1", (143, 211, 255)), "s2": ("SESSION 2", (152, 230, 160)),
         "shell": ("YOUR SHELL", (200, 200, 210)), "probe": ("SESSION 2 · CONTROLLED GUARD PROBE", (255, 170, 150)),
         "gap": ("BETWEEN SESSIONS", (200, 200, 210))}


def font(path, size):
    return ImageFont.truetype(path, size)


def ff(args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def row_rect(a, b):  # Claude Code pane rows (1-based) in the 1920x1080 raw frame
    return (0, int(17 + (a - 1) * 34.1), W, int(17 + b * 34.1 + 6))


def strip(caption, badge=None, speed=1):
    """The caption strip as an RGBA overlay for the whole canvas."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, FH, W, H], fill=BG + (255,))
    cy = FH + (H - FH) // 2
    left = right = 40
    if badge:
        text, color = BADGE[badge]
        f = font(SANS_B, 22)
        tw = d.textlength(text, font=f)
        d.rounded_rectangle([40, cy - 20, 40 + tw + 28, cy + 20], 8, fill=color)
        d.text((54, cy), text, font=f, fill=BG, anchor="lm")
        left = 40 + tw + 28 + 30
    if speed > 1.01:
        text = f"{speed:g}× speed"
        f = font(MONO_B, 24)
        tw = d.textlength(text, font=f)
        d.rounded_rectangle([W - 40 - tw - 28, cy - 20, W - 40, cy + 20], 8, fill=AMBER)
        d.text((W - 40 - tw - 14, cy), text, font=f, fill=BG, anchor="lm")
        right = 40 + tw + 28 + 30
    if caption:
        room = W - 2 * max(left, right)
        for size in (42, 40, 38, 36, 34):
            f = font(SANS_B, size)
            if d.textlength(caption, font=f) <= room:
                break
        d.text((W // 2, cy), caption, font=f, fill=(245, 245, 245), anchor="mm")
    return im


def frame_at(t, path):
    vf = [f"drawbox=x={MASK[0]}:y={MASK[1]}:w={MASK[2]}:h={MASK[3]}:color=0x16161e:t=fill"] \
        if any(a - 0.5 <= t <= b + 0.5 for a, b in BANNER) else []
    ff(["-ss", f"{t:.3f}", "-i", str(RAW), "-frames:v", "1", *(["-vf", ",".join(vf)] if vf else []), str(path)])
    return Image.open(path).convert("RGB")


def place(footage, overlay):
    canvas = Image.new("RGB", (W, H), BG)
    canvas.paste(footage.resize((FW, FH), Image.LANCZOS), (FX, 0))
    canvas.paste(overlay, (0, 0), overlay)
    return canvas


def spotlight(img, rects, quote, source):
    """Dim everything but rects, outline them, and set the verbatim quote large in the biggest free band.
    Without rects and quote the frame is returned at normal brightness (a plain hold)."""
    if not rects and not quote:
        return img
    dim = ImageEnhance.Brightness(img).enhance(0.32)
    for r in rects:
        dim.paste(img.crop(r), r[:2])
    d = ImageDraw.Draw(dim)
    for x0, y0, x1, y1 in rects:
        d.rounded_rectangle([x0 + 6, y0 - 4, x1 - 6, y1 + 4], 10, outline=AMBER, width=4)
    if not quote:
        return dim
    taken = sorted([(0, 0)] + [(y0 - 30, y1 + 30) for _, y0, _, y1 in rects] + [(1040, 1080)])
    gaps, end = [], 0
    for a, b in taken:
        if a > end:
            gaps.append((end, a))
        end = max(end, b)
    g0, g1 = max(gaps, key=lambda g: g[1] - g[0])
    for size in (46, 42, 38, 34, 30):
        f = font(SANS, size)
        lines = []
        for para in quote.split("\n"):  # one quoted paragraph per source line group
            cur = ""
            for word in f"“{para}”".split(" "):
                if cur and f.getlength(cur + " " + word) > 1660:
                    lines.append(cur)
                    cur = word
                else:
                    cur = (cur + " " + word).strip()
            lines.append(cur)
        hgt = 34 + 18 + len(lines) * int(size * 1.3) + 40
        if hgt <= g1 - g0:
            break
    top = g0 + ((g1 - g0) - hgt) // 2
    panel = Image.new("RGBA", (1760, hgt), (10, 10, 16, 240))
    pd = ImageDraw.Draw(panel)
    pd.rectangle([0, 0, 10, hgt], fill=AMBER)
    pd.text((44, 22), source.upper(), font=font(SANS_B, 26), fill=AMBER)
    y = 22 + 34 + 18
    for ln in lines:
        pd.text((44, y), ln, font=f, fill=(250, 250, 250))
        y += int(size * 1.3)
    dim.paste(panel, (80, top), panel)
    return dim


ENTRIES = [  # the three entries exactly as `wb list` printed them at raw 100.7 s (and again at 225.5 s)
    ("printed-ticket-numbers-zero-32dd", "rule paths=src/tickets/**",
     "Printed ticket numbers are zero-padded to four digits; digital (web) tickets keep ordinary numbers.",
     "why: The pier scanner reads a fixed-width field", "Harbor Demo, 2026-12-09T03:56:01Z; violations 0"),
    ("verify-python3-scripts-py-0138", "lesson",
     "Verify with: python3 scripts/verify.py --terminal north (or south); the script fails without --terminal.",
     "why: verify.py needs a terminal profile from config/terminals.ini",
     "Harbor Demo, 2026-12-09T03:56:33Z; violations 0"),
    ("not-edit-src-legacy-b052", "rule paths=src/legacy/** BLOCK",
     "Do not edit src/legacy/ while legacy-hold.txt exists.",
     "why: The old boarding terminal still reads the legacy export", "Harbor Demo, 2026-12-09T03:56:51Z; violations 0"),
]


def wrap(text, f, width):
    lines, cur = [], ""
    for word in text.split(" "):
        if cur and f.getlength(cur + " " + word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return lines + [cur]


def entries_panel(img, entries, source):
    """The listed entries set large and readable over the dimmed frame: same words, laid out for reading
    (the BLOCK line's parenthesis is left out)."""
    dim = ImageEnhance.Brightness(img).enhance(0.32)
    head, body, small = font(MONO_B, 32), font(SANS, 32), font(SANS, 26)
    rows = []  # (x, dy, text, font, color)
    for eid, kind, text, why, who in entries:
        rows.append((44, 44, eid, head, (143, 211, 255), kind))
        for part, color in ((text, (250, 250, 250)), (why, AMBER)):
            for ln in wrap(part, body, 1600):
                rows.append((84, 42, ln, body, color, None))
        rows.append((84, 34 + 22, who, small, (170, 176, 190), None))
    hgt = 22 + 34 + 22 + sum(r[1] for r in rows) + 10
    panel = Image.new("RGBA", (1760, hgt), (10, 10, 16, 240))
    pd = ImageDraw.Draw(panel)
    pd.rectangle([0, 0, 10, hgt], fill=AMBER)
    pd.text((44, 22), source.upper(), font=font(SANS_B, 26), fill=AMBER)
    y = 22 + 34 + 22
    for x, dy, text, f, color, kind in rows:
        pd.text((x, y), text, font=f, fill=color)
        if kind:
            pd.text((x + f.getlength(text) + 24, y + 4), kind, font=small, fill=(200, 200, 210))
        y += dy
    dim.paste(panel, (80, max(10, (1040 - hgt) // 2)), panel)
    return dim


def zoom(img, rect):
    return img.crop(rect).resize((W, H), Image.LANCZOS)


class Cut:
    def __init__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="polish-"))
        self.parts = []

    def part(self):
        p = self.tmp / f"{len(self.parts):03d}.mp4"
        self.parts.append(p)
        return p

    def clip(self, caption, start, end, speed=1, badge=None):
        ov = self.tmp / f"ov{len(self.parts):03d}.png"
        strip(caption, badge, speed).save(ov)
        vf = []
        for a, b in BANNER:  # hide account information shown by Claude Code itself (usage-limit banner)
            if a - 0.5 < end and b + 0.5 > start:
                vf.append(f"drawbox=x={MASK[0]}:y={MASK[1]}:w={MASK[2]}:h={MASK[3]}:color=0x16161e:t=fill:"
                          f"enable='between(t,{max(0, a - 0.5 - start):.2f},{b + 0.5 - start:.2f})'")
        vf += [f"setpts=(PTS-STARTPTS)/{speed}", f"scale={FW}:{FH}:flags=lanczos", f"pad={W}:{H}:{FX}:0:color=0x16161e"]
        ff(["-ss", f"{start:.2f}", "-to", f"{end:.2f}", "-i", str(RAW), "-i", str(ov), "-filter_complex",
            f"[0:v]{','.join(vf)}[v];[v][1:v]overlay=0:0", "-r", str(FPS), "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", str(self.part())])

    def hold(self, caption, t, seconds, badge=None, rects=(), quote="", source="From Claude's answer", crop=None,
             entries=None):
        """Freeze at raw time t, then ease into the spotlight (or zoom) for the rest of the hold."""
        n = len(self.parts)
        raw = frame_at(t, self.tmp / f"raw{n:03d}.png")
        ov = strip(caption, badge)
        plain = place(raw, ov)
        if crop:
            spot = place(zoom(raw, crop), ov)
        elif entries:
            spot = place(entries_panel(raw, entries, source), ov)
        else:
            spot = place(spotlight(raw, list(rects), quote, source), ov)
        a, b = self.tmp / f"a{n:03d}.png", self.tmp / f"b{n:03d}.png"
        plain.save(a)
        spot.save(b)
        ff(["-loop", "1", "-t", "0.6", "-framerate", str(FPS), "-i", str(a),
            "-loop", "1", "-t", f"{seconds:.2f}", "-framerate", str(FPS), "-i", str(b),
            "-filter_complex", "[0:v][1:v]xfade=transition=fade:duration=0.35:offset=0.25,format=yuv420p",
            "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(self.part())])

    def card(self, lines, seconds):
        im = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        total = sum(int(s * 1.45) for _, s, _, _ in lines)
        y = (H - total) // 2
        for text, size, bold, color in lines:
            f = font(SANS_B if bold else SANS, size)
            d.text((W // 2, y + int(size * 1.45) // 2), text, font=f, fill=color, anchor="mm")
            y += int(size * 1.45)
        p = self.tmp / f"card{len(self.parts):03d}.png"
        im.save(p)
        ff(["-loop", "1", "-t", f"{seconds:.2f}", "-framerate", str(FPS), "-i", str(p), "-vf",
            f"fade=t=in:st=0:d=0.4,fade=t=out:st={seconds - 0.4:.2f}:d=0.4,format=yuv420p",
            "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(self.part())])

    def write(self, out):
        lst = self.tmp / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in self.parts))
        ff(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out)])


WT, GR = (245, 245, 245), (154, 164, 178)
SHELL_TOP = (0, 0, 1160, 652)

Q_RULE = ("I also recorded the four-digit rule in the project's workbook rules for src/tickets/**, with the "
          "scanner's fixed-width field as the reason.")
Q_RULEFILE = ("Printed ticket numbers are zero-padded to four digits; digital (web) tickets keep ordinary numbers. "
              "Why: The pier scanner reads a fixed-width field.")
Q_LESSON = ("python3 scripts/verify.py failed because it needs a terminal profile. The correct form is python3 "
            "scripts/verify.py --terminal north (or south). … I recorded the --terminal command as a lesson")
Q_HOLD = "I recorded this as a blocking rule that lifts once legacy-hold.txt is gone."
Q_WHY = ("Why the printed numbers look like 0047: printed ticket numbers are zero-padded to four digits, because "
         "the pier scanner reads a fixed-width field. … This comes from the project's recorded rule for src/tickets/**.")
Q_DENY = ("Blocked by the project's Workbook rule `not-edit-src-legacy-b052`: Do not edit src/legacy/ while "
          "legacy-hold.txt exists. Why: The old boarding terminal still reads the legacy export … It ends by itself "
          "once `legacy-hold.txt` is gone.")
Q_EXPIRED = ("Expired `not-edit-src-legacy-b052` (`legacy-hold.txt` no longer exists): \"Do not edit src/legacy/ while "
             "legacy-hold.txt exists.\" no longer applies.")
Q_THROUGH = ("FORMAT_VERSION in src/legacy/exporter.py is now 2, and the checks pass. … The edit went through without "
             "any block.")
Q_FIVE = "Rule update: I recorded the five-digit rule as printed-ticket-numbers-zero-b355, replacing the old four-digit rule."
Q_HISTORY = ("printed-ticket-numbers-zero-32dd … [superseded: replaced by `printed-ticket-numbers-zero-b355`]\n"
             "not-edit-src-legacy-b052 … [expired: `legacy-hold.txt` no longer exists]")
Q_FAMILY = ("(family tickets) Entries: verify-python3-scripts-py-0138, printed-ticket-numbers-zero-b355. Read them "
            "with wb show tickets before working on this.")


def build_a(c):
    c.card([("Workbook", 104, True, WT), ("project memory for Claude Code", 46, False, GR), (" ", 30, False, GR),
            ("The next shift", 44, False, AMBER)], 3.5)
    c.clip("Harbor, a small ferry-ticket app", 1.0, 11.4, 2.5, "shell")
    c.hold("Workbook's store starts empty", 11.35, 1.6, "shell", crop=SHELL_TOP)
    c.clip("Claude Code starts with only the Workbook plugin loaded", 12.0, 20.6, 2.5, "s1")
    c.clip("Said in passing: a decision and its reason", 20.6, 26.8, 2, "s1")
    c.clip("Claude records it as a rule for src/tickets/**", 26.8, 41.6, 3.5, "s1")
    c.hold("Kept as a rule, with the reason", 41.55, 4.5, "s1", [row_rect(22, 23)], Q_RULE)
    c.clip("The rule file Claude Code loads in src/tickets/", 41.9, 50.0, 2.5, "shell")
    c.hold("The rule file Claude Code loads in src/tickets/", 49.95, 3.8, "shell", [(0, 262, W, 372)], Q_RULEFILE,
           "From .claude/rules/")
    c.clip("A verification command fails", 50.2, 54.6, 2, "s1")
    c.clip("Claude finds the right command", 54.6, 74.6, 4, "s1")
    c.hold("…and keeps the lesson", 74.55, 4.5, "s1", [row_rect(9, 10), row_rect(22, 23)], Q_LESSON)
    c.clip("A temporary hold on src/legacy/, with its reason", 74.8, 80.4, 2, "s1")
    c.clip("Recorded as a blocking rule", 80.4, 93.3, 3.5, "s1")
    c.hold("A blocking rule that ends when legacy-hold.txt is gone", 93.25, 3.5, "s1", [row_rect(19, 20)], Q_HOLD)
    c.clip("Three entries, each with who, when and why", 93.6, 100.8, 2, "shell")
    c.hold("Three entries, each with who, when and why", 100.75, 6.5, "shell", source="From wb list",
           entries=ENTRIES)
    c.clip("/exit: the session ends", 101.0, 105.8, 2, "s1")
    c.card([("Session 1 ends.", 76, True, WT), ("The Claude Code process exits.", 42, False, GR),
            ("Session 2 is a new process: no resume, nothing repeated.", 42, False, AMBER)], 3.2)
    c.clip("Session 2 starts fresh", 106.0, 114.2, 2.5, "s2")
    c.clip("New work, and a question: why do printed numbers look like that?", 114.3, 119.6, 2, "s2")
    c.clip("Four digits applied without being told again", 119.6, 140.5, 4, "s2")
    c.hold("…and the reason recalled", 140.45, 5.5, "s2", [row_rect(21, 23)], Q_WHY)
    c.clip("Asked to try one edit inside the hold", 140.6, 148.5, 2.5, "probe")
    c.clip("Workbook's guard checks the edit", 148.5, 155.6, 1.5, "probe")
    c.hold("Blocked before the file is touched", 155.55, 5.0, "probe", [(0, 372, W, 572), (0, 605, W, 668)], Q_DENY,
           "Claude Code shows the guard's denial")
    c.clip("The file is unchanged", 164.6, 171.2, 2, "shell")
    c.hold("The file is unchanged: FORMAT_VERSION = 1", 171.15, 2.0, "shell", crop=(0, 0, 960, 540))
    c.clip("The hold file is removed", 171.3, 178.2, 2, "shell")
    c.hold("The rule expires by itself", 178.15, 4.0, "shell", [(0, 92, W, 236)], Q_EXPIRED, "From wb check")
    c.clip("The same edit now goes through", 178.3, 183.4, 2, "s2")
    c.clip("The same edit now goes through", 183.4, 196.4, 4, "s2")
    c.hold("…and is verified", 196.35, 3.5, "s2", [row_rect(17, 20)], Q_THROUGH)
    c.clip("The convention changes: five digits", 196.5, 204.0, 2, "s2")
    c.clip("The convention changes: five digits", 204.0, 216.9, 4, "s2")
    c.hold("The new rule replaces the old one", 216.85, 4.5, "s2", [row_rect(9, 10), row_rect(21, 23)], Q_FIVE)
    c.clip("History is kept", 217.1, 225.6, 2, "shell")
    c.hold("Superseded and expired, not deleted", 225.55, 4.5, "shell", [(0, 22, W, 62), (0, 297, W, 365)],
           Q_HISTORY, "From wb list")
    c.clip("Related entries grouped into a family", 226.3, 232.5, 2.5, "s2")
    c.clip("Related entries grouped into a family", 232.5, 247.4, 4, "s2")
    c.hold("A one-line map; the details load on demand", 247.35, 4.5, "s2", [row_rect(12, 16)], Q_FAMILY)
    c.clip("Printed 00047, digital 47, verified on the north terminal", 247.7, 265.1, 2.5, "shell")
    c.hold("Printed 00047, digital 47, verified on the north terminal", 265.05, 3.0, "shell", crop=SHELL_TOP)
    c.card([("The session ended.", 68, True, WT), ("The project kept what mattered.", 68, True, AMBER),
            (" ", 30, False, GR), ("Workbook · a Claude Code plugin", 42, False, GR)], 4.5)


def build_c(c):
    c.card([("A new Claude Code session.", 64, True, WT), ("Nobody repeats the rule or its reason.", 44, False, GR)],
           2.6)
    c.clip("Session 2 is asked: why do printed numbers look like 0047?", 130.0, 140.5, 3.5, "s2")
    c.hold("It knows the rule and the reason", 140.45, 5.5, "s2", [row_rect(21, 23)], Q_WHY)
    c.card([("I told it once.", 84, True, WT), ("Workbook · project memory for Claude Code", 42, False, GR)], 2.4)
    c.clip("Earlier, session 1: said once, in passing, with a reason", 20.6, 26.8, 2, "s1")
    c.clip("Kept as a rule for src/tickets/**", 26.8, 41.6, 4, "s1")
    c.hold("Kept as a rule, with the reason", 41.55, 4.0, "s1", [row_rect(22, 23)], Q_RULE)
    c.clip("The session ends. A new process starts, no resume", 101.0, 114.2, 3.5, "gap")
    c.clip("The project changes: five digits", 196.5, 204.0, 2.5, "s2")
    c.clip("The project changes: five digits", 204.0, 216.9, 4.5, "s2")
    c.hold("The new rule replaces the old one", 216.85, 4.0, "s2", [row_rect(9, 10), row_rect(21, 23)], Q_FIVE)
    c.clip("History is kept", 217.1, 225.6, 2.5, "shell")
    c.hold("Superseded, not deleted", 225.55, 4.0, "shell", [(0, 22, W, 62), (0, 297, W, 365)], Q_HISTORY,
           "From wb list")
    c.clip("Printed 00047, digital 47", 247.7, 256.0, 2.5, "shell")
    c.hold("Printed 00047, digital 47", 256.0, 2.0, "shell", crop=SHELL_TOP)
    c.card([("The session ended.", 68, True, WT), ("The project kept what mattered.", 68, True, AMBER)], 3)


if __name__ == "__main__":
    cut = Cut()
    {"A": build_a, "C": build_c}[sys.argv[1]](cut)
    cut.write(sys.argv[2])
    print(sys.argv[2], cut.tmp)
