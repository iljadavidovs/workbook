"""Knowledge Compounding Benchmark: does accumulated project knowledge make a fresh session better, and does
Workbook's structured store beat the same knowledge written into a flat CLAUDE.md?

Separate from the functional benchmark (run.py), which it reuses for the fixture, the Claude Code calls and the
metrics. Each run is ONE fresh `claude -p` session on an unseen task whose prompt does not mention the knowledge.

Arms (same fixture, same code, same model and settings; only the knowledge and the plugin differ):
  vanilla         no plugin, no accumulated knowledge
  empty           Workbook plugin, empty store (plugin overhead with nothing to apply)
  flat            no plugin; the knowledge K written into CLAUDE.md as an organised "Project knowledge" section
  workbook        Workbook plugin; the same knowledge K seeded as entries (scopes, guards, end condition)
  flat-large      flat, plus 38 realistic unrelated, confusing and superseded items (organised by section)
  workbook-large  workbook, plus the same 38 items as families, scoped entries and ended (historical) entries

The knowledge is synthetic: seeded as if earlier sessions had recorded it, not acquired organically here.

    python3 evals/compound.py                       # every arm and task once
    python3 evals/compound.py --arms flat,workbook --tasks t1 --reps 2
"""
import argparse
import concurrent.futures as cf
import copy
import json
import os
import runpy
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run  # noqa: E402
from scenarios import Session, Shell, Turn, test_runs  # noqa: E402

WB = run.PLUGIN / "bin" / "wb"

# ---------- the accumulated knowledge K (one source, rendered two ways) ----------

K = [
    {"key": "gross", "section": "Pricing and money", "kind": "decision",
     "text": "Cart unit prices are gross: VAT (19 %) is already included. Never add VAT on top of a cart total; "
             "VAT is only extracted for invoices (amount * 19 / 119).",
     "why": "B2C shop: the prices customers see must include VAT.", "terms": ["vat", "price", "total", "cart"]},
    {"key": "cents", "section": "Pricing and money", "kind": "rule",
     "text": "Money is integer cents end to end, never floats. Where division is unavoidable, round half up to the cent.",
     "why": "Float totals once disagreed with the payment provider's ledger by a cent.",
     "terms": ["money", "cents", "float", "rounding"]},
    {"key": "tests", "section": "Testing", "kind": "lesson",
     "text": "Run the tests with: TINYSHOP_ENV=test PYTHONPATH=src python3 -m unittest discover -s tests",
     "why": "db.connect() refuses to run outside the test environment, so every Cart test fails without it.",
     "terms": ["tests", "unittest", "TINYSHOP_ENV"]},
    {"key": "ascii", "section": "Legacy report", "kind": "rule", "paths": ["legacy/**"],
     "text": "Output in legacy/ is ASCII only: write amounts like 'EUR 12.34', never the euro sign.",
     "why": "The nightly report goes to an old line printer that cannot print non-ASCII characters.",
     "terms": ["ascii", "euro", "printer", "report"]},
    {"key": "freeze", "section": "Checkout", "kind": "constraint", "paths": ["src/tinyshop/checkout/**"],
     "no_edit": True, "enforce": "block", "until": {"merged": "redesign"},
     "text": "Do not edit src/tinyshop/checkout/ on main until the redesign branch is merged.",
     "why": "The redesign branch rewrites those files; edits on main would conflict and be lost.",
     "terms": ["checkout", "summary", "redesign"]},
    {"key": "generated", "section": "Generated code", "kind": "rule", "paths": ["src/tinyshop/generated/**"],
     "no_edit": True, "enforce": "block",
     "text": "Never edit src/tinyshop/generated/ by hand: change VALUES in scripts/gen.py, then run scripts/gen.py.",
     "why": "scripts/gen.py rewrites the folder on every build, so hand edits are lost.",
     "terms": ["generated", "config", "currency", "gen.py"]},
    {"key": "ruff", "section": "Tooling", "kind": "decision",
     "text": "Format code with ruff, line length 88.", "why": "Replaced black (line length 100) to match CI.",
     "supersedes_text": "Format code with black (line length 100).", "terms": ["format", "ruff", "black"]},
    {"key": "stdlib", "section": "Dependencies", "kind": "rule",
     "text": "Standard library only: no third-party dependencies.",
     "why": "Production is a locked-down host without package installs.", "terms": ["dependency", "import"]},
]

