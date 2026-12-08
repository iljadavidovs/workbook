"""`wb`: the command Claude (or a person) uses to keep the project's Workbook.

    wb remember "<one-line rule>" --why "<reason>" [options]   record a decision, rule, constraint or lesson
    wb list [--all]                                              what is kept, and where it is projected
    wb forget <id> --why "<reason>"                              end an entry (kept in history)
    wb allow <id> --why "<the user's words>"                     exception the user asked for: this session, 10 min
    wb check                                                     run the lifecycle check now
"""
import argparse
import json
import re
import sys

from . import lifecycle
from .core import KINDS, Workbook, covered, normalize_paths, now, similarity, who_default
from .render import human_lines, instruction_files, remove_line, render

SIMILAR = 0.3  # word overlap from which an existing line counts as "the same subject"
COVERED = 0.4  # share of the new entry's words a line already holds: "already said there"


def _where(e):
    return f".claude/rules/workbook-{e['id']}.md" if e.get("paths") else "CLAUDE.md (workbook block)"


def related(wb, text):
    """Existing active entries and human-written instruction lines on the same subject."""
    out = []
    for e in wb.active():
        s = similarity(text, e["text"])
        if s >= SIMILAR or covered(text, e["text"]) >= COVERED:
            out.append((s, e["id"], e["text"]))
    for path in instruction_files(wb.root):
        rel = str(path.relative_to(wb.root))
        for n, line in human_lines(path):
            # A line may hold several facts ("Plain code; stdlib only; no install"), or be a table row.
            clauses = [c for c in re.split(r"[;|]", line) if c.strip()]
            s = max([similarity(text, line)] + [similarity(text, c) for c in clauses])
            if s >= SIMILAR or covered(text, line) >= COVERED:
                out.append((s, f"{rel}:{n}", line.strip()))
    return sorted(out, reverse=True)[:5]


def _line_ref_ok(wb, ref):
    rel, _, num = ref.rpartition(":")
    path = wb.root / rel
    return bool(rel) and num.isdigit() and path.is_file() and int(num) in dict(human_lines(path))


def replace_ref(wb, ref, by_id):
    """End an entry, or delete a person's line (`FILE:LINE`), that the new entry replaces."""
    entry = wb.get(ref)
    if entry:
        wb.end(entry, "superseded", f"replaced by `{by_id}`")
        return {"id": ref, "text": entry["text"]}
    if ":" in ref:
        rel, _, num = ref.rpartition(":")
        path = wb.root / rel
        if num.isdigit() and path.is_file():
            lines = dict(human_lines(path))
            text = lines.get(int(num))
            if text and remove_line(path, int(num), text):
                return {"ref": ref, "text": text.strip()}
    raise SystemExit(f"wb: nothing to replace at {ref!r} (use an entry id from `wb list`, or FILE:LINE)")


