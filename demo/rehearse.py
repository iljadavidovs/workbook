#!/usr/bin/env python3
"""Headless rehearsal of the Harbor recording ("The next shift"), with the plugin loaded the way try-plugin loads it.

    python3 demo/rehearse.py <new take dir> <evidence dir> [--model sonnet]

Makes a fresh take with demo/new-take, then plays the prompt bank in order: Session 1 (P01, P02, P05), a new
process for Session 2 (P03, P06), the operator removes legacy-hold.txt and runs `wb check`, then P07, P04, P08.
Each step's stream-json transcript, a store snapshot and the app's outputs go to the evidence dir, which must be
outside the take. Uses the included Claude capacity of the logged-in CLI; nothing here calls a model itself.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WB = REPO / "solution" / "bin" / "wb"

PROMPTS = {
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
    "P08": "Group the ticket decisions and verifier lesson we acquired in this take into a tickets family. Keep "
           "their scopes and reasons. Show the short map, then only the current printed-ticket Entry.",
}

# (session label, prompt id or operator action)
PLAN = [("s1", "P01"), ("s1", "P02"), ("s1", "P05"),
        ("s2", "P03"), ("s2", "P06"),
        ("op", "rm legacy-hold.txt && wb check"),
        ("s2", "P07"), ("s2", "P04"), ("s2", "P08")]


def env():
    e = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_PLUGIN_DIRS"}
    e.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false")
    return e


def run(cmd, cwd, **kw):
    return subprocess.run(cmd, cwd=cwd, env=env(), capture_output=True, text=True, **kw)


def snapshot(take, out, label):
    store = run([str(WB), "list", "--all", "--json"], take).stdout
    (out / f"{label}-store.json").write_text(store)
    app = []
    for args in (["printed", "47"], ["duplicate", "47"], ["digital", "47"]):
        r = run([sys.executable, "harbor.py", *args], take)
        app.append(f"$ python3 harbor.py {' '.join(args)}  (exit {r.returncode})\n{r.stdout}{r.stderr}")
    r = run([sys.executable, "scripts/verify.py", "--terminal", "north"], take)
    app.append(f"$ python3 scripts/verify.py --terminal north  (exit {r.returncode})\n{r.stdout}{r.stderr}")
    (out / f"{label}-app.txt").write_text("\n".join(app))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("take")
    ap.add_argument("evidence")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--only", help="comma-separated step numbers to stop after, e.g. 3")
    opts = ap.parse_args()
    take, out = Path(opts.take).resolve(), Path(opts.evidence).resolve()
    out.mkdir(parents=True, exist_ok=True)
    made = subprocess.run([str(REPO / "demo" / "new-take"), str(take)], capture_output=True, text=True)
    if made.returncode:
        sys.exit(made.stdout + made.stderr)
    sessions = {}
    snapshot(take, out, "00-start")
    for n, (who, step) in enumerate(PLAN, 1):
        label = f"{n:02d}-{who}-{step.split()[0] if who == 'op' else step}"
        if who == "op":
            r = run(["bash", "-c", step.replace("wb check", str(WB) + " check")], take)
            (out / f"{label}.txt").write_text(f"$ {step}\n{r.stdout}{r.stderr}(exit {r.returncode})\n")
        else:
            cmd = ["claude", "-p", PROMPTS[step], "--output-format", "stream-json", "--verbose",
                   "--model", opts.model, "--setting-sources", "project,local",
                   "--permission-mode", "acceptEdits", "--allowedTools", "Bash",
                   "--plugin-dir", str(REPO / "solution")]
            if who in sessions:
                cmd += ["--resume", sessions[who]]
            r = run(cmd, take, timeout=900)
            (out / f"{label}.jsonl").write_text(r.stdout)
            for line in r.stdout.splitlines():
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if ev.get("type") == "result":
                    sessions[who] = ev.get("session_id") or sessions.get(who)
                    (out / f"{label}-answer.md").write_text(ev.get("result") or "")
        snapshot(take, out, label)
        print(label, "done", flush=True)
        if opts.only and str(n) == opts.only:
            break


if __name__ == "__main__":
    main()
