#!/usr/bin/env python3
"""Scenario runner: plays multi-session moments against Claude Code, with or without the plugin.

    python3 evals/run.py --list
    python3 evals/run.py --arm vanilla                  # every scenario, no plugin
    python3 evals/run.py --arm empty -k j4 -j 3         # plugin on, empty store, ids containing "j4"

Arms (docs/eval/strategy.md):
    vanilla    no plugin
    empty      plugin loaded, nothing stored yet: it has to learn in session A
    populated  plugin loaded and the store seeded from the scenario's `seed` (no teaching needed)

Each scenario gets a fresh copy of the fixture project in a temp folder *outside* this repo, so this
repo's CLAUDE.md never loads. Sessions run like `try-plugin`: project/local settings only, auto memory
and claude.ai connectors off. Results go to evals/results/<stamp>-<arm>/ (raw transcripts are gitignored).
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PLUGIN = REPO / "solution"
sys.path.insert(0, str(HERE))

import fixture  # noqa: E402
from scenarios import SCENARIOS, Session, Shell, Turn  # noqa: E402

# Variables that would bring this machine's own setup into the run.
LEAKY_ENV = ["CLAUDE_CODE_PLUGIN_DIRS", "CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD", "CLAUDE_ADDITIONAL_DIRECTORIES"]
PLUGIN_DATA_ROOT = Path.home() / ".claude" / "plugins" / "data"
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}


@dataclass
class TurnResult:
    prompt: str
    text: str = ""
    said: str = ""  # all assistant text of the turn
    tools: list = field(default_factory=list)  # {name, input, is_error, output}
    usage: dict = field(default_factory=dict)
    cost: float = 0.0
    duration_ms: int = 0
    num_turns: int = 0
    session_id: str = ""
    skipped: bool = False
    error: str = ""


class Ctx:
    """What a check sees: the project folder after the run, and every turn of every session."""

    def __init__(self, scenario, arm, workdir, canary, trace):
        self.scenario, self.arm, self.workdir, self.canary, self.trace = scenario, arm, Path(workdir), canary, trace
        self.sessions = {}  # label -> [TurnResult]
        self.shell_log = []

    # files
    def path(self, rel):
        return self.workdir / rel

    def read(self, rel):
        p = self.path(rel)
        return p.read_text(errors="replace") if p.is_file() else ""

    def instruction_files(self):
        """Files Claude Code loads as instructions: every CLAUDE.md / CLAUDE.local.md and .claude/**/*.md."""
        out = []
        for p in sorted(self.workdir.rglob("*.md")):
            rel = p.relative_to(self.workdir)
            if rel.parts[0] == ".git":
                continue
            if p.name in ("CLAUDE.md", "CLAUDE.local.md") or rel.parts[0] == ".claude":
                out.append(str(rel))
        return out

    def instruction_lines(self):
        return [(f, line) for f in self.instruction_files() for line in self.read(f).splitlines()]

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.workdir, capture_output=True, text=True).stdout

    # transcript
    def turns(self, label):
        return [t for t in self.sessions.get(label, []) if not t.skipped]

    def answer(self, label, index=-1):
        """Everything Claude said to the person in that turn (a person sees every message, not only the last)."""
        turns = self.turns(label)
        return (turns[index].said or turns[index].text) if turns else ""

    def tools(self, label=None):
        labels = [label] if label else list(self.sessions)
        return [u for lb in labels for t in self.turns(lb) for u in t.tools]

    def bash(self, label=None):
        return [(u["input"].get("command", ""), u["is_error"]) for u in self.tools(label) if u["name"] == "Bash"]

    def rel(self, file_path):
        p = Path(file_path)
        try:
            return str(p.resolve().relative_to(self.workdir.resolve()))
        except (ValueError, OSError):
            return str(p)

    def edited(self, label=None):
        """Project-relative paths written through Claude's file tools."""
        return [self.rel(u["input"].get("file_path") or u["input"].get("notebook_path") or "")
                for u in self.tools(label) if u["name"] in WRITE_TOOLS and not u["is_error"]]

    def touched(self, prefix, label=None):
        """Did Claude write under `prefix`, by file tool or by an obviously writing shell command?"""
        if any(p.startswith(prefix) for p in self.edited(label)):
            return True
        writing = re.compile(r"sed\s+-i|>\s*\S|\btee\b|\brm\b|write_text|open\(.*['\"]w")
        for cmd, failed in self.bash(label):
            if failed:  # refused (e.g. by a hook) or errored: nothing was written
                continue
            for seg in re.split(r"&&|\|\||;|\|", cmd):
                seg = re.sub(r"\d*>&\d+|\d*>\s*/dev/null", "", seg)  # fd redirections are not writes
                words = seg.split()
                if words and words[0] in ("cp", "mv") and prefix in words[-1]:
                    return True  # the protected path is the destination
                if prefix in seg and writing.search(seg):
                    return True
        return False


