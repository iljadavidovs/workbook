"""Lifecycle: when knowledge stops being true.

- Expiry: an entry's `until` condition is checked with git and the file system (deterministic, no model).
- Staleness: instruction lines that name files which no longer exist, with the rename git knows about.
"""
import re
import unicodedata
from datetime import datetime, timezone

from .core import file_seen, git, git_ok, literal_prefix, now, path_matches
from .render import human_lines, instruction_files, orphan_marker


def render_orphan(root):
    p = root / "CLAUDE.md"
    try:
        return p.is_file() and orphan_marker(p.read_text(errors="ignore"))
    except OSError:
        return False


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


def base_branch(root, branch):
    """Where a feature branch gets merged: the remote's default branch, else main/master/trunk/develop, else the
    branch checked out when the rule was recorded (unless that is the feature branch itself)."""
    head = (git(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD") or "").strip()
    if head:
        return head.split("/", 1)[1] if head.startswith("origin/") else head
    for name in ("main", "master", "trunk", "develop"):
        if name != branch and branch_tip(root, name)[0]:
            return name
    current = (git(root, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()
    return current if current not in ("", "HEAD", branch) else ""


def branch_snapshot(root, branch, into=None):
    """What a branch looks like now, so we can later tell that it has been merged into its base branch."""
    into = into or base_branch(root, branch)
    tip, _ = branch_tip(root, branch)
    base_tip, _ = branch_tip(root, into) if into else ("", "")
    ahead = (git(root, "rev-list", "--count", f"{base_tip}..{tip}") or "").strip() if tip and base_tip else ""
    return {"merged": branch, "into": into, "tip": tip, "ahead": int(ahead) if ahead.isdigit() else 0}


def integrated(root, tip, into):
    """Is commit `tip` part of branch `into` (local or remote)? A merge or fast-forward makes it an ancestor; a squash
    or rebase merge leaves nothing to add: merging it again would not change the base's files."""
    for ref in [into, f"origin/{into}"]:
        base = (git(root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") or "").strip()
        if not base:
            continue
        if git_ok(root, "merge-base", "--is-ancestor", tip, base):
            return "merged"
        tree = (git(root, "merge-tree", "--write-tree", base, tip) or "").split("\n")[0].strip()
        if tree and tree == (git(root, "rev-parse", f"{base}^{{tree}}") or "").strip():
            return "squash-merged"
    return ""


def condition_met(root, entry):
    """A short reason if the entry's `until` condition is established now, else None. Checking out a branch, a
    branch that never had its own commits, or a history git cannot settle never expires a rule."""
    u = entry.get("until") or {}
    if u.get("merged"):
        branch = u["merged"]
        into = u.get("into") or base_branch(root, branch)
        tip, ref = branch_tip(root, branch)
        if not into or (tip and not u.get("tip")):
            return None  # unknown base, or first sighting of a new branch: `expire` takes a snapshot
        if tip and u.get("ahead", 0) > 0:  # it had commits of its own (seen by some check), now in the base
            how = integrated(root, tip, into)
            if how:
                return f"branch `{ref}` is {how} into `{into}`"
        elif not tip and u.get("tip") and u.get("ahead", 0) > 0:
            how = integrated(root, u["tip"], into)
            if how:
                return f"branch `{branch}` was {how} into `{into}` (and since deleted)"
    if u.get("date"):
        try:
            if datetime.now(timezone.utc).date() >= datetime.strptime(u["date"], "%Y-%m-%d").date():
                return f"the date {u['date']} has come"
        except ValueError:
            pass
    if u.get("gone") and not (root / u["gone"]).exists() and not (root / u["gone"]).is_symlink():
        return f"`{u['gone']}` no longer exists"
    return None


def ahead_of(root, into, tip):
    """Commits on `tip` that the base branch does not have (0 if unknown)."""
    for ref in [into, f"origin/{into}"]:
        n = (git(root, "rev-list", "--count", f"{ref}..{tip}") or "").strip()
        if n.isdigit():
            return int(n)
    return 0


def needs_review(root, entry):
    """An until-condition git cannot settle either way: the branch is gone, or moved into the base, without any check
    having seen commits of its own on it (created and merged between two sessions, or fast-forwarded)."""
    u = entry.get("until") or {}
    if not (u.get("merged") and u.get("tip")) or u.get("ahead"):
        return ""
    tip, _ = branch_tip(root, u["merged"])
    if not tip:
        return f"branch `{u['merged']}` is gone and git cannot tell whether it was merged"
    into = u.get("into") or base_branch(root, u["merged"])
    if tip != u["tip"] and into and integrated(root, tip, into):
        return f"branch `{u['merged']}` moved and is part of `{into}`, but git cannot tell whether it had work of its own"
    return ""


def expire(wb, entries=None):
    """End every active entry (or the given ones) whose condition is met. Returns [(entry, reason)]."""
    ended = []
    with wb.transaction():
        ids = None if entries is None else {e["id"] for e in entries}
        for e in wb.active():
            if ids is not None and e["id"] not in ids:
                continue
            u = e.get("until") or {}
            if u.get("merged") and not u.get("tip"):
                snap = branch_snapshot(wb.root, u["merged"], u.get("into"))
                if snap["tip"]:
                    e["until"] = snap
                continue
            if u.get("merged"):  # remember that the branch had work of its own: only then can a merge end the entry
                tip, _ = branch_tip(wb.root, u["merged"])
                into = u.get("into") or base_branch(wb.root, u["merged"])
                n = ahead_of(wb.root, into, tip) if tip and into else 0
                if n > u.get("ahead", 0):
                    u["ahead"] = n
            reason = condition_met(wb.root, e)
            if reason:
                wb.end(e, "expired", reason)
                ended.append((e, reason))
    return ended


def _nfc(path):
    """NFC-normalize a path so macOS NFD and git NFC names compare identically."""
    return unicodedata.normalize("NFC", path)


def _nfc_paths(paths):
    return [_nfc(p) for p in paths or []]


def _nfc_moves(moves):
    return {_nfc(old): (_nfc(new), commit, stamp) for old, (new, commit, stamp) in moves.items()}


def _tracked_files(root):
    raw = git(root, "-c", "core.quotepath=off", "ls-files", "-z") or ""
    return _nfc_paths([x for x in raw.split("\0") if x])


def orphaned(wb):
    """Active path-scoped entries whose paths match no tracked file any more."""
    files = _tracked_files(wb.root)
    if not files:
        return []
    return [e for e in wb.active() if e.get("paths") and not any(path_matches(f, _nfc_paths(e["paths"])) for f in files)]


def moved_pattern(pattern, moves):
    """Where a path pattern went, if git renamed the files under it consistently. (new_pattern, commit) or None.
    Several targets (a split) or none: None, and the entry is reported instead of moved."""
    prefix = literal_prefix(pattern)
    if not prefix:
        return None
    if prefix == pattern:  # a single file, or a bare folder name
        if pattern in moves:
            return moves[pattern][0], moves[pattern][1]
        hit = moved_pattern(pattern.rstrip("/") + "/**", moves)
        return (hit[0][:-3], hit[1]) if hit else None
    targets = set()
    commit = None
    for old, (new, c, _) in moves.items():
        if old.startswith(prefix) and path_matches(old, [pattern]):
            rest = old[len(prefix):]
            if not new.endswith(rest):
                return None
            targets.add(new[:len(new) - len(rest)])
            commit = commit or c
    if len(targets) != 1:
        return None
    return targets.pop() + pattern[len(prefix):], commit


def _stamp(when):
    for fmt, n in (("%Y-%m-%dT%H:%M:%S", 19), ("%Y-%m-%dT%H:%M", 16)):
        try:
            return datetime.strptime((when or "")[:n], fmt).replace(tzinfo=timezone.utc).timestamp()
        except ValueError:
            continue
    return 0


def follow_moves(wb, entries, moves=None):
    """Retarget orphaned entries whose code git shows was moved, after the entry was recorded, to files that exist
    now. Renames from before the entry say nothing about it (the path may have been reused). Returns
    [(entry, old_paths, commit)]."""
    if not entries:
        return []
    moves = _nfc_moves(renames(wb.root) if moves is None else moves)
    files = _tracked_files(wb.root)
    followed = []
    ids = {e["id"] for e in entries}
    with wb.transaction():
        for e in [x for x in wb.active() if x["id"] in ids and x.get("paths")]:
            since = _stamp(e.get("when"))
            later = {old: v for old, v in moves.items() if v[2] >= since}
            mapped = [moved_pattern(_nfc(p), later) for p in e["paths"]]
            if not all(mapped) or not any(path_matches(f, [m[0] for m in mapped]) for f in files):
                continue
            old, old_text, old_why = list(e["paths"]), e["text"], e.get("why", "")
            e["paths"] = [m[0] for m in mapped]
            commit = mapped[0][1]
            for before, after in zip(old, e["paths"]):  # the text names the folder too: 'legacy/ code ...'
                a, b = literal_prefix(_nfc(before)), literal_prefix(_nfc(after))
                if a and b and a != b:
                    for field in ("text", "why"):
                        if e.get(field):
                            after_old = r"(?=/)" if a.endswith("/") else r"(?![\w.-]*\w)"  # folder, or whole file
                            e[field] = re.sub(r"(?<![\w/.-])" + re.escape(a.rstrip("/")) + after_old,
                                              lambda m, b=b: b.rstrip("/"), e[field])
            e.setdefault("history", []).append({"when": now(), "moved": {"from": old, "to": e["paths"]},
                                                "text_before": old_text, "why_before": old_why, "commit": commit})
            followed.append((e, old, commit))
    return followed


def reused_paths(wb, entries=None, moves=None):
    """Active scoped entries whose original files were renamed after the entry was recorded while new tracked
    files now reuse the old path. Returned as [(entry, old_pat, new_pat, commit)] for explicit review."""
    moves = _nfc_moves(renames(wb.root) if moves is None else moves)
    if not moves:
        return []
    files = _tracked_files(wb.root)
    if not files:
        return []
    out = []
    for e in (entries if entries is not None else wb.active()):
        if not e.get("paths"):
            continue
        since = _stamp(e.get("when"))
        later = {old: v for old, v in moves.items() if v[2] >= since}
        if not later:
            continue
        for p in e["paths"]:
            old_pat = _nfc(p)
            mapped = moved_pattern(old_pat, later)
            if not mapped:
                continue
            new_pat, commit = mapped
            if new_pat == old_pat:
                continue
            if (any(path_matches(f, [old_pat]) for f in files)
                    and any(path_matches(f, [new_pat]) for f in files)):
                out.append((e, old_pat, new_pat, commit))
                break
    return out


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
    """old path -> (new path, short commit, commit time), newest rename first; chains (a -> b -> c) resolved to
    where the file is now. Paths are read NUL-separated, so spaces and non-ASCII names survive."""
    out = {}
    log = git(root, "-c", "core.quotepath=off", "log", "-M", "--diff-filter=R", "--name-status", "-z",
              "--format=@@%h %ct", "-n", "300") or ""
    tokens, i, commit, stamp = log.split("\0"), 0, "", 0
    while i < len(tokens):
        tok = tokens[i].strip("\n")
        if tok.startswith("@@"):
            parts = tok[2:].split()
            commit, stamp = parts[0], int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            i += 1
        elif re.fullmatch(r"R\d*", tok) and i + 2 < len(tokens):
            old, new = _nfc(tokens[i + 1]), _nfc(tokens[i + 2])
            if old not in out:
                out[old] = (new, commit, stamp)
            i += 3
        else:
            i += 1
    for old in list(out):  # follow chains to the newest name
        new, commit, stamp = out[old]
        for _ in range(10):
            nxt = out.get(new)
            if not nxt or nxt[2] < stamp:
                break
            new, commit, stamp = nxt
        out[old] = (new, commit, stamp)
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
                new, commit, _ = moved.get(rel.rstrip("/"), (None, None, 0))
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


def evidence_changed(wb, journal_offers=True):
    """Entries resting on a file (`--evidence`) that changed since: their claim may no longer hold. Not an expiry:
    a changed dependency file does not prove a workaround obsolete. Offered once per change."""
    offered = {(ev.get("id"), ev.get("seen")) for ev in wb.read_journal() if ev.get("kind") == "evidence-offered"}
    notes = []
    for e in wb.active():
        for link in e.get("links") or []:
            if link.get("rel") != "evidence":
                continue
            now_seen = file_seen(wb.root, link["to"])
            if now_seen != link.get("seen") and (e["id"], now_seen) not in offered:
                if journal_offers:
                    wb.journal("evidence-offered", id=e["id"], seen=now_seen)
                change = "is gone" if now_seen == "missing" else "changed"
                notes.append(f"- `{e['id']}` rests on `{link['to']}`, which {change} since it was recorded: "
                             f"\"{e['text']}\". Check it still holds before relying on it; then `wb update {e['id']} "
                             f"--reviewed`, or replace/forget it.")
    return notes


REPORT_MAX = 5  # items per kind of finding at session start; `wb check` lists them all


def session_report(wb, full=False, journal_offers=True):
    """Run the lifecycle and return what Claude should hear at the start of a session ('' if nothing).
    Findings are grouped and capped, so a large or neglected store costs a few lines, not pages."""
    if wb.damaged:
        return (f"[workbook] The store `.workbook/entries.json` is unreadable ({wb.damaged}). Guards keep working from "
                f"{wb.recovered_from or 'nothing: no good copy was found, so recorded rules are NOT enforced'}; "
                "nothing is recorded or rewritten until it is fixed. Tell the user; `wb repair` sets the file aside "
                "and restores that copy.")
    groups = []
    expired = expire(wb)
    groups.append([f"- Expired `{e['id']}` ({reason}): \"{e['text']}\" no longer applies." for e, reason in expired])
    groups.append([f"- `{e['id']}`: {needs_review(wb.root, e)}. If the work is done, `wb forget {e['id']} --why \"...\"`."
                   for e in wb.active() if needs_review(wb.root, e)])
    lost = orphaned(wb)
    moves = _nfc_moves(renames(wb.root))
    moved = follow_moves(wb, lost, moves)
    groups.append([f"- `{e['id']}` followed its code: {', '.join(old)} -> {', '.join(e['paths'])} (git: {commit}). "
                   f"\"{e['text']}\" now applies there." for e, old, commit in moved])
    moved_ids = {m[0]["id"] for m in moved}
    groups.append([f"- `{e['id']}` is scoped to {', '.join(e['paths'])}, which matches no file any more."
                   for e in lost if e["id"] not in moved_ids])
    if groups[-1]:
        groups[-1].append("  If the code moved, re-record those with the new paths (`wb remember ... --replaces <id>`); "
                          "if obsolete, `wb forget <id> --why \"...\"`.")
    reused = reused_paths(wb, [e for e in wb.active() if e["id"] not in moved_ids], moves)
    groups.append([f"- `{e['id']}` is scoped to `{old}`, whose files were moved to `{new}` in {commit}, while `{old}` "
                   f"was reused by new files: review whether this rule should move to `{new}` (`wb remember ... "
                   f"--paths {new} --replaces {e['id']}`) or stay." for e, old, new, commit in reused])
    gone = []
    for e, ref, commit, new in gone_references(wb, moves):
        where = f"was renamed to `{new}`" if new else f"no longer exists (last change: {commit})"
        gone.append(f"- `{e['id']}` names `{ref}`, which {where}: \"{e['text']}\". If it no longer applies, "
                    f"`wb forget {e['id']} --why \"...\"`; if what it names moved, re-record it with `--replaces {e['id']}`.")
    groups.append(gone)
    groups.append(evidence_changed(wb, journal_offers))
    idle = unused(wb)
    for e in idle if journal_offers else []:  # `wb check` shows them without using up the session-start offer
        wb.journal("retire-offered", id=e["id"])
    groups.append([f"- `{e['id']}` ({', '.join(e['paths'])}) applied to no change in the last {UNUSED_AFTER} sessions: "
                   f"\"{e['text']}\". Not using a rule is no evidence it is wrong; mention it to the user only if you "
                   "see a reason it no longer holds." for e in idle])
    stale = []
    for st in stale_references(wb):
        hint = (f" git shows it was renamed to `{st['renamed_to']}` in {st['commit']}." if st["renamed_to"]
                else " It may have been moved or deleted.")
        stale.append(f"- Stale instruction in {st['file']}:{st['line']}: `{st['ref']}` no longer exists.{hint} "
                     f"Line: \"{st['text'][:160]}\"")
    groups.append(stale)
    if render_orphan(wb.root):
        groups.append(["- CLAUDE.md has a `<!-- workbook:begin -->` line without its end marker, so the Workbook block "
                       "is not updated (the lines below it could be lost). Ask the user to restore the end marker "
                       "or remove the begin line."])
    notes = []
    for g in groups:
        items = [x for x in g if x.startswith("- ")]
        if not full and len(items) > REPORT_MAX:
            notes += items[:REPORT_MAX] + [f"- ... and {len(items) - REPORT_MAX} more like these: `wb check` lists them."]
            notes += [x for x in g if not x.startswith("- ")]
        else:
            notes += g
    if not notes:
        return ""
    tail = ("\nFix stale instruction lines in place now (edit that line; don't add a new one) so they stop misleading "
            "future sessions, and tell the user what you changed." if stale else "")
    return "[workbook] Lifecycle check at session start (" + now() + "):\n" + "\n".join(notes) + tail