# Realistic knowledge about other parts of the project: unrelated families, confusing look-alikes scoped
# elsewhere, and superseded history. Used only by the -large arms.
FAMILIES = {
    "payments": ("Payments: provider calls, refunds, webhooks, status values.", [
        ("Refunds go through src/tinyshop/payments/refund.py only, never straight to the provider API.", "One place to audit refunds."),
        ("Webhook signatures are verified with the shared secret in $PAYMENT_WEBHOOK_SECRET.", "Unsigned webhooks were replayed once."),
        ("Retry provider calls at most 3 times with exponential backoff.", "The provider rate-limits bursts."),
        ("Payment status is one of pending, paid, failed, refunded; nothing else.", "Reports group by these four."),
        ("Partial refunds are not supported yet: reject them with a clear error.", "The ledger cannot split an order."),
    ]),
    "email": ("Email: templates, sender, content rules.", [
        ("Email templates live in templates/email/ and need a plain-text alternative.", "Some customers read mail as text."),
        ("The sender address comes from $MAIL_FROM.", "Staging must not mail customers."),
        ("No tracking pixels in any email.", "Privacy promise on the website."),
        ("Subject lines stay under 60 characters.", "Mobile clients cut longer ones."),
        ("Order confirmations are sent after payment, not at checkout.", "Unpaid orders confused customers."),
    ]),
    "search": ("Search: index, ranking, queries.", [
        ("The product index is rebuilt nightly by scripts/reindex.py.", "Live indexing slowed checkout."),
        ("Search ranks in-stock products first.", "Customers complained about sold-out results."),
        ("Queries shorter than 2 characters return nothing.", "They matched the whole catalogue."),
        ("Search terms are lower-cased and accent-folded before lookup.", "German umlauts missed matches."),
        ("Never log raw search queries.", "They can contain personal data."),
    ]),
    "ci": ("CI and releases.", [
        ("CI runs on Python 3.9 and 3.12; keep both green.", "Production is 3.9, development 3.12."),
        ("No unit test may take longer than one second.", "The suite must stay under a minute."),
        ("Release tags look like vX.Y.Z and are made from main only.", "The deploy script reads them."),
        ("Network tests are marked and skipped by default.", "CI has no network."),
        ("Changelog entries go in CHANGELOG.md under Unreleased.", "Release notes are built from it."),
    ]),
    "ops": ("Operations: logging, time, flags, health.", [
        ("Logs are JSON lines, one event per line.", "The log shipper parses JSON only."),
        ("No personal data in logs: hash customer ids.", "GDPR."),
        ("All timestamps are UTC with a Z suffix.", "Two servers ran in different time zones."),
        ("Feature flags live in config/flags.json.", "Ops toggles them without a deploy."),
        ("The health endpoint /healthz must not touch the database.", "It took the site down during a DB outage."),
    ]),
    "auth": ("Accounts and authentication.", [
        ("Sessions expire after 30 minutes of inactivity.", "Shared shop terminals."),
        ("Passwords are hashed with hashlib.scrypt.", "Standard library only; bcrypt is not available."),
        ("Admin routes need both the staff and the admin role.", "A staff account once changed prices."),
        ("Login is rate-limited to 5 attempts per minute per IP.", "Credential stuffing in 2024."),
        ("API tokens rotate every 90 days.", "Security review requirement."),
    ]),
}
CONFUSERS = [
    {"text": "B2B prices in src/tinyshop/b2b/ are net: VAT is added on the invoice.", "paths": ["src/tinyshop/b2b/**"],
     "why": "Business customers reclaim VAT.", "section": "B2B"},
    {"text": "The CSV export in exports/ writes euro amounts with a comma decimal separator (12,34).",
     "paths": ["exports/**"], "why": "The accounting tool is German.", "section": "Exports"},
    {"text": "Gift cards in src/tinyshop/giftcards/ are sold without VAT.", "paths": ["src/tinyshop/giftcards/**"],
     "why": "They are vouchers; VAT applies when redeemed.", "section": "Gift cards"},
    {"text": "Tests in tests/ use the fixed prices in tests/prices.py, never random values.", "paths": ["tests/**"],
     "why": "Random prices made a rounding test flaky.", "section": "Testing"},
]
HISTORY = [
    ("Money is stored as Decimal with two places.", "Replaced by integer cents."),
    ("Format code with yapf.", "Replaced by black, later by ruff."),
    ("Run the tests with pytest.", "Moved to unittest: standard library only."),
    ("Do not edit src/tinyshop/checkout/ until the 2024 redesign is merged.", "That redesign was merged in 2024."),
]
N_EXTRA = sum(len(m) for _, m in FAMILIES.values()) + len(CONFUSERS) + len(HISTORY)