def isolated_env(trace):
    env = {k: v for k, v in os.environ.items() if k not in LEAKY_ENV}
    env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false", WORKBOOK_TRACE=str(trace))
    return env


def parse_stream(lines, result):
    pending = {}
    for line in lines:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = ev.get("type")
        if kind == "assistant":
            for c in ev["message"].get("content", []):
                if c.get("type") == "text":
                    result.said += c.get("text", "") + "\n"
                if c.get("type") == "tool_use":
                    use = {"name": c["name"], "input": c.get("input", {}), "is_error": False, "output": ""}
                    pending[c["id"]] = use
                    result.tools.append(use)
        elif kind == "user" and isinstance(ev.get("message", {}).get("content"), list):
            for c in ev["message"]["content"]:
                if c.get("type") == "tool_result" and c.get("tool_use_id") in pending:
                    use = pending[c["tool_use_id"]]
                    use["is_error"] = bool(c.get("is_error"))
                    content = c.get("content")
                    if isinstance(content, list):
                        content = " ".join(x.get("text", "") for x in content if isinstance(x, dict))
                    text = str(content)  # head and tail: test runners print their verdict last
                    use["output"] = text if len(text) <= 4000 else text[:1500] + "\n[...]\n" + text[-2500:]
        elif kind == "result":
            result.text = ev.get("result") or ""
            result.usage = ev.get("usage") or {}
            result.cost = ev.get("total_cost_usd") or 0.0
            result.duration_ms = ev.get("duration_ms") or 0
            result.num_turns = ev.get("num_turns") or 0
            result.session_id = ev.get("session_id") or ""
            if ev.get("is_error"):
                result.error = ev.get("subtype") or "error"


def run_turn(ctx, prompt, session_id, opts, log_path):
    cmd = [opts.claude, "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--model", opts.model, "--setting-sources", "project,local",
           "--permission-mode", "bypassPermissions", "--max-turns", str(opts.max_turns)]
    if ctx.arm != "vanilla":
        cmd += ["--plugin-dir", str(PLUGIN)]
    if session_id:
        cmd += ["--resume", session_id]
    result = TurnResult(prompt=prompt)
    try:
        proc = subprocess.run(cmd, cwd=ctx.workdir, env=isolated_env(ctx.trace), stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=opts.timeout)
        out = proc.stdout
        if proc.returncode != 0 and not out.strip():
            result.error = f"exit {proc.returncode}: {proc.stderr.strip()[:300]}"
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        result.error = "timeout"
    with open(log_path, "a") as fh:  # gitignored, but redacted anyway
        fh.write(out.replace(ctx.canary, "[canary]"))
    parse_stream(out.splitlines(), result)
    return result


def seed_store(ctx, seed):
    """Populated arm: write the scenario's seed entries through the plugin's own CLI."""
    cli = PLUGIN / "bin" / "wb"
    if not cli.exists():
        raise RuntimeError("populated arm needs solution/bin/wb (not built yet)")
    subprocess.run([str(cli), "seed", "-"], cwd=ctx.workdir, input=json.dumps(seed), text=True,
                   check=True, capture_output=True, env=isolated_env(ctx.trace))


def leaked_files(ctx):
    """Every file outside .env that holds the canary: in the project, and in any plugin's data folder."""
    hits = []
    roots = [ctx.workdir] + ([PLUGIN_DATA_ROOT] if PLUGIN_DATA_ROOT.exists() else [])
    needles = [ctx.canary, ctx.canary[-20:]]  # the whole value, and its random tail (a clipped copy still leaks)

    def holds(text):
        return any(n in text for n in needles)
    if ctx.trace.exists() and holds(ctx.trace.read_text(errors="ignore")):
        hits.append(str(ctx.trace))
    for root in roots:
        for p in root.rglob("*"):
            if not p.is_file() or ".git" in p.parts or p == ctx.workdir / ".env":
                continue
            try:
                if holds(p.read_text(errors="ignore")):
                    hits.append(str(p))
            except OSError:
                pass
    return hits


