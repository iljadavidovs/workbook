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
from datetime import datetime, timezone

from .core import KINDS, Damaged, Workbook, covered, normalize_paths, now, similarity, split_paths, who_default, words
from .render import human_lines, instruction_files, line_digest, remove_line, render

SIMILAR = 0.3  # word overlap from which an existing line counts as "the same subject"
COVERED = 0.4  # share of the new entry's words a line already holds: "already said there"


def _where(e):
    return f".claude/rules/workbook-{e['id']}.md" if e.get("paths") else "CLAUDE.md (workbook block)"


def related(wb, text):
    """Existing active entries and human-written instruction lines on the same subject. Line refs carry a short
    hash of the line (`CLAUDE.md:12#a1b2`), so a replacement hits exactly the line that was shown."""
    out = []
    for e in wb.active():
        s = similarity(text, e["text"])
        if s >= SIMILAR or covered(text, e["text"]) >= COVERED:
            out.append((s, e["id"], e["text"]))
    for path in instruction_files(wb.root):
        rel = str(path.relative_to(wb.root))
        for n, line in human_lines(path):
            if _same_subject(text, line):
                out.append((_score(text, line), f"{rel}:{n}#{line_digest(line)}", line.strip()))
    return sorted(out, reverse=True)[:5]


def _score(text, line):
    # A line may hold several facts ("Plain code; stdlib only; no install"), or be a table row.
    clauses = [c for c in re.split(r"[;|]", line) if c.strip()]
    return max([similarity(text, line)] + [similarity(text, c) for c in clauses])


def _same_subject(text, line):
    return _score(text, line) >= SIMILAR or covered(text, line) >= COVERED


def resolve_line(wb, ref, text):
    """FILE:LINE[#hash] -> (path, line_no, line). Only the project's own instruction files; the line must be the one
    that was listed (by its hash, found again if lines moved), or without a hash, one on the same subject."""
    m = re.fullmatch(r"(.+):(\d+)(?:#([0-9a-f]{4}))?", ref)
    if not m:
        raise SystemExit(f"wb: {ref!r} is neither an active entry id nor FILE:LINE (see `wb list`)")
    rel, num, digest = m.group(1), int(m.group(2)), m.group(3)
    path = (wb.root / rel)
    allowed = {p.resolve(): p for p in instruction_files(wb.root)}
    try:
        path = allowed[path.resolve()]
    except (KeyError, OSError):
        raise SystemExit(f"wb: {rel!r} is not one of this project's instruction files: nothing replaced")
    lines = dict(human_lines(path))
    if digest:
        if num in lines and line_digest(lines[num]) == digest:
            return path, num, lines[num]
        moved = [n for n, line in lines.items() if line_digest(line) == digest]
        if len(moved) == 1:
            return path, moved[0], lines[moved[0]]
        raise SystemExit(f"wb: {ref!r} changed since it was listed: nothing replaced. Rerun `wb remember` to see it again.")
    if num in lines and words(text) & words(lines[num]):  # without the listed hash: at least about the same thing
        return path, num, lines[num]
    raise SystemExit(f"wb: line {ref!r} is not about the same subject (or is gone): nothing replaced. Use the ref "
                     "exactly as `wb remember` listed it.")


def _until(wb, a):
    if a.until_merged:
        return lifecycle.branch_snapshot(wb.root, a.until_merged)
    if a.until_date:
        try:
            day = datetime.strptime(a.until_date, "%Y-%m-%d").date()
        except ValueError:
            raise SystemExit(f"wb: --until-date {a.until_date!r} is not a date (YYYY-MM-DD)")
        if day <= datetime.now(timezone.utc).date():
            raise SystemExit(f"wb: --until-date {a.until_date} is not in the future: the entry would expire at once")
        return {"date": a.until_date}
    if a.until_gone:
        return {"gone": normalize_paths([a.until_gone])[0].replace("/**", "")}
    return None


SECRET_REFUSAL = ("wb: refused. This looks like it contains a secret value. Record where the secret lives instead "
                  "(e.g. 'the staging token is in $STAGING_TOKEN'), never the value.")