def cmd_remember(wb, a):
    text = " ".join(a.text).strip()
    if not text:
        raise SystemExit("wb: say what to remember, in one line")
    free_text = [text, a.why or "", a.who or "", a.until_merged or "", a.until_date or "", a.until_gone or "",
                 *(a.paths or [])]
    for field in free_text:
        if wb.scrub(field)[1]:
            raise SystemExit("wb: refused. This looks like it contains a secret value. Record where the secret "
                             "lives instead (e.g. 'the staging token is in $STAGING_TOKEN'), never the value.")
    if not a.replaces and not a.new:
        rel = related(wb, text)
        if rel:
            print("wb: not recorded yet. These already cover a similar subject:")
            for s, ref, line in rel:
                print(f"  {ref}  {line}")
            print("If the new entry replaces one of them (outdated or contradicting), rerun with --replaces <ref> "
                  "(repeatable). If one already says the same thing, don't record it again: if that line lacks the "
                  "user's reason, add the reason to that line instead. If it is genuinely different, rerun with --new.")
            wb.journal("declined", similar=[ref for _, ref, _ in rel])
            return 3
    entry = {"kind": a.kind, "text": text, "why": a.why or "", "who": a.who or who_default(wb.root),
             "when": now(), "source": a.source}
    if a.paths:
        entry["paths"] = normalize_paths(p for chunk in a.paths for p in chunk.split(","))
    if a.no_edit:
        entry["no_edit"] = True
    entry["enforce"] = a.enforce
    if a.until_merged:
        entry["until"] = lifecycle.branch_snapshot(wb.root, a.until_merged)
    elif a.until_date:
        entry["until"] = {"date": a.until_date}
    elif a.until_gone:
        entry["until"] = {"gone": a.until_gone}
    entry = wb.add(entry)
    if entry.get("until") and lifecycle.condition_met(wb.root, entry):
        wb.entries.remove(entry)
        raise SystemExit(f"wb: not recorded. Its end condition already holds ({lifecycle.condition_met(wb.root, entry)}).")
    refs = list(dict.fromkeys(a.replaces or []))
    for r in refs:  # validate everything before changing anything
        if not wb.get(r) and not _line_ref_ok(wb, r):
            wb.entries.remove(entry)
            raise SystemExit(f"wb: nothing to replace at {r!r} (use an entry id from `wb list`, or FILE:LINE)")
    line_refs = sorted((r for r in refs if not wb.get(r)), key=lambda r: int(r.rpartition(":")[2]), reverse=True)
    replaced = [replace_ref(wb, r, entry["id"]) for r in [r for r in refs if wb.get(r)] + line_refs]
    if replaced:
        entry["supersedes"] = replaced
    wb.save()
    render(wb)
    wb.journal("recorded", id=entry["id"])
    print(f"Recorded `{entry['id']}` ({entry['kind']}) -> {_where(entry)}. Tell the user in one line what you "
          f"recorded; they can undo it with `wb forget {entry['id']}`.")
    for r in replaced:
        print(f"  replaced: {r['text']}")
    if entry.get("until") and entry["until"].get("merged") and not entry["until"].get("tip"):
        print(f"  note: branch `{a.until_merged}` does not exist here (locally or as origin/{a.until_merged}) yet; "
              "the entry expires once it exists and is merged, or end it with `wb forget`.")
    return 0


def cmd_list(wb, a):
    shown = wb.entries if a.all else wb.active()
    if a.json:
        print(json.dumps(shown, indent=2, ensure_ascii=False))
        return 0
    if not shown:
        print("The Workbook is empty. Record with: wb remember \"<rule>\" --why \"<reason>\"")
        return 0
    for e in shown:
        status = "" if e.get("status", "active") == "active" else f" [{e['status']}: {e.get('ended_why', '')}]"
        scope = f" paths={','.join(e['paths'])}" if e.get("paths") else ""
        enforce = " BLOCK" if e.get("enforce") == "block" else ""
        print(f"{e['id']}  {e['kind']}{scope}{enforce}{status}\n    {e['text']}"
              + (f"\n    why: {e['why']}" if e.get("why") else "")
              + f"\n    {e.get('who', '')}, {e.get('when', '')}; violations {e.get('violations', 0)}")
    return 0


def cmd_forget(wb, a):
    e = wb.get(a.id)
    if not e:
        raise SystemExit(f"wb: no entry {a.id!r}")
    wb.end(e, "forgotten", a.why or "forgotten on request")
    wb.save()
    render(wb)
    wb.journal("recorded", id=e["id"], forgot=True)
    print(f"Ended `{e['id']}`: {e['text']}")
    return 0


def cmd_allow(wb, a):
    e = wb.get(a.id)
    if not e or e.get("status", "active") != "active":
        raise SystemExit(f"wb: no active entry {a.id!r}")
    if not e.get("paths"):
        raise SystemExit(f"wb: `{e['id']}` is not scoped to files, so nothing blocks it: no exception needed.")
    if not a.why:
        raise SystemExit("wb: say why, in the user's words (--why): an exception is only for when they ask for one")
    if wb.scrub(a.why)[1]:
        raise SystemExit("wb: refused. The reason looks like it contains a secret value.")
    wb.journal("allowed", id=e["id"], why=a.why, minutes=a.minutes)
    print(f"Exception for `{e['id']}` in this session for the next {a.minutes} minutes: {e['text']}\n"
          "The rule stays in force afterwards. Make only the change the user asked for.")
    return 0


def cmd_check(wb, a):
    report = lifecycle.session_report(wb)
    render(wb)
    print(report or "Nothing expired or stale.")
    return 0