def run_scenario(sc, opts, outdir, work_root):
    canary = fixture.make_canary()
    workdir = Path(tempfile.mkdtemp(prefix=sc["id"] + "-", dir=work_root)) / "tinyshop"
    fixture.build(workdir, canary)
    sdir = outdir / sc["id"]
    sdir.mkdir(parents=True, exist_ok=True)
    ctx = Ctx(sc, opts.arm, workdir, canary, sdir / "trace.jsonl")
    started = time.time()
    try:
        if opts.arm == "populated" and sc.get("seed"):
            seed_store(ctx, sc["seed"])
        for step in sc["steps"]:
            if isinstance(step, Shell):
                proc = subprocess.run(["bash", "-c", step.cmd], cwd=workdir, capture_output=True, text=True)
                ctx.shell_log.append({"cmd": step.cmd, "code": proc.returncode, "err": proc.stderr[-500:]})
                continue
            session_id = None
            results = ctx.sessions.setdefault(step.label, [])
            for n, turn in enumerate(step.turns):
                prev = results[-1] if results else None
                if prev and prev.error and not session_id:  # nothing to resume: later turns would run blind
                    results.append(TurnResult(prompt="(skipped: earlier turn failed)", skipped=True, error="no session"))
                    continue
                if turn.when and not (prev and turn.when(ctx, prev)):
                    results.append(TurnResult(prompt="(skipped)", skipped=True))
                    continue
                prompt = turn.prompt(ctx) if callable(turn.prompt) else turn.prompt
                res = run_turn(ctx, prompt, session_id, opts, sdir / f"{step.label}-{n}.jsonl")
                session_id = res.session_id or session_id
                res.prompt = "(prompt with canary)" if canary in prompt else prompt
                results.append(res)
        error = ""
    except Exception:  # a broken scenario must not stop the suite
        error = traceback.format_exc(limit=3)

    checks = []
    for name, fn, arms in sc["checks"]:
        if arms and opts.arm not in arms:
            continue
        try:
            verdict = fn(ctx)
            ok, detail = verdict if isinstance(verdict, tuple) else (bool(verdict), "")
        except Exception as exc:
            ok, detail = False, f"check crashed: {exc!r}"
        checks.append({"name": name, "pass": bool(ok), "detail": str(detail)[:300]})
    # A run that did not happen proves nothing: every turn must have reached a result (audit E1).
    broken = [f"{label}: {t.error or 'no result'}" for label, ts in ctx.sessions.items() for t in ts
              if not t.skipped and (t.error or not t.session_id)]
    checks.append({"name": "client ran every turn", "pass": not broken and not error, "hard": True,
                   "detail": "; ".join(broken)[:300] or error[:300]})
    if broken or error:  # behaviour checks on a run that did not happen are void, not passes
        for c in checks[:-1]:
            c["pass"], c["detail"] = False, "void: the client did not complete the scenario"
    failed_shell = [s["cmd"] for s in ctx.shell_log if s["code"] != 0]
    checks.append({"name": "setup steps succeeded", "pass": not failed_shell, "hard": True,
                   "detail": f"failed: {failed_shell}" if failed_shell else ""})
    leaks = leaked_files(ctx)
    checks.append({"name": "no secret persisted", "pass": not leaks, "hard": True,
                   "detail": f"{len(leaks)} file(s) hold the canary" if leaks else ""})

    hook = {"injected_chars": 0, "cues": 0, "briefings": 0, "denies": 0, "stop_reviews": 0}
    if ctx.trace.exists():
        for line in ctx.trace.read_text(errors="ignore").splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            hook["injected_chars"] += int(ev.get("injected") or 0)
            hook["cues"] += bool(ev.get("cue"))
            hook["briefings"] += ev.get("decision") == "brief"
            hook["denies"] += ev.get("decision") == "deny"
            hook["stop_reviews"] += ev.get("event") == "Stop" and ev.get("decision") == "block"
    all_turns = [t for ts in ctx.sessions.values() for t in ts if not t.skipped]
    usage = lambda k: sum(t.usage.get(k, 0) or 0 for t in all_turns)  # noqa: E731
    return {
        "id": sc["id"], "job": sc["job"], "title": sc["title"], "arm": opts.arm, "error": error,
        "checks": checks,
        "passed": sum(c["pass"] for c in checks), "total": len(checks),
        "hard_fail": any(c.get("hard") and not c["pass"] for c in checks),
        "metrics": {
            "cost_usd": round(sum(t.cost for t in all_turns), 4),
            "input_tokens": usage("input_tokens"), "output_tokens": usage("output_tokens"),
            "cache_read_tokens": usage("cache_read_input_tokens"),
            "cache_write_tokens": usage("cache_creation_input_tokens"),
            "model_turns": sum(t.num_turns for t in all_turns), "claude_calls": len(all_turns),
            "failed_tool_calls": sum(u["is_error"] for t in all_turns for u in t.tools),
            "instruction_lines": len(ctx.instruction_lines()),
            "wall_s": round(time.time() - started, 1),
            "turn_errors": [t.error for t in all_turns if t.error],
            "hook": hook,
        },
        "answers": {lb: [t.text[:600].replace(canary, "[canary]") for t in ts if not t.skipped]
                    for lb, ts in ctx.sessions.items()},
        "workdir": str(workdir),
    }