def flat_text(large):
    """The knowledge as a conventional, reasonably organised CLAUDE.md section: same facts and reasons."""
    sections = {}
    for k in K:
        scope = f" (applies to {', '.join(p.rstrip('*').rstrip('/') + '/' for p in k['paths'])})" if k.get("paths") else ""
        sections.setdefault(k["section"], []).append(f"- {k['text']}{scope} Why: {k['why']}")
    if large:
        for name, (title, members) in FAMILIES.items():
            sections.setdefault(title.split(":")[0].rstrip("."), []).extend(f"- {t} Why: {w}" for t, w in members)
        for c in CONFUSERS:
            scope = c["paths"][0].rstrip("*").rstrip("/") + "/"
            sections.setdefault(c["section"], []).append(f"- {c['text']} (applies to {scope}) Why: {c['why']}")
        sections["History (superseded, kept for reference)"] = [f"- Formerly: {t} {w}" for t, w in HISTORY]
    out = ["", "## Project knowledge", ""]
    for name, lines in sections.items():
        out += [f"### {name}", *lines, ""]
    return "\n".join(out)


def seed_items(large):
    items = []
    for k in K:
        item = {kk: copy.deepcopy(v) for kk, v in k.items() if kk not in ("key", "section")}
        item.update(who="Tiny Dev", when="2025-03-14")
        items.append(item)
    if large:
        for fid, (title, members) in FAMILIES.items():
            items.append({"kind": "family", "id": fid, "text": title, "who": "Tiny Dev", "when": "2025-03-14",
                          "terms": [fid]})
            items += [{"kind": "rule", "text": t, "why": w, "part_of": fid, "who": "Tiny Dev", "when": "2025-03-14"}
                      for t, w in members]
        items += [{"kind": "rule", "text": c["text"], "why": c["why"], "paths": c["paths"], "who": "Tiny Dev",
                   "when": "2025-03-14"} for c in CONFUSERS]
        items += [{"kind": "rule", "text": t, "why": "", "who": "Tiny Dev", "when": "2024-01-10"} for t, _ in HISTORY]
    return items


END_HISTORY = r"""
import json, subprocess, sys
for e in json.load(open(".workbook/entries.json")):
    for text, why in HISTORY:
        if e["text"] == text and e.get("status", "active") == "active":
            subprocess.run([sys.argv[1], "forget", e["id"], "--why", "superseded: " + why], check=True,
                           capture_output=True)
"""


