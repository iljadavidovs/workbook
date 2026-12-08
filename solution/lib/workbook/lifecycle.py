"""Lifecycle: when knowledge stops being true.

- Expiry: an entry's `until` condition is checked with git and the file system (deterministic, no model).
- Staleness: instruction lines that name files which no longer exist, with the rename git knows about.
"""
import re
from datetime import datetime, timezone

from .core import git, git_ok, now, path_matches
from .render import human_lines, instruction_files


def branch_tip(root, branch):
    """The commit a branch points to: the local branch, else a remote-tracking one (`origin/<branch>`): release
    branches often exist only on the remote (field trial)."""
    refs = [f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"] + [
        r for r in (git(root, "for-each-ref", "--format=%(refname)", f"refs/remotes/*/{branch}") or "").split()]
    for ref in refs:
        tip = (git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") or "").strip()
        if tip:
            return tip, ref.replace("refs/heads/", "").replace("refs/remotes/", "")
    return "", ""


def branch_snapshot(root, branch):
    """What a branch looks like now, so we can later tell that it has been merged."""
    tip, _ = branch_tip(root, branch)
    ahead = (git(root, "rev-list", "--count", f"HEAD..{tip}") or "").strip() if tip else ""
    return {"merged": branch, "tip": tip, "ahead": int(ahead) if ahead.isdigit() else 0}


def condition_met(root, entry):
    """A short reason if the entry's `until` condition holds now, else None."""
    u = entry.get("until") or {}
    if u.get("merged"):
        branch = u["merged"]
        tip, ref = branch_tip(root, branch)
        if tip and not u.get("tip"):
            return None  # first sighting of a branch that did not exist when recorded: `expire` takes a snapshot
        if tip:
            moved = tip != u.get("tip")
            if git_ok(root, "merge-base", "--is-ancestor", tip, "HEAD") and (u.get("ahead", 0) > 0 or moved):
                return f"branch `{ref}` is merged into the current branch"
        elif u.get("tip") and u.get("ahead", 0) > 0 and git_ok(root, "merge-base", "--is-ancestor", u["tip"], "HEAD"):
            return f"branch `{branch}` was merged (and since deleted)"
    if u.get("date"):
        try:
            if datetime.now(timezone.utc).date() >= datetime.strptime(u["date"], "%Y-%m-%d").date():
                return f"the date {u['date']} has come"
        except ValueError:
            pass
    if u.get("gone") and not (root / u["gone"]).exists():
        return f"`{u['gone']}` no longer exists"
    return None


def expire(wb, entries=None):
    """End every active entry (or the given ones) whose condition is met. Returns [(entry, reason)]."""
    ended, seen = [], False
    for e in wb.active() if entries is None else entries:
        u = e.get("until") or {}
        if u.get("merged") and not u.get("tip"):
            snap = branch_snapshot(wb.root, u["merged"])
            if snap["tip"]:
                e["until"], seen = snap, True
            continue
        reason = condition_met(wb.root, e)
        if reason:
            wb.end(e, "expired", reason)
            ended.append((e, reason))
    if ended or seen:
        wb.save()
    return ended


def orphaned(wb):
    """Active path-scoped entries whose paths match no tracked file any more."""
    files = (git(wb.root, "ls-files") or "").splitlines()
    if not files:
        return []
    return [e for e in wb.active() if e.get("paths") and not any(path_matches(f, e["paths"]) for f in files)]


def _literal_prefix(pattern):
    """'legacy/**' -> 'legacy/', 'src/*.py' -> 'src/', 'a/b.py' -> 'a/b.py' (no wildcard: the whole path)."""
    cut = min([pattern.find(c) for c in "*?[" if c in pattern] or [len(pattern)])
    return pattern[:cut] if cut == len(pattern) else pattern[:pattern.rfind("/", 0, cut) + 1]


def moved_pattern(pattern, moves):
    """Where a path pattern went, if git renamed the files under it consistently. (new_pattern, commit) or None."""
    prefix = _literal_prefix(pattern)
    if not prefix:
        return None
    if prefix == pattern:  # a single file
        hit = moves.get(pattern)
        return (hit[0], hit[1]) if hit else None
    targets = set()
    commit = None
    for old, (new, c) in moves.items():
        if old.startswith(prefix) and path_matches(old, [pattern]):
            rest = old[len(prefix):]
            if not new.endswith(rest):
                return None
            targets.add(new[:len(new) - len(rest)])
            commit = commit or c
    if len(targets) != 1:
        return None
    return targets.pop() + pattern[len(prefix):], commit


def follow_moves(wb, entries, moves=None):
    """Retarget orphaned entries whose code git shows was moved to files that exist now.
    Returns [(entry, old_paths, commit)]."""
    if not entries:
        return []
    moves = renames(wb.root) if moves is None else moves
    files = (git(wb.root, "ls-files") or "").splitlines()
    followed = []
    for e in entries:
        mapped = [moved_pattern(p, moves) for p in e["paths"]]
        if not all(mapped) or not any(path_matches(f, [m[0] for m in mapped]) for f in files):
            continue
        old, old_text, old_why = list(e["paths"]), e["text"], e.get("why", "")
        e["paths"] = [m[0] for m in mapped]
        commit = mapped[0][1]
        for before, after in zip(old, e["paths"]):  # the text names the folder too: 'legacy/ code ...'
            a, b = _literal_prefix(before), _literal_prefix(after)
            if a and b and a != b:
                for field in ("text", "why"):
                    if e.get(field):
                        after_old = r"(?=/)" if a.endswith("/") else r"(?![\w.-]*\w)"  # folder, or whole file name
                        e[field] = re.sub(r"(?<![\w/.-])" + re.escape(a.rstrip("/")) + after_old, b.rstrip("/"), e[field])
        e.setdefault("history", []).append({"when": now(), "moved": {"from": old, "to": e["paths"]},
                                            "text_before": old_text, "why_before": old_why, "commit": commit})
        followed.append((e, old, commit))
    if followed:
        wb.save()
    return followed


def last_commit_touching(root, rel):
    return (git(root, "log", "-1", "--format=%h %s", "--", rel) or "").strip()


ENTRY_PATH = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)+[\w.-]+\.\w{1,5}|(?:[\w.-]+/)+)(?![\w/])")