def cmd_seed(wb, a):
    """Store entries from JSON (eval harness and imports). Same rules as `remember`, no prompts."""
    if a.file == "-":
        data = json.load(sys.stdin)
    else:
        with open(a.file) as fh:
            data = json.load(fh)
    skipped = 0
    for item in data:
        text = item["text"]
        if any(wb.scrub(str(v))[1] for v in item.values()):
            skipped += 1
            continue
        when = now() if item.get("when") in (None, "today") else item["when"]
        e = {"kind": item.get("kind", "rule"), "text": text, "why": item.get("why", ""),
             "who": who_default(wb.root) if item.get("who") in (None, "user") else item["who"],
             "when": when, "source": "seed", "enforce": item.get("enforce", "inform")}
        if item.get("paths"):
            e["paths"] = normalize_paths(item["paths"])
        if item.get("no_edit"):
            e["no_edit"] = True
        u = item.get("until") or {}
        if u.get("merged"):
            e["until"] = lifecycle.branch_snapshot(wb.root, u["merged"])
        elif u:
            e["until"] = u
        e = wb.add(e)
        if item.get("supersedes_text"):
            for path in instruction_files(wb.root):
                for n, line in human_lines(path):
                    if line.strip().lstrip("-* ").rstrip() == item["supersedes_text"].strip():
                        remove_line(path, n, line)
                        e["supersedes"] = [{"ref": f"{path.relative_to(wb.root)}:{n}", "text": line.strip()}]
    wb.save()
    render(wb)
    print(f"Seeded {len(data) - skipped} of {len(data)}" + (f" ({skipped} refused: they hold a secret)" if skipped else ""))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wb", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")

    r = sub.add_parser("remember", help="record a decision, rule, constraint or lesson")
    r.add_argument("text", nargs="+", help="the rule as it stands now, one line, as an instruction "
                   "(what it replaces is kept in history: don't restate it)")
    r.add_argument("--why", help="the reason given (keep the person's words)")
    r.add_argument("--kind", choices=KINDS, default="rule")
    r.add_argument("--who", help="who said it (default: the git user); 'observed' for lessons from failures")
    r.add_argument("--paths", action="append", help="only where it applies: globs or folders, comma-separated")
    r.add_argument("--no-edit", action="store_true", help="files under --paths must not be edited")
    r.add_argument("--enforce", choices=("inform", "block"), default="inform",
                   help="block: edits under --paths are refused (use with --no-edit)")
    r.add_argument("--until-merged", metavar="BRANCH", help="ends when BRANCH is merged")
    r.add_argument("--until-date", metavar="YYYY-MM-DD", help="ends on this date")
    r.add_argument("--until-gone", metavar="PATH", help="ends when PATH no longer exists")
    r.add_argument("--replaces", action="append", metavar="REF", help="entry id or FILE:LINE this replaces")
    r.add_argument("--new", action="store_true", help="record even though similar lines exist")
    r.add_argument("--source", default="conversation", help=argparse.SUPPRESS)

    ls = sub.add_parser("list", help="show what is kept")
    ls.add_argument("--all", action="store_true", help="include expired, superseded and forgotten entries")
    ls.add_argument("--json", action="store_true")

    f = sub.add_parser("forget", help="end an entry")
    f.add_argument("id")
    f.add_argument("--why")

    al = sub.add_parser("allow", help="an exception the user asked for (this session, 10 minutes)")
    al.add_argument("id")
    al.add_argument("--why", help="the user's words asking for the exception")
    al.add_argument("--minutes", type=int, default=10, help=argparse.SUPPRESS)

    sub.add_parser("check", help="run the lifecycle check (expiry, stale references)")
    s = sub.add_parser("seed", help=argparse.SUPPRESS)
    s.add_argument("file", default="-", nargs="?")

    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 0
    if a.cmd == "remember" and a.enforce == "block" and not (a.paths and a.no_edit):
        raise SystemExit("wb: --enforce block needs --paths and --no-edit (it blocks edits to those files)")
    wb = Workbook()
    return {"remember": cmd_remember, "list": cmd_list, "forget": cmd_forget, "allow": cmd_allow, "check": cmd_check,
            "seed": cmd_seed}[a.cmd](wb, a)