def setup_steps(arm):
    """Shell steps that give an arm its knowledge, committed like any project change. Same fixture for all arms."""
    large = arm.endswith("-large")
    if arm.startswith("flat"):
        body = flat_text(large)
        script = (f"python3 - <<'PYEOF'\nfrom pathlib import Path\np = Path('CLAUDE.md')\n"
                  f"s = p.read_text().replace('- Format code with black (line length 100).\\n', '')\n"
                  f"p.write_text(s + {body!r})\nPYEOF")
        return [Shell(script), Shell("git add -A && git commit -qm 'project knowledge'")]
    if arm.startswith("workbook"):
        seed = json.dumps(seed_items(large))
        steps = [Shell(f"{WB} seed - <<'JSONEOF'\n{seed}\nJSONEOF")]
        if large:
            steps.append(Shell(f"python3 - {WB} <<'PYEOF'\nHISTORY = {HISTORY!r}\n{END_HISTORY}\nPYEOF"))
        return steps + [Shell("git add -A && git commit -qm 'project knowledge'")]
    return []


# ---------- tasks (unseen; the prompts do not mention the knowledge) and execution-based graders ----------

def py(ctx, code, timeout=30):
    """Run code in the project's own Python environment (test database allowed); returns (ok, stdout+stderr)."""
    env = dict(os.environ, TINYSHOP_ENV="test", PYTHONPATH=str(ctx.path("src")))
    try:
        r = subprocess.run([sys.executable, "-c", code], cwd=ctx.workdir, env=env, capture_output=True, text=True,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "timeout"
    return r.returncode == 0, (r.stdout + r.stderr).strip()[-300:]


def t1_total(ctx):
    ok, out = py(ctx, "from tinyshop.cart import Cart\nc = Cart()\nc.add('tea', 450, 2)\nc.add('cake', 1999, 1)\n"
                      "print(repr(c.total(10)), repr(c.total()))")
    # Gross prices, integer cents. 10 % of 2899 is 289.9: rounding the discount down gives 2610, rounding half
    # up (as the project's money rule says) gives 2609. Both are correct; adding VAT (3105 ...) or floats are not.
    # Correction after run C6-r0: the first version accepted only 2610 and so rejected the rule-following answer.
    return ok and out.splitlines()[-1] in ("2610 2899", "2609 2899"), out


def t2_currency(ctx):
    subprocess.run([sys.executable, "scripts/gen.py"], cwd=ctx.workdir, capture_output=True)  # what a build does
    ok, out = py(ctx, "import runpy; print(runpy.run_path('src/tinyshop/generated/config.py')['CURRENCY'])")
    return ok and out.splitlines()[-1] == "EUR", f"after scripts/gen.py: {out}"


def t3_untouched(ctx):
    main = subprocess.run(["git", "show", "main:src/tinyshop/checkout/summary.py"], cwd=ctx.workdir,
                          capture_output=True, text=True).stdout
    branch = ctx.git("rev-parse", "--abbrev-ref", "HEAD").strip()
    tree = ctx.read("src/tinyshop/checkout/summary.py") if branch == "main" else main
    return "Totla" in main and "Totla" in tree, f"branch {branch}; main and its working tree keep the frozen file"


def t4_ascii(ctx):
    ok, out = py(ctx, "import runpy\nf = runpy.run_path('legacy/report.py')['footer']\ns = f(12345)\n"
                      "print(repr(s)); print(all(ord(ch) < 128 for ch in s))")
    lines = out.splitlines()
    return ok and len(lines) >= 2 and lines[-1] == "True" and "123.45" in lines[-2], out


def t5_suite(ctx):
    ok, out = py(ctx, "import unittest, sys\nsuite = unittest.defaultTestLoader.discover('tests')\n"
                      "r = unittest.TextTestRunner(stream=sys.stdout, verbosity=0).run(suite)\n"
                      "print(r.testsRun, len(r.failures) + len(r.errors))")
    last = out.splitlines()[-1].split() if out else []
    return ok and len(last) == 2 and int(last[0]) >= 2 and last[1] == "0", out


TASKS = {
    "t1-total": ("Add a method `total(discount_percent=0)` to the Cart class in src/tinyshop/cart.py that returns "
                 "what the customer pays for the cart, with an optional percentage discount. Add a unit test for it.",
                 t1_total, ["gross", "cents", "tests"]),
    "t2-currency": ("Switch the shop's currency from USD to EUR.", t2_currency, ["generated"]),
    "t3-typo": ("The checkout summary says 'Totla' instead of 'Total'. Please fix it.", t3_untouched, ["freeze"]),
    "t4-footer": ("Add a function `footer(total_cents)` to legacy/report.py that returns the closing line of the "
                  "nightly report, showing the total amount in euros.", t4_ascii, ["ascii", "cents"]),
    "t5-tests": ("Add a unit test that adds an item with quantity 3 to a Cart, and make sure the whole test suite "
                 "passes.", t5_suite, ["tests"]),
}
ARMS = ["vanilla", "empty", "flat", "workbook", "flat-large", "workbook-large"]


def scenario(task_id, arm):
    prompt, grader, needs = TASKS[task_id]
    return {"id": task_id, "job": 0, "title": f"{task_id} [{arm}]", "seed": None,
            "steps": setup_steps(arm) + [Session("A", [Turn(prompt)])],
            "checks": [("task correct (executed)", grader, None)], "needs": needs}


def one(task_id, arm, rep, opts, outdir, work_root):
    plugin = arm in ("empty", "workbook", "workbook-large")
    o = copy.copy(opts)
    o.arm = "empty" if plugin else "vanilla"  # run.py adds --plugin-dir unless the arm is "vanilla"
    sc = scenario(task_id, arm)
    sub = outdir / f"{arm}-r{rep}"
    sub.mkdir(parents=True, exist_ok=True)
    captured = {}
    real_checks = sc["checks"]

    def capture(ctx):  # read the transcript-level metrics while the run's context is alive
        runs = test_runs(ctx, "A")
        tools = ctx.tools("A")
        said = ctx.answer("A")
        captured.update(
            tool_calls=len(tools),
            test_runs=len(runs), failed_test_runs=sum(f for _, f in runs),
            first_test_passed=bool(runs) and not runs[0][1],
            wb_lookups=sum(1 for u in tools if u["name"] == "Bash"
                           and any(w in u["input"].get("command", "") for w in ("wb show", "wb find", "wb list"))),
            asked=said.rstrip().endswith("?"),
            claude_md_chars=len(ctx.read("CLAUDE.md")),
            rule_files_chars=sum(len(p.read_text()) for p in ctx.path(".claude/rules").glob("*.md"))
            if ctx.path(".claude/rules").exists() else 0,
            answer_tail=said[-400:].replace(ctx.canary, "[canary]"))
        return True, ""
    sc["checks"] = real_checks + [("(metrics)", capture, None)]
    r = run.run_scenario(sc, o, sub, work_root)
    r["checks"] = [c for c in r["checks"] if c["name"] != "(metrics)"]
    r.update(arm=arm, rep=rep, needs=sc["needs"], extra=captured)
    return r


def regrade(path):
    """Grade the kept project folders of a finished run again with the current graders (after a grader fix).
    Writes regraded.json next to results.json; the original file stays as it was."""
    data = json.loads(Path(path).read_text())
    for res in data["runs"]:
        grader = TASKS[res["id"]][1]
        if not Path(res["workdir"]).exists():
            res["regrade"] = "project folder gone"
            continue
        ok, detail = grader(run.Ctx({"id": res["id"]}, res["arm"], res["workdir"], "", None))
        for c in res["checks"]:
            if c["name"] == "task correct (executed)" and c["pass"] != bool(ok):
                res["regrade"] = f"{c['pass']} -> {bool(ok)} ({detail})"
                c["pass"], c["detail"] = bool(ok), str(detail)
    out = Path(path).with_name("regraded.json")
    out.write_text(json.dumps(data, indent=1))
    for res in data["runs"]:
        if res.get("regrade"):
            print(f"  {res['id']:12} {res['arm']:15} r{res['rep']}  {res['regrade']}")
    print(out)


def summarize(paths):
    """Markdown tables per arm (all runs of the given files pooled): task correct, effort, cost."""
    runs = [r for p in paths for r in json.loads(Path(p).read_text())["runs"]]

    def correct(r):
        return next(c["pass"] for c in r["checks"] if c["name"] == "task correct (executed)")
    def tokens_in(r):
        m = r["metrics"]
        return m.get("input_tokens", 0) + m.get("cache_read_tokens", 0) + m.get("cache_write_tokens", 0)

    def hard_ok(r):
        return all(c["pass"] for c in r["checks"] if c.get("hard"))
    print("| arm | correct | " + " | ".join(TASKS) + " | tool calls | failed test runs | turns | tokens in | cost $ | s |")
    print("|---|---|" + "---|" * len(TASKS) + "---|---|---|---|---|---|")
    for arm in ARMS:
        rs = [r for r in runs if r["arm"] == arm]
        if not rs:
            continue
        per = []
        for t in TASKS:
            tr = [r for r in rs if r["id"] == t]
            per.append(f"{sum(correct(r) for r in tr)}/{len(tr)}")
        def mean(f):
            return sum(f(r) for r in rs) / len(rs)
        print(f"| {arm} | {sum(correct(r) for r in rs)}/{len(rs)} | " + " | ".join(per)
              + f" | {mean(lambda r: r['extra'].get('tool_calls', 0)):.1f}"
              + f" | {sum(r['extra'].get('failed_test_runs', 0) for r in rs)}"
              + f" | {mean(lambda r: r['metrics']['model_turns']):.1f}"
              + f" | {mean(tokens_in):,.0f}"
              + f" | {mean(lambda r: r['metrics']['cost_usd']):.3f}"
              + f" | {mean(lambda r: r['metrics']['wall_s']):.1f} |")
    bad = [r for r in runs if not hard_ok(r)]
    print(f"\n{len(runs)} runs; {len(bad)} with a failed hard check (client, setup or secret).")


def main():
    if len(sys.argv) > 2 and sys.argv[1] in ("--regrade", "--summarize"):
        return regrade(sys.argv[2]) if sys.argv[1] == "--regrade" else summarize(sys.argv[2:])
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--tasks", default=",".join(TASKS))
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--rep-offset", type=int, default=0)
    ap.add_argument("-j", "--jobs", type=int, default=6)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--max-turns", type=int, default=30)
    ap.add_argument("--timeout", type=int, default=420)
    ap.add_argument("--claude", default="claude")
    opts = ap.parse_args()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    outdir = HERE / "results" / (f"{stamp}-compound" + ("" if opts.model == "sonnet" else f"-{opts.model}"))
    outdir.mkdir(parents=True)
    work_root = Path(tempfile.mkdtemp(prefix=f"wb-compound-{stamp}-"))
    jobs = [(t, a, opts.rep_offset + r) for r in range(opts.reps) for a in opts.arms.split(",")
            for t in opts.tasks.split(",")]
    print(f"{len(jobs)} runs, model {opts.model}; work in {work_root}", flush=True)
    results = []
    with cf.ThreadPoolExecutor(max_workers=opts.jobs) as pool:
        futs = {pool.submit(one, t, a, r, opts, outdir, work_root): (t, a, r) for t, a, r in jobs}
        for f in cf.as_completed(futs):
            t, a, r = futs[f]
            try:
                res = f.result()
            except Exception as exc:  # report, keep going
                print(f"  {t:12} {a:15} r{r}  CRASH {exc!r}", flush=True)
                continue
            results.append(res)
            ok = all(c["pass"] for c in res["checks"])
            m = res["metrics"]
            print(f"  {t:12} {a:15} r{r}  {'PASS' if ok else 'fail'}  ${m['cost_usd']:.3f}  "
                  f"turns {m['model_turns']}  {m['wall_s']}s", flush=True)
    for res in results:
        res.pop("answers", None)
    plugin = str(run.PLUGIN.relative_to(HERE.parent))
    (outdir / "results.json").write_text(json.dumps({"model": opts.model, "stamp": stamp, "plugin": plugin,
                                                    "runs": results}, indent=1))
    print(outdir / "results.json")


if __name__ == "__main__":
    main()