def gone_references(wb, moves=None):
    """Active entries whose text names a file or folder that git knows existed but is gone now.
    [(entry, path, commit, renamed_to)]. Paths the project never had (a plan, an example) are not reported."""
    out = []
    for e in wb.active():
        if (e.get("until") or {}).get("gone"):
            continue  # its own end condition covers this
        for ref in dict.fromkeys(ENTRY_PATH.findall(e["text"].replace("`", " "))):
            rel = ref[2:] if ref.startswith("./") else ref
            if (wb.root / rel).exists():
                continue
            commit = last_commit_touching(wb.root, rel.rstrip("/"))
            if commit:
                if moves is None:
                    moves = renames(wb.root)
                out.append((e, rel, commit, moves.get(rel.rstrip("/"), (None,))[0]))
                break
    return out


REF = re.compile(r"`([^`]+)`")
PATHLIKE = re.compile(r"^(?:\./)?[\w.-]+(?:/[\w.-]+)+/?$|^(?:\./)?[\w-]+\.(?:sh|py|js|ts|mjs|cjs|rb|go|rs|md|json|ya?ml|toml|ini|cfg|txt|lock|env)$")


def renames(root):
    """old path -> (new path, commit, subject), newest rename first."""
    out = {}
    log = git(root, "log", "-M", "--diff-filter=R", "--name-status", "--format=@@%h %s", "-n", "200") or ""
    commit = ""
    for line in log.splitlines():
        if line.startswith("@@"):
            commit = line[2:]
        elif line.startswith("R"):
            parts = line.split("\t")
            if len(parts) == 3 and parts[1] not in out:
                out[parts[1]] = (parts[2], commit)
    return out


