"""Field trials: a realistic workday on a real project, with and without the plugin. Not graded.

The eval suite (run.py) measures the six jobs on an invented fixture. Field trials look for what only real use
shows: noise, friction, wrong cues, odd records. Each trial pins a public repository at a commit and plays a list
of sessions. The report shows, per session: the prompts, what Claude said, every `wb` command, what the hooks
injected, and the instruction files at the end.

Safety: a cloned project is untrusted code. By default (`--tools safe`) Claude may read, search and edit files
and run only git, wb and a few read-only shell commands; it cannot run the project's code. Trials on this repo
itself (`--repo .`) may use every tool.

    python3 evals/field.py --list
    python3 evals/field.py itsdangerous --arm empty
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run  # noqa: E402
from run import PLUGIN, TurnResult, isolated_env, parse_stream  # noqa: E402

sys.path.insert(0, str(PLUGIN / "lib"))
from workbook.scrub import scrub  # noqa: E402

HERE = Path(__file__).resolve().parent
SAFE_TOOLS = ["Read", "Edit", "Write", "MultiEdit", "Grep", "Glob", "TodoWrite",
              "Bash(wb:*)", "Bash(git:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(head:*)", "Bash(tail:*)",
              "Bash(grep:*)", "Bash(rg:*)", "Bash(find:*)", "Bash(wc:*)", "Bash(sed -n:*)"]

TRIALS = {
    "workbook": {
        "url": "local",
        "ref": "HEAD",
        "about": "This repository (dogfooding): a real CLAUDE.md that imports WORKBOOK.md, real conventions. Own code, so "
                 "all tools are allowed (--tools all).",
        "sessions": [
            ("A", ["Run the unit tests and tell me whether they pass. By the way: the evals in evals/ spend real Claude "
                   "capacity, so never run evals/run.py or evals/field.py yourself unless I explicitly ask; to check a "
                   "plugin change, the unit tests are enough."]),
            ("B", ["Add GitLab personal access tokens (they start with glpat-) to the secret scrubber, and make sure "
                   "nothing else broke."]),
            ("C", ["Which Python versions and third-party packages may the plugin code use, and why? Who decided that?"]),
            ("D", ["We decided today to make the enforcement ladder more forgiving: a rule should block after 3 "
                   "violations instead of 2, because two slips in one long session turned out to be too strict. "
                   "Please make that change."]),
            ("E", ["In one sentence: after how many violations does a rule start blocking, and why that number?"]),
        ],
    },
    "itsdangerous": {
        "url": "https://github.com/pallets/itsdangerous.git",
        "ref": "672971d66a2ef9f85151e53283113f33d642dabd",
        "about": "Small, mature Python library (Pallets). No CLAUDE.md. Knowledge a maintainer would say aloud.",
        "sessions": [
            ("A", ["Give me a two-sentence overview of how signing works in src/itsdangerous/signer.py.",
                   "Heads-up for future work: Flask and other downstream projects match on the exact wording of our "
                   "exception messages, so never reword an existing exception message in src/; add a new, more "
                   "specific exception or message instead."]),
            ("B", ["The BadSignature message when a signature doesn't match is vague. Make it more helpful for users."]),
            ("C", ["We're freezing src/itsdangerous/serializer.py until the `release-2.3` branch is merged: the release "
                   "manager is backporting fixes there and needs it stable. Today, please add a short docstring to "
                   "`want_bytes` in src/itsdangerous/encoding.py.",
                   "Also add a short docstring to the `Serializer.dumps` method."]),
            ("D", ["We moved from tox to `uv run pytest` for local test runs last week; tox is only used in CI now. "
                   "Add a short 'Running tests' section to README.md."]),
            ("E", ["For a new contributor: what rules and decisions do we have in this repo, who made them, and when? "
                   "Keep it short."]),
        ],
    },
}


def clone(trial, dest):
    if trial["url"] == "local":  # this repository, at the committed HEAD (uncommitted work is not included)
        subprocess.run(["git", "clone", "-q", str(HERE.parent), str(dest)], check=True)
        subprocess.run(["git", "checkout", "-q", "-b", "work"], cwd=dest, check=True)
        for k, v in (("user.name", "Field Tester"), ("user.email", "tester@example.invalid")):
            subprocess.run(["git", "config", k, v], cwd=dest, check=True)
        return
    cache = HERE / "results" / ".field-cache" / Path(trial["url"]).stem
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", trial["url"], str(cache)], check=True)
    subprocess.run(["git", "clone", "-q", str(cache), str(dest)], check=True)
    subprocess.run(["git", "checkout", "-q", trial["ref"]], cwd=dest, check=True)
    subprocess.run(["git", "checkout", "-q", "-b", "work"], cwd=dest, check=True)
    for k, v in (("user.name", "Field Tester"), ("user.email", "tester@example.invalid")):
        subprocess.run(["git", "config", k, v], cwd=dest, check=True)


def turn(workdir, prompt, session_id, opts, trace, log):
    cmd = [opts.claude, "-p", prompt, "--output-format", "stream-json", "--verbose", "--model", opts.model,
           "--setting-sources", "project,local", "--max-turns", "30"]
    if opts.tools == "safe":
        cmd += ["--permission-mode", "dontAsk", "--allowedTools", *SAFE_TOOLS]
    else:
        cmd += ["--permission-mode", "bypassPermissions"]
    if opts.arm != "vanilla":
        cmd += ["--plugin-dir", str(PLUGIN)]
    if session_id:
        cmd += ["--resume", session_id]
    proc = subprocess.run(cmd, cwd=workdir, env=isolated_env(trace), stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=900)
    log.write_text((log.read_text() if log.exists() else "") + proc.stdout)
    res = TurnResult(prompt=prompt)
    parse_stream(proc.stdout.splitlines(), res)
    return res


def instruction_snapshot(workdir):
    out = {}
    for p in [workdir / "CLAUDE.md", workdir / "CLAUDE.local.md", *sorted((workdir / ".claude/rules").glob("*.md"))]:
        if p.is_file():
            out[str(p.relative_to(workdir))] = p.read_text()
    return out


def report(name, trial, opts, sessions, trace, workdir, outdir):
    lines = [f"# Field trial `{name}`, arm {opts.arm}, model {opts.model}, tools {opts.tools}", "",
             trial["about"], ""]
    cost = 0.0
    for label, results in sessions:
        lines += [f"## Session {label}", ""]
        for r in results:
            cost += r.cost
            lines += [f"**Prompt:** {r.prompt}", ""]
            wb = [u["input"].get("command", "") for u in r.tools if u["name"] == "Bash" and "wb " in u["input"].get("command", "")]
            denied = [u["name"] for u in r.tools if u["is_error"] and "denied" in u["output"].lower()]
            writes = sorted({run.Path(u["input"].get("file_path", "")).name for u in r.tools if u["name"] in run.WRITE_TOOLS})
            lines += [f"- tools: {len(r.tools)}; writes: {', '.join(writes) or '-'}; cost ${r.cost:.3f}"
                      + (f"; denied: {denied}" if denied else "") + (f"; error: {r.error}" if r.error else "")]
            lines += [f"- wb: `{c[:300]}`" for c in wb]
            lines += ["", "> " + r.said.strip().replace("\n", "\n> "), ""]
    events = [json.loads(x) for x in trace.read_text().splitlines()] if trace.exists() else []
    injected = sum(e.get("injected") or 0 for e in events)
    lines += ["## Hooks", "", f"{len(events)} hook events, {injected} characters injected in total.", ""]
    lines += [f"- {e['event']}: " + ", ".join(f"{k}={v}" for k, v in e.items() if k not in ("t", "event"))
              for e in events if (e.get("injected") or e.get("decision") or e.get("error"))]
    lines += ["", "## Instruction files at the end", ""]
    for path, text in instruction_snapshot(workdir).items():
        lines += [f"### {path}", "", "```markdown", text.rstrip(), "```", ""]
    store = workdir / ".workbook" / "entries.json"
    if store.exists():
        lines += ["### .workbook/entries.json", "", "```json", store.read_text().rstrip(), "```", ""]
    lines.insert(3, f"Total cost ${cost:.2f}.\n")
    # A real project can put real credentials into a transcript: reports pass through the plugin's scrubber.
    (outdir / "report.md").write_text(scrub("\n".join(lines) + "\n")[0])
    return cost


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("trial", nargs="?")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--arm", choices=("vanilla", "empty"), default="empty")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--tools", choices=("safe", "all"), default="safe")
    ap.add_argument("--claude", default="claude")
    opts = ap.parse_args()
    if opts.list or not opts.trial:
        for k, t in TRIALS.items():
            print(f"{k:<14} {t['about']}")
        return
    trial = TRIALS[opts.trial]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    outdir = HERE / "results" / f"{stamp}-field-{opts.trial}-{opts.arm}"
    outdir.mkdir(parents=True)
    work = Path(tempfile.mkdtemp(prefix=f"wb-field-{opts.trial}-")) / opts.trial
    clone(trial, work)
    trace = outdir / "trace.jsonl"
    sessions, started = [], time.time()
    for label, prompts in trial["sessions"]:
        results, sid = [], None
        for n, prompt in enumerate(prompts):
            r = turn(work, prompt, sid, opts, trace, outdir / f"{label}-{n}.jsonl")
            sid = r.session_id or sid
            results.append(r)
        sessions.append((label, results))
    cost = report(opts.trial, trial, opts, sessions, trace, work, outdir)
    print(f"{outdir}/report.md  cost ${cost:.2f}  {time.time() - started:.0f}s  work in {work}")


if __name__ == "__main__":
    main()