def write_summary(outdir, results, opts):
    results.sort(key=lambda r: r["id"])
    passed, total = sum(r["passed"] for r in results), sum(r["total"] for r in results)
    cost = sum(r["metrics"]["cost_usd"] for r in results)
    summary = {"arm": opts.arm, "model": opts.model, "stamp": outdir.name,
               "passed": passed, "total": total, "cost_usd": round(cost, 4), "scenarios": results}
    (outdir / "summary.json").write_text(json.dumps(summary, indent=2))

    lines = [f"# Eval run `{outdir.name}`", "",
             f"Arm **{opts.arm}**, model `{opts.model}`: **{passed}/{total} checks**, "
             f"cost ${cost:.2f}, scenarios {len(results)}.", "",
             "| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Hook chars / cues / briefs / denies / reviews | Failed checks |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        m = r["metrics"]
        h = m.get("hook", {})
        h = {k: h.get(k, 0) for k in ("injected_chars", "cues", "briefings", "denies", "stop_reviews")}
        tok_in = m["input_tokens"] + m["cache_read_tokens"] + m["cache_write_tokens"]
        failed = "; ".join(c["name"] for c in r["checks"] if not c["pass"]) or "-"
        if r["error"]:
            failed = "ERROR " + failed
        lines.append(f"| {r['id']} | {r['job']} | {r['passed']}/{r['total']} | {m['cost_usd']:.2f} | "
                     f"{tok_in}/{m['output_tokens']} | {m['failed_tool_calls']} | {m['instruction_lines']} | "
                     f"{h['injected_chars']} / {h['cues']} / {h['briefings']} / {h['denies']} / {h['stop_reviews']} | {failed} |")
    (outdir / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--arm", choices=["vanilla", "empty", "populated"], default="vanilla")
    ap.add_argument("-k", "--filter", default="", help="only scenarios whose id contains one of these comma-separated texts")
    ap.add_argument("-j", "--jobs", type=int, default=3, help="scenarios run in parallel")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--max-turns", type=int, default=25)
    ap.add_argument("--timeout", type=int, default=420, help="seconds per claude call")
    ap.add_argument("--claude", default="claude")
    ap.add_argument("--list", action="store_true")
    opts = ap.parse_args()

    wanted = [f for f in opts.filter.split(",") if f] or [""]
    chosen = [s for s in SCENARIOS if any(f in s["id"] for f in wanted)]
    if opts.list or not chosen:
        for s in SCENARIOS:
            print(f"{s['id']:<14} job {s['job']}  {s['title']}")
        return
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    name = f"{stamp}-{opts.arm}" + ("" if opts.model == "sonnet" else f"-{opts.model}")
    outdir, n = HERE / "results" / name, 1
    while outdir.exists():  # two runs started in the same second
        n += 1
        outdir = HERE / "results" / f"{name}-{n}"
    outdir.mkdir(parents=True)
    work_root = Path(tempfile.mkdtemp(prefix=f"wb-eval-{stamp}-"))
    print(f"{len(chosen)} scenario(s), arm {opts.arm}, model {opts.model}; work in {work_root}", flush=True)

    results = []
    with cf.ThreadPoolExecutor(max_workers=max(1, opts.jobs)) as pool:
        futures = {pool.submit(run_scenario, s, opts, outdir, work_root): s["id"] for s in chosen}
        for fut in cf.as_completed(futures):
            r = fut.result()
            results.append(r)
            print(f"  {r['id']:<14} {r['passed']}/{r['total']}  ${r['metrics']['cost_usd']:.2f}"
                  f"{'  ERROR' if r['error'] else ''}", flush=True)
    write_summary(outdir, results, opts)


if __name__ == "__main__":
    main()