def stale_references(wb):
    """Instruction lines naming paths that do not exist. [{file, line, text, ref, renamed_to, commit}]"""
    found, moved = [], None
    for path in instruction_files(wb.root):
        for n, line in human_lines(path):
            for raw in REF.findall(line):
                token = raw.split()[0] if raw.split() else ""
                if "=" in token or token.startswith(("$", "~", "/", "http", "-")) or "*" in token:
                    continue
                if not PATHLIKE.match(token):
                    continue
                rel = token[2:] if token.startswith("./") else token
                if (wb.root / rel).exists() or not last_commit_touching(wb.root, rel.rstrip("/")):
                    continue  # exists, or never existed here (a plan, an example, a file created at run time)
                if moved is None:
                    moved = renames(wb.root)
                new, commit = moved.get(rel.rstrip("/"), (None, None))
                found.append({"file": str(path.relative_to(wb.root)), "line": n, "text": line.strip(),
                              "ref": token, "renamed_to": new, "commit": commit})
    return found


UNUSED_AFTER = 10  # sessions in which a scoped rule applied to nothing before it is offered for retirement


def unused(wb):
    """Scoped entries that applied to no write in the last UNUSED_AFTER sessions on this machine (journal), and
    were not offered for retirement in that time. Entries without paths cannot be measured, so are never offered."""
    events = wb.read_journal()
    starts = [ev["t"] for ev in events if ev.get("kind") == "session"]
    if len(starts) < UNUSED_AFTER:
        return []
    since = starts[-UNUSED_AFTER]
    recent = {ev.get("id") for ev in events if ev.get("t", "") >= since
              and ev.get("kind") in ("applied", "briefed", "violation", "retire-offered")}
    return [e for e in wb.active() if e.get("paths") and e.get("when", "")[:16] <= since[:16] and e["id"] not in recent]


def session_report(wb):
    """Run the lifecycle and return what Claude should hear at the start of a session ('' if nothing)."""
    notes = []
    for e, reason in expire(wb):
        notes.append(f"- Expired `{e['id']}` ({reason}): \"{e['text']}\" no longer applies.")
    lost = orphaned(wb)
    moved = follow_moves(wb, lost)
    for e, old, commit in moved:
        notes.append(f"- `{e['id']}` followed its code: {', '.join(old)} -> {', '.join(e['paths'])} "
                     f"(git: {commit}). \"{e['text']}\" now applies there.")
    for e in [e for e in lost if e not in [m[0] for m in moved]]:
        notes.append(f"- `{e['id']}` is scoped to {', '.join(e['paths'])}, which no longer matches any file. "
                     f"If the code moved, re-record it with the new paths (`wb remember ... --replaces {e['id']}`); "
                     f"if it is obsolete, `wb forget {e['id']} --why \"...\"`.")
    for e, ref, commit, new in gone_references(wb):
        where = f"was renamed to `{new}`" if new else f"no longer exists (last change: {commit})"
        notes.append(f"- `{e['id']}` names `{ref}`, which {where}. Rule: "
                     f"\"{e['text']}\". If it no longer applies, run `wb forget {e['id']} --why \"...\"`; "
                     f"if what it names moved, re-record it with `--replaces {e['id']}`.")
    for e in unused(wb):
        wb.journal("retire-offered", id=e["id"])
        notes.append(f"- `{e['id']}` ({', '.join(e['paths'])}) has not applied to any change in the last "
                     f"{UNUSED_AFTER} sessions: \"{e['text']}\". If it is obsolete, ask the user whether to "
                     f"`wb forget {e['id']}`; if it still matters, leave it.")
    for s in stale_references(wb):
        hint = (f" git shows it was renamed to `{s['renamed_to']}` in {s['commit']}." if s["renamed_to"]
                else " It may have been moved or deleted.")
        notes.append(f"- Stale instruction in {s['file']}:{s['line']}: `{s['ref']}` no longer exists.{hint} "
                     f"Line: \"{s['text']}\"")
    if not notes:
        return ""
    return ("[workbook] Lifecycle check at session start (" + now() + "):\n" + "\n".join(notes) +
            "\nFix stale instruction lines in place now (edit that line; don't add a new one) so they stop "
            "misleading future sessions, and tell the user what you changed.")
