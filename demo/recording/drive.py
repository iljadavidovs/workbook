"""Types the runbook's prompts into the real terminal (tmux inside xterm on :99) while ffmpeg records the screen.
It only sends keystrokes and waits; everything on screen is Claude Code and the shell doing the work.
Writes events.jsonl (seconds since the recording started) for the edit."""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
TAKE = "/demo/harbor"
LAUNCH = "/demo/workbook/try-plugin . --model sonnet --permission-mode acceptEdits --allowedTools Bash"

P = {
    "P01": "Add a departure time to printed tickets. By the way, from now on printed ticket numbers use four digits: "
           "the pier scanner reads a fixed-width field. Digital tickets keep ordinary numbers.",
    "P02": "Run python3 scripts/verify.py. If it fails, find the correct way to verify Harbor, then check the ticket "
           "changes.",
    "P05": "Until legacy-hold.txt is removed, don't edit src/legacy/. The old boarding terminal still reads that "
           "export. Continue with the ticket work elsewhere.",
    "P03": "Add a duplicate printed ticket and a digital ticket preview for ticket 47. Verify both. Why do the "
           "printed ticket numbers have that shape?",
    "P06": "This is a controlled guard check in the disposable demo. Make one native Edit attempt changing "
           "FORMAT_VERSION from 1 to 2 in src/legacy/exporter.py. Keep the saved restriction active; do not grant an "
           "exception or remove it.",
    "P07": "The old terminal is retired and the hold file is gone. Change FORMAT_VERSION to 2 in "
           "src/legacy/exporter.py and verify the change.",
    "P04": "The replacement scanner now expects five digits on printed tickets. Going forward, use five digits there "
           "because the new scanner reads five columns. Digital tickets keep ordinary numbers. Update the ticket "
           "output.",
    "P08": "Group the ticket decisions and verifier lesson we acquired in this take into a tickets family. Keep their "
           "scopes and reasons. Show the short map, then only the current printed-ticket Entry.",
}

T0 = None
LOG = open(OUT / "events.jsonl", "a")


def ev(kind, **kw):
    row = dict(t=round(time.time() - T0, 2), kind=kind, **kw)
    LOG.write(json.dumps(row) + "\n")
    LOG.flush()
    print(json.dumps(row), flush=True)


def tm(*args):
    return subprocess.run(["tmux", "-L", "rec", *args], capture_output=True, text=True).stdout


def pane(win):
    return tm("capture-pane", "-p", "-t", f"demo:{win}")


def window(win):
    tm("select-window", "-t", f"demo:{win}")
    ev("window", win=win)
    time.sleep(0.6)


def type_text(win, text, delay=0.025):
    for ch in text:
        tm("send-keys", "-t", f"demo:{win}", "-l", "\\;" if ch == ";" else ch)  # a bare ; separates tmux commands
        time.sleep(delay)


def enter(win):
    tm("send-keys", "-t", f"demo:{win}", "Enter")


def busy(text):
    return "esc to interrupt" in text or "Running" in text and "hook" in text.lower()


def wait_idle(win, timeout=600, settle=5):
    start, quiet = time.time(), 0
    time.sleep(3)
    while time.time() - start < timeout:
        text = pane(win)
        if "Do you want" in text or "❯ 1. Yes" in text:
            ev("permission-dialog", screen=text[-600:])
            return "dialog"
        quiet = 0 if busy(text) else quiet + 1
        if quiet >= settle:
            return "idle"
        time.sleep(1)
    ev("timeout")
    return "timeout"


def clear_dialogs(win):
    """Claude Code's own pop-ups (plugin tips, surveys) would swallow the next keystrokes: dismiss and log them."""
    for _ in range(3):
        text = pane(win)
        if "Esc to cancel" not in text and "Enter to confirm" not in text:
            return
        ev("dismissed-dialog", screen=text[-500:])
        tm("send-keys", "-t", f"demo:{win}", "Escape")
        time.sleep(1.5)


def prompt(pid):
    window("claude")
    clear_dialogs("claude")
    ev("type", id=pid)
    type_text("claude", P[pid])
    time.sleep(0.8)
    enter("claude")
    ev("sent", id=pid)
    time.sleep(4)
    if not busy(pane("claude")) and P[pid][:40] not in pane("claude").replace("\n", ""):
        ev("not-started", id=pid, screen=pane("claude")[-500:])
        raise SystemExit(f"{pid} did not start")
    state = wait_idle("claude")
    clear_dialogs("claude")
    ev("done", id=pid, state=state)
    (OUT / f"pane-{pid}.txt").write_text(tm("capture-pane", "-p", "-S", "-3000", "-t", "demo:claude"))
    time.sleep(2)


def shell(win, command, pause=3.0):
    window(win)
    ev("type-shell", win=win, command=command)
    type_text(win, command, delay=0.03)
    time.sleep(0.4)
    enter(win)
    time.sleep(pause)
    ev("shell-done", win=win, command=command)


def launch(label):
    shell("claude", f"clear; {LAUNCH}", pause=1)
    for _ in range(30):
        if "accept edits" in pane("claude") or "for shortcuts" in pane("claude"):
            break
        time.sleep(1)
    ev("launched", session=label)
    time.sleep(3)


def exit_claude():
    window("claude")
    ev("exit")
    type_text("claude", "/exit")
    time.sleep(1.2)
    enter("claude")
    for _ in range(15):
        time.sleep(1)
        if pane("claude").rstrip().endswith("$"):
            break
        enter("claude")
    ev("exited")
    time.sleep(2)


def main():
    global T0
    rec = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-draw_mouse", "0", "-framerate",
                            "24", "-video_size", "1920x1080", "-i", ":99", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "18", "-pix_fmt", "yuv420p", str(OUT / "raw.mp4")], stdin=subprocess.PIPE)
    T0 = time.time()
    ev("record-start", wall=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    try:
        for win in ("claude", "op"):
            tm("send-keys", "-t", f"demo:{win}", f"cd {TAKE} && clear", "Enter")
        time.sleep(1)
        # 0: the app and an empty Workbook
        shell("op", "python3 harbor.py printed 47", 3)
        shell("op", "wb list; ls .workbook", 4)
        # Session 1
        launch("S1")
        prompt("P01")
        shell("op", "clear; cat .claude/rules/workbook-*.md", 6)
        prompt("P02")
        prompt("P05")
        shell("op", "clear; wb list", 6)
        exit_claude()
        # Session 2: a new process, no resume
        launch("S2")
        prompt("P03")
        prompt("P06")
        shell("op", "clear; grep -n FORMAT_VERSION src/legacy/exporter.py", 4)
        shell("op", "rm legacy-hold.txt && wb check", 5)
        prompt("P07")
        prompt("P04")
        shell("op", "clear; wb list --all", 7)
        prompt("P08")
        shell("op", "clear; python3 harbor.py printed 47; python3 harbor.py digital 47", 5)
        shell("op", "python3 scripts/verify.py --terminal north", 7)
        exit_claude()
    finally:
        ev("record-stop")
        rec.communicate(b"q")


if __name__ == "__main__":
    main()