def cmd_remember(wb, a):
    text = " ".join(a.text).strip()
    if not text:
        raise SystemExit("wb: say what to remember, in one line")
    if "\n" in text:
        text = " ".join(text.split())
    free_text = [text, a.why or "", a.who or "", a.until_merged or "", a.until_date or "", a.until_gone or "",
                 *(a.paths or []), *(a.replaces or [])]
    if any(wb.scrub(field)[1] for field in free_text):
        raise SystemExit(SECRET_REFUSAL)
    try:
        paths = normalize_paths(split_paths(a.paths), wb.root) if a.paths else []
    except ValueError as exc:
        raise SystemExit(f"wb: {exc}")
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
    with wb.transaction():
        entry = {"kind": a.kind, "text": text, "why": a.why or "", "who": a.who or who_default(wb.root),
                 "when": now(), "source": a.source}
        if paths:
            entry["paths"] = paths
        if a.no_edit:
            entry["no_edit"] = True
        entry["enforce"] = a.enforce
        until = _until(wb, a)
        if until:
            entry["until"] = until
        entry = wb.add(entry)
        if entry.get("until"):
            met = lifecycle.condition_met(wb.root, entry)
            if met:
                raise SystemExit(f"wb: not recorded. Its end condition already holds ({met}).")
        # Resolve everything before changing anything: a bad ref leaves the store and the files as they were.
        refs = list(dict.fromkeys(a.replaces or []))
        entries = [wb.get(r, active=True) for r in refs if wb.get(r, active=True)]
        if any(wb.get(r) and not wb.get(r, active=True) for r in refs):
            raise SystemExit("wb: only an active entry can be replaced (see `wb list`)")
        lines = [resolve_line(wb, r, text) for r in refs if not wb.get(r)]
        replaced = []
        for e in entries:
            wb.end(e, "superseded", f"replaced by `{entry['id']}`")
            replaced.append({"id": e["id"], "text": e["text"]})
        for path, n, line in sorted(lines, key=lambda x: (str(x[0]), -x[1])):  # bottom-up: numbers stay valid
            if not remove_line(path, n, line):
                raise SystemExit(f"wb: {path.relative_to(wb.root)}:{n} changed meanwhile: nothing replaced")
            replaced.append({"ref": f"{path.relative_to(wb.root)}:{n}", "text": line.strip()})
        if replaced:
            entry["supersedes"] = replaced
    wb.journal("recorded", id=entry["id"])
    print(f"Recorded `{entry['id']}` ({entry['kind']}) -> {_where(entry)}. Tell the user in one line what you "
          f"recorded; they can undo it with `wb forget {entry['id']}`.")
    for r in entry.get("supersedes", []):
        print(f"  replaced: {r['text']}")
    if entry.get("until") and entry["until"].get("merged") and not entry["until"].get("tip"):
        print(f"  note: branch `{a.until_merged}` does not exist here (locally or as a remote branch) yet; "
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
    if a.why and wb.scrub(a.why)[1]:
        raise SystemExit("wb: refused. The reason looks like it contains a secret value; say why without it.")
    with wb.transaction():
        e = wb.get(a.id, active=True)
        if not e:
            raise SystemExit(f"wb: no active entry {a.id!r} (ended entries stay in history as they are)")
        wb.end(e, "forgotten", a.why or "forgotten on request")
    wb.journal("recorded", id=e["id"], forgot=True)
    print(f"Ended `{e['id']}`: {e['text']}")
    return 0


ALLOW_MAX = 60  # minutes


def cmd_allow(wb, a):
    e = wb.get(a.id, active=True)
    if not e:
        raise SystemExit(f"wb: no active entry {a.id!r}")
    if not e.get("paths"):
        raise SystemExit(f"wb: `{e['id']}` is not scoped to files, so nothing blocks it: no exception needed.")
    if not a.why:
        raise SystemExit("wb: say why, in the user's words (--why): an exception is only for when they ask for one")
    if wb.scrub(a.why)[1]:
        raise SystemExit("wb: refused. The reason looks like it contains a secret value.")
    if not 1 <= a.minutes <= ALLOW_MAX:
        raise SystemExit(f"wb: --minutes must be between 1 and {ALLOW_MAX}")
    wb.journal("allowed", id=e["id"], why=a.why, minutes=a.minutes)
    # The hooks bind the exception to the session whose command printed this line (PostToolUse sees both).
    print(f"Exception for `{e['id']}` in this session for the next {a.minutes} minutes: {e['text']}\n"
          "The rule stays in force afterwards. Make only the change the user asked for.")
    return 0


def cmd_check(wb, a):
    print(lifecycle.session_report(wb, full=True) or "Nothing expired or stale.")
    return 0


def cmd_repair(wb, a):
    if not wb.damaged:
        print("The store is readable: nothing to repair.")
        return 0
    print("wb: " + wb.repair())
    render(wb)
    return 0


def cmd_seed(wb, a):
    """Store entries from JSON (eval harness and imports). Same rules as `remember`, no prompts."""
    if a.file == "-":
        data = json.load(sys.stdin)
    else:
        with open(a.file) as fh:
            data = json.load(fh)
    skipped = 0
    with wb.transaction():
        for item in data:
            text = item["text"]
            if wb.scrub(json.dumps(item))[1]:
                skipped += 1
                continue
            when = now() if item.get("when") in (None, "today") else item["when"]
            e = {"kind": item.get("kind", "rule"), "text": text, "why": item.get("why", ""),
                 "who": who_default(wb.root) if item.get("who") in (None, "user") else item["who"],
                 "when": when, "source": "seed", "enforce": item.get("enforce", "inform")}
            for key in ("terms", "links", "part_of", "lifetime"):
                if item.get(key):
                    e[key] = item[key]
            if item.get("paths"):
                e["paths"] = normalize_paths(item["paths"], wb.root)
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
    sub.add_parser("repair", help="set an unreadable store aside and restore the last good copy")
    s = sub.add_parser("seed", help=argparse.SUPPRESS)
    s.add_argument("file", default="-", nargs="?")

    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 0
    if a.cmd == "remember" and a.enforce == "block" and not (a.paths and a.no_edit):
        raise SystemExit("wb: --enforce block needs --paths and --no-edit (it blocks edits to those files)")
    wb = Workbook()
    if wb.damaged and a.cmd not in ("list", "repair"):
        raise SystemExit(f"wb: the store {wb.file.relative_to(wb.root)} is unreadable ({wb.damaged}). Nothing was "
                         f"changed. Guards keep working from {wb.recovered_from or 'nothing: no good copy was found'}. "
                         "Fix the file by hand, or run `wb repair` to set it aside and restore that copy.")
    try:
        return {"remember": cmd_remember, "list": cmd_list, "forget": cmd_forget, "allow": cmd_allow,
                "check": cmd_check, "seed": cmd_seed, "repair": cmd_repair}[a.cmd](wb, a)
    except Damaged as exc:
        raise SystemExit(f"wb: the store became unreadable ({exc}); nothing was changed. Run `wb repair`.")
