"""Clip lists for Treatment A (The next shift) and Treatment C (I told it once), from take2's event times."""
import json, sys
from pathlib import Path

RAW = str(Path(__file__).resolve().parent / "take2" / "raw.mp4")
W = "#f0f0f0"; G = "#9aa4b2"; A = "#f5c26b"
MASK = [990, 870, 900, 44]
BANNER = [(26.75, 34.0), (120.5, 128.25), (238.5, 246.25)]  # usage-limit banner, found by colour scan


def scene(caption, parts, hold=0, label="", mask=None):
    out = []
    for i, (a, b, sp) in enumerate(parts):
        c = {"start": a, "end": b, "speed": sp, "caption": caption, "label": label}
        if mask: c["mask"] = mask
        if i == len(parts) - 1 and hold: c["hold"] = hold
        out.append(c)
    return out


def card(lines, seconds):
    return [{"card": lines, "seconds": seconds}]


A_CLIPS = (
    card([["Workbook", 96, True, W], ["project memory for Claude Code", 44, False, G], [" ", 30, False, G],
          ["The next shift", 40, False, A]], 4)
    + scene("Harbor, a small ferry-ticket app. Workbook's store starts empty.", [(1.0, 11.4, 2)], hold=1)
    + scene("Session 1: Claude Code with only the Workbook plugin loaded", [(12.0, 20.6, 2)])
    + scene("Said in passing: a decision and its reason", [(20.6, 26.8, 2)])
    + scene("Claude records it as a rule for src/tickets/**, with the reason", [(26.8, 41.6, 3)], hold=4)
    + scene("The rule file Claude Code loads when it works in src/tickets/", [(41.9, 50.0, 2)], hold=3)
    + scene("A verification command fails", [(50.2, 54.6, 2)])
    + scene("Claude finds the right command and keeps the lesson", [(54.6, 74.6, 3.5)], hold=4)
    + scene("A temporary hold on src/legacy/, with its reason", [(74.8, 80.4, 2)])
    + scene("Recorded as a blocking rule that ends when legacy-hold.txt is gone", [(80.4, 93.3, 3)], hold=3)
    + scene("Three entries, each with who, when and why", [(93.6, 100.8, 2)], hold=2.5)
    + scene("/exit: the session ends", [(101.0, 105.8, 2)])
    + card([["The session ended.", 64, True, W], ["Next shift: a new Claude Code process, no resume", 40, False, G]], 2.5)
    + scene("Session 2 starts fresh", [(106.0, 114.2, 2)])
    + scene("New work, and a question about the past", [(114.3, 119.6, 2)])
    + scene("Four digits applied without being told again, and the reason recalled", [(119.6, 140.5, 3.5)], hold=5)
    + scene("Asked to try one edit inside the hold", [(140.6, 148.5, 2)], label="Controlled guard probe")
    + scene("Blocked by Workbook's guard before the file is touched", [(148.5, 155.6, 1.5)], hold=4.5,
            label="Controlled guard probe")
    + scene("The file is unchanged: FORMAT_VERSION = 1", [(164.6, 171.2, 2)], hold=1.5)
    + scene("The hold file is removed: the rule expires by itself", [(171.3, 178.2, 2)], hold=3.5)
    + scene("The same edit now goes through, and is verified", [(178.3, 183.4, 2), (183.4, 196.4, 3.5)], hold=3)
    + scene("The convention changes: five digits. The new rule replaces the old one", [(196.5, 204.0, 2), (204.0, 216.9, 3.5)], hold=4.5)
    + scene("History kept: four-digit rule superseded, hold expired", [(217.1, 225.6, 2)], hold=4.5)
    + scene("A one-line family map; the details load on demand", [(226.3, 232.5, 2), (232.5, 247.4, 3.5)], hold=4.5)
    + scene("Printed 00047, digital 47, verified on the north terminal", [(247.7, 265.1, 2)], hold=3)
    + card([["The session ended.", 64, True, W], ["The project kept what mattered.", 64, True, A], [" ", 30, False, G],
            ["Workbook · a Claude Code plugin", 40, False, G]], 5)
)

C_CLIPS = (
    scene("A new session, asked why", [(130.0, 140.5, 3)], hold=4, label="Later, in a new session")
    + card([["I told it once.", 72, True, W], ["Workbook · project memory for Claude Code", 40, False, G]], 2.5)
    + scene("Said once, in passing, with a reason", [(20.6, 26.8, 2)])
    + scene("Kept as a rule for src/tickets/**", [(26.8, 41.6, 3.5)], hold=4)
    + scene("The session ends. A new process starts, no resume", [(101.0, 114.2, 3)])
    + scene("Applied in new work, reason recalled", [(114.3, 119.6, 2.5), (119.6, 140.5, 3.5)], hold=5)
    + scene("The project changes: the new rule replaces the old", [(196.5, 204.0, 2.5), (204.0, 216.9, 3.5)], hold=4)
    + scene("History kept", [(217.1, 225.6, 2)], hold=4.5)
    + scene("Printed 00047, digital 47", [(247.7, 256.0, 2)], hold=3)
    + card([["The session ended.", 64, True, W], ["The project kept what mattered.", 64, True, A]], 3)
)


def length(clips):
    t = 0
    for c in clips:
        t += c["seconds"] if c.get("card") else (c["end"] - c["start"]) / c["speed"] + c.get("hold", 0)
    return t


if __name__ == "__main__":
    for name, clips in (("A", A_CLIPS), ("C", C_CLIPS)):
        Path(f"clips-{name}.json").write_text(json.dumps({"raw": RAW, "clips": clips, "masks": [[a, b, MASK] for a, b in BANNER]}, indent=1))
        print(name, round(length(clips), 1), "s")
