"""Lifecycle: when knowledge stops being true.

- Expiry: an entry's `until` condition is checked with git and the file system (deterministic, no model).
- Staleness: instruction lines that name files which no longer exist, with the rename git knows about.
"""
import re
from datetime import datetime, timezone

from .core import git, git_ok, now, path_matches
from .render import human_lines, instruction_files


def branch_snapshot(root, branch):
    """What a branch looks like now, so we can later tell that it has been merged."""
    tip = (git(root, "rev-parse", "--verify", "--quiet", f"{branch}^{{commit}}") or "").strip()
    ahead = (git(root, "rev-list", "--count", f"HEAD..{branch}") or "").strip() if tip else ""
    return {"merged": branch, "tip": tip, "ahead": int(ahead) if ahead.isdigit() else 0}


def condition_met(root, entry):
    """A short reason if the entry's `until` condition holds now, else None."""
    u = entry.get("until") or {}
    if u.get("merged"):
        branch = u["merged"]
        tip = (git(root, "rev-parse", "--verify", "--quiet", f"{branch}^{{commit}}") or "").strip()
        if tip:
            moved = tip != u.get("tip")
            if git_ok(root, "merge-base", "--is-ancestor", tip, "HEAD") and (u.get("ahead", 0) > 0 or moved):
                return f"branch `{branch}` is merged into the current branch"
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
    ended = []
    for e in wb.active() if entries is None else entries:
        reason = condition_met(wb.root, e)
        if reason:
            wb.end(e, "expired", reason)
            ended.append((e, reason))
    if ended:
        wb.save()
    return ended


def orphaned(wb):
    """Active path-scoped entries whose paths match no tracked file any more."""
    files = (git(wb.root, "ls-files") or "").splitlines()
    if not files:
        return []
    return [e for e in wb.active() if e.get("paths") and not any(path_matches(f, e["paths"]) for f in files)]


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
                if (wb.root / rel).exists():
                    continue
                if moved is None:
                    moved = renames(wb.root)
                new, commit = moved.get(rel.rstrip("/"), (None, None))
                found.append({"file": str(path.relative_to(wb.root)), "line": n, "text": line.strip(),
                              "ref": token, "renamed_to": new, "commit": commit})
    return found


def session_report(wb):
    """Run the lifecycle and return what Claude should hear at the start of a session ('' if nothing)."""
    notes = []
    for e, reason in expire(wb):
        notes.append(f"- Expired `{e['id']}` ({reason}): \"{e['text']}\" no longer applies.")
    for e in orphaned(wb):
        notes.append(f"- `{e['id']}` is scoped to {', '.join(e['paths'])}, which no longer matches any file. "
                     f"If the code moved, re-record it with the new paths (`wb remember ... --replaces {e['id']}`); "
                     f"if it is obsolete, `wb forget {e['id']} --why \"...\"`.")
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
