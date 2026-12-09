"""`wb`: the command Claude (or a person) uses to keep the project's Workbook.

    wb remember "<one-line rule>" --why "<reason>" [options]   record a decision, rule, constraint or lesson
    wb find <words>                                              entries relevant to a task
    wb show <id|family>                                          an entry, or a family's entries, in full
    wb family <name> "<summary>"                                 group related entries (loaded on demand)
    wb update <id> [--why|--terms|--part-of|--evidence|--reviewed]  enrich an entry without changing its claim
    wb list [--all]                                              what is kept, and where it is projected
    wb forget <id> --why "<reason>"                              end an entry (kept in history)
    wb allow <id> --why "<the user's words>"                     exception the user asked for: this session, 10 min
    wb check                                                     run the lifecycle check now
    wb repair                                                    restore an unreadable store from its last good copy
"""
import argparse
import json
import re
import secrets
import sys

from . import lifecycle
from datetime import datetime, timezone

from .core import (KINDS, Damaged, Workbook, covered, git_ok, normalize_paths, now, similarity, split_paths,
                   who_default, words, file_seen, atomic_write, safe_id)
from . import render
from .index import Index, lifetime
from .render import human_lines, instruction_files, line_digest, remove_line
from .scrub import has_secret, inspect_tree

SIMILAR = 0.3  # word overlap from which an existing line counts as "the same subject"
COVERED = 0.4  # share of the new entry's words a line already holds: "already said there"


def _where(e):
    return f".claude/rules/workbook-{e['id']}.md" if e.get("paths") else "CLAUDE.md (workbook block)"


def related(wb, text, terms=()):
    """Existing active entries and human-written instruction lines on the same subject. Line refs carry a short
    hash of the line (`CLAUDE.md:12#a1b2`), so a replacement hits exactly the line that was shown.
    Entries are found by wording (overlap) and by the relevance index (shared terms and scope words), so a
    paraphrase that reuses an entry's terms is caught too."""
    out, seen = [], set()
    claims = [e for e in wb.active() if e.get("kind") != "family"]
    for e in claims:
        s = similarity(text, e["text"])
        if s >= SIMILAR or covered(text, e["text"]) >= COVERED:
            out.append((s, e["id"], e["text"]))
            seen.add(e["id"])
    idx = Index(wb.entries)
    query = " ".join([text, *terms])
    for score, e, matched in idx.rank(query, candidates=[e for e in claims if e["id"] not in seen], mode="related"):
        out.append((min(score / 20, 0.99), e["id"], e["text"]))  # a candidate to review, never replaced on its own
        seen.add(e["id"])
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
    listed = {ref.split("#")[0] for _, ref, _ in related(wb, text)}
    if num in lines and f"{path.relative_to(wb.root)}:{num}" in listed:  # without a hash: a line wb would list
        return path, num, lines[num]
    raise SystemExit(f"wb: line {ref!r} is not one `wb remember` lists for this rule (or is gone): nothing replaced. "
                     "Use the ref exactly as listed, with its #hash.")


class _Declined(Exception):
    """Internal control-flow signal to exit a transaction cleanly without committing."""


def _warn_recovered(wb):
    """Print a one-line warning to stderr when a read-only CLI command reads from a recovered backup."""
    if getattr(wb, "damaged", ""):
        print(f"wb: warning: store is damaged ({wb.damaged}); showing "
              f"{wb.recovered_from or 'no entries'}. Run `wb repair` to restore.", file=sys.stderr)


def _rel_context(wb, ref):
    """Compact scope/lifetime/family annotation for related entries listed on exit 3."""
    e = wb.get(ref)
    if not e:
        return ""
    bits = []
    if e.get("paths"):
        bits.append("paths: " + ", ".join(e["paths"]))
    if e.get("until"):
        text = render.until_text(e).strip()
        if text.lower().startswith("until "):
            text = text[6:].strip()
        bits.append("until: " + (text or "conditional"))
    elif lifetime(e) == "review on change":
        bits.append("lifetime: review on change")
    if e.get("part_of"):
        fam = wb.get(e["part_of"])
        suffix = " (ended family)" if fam and fam.get("status", "active") != "active" else ""
        bits.append("family: " + e["part_of"] + suffix)
    return f"  [{' | '.join(bits)}]" if bits else ""


def _already_merged(wb, snap):
    """Refuse --until-merged when the branch strictly precedes its base branch (already merged)."""
    if not isinstance(snap, dict):
        return ""
    tip = snap.get("tip") or ""
    into = snap.get("into") or ""
    if not tip or not into or snap.get("ahead", 0) != 0:
        return ""
    base_tip, _ = lifecycle.branch_tip(wb.root, into)
    if base_tip and tip != base_tip and git_ok(wb.root, "merge-base", "--is-ancestor", tip, base_tip):
        return f"branch `{snap.get('merged')}` is already merged into `{into}`"
    return ""


def _until(wb, a):
    if a.until_merged:
        snap = lifecycle.branch_snapshot(wb.root, a.until_merged)
        why = _already_merged(wb, snap)
        if why:
            raise SystemExit(f"wb: not recorded. {why}.")
        return snap
    if a.until_date:
        moment = lifecycle.end_moment(a.until_date)
        if moment is None:
            raise SystemExit(f"wb: --until-date {a.until_date!r} is not a date (YYYY-MM-DD) or a moment with a zone "
                             "(YYYY-MM-DDTHH:MMZ or YYYY-MM-DDTHH:MM+01:00)")
        if moment <= datetime.now(timezone.utc):
            raise SystemExit(f"wb: --until-date {a.until_date} is not in the future: the entry would expire at once")
        return {"date": a.until_date.strip()}
    if a.until_gone:
        return {"gone": normalize_paths([a.until_gone])[0].replace("/**", "")}
    return None


def _refuse_if_secret(wb, payload):
    """Validate a structured payload before serialization or file edits; refuse with safe category names."""
    _, count, cats = inspect_tree(payload, wb.root)
    if count:
        why = f" ({', '.join(cats)})" if cats else ""
        raise SystemExit(
            f"wb: refused. This looks like it contains a secret value{why}. Record a safe symbolic reference "
            "instead (e.g. '$STAGING_TOKEN', 'os.environ[\"API_KEY\"]', 'op://vault/item/field'), never the value."
        )


def _is_local_only(path, root):
    rel = str(path.relative_to(root)).replace("\\", "/")
    return rel == "CLAUDE.local.md" or rel.endswith(".local.md")


def cmd_remember(wb, a):
    text = " ".join(a.text).strip()
    if not text:
        raise SystemExit("wb: say what to remember, in one line")
    if "\n" in text:
        text = " ".join(text.split())
    _refuse_if_secret(wb, {
        "text": text, "why": a.why or "", "who": a.who or "",
        "until": [a.until_merged or "", a.until_date or "", a.until_gone or ""],
        "paths": a.paths or [], "replaces": a.replaces or [],
        "terms": _terms(a), "see": a.see or [], "evidence": a.evidence or [],
        "part_of": a.part_of or "", "source": a.source or "",
    })
    try:
        paths = normalize_paths(split_paths(a.paths), wb.root) if a.paths else []
    except ValueError as exc:
        raise SystemExit(f"wb: {exc}")
    if a.part_of and not (wb.get(a.part_of, active=True) or {}).get("kind") == "family":
        raise SystemExit(f"wb: no family {a.part_of!r}; create it with `wb family <name> \"<one-line summary>\"`")
    originals = {}  # instruction files changed so far: restored if anything later fails (store unchanged too)
    try:
        with wb.transaction():
            # Inside the exclusive lock after _load(): concurrent identical remembers serialize here.
            if not a.replaces and not a.new:
                rel = related(wb, text, _terms(a))
                if rel:
                    print("wb: not recorded yet. These already cover a similar subject:")
                    for s, ref, line in rel:
                        print(f"  {ref}  {line}{_rel_context(wb, ref)}")
                    print("Decide how the new one relates, then act:\n"
                          "- replaces one (outdated or contradicting): rerun with --replaces <ref> (repeatable); the old one "
                          "stays in history\n"
                          "- says the same thing: don't record it again; to add the user's reason or terms to an entry: "
                          "`wb update <id> --why \"...\" --terms ...` (for a person's line, add the reason to that line)\n"
                          "- a narrower case, another scope or a complement: rerun with --new (with --part-of <family> to keep "
                          "related entries together)\n"
                          "- unrelated: rerun with --new")
                    wb.journal("declined", similar=[ref for _, ref, _ in rel])
                    raise _Declined()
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
            _apply_links(wb, entry, a)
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
                originals.setdefault(path, path.read_text())
                if not remove_line(path, n, line):
                    raise SystemExit(f"wb: {path.relative_to(wb.root)}:{n} changed meanwhile: nothing replaced")
                rel_p = f"{path.relative_to(wb.root)}:{n}"
                if _is_local_only(path, wb.root):
                    # Never promote raw local-only text into git-tracked entries.json.
                    replaced.append({"ref": rel_p, "sha": line_digest(line), "local": True})
                else:
                    replaced.append({"ref": rel_p, "text": wb.scrub(line.strip())[0]})
            if replaced:
                entry["supersedes"] = replaced
    except _Declined:
        return 3
    except BaseException:
        for path, original in originals.items():
            atomic_write(path, original)
        raise
    wb.journal("recorded", id=entry["id"])
    print(f"Recorded `{entry['id']}` ({entry['kind']}) -> {_where(entry)}. Tell the user in one line what you "
          f"recorded; they can undo it with `wb forget {entry['id']}`.")
    for r in entry.get("supersedes", []):
        print(f"  replaced: {r.get('text') or r.get('ref', '')}")
    if not entry.get("part_of"):
        fams = [e for e in wb.active() if e.get("kind") == "family"]
        fam = Index(wb.entries).suggest_family(" ".join([text, *_terms(a)])) if fams else None
        if fam:
            print(f"  it may belong with family `{fam['id']}` ({fam['text']}): "
                  f"`wb update {entry['id']} --part-of {fam['id']}` if so.")
    if entry.get("until") and entry["until"].get("merged") and not entry["until"].get("tip"):
        print(f"  note: branch `{a.until_merged}` does not exist here (locally or as a remote branch) yet; "
              "the entry expires once it exists and is merged, or end it with `wb forget`.")
    return 0


def _terms(a):
    return [t.strip() for chunk in (getattr(a, "terms", None) or []) for t in chunk.split(",") if t.strip()]


def _apply_links(wb, entry, a):
    """Terms, family, references and evidence: the links an entry has besides its scope (paths), its end condition
    (until) and what it replaced (supersedes)."""
    terms = _terms(a)
    if terms:
        entry["terms"] = sorted(dict.fromkeys(entry.get("terms", []) + terms))
    if getattr(a, "part_of", None):
        entry["part_of"] = a.part_of
    if getattr(a, "always", False):
        entry["always"] = True
    links = list(entry.get("links") or [])
    for ref in getattr(a, "see", None) or []:
        links.append({"rel": "see", "to": ref})
    for path in getattr(a, "evidence", None) or []:
        rel = normalize_paths([path])[0]
        if (wb.root / rel).is_dir() or "*" in rel:
            raise SystemExit(f"wb: --evidence names one file (a lockfile, a config), not a folder: {path!r}")
        links = [x for x in links if not (x.get("rel") == "evidence" and x.get("to") == rel)]
        links.append({"rel": "evidence", "to": rel, "seen": file_seen(wb.root, rel)})
    if links:
        entry["links"] = links


def cmd_family(wb, a):
    """A family: a one-line summary of a subject that its member entries link to with --part-of. CLAUDE.md shows
    the summary and the members' ids; Claude loads the members with `wb show` when the task needs them."""
    name = re.sub(r"[^a-z0-9-]+", "-", a.name.lower()).strip("-")[:60].strip("-")
    summary = " ".join(a.summary).strip()
    if not name or not summary:
        raise SystemExit("wb: wb family <name> \"<one-line summary of the subject>\"")
    _refuse_if_secret(wb, {"name": name, "summary": summary, "terms": _terms(a), "who": a.who or ""})
    with wb.transaction():
        if wb.get(name):
            raise SystemExit(f"wb: `{name}` already exists")
        entry = {"id": name, "kind": "family", "text": summary, "why": "", "who": a.who or who_default(wb.root),
                 "when": now(), "source": "conversation", "status": "active"}
        if _terms(a):
            entry["terms"] = _terms(a)
        wb.entries.append(entry)
        for eid in a.members or []:
            m = wb.get(eid, active=True)
            if not m or m.get("kind") == "family":
                raise SystemExit(f"wb: no active entry {eid!r} to add")
            m["part_of"] = name
    print(f"Family `{name}` created. Add entries with `wb remember ... --part-of {name}` or "
          f"`wb update <id> --part-of {name}`.")
    return 0


def cmd_update(wb, a):
    """Enrich an entry without changing its claim: reason, terms, family, references, evidence, review."""
    _refuse_if_secret(wb, {
        "why": a.why or "", "terms": _terms(a), "see": a.see or [],
        "evidence": a.evidence or [], "part_of": a.part_of or "",
    })
    with wb.transaction():
        e = wb.get(a.id, active=True)
        if not e:
            raise SystemExit(f"wb: no active entry {a.id!r}")
        if e.get("kind") == "family" and a.part_of and a.part_of != "-":
            raise SystemExit("wb: a family cannot be part of another family (families do not nest)")
        if a.part_of and a.part_of != "-" and (wb.get(a.part_of, active=True) or {}).get("kind") != "family":
            raise SystemExit(f"wb: no family {a.part_of!r}")
        before = {k: e.get(k) for k in ("why", "terms", "part_of", "links", "always") if e.get(k)}
        if a.why:
            e["why"] = a.why
        if a.part_of == "-":
            e.pop("part_of", None)
            a.part_of = None
        if a.reviewed:
            for link in e.get("links") or []:
                if link.get("rel") == "evidence":
                    link["seen"] = file_seen(wb.root, link["to"])
        if a.not_always:
            e.pop("always", None)
        _apply_links(wb, e, a)
        e.setdefault("history", []).append({"when": now(), "updated": before, "reviewed": bool(a.reviewed)})
    print(f"Updated `{e['id']}`.")
    return 0


def _family_ref(wb, e):
    fid = e.get("part_of")
    if not fid:
        return ""
    fam = wb.get(fid)
    if fam and fam.get("status", "active") != "active":
        return f"  family: `{fid}` (ended family)"
    if not fam:
        return f"  family: `{fid}` (missing family)"
    return f"  family: `{fid}`"


GUARD_SCOPE = "recognized writes blocked; reads are not blocked by Workbook"


def describe(wb, e, idx=None):
    status = e.get("status", "active")
    label = f"`{e['id']}` ({e['kind']})" + (f" [{status.upper()}]" if status != "active" else "")
    lines = [f"{label}: {e['text']}"]
    if e.get("why"):
        lines.append(f"  why: {e['why']}")
    if status == "active":
        lines.append(f"  {e.get('who', '')}, {(e.get('when') or '')[:10]}; holds {lifetime(e)}"
                     + (f" ({render.until_text(e).strip()})" if e.get("until") else ""))
    else:
        ended = (e.get("ended") or "")[:10]
        line = f"  {e.get('who', '')}, {(e.get('when') or '')[:10]}; ended"
        if ended:
            line += f" {ended}"
        if e.get("ended_why"):
            line += f": {e['ended_why']}"
        lines.append(line)
    if e.get("paths"):
        lines.append(f"  applies to: {', '.join(e['paths'])}" + (f" ({GUARD_SCOPE})" if e.get("enforce") == "block" else
                                                                ", no edits" if e.get("no_edit") else ""))
    if e.get("terms"):
        lines.append(f"  terms: {', '.join(e['terms'])}")
    fam_line = _family_ref(wb, e)
    if fam_line:
        lines.append(fam_line)
    for link in e.get("links") or []:
        lines.append(f"  {link['rel']}: {link['to']}")
    for old in e.get("supersedes") or []:
        lines.append(f"  replaced: {old.get('text') or old.get('ref', '')}")
    return "\n".join(lines)


def _member_line(wb, m):
    status = m.get("status", "active")
    tag = "" if status == "active" else f" [{status.upper()}]"
    scope = f"  [paths: {', '.join(m['paths'])}]" if m.get("paths") else ""
    why_end = f"  (ended: {m['ended_why']})" if status != "active" and m.get("ended_why") else ""
    return f"  `{m['id']}`{tag} ({m['kind']}): {m['text']}{scope}{why_end}"


def cmd_show(wb, a):
    _warn_recovered(wb)
    brief = getattr(a, "brief", False)
    include_all = getattr(a, "all", False)
    for eid in a.ids:
        e = wb.get(eid)
        if not e:
            print(f"wb: no entry {eid!r}")
            continue
        print(describe(wb, e))
        if e.get("kind") == "family":
            active = [m for m in wb.active() if m.get("part_of") == e["id"]]
            ended = [m for m in wb.entries if m.get("part_of") == e["id"]
                     and m.get("status", "active") != "active"]
            compact = brief or len(active) + (len(ended) if include_all else 0) > 8
            print(f"  active members: {len(active)}")
            if active:
                for m in active:
                    print(_member_line(wb, m) if compact else "\n" + describe(wb, m))
            else:
                print("  (no active entries yet)")
            if ended:
                if include_all:
                    print(f"  ended/historical members: {len(ended)}")
                    for m in ended:
                        print(_member_line(wb, m) if compact else "\n" + describe(wb, m))
                else:
                    print(f"  (+{len(ended)} ended/historical member"
                          f"{'s' if len(ended) != 1 else ''}; `wb show {eid} --all` includes them)")
        wb.journal("shown", id=eid)
    return 0


def cmd_find(wb, a):
    _warn_recovered(wb)
    query = " ".join(a.words)
    idx = Index(wb.entries, wb.root)
    paths = tuple(normalize_paths(a.path)) if a.path else ()
    hits = idx.rank(query, limit=a.limit, mode="find", paths=paths)
    if not hits:
        print("Nothing in the Workbook matches. (`wb list` shows everything.)")
        return 0
    for score, e, matched in hits:
        fam = f" [family {e['part_of']}]" if e.get("part_of") else ""
        why = idx.reasons.get(e["id"]) if a.explain else ""
        print(f"{e['id']}{fam}  {e['text']}\n    matched: {why or ', '.join(matched)} · {lifetime(e)}")
    return 0


def cmd_map(wb, a):
    """The project map. Claude writes the sections; this keeps the file owned, scrubbed, contained and atomic."""
    from . import projectmap as pm
    try:
        if a.action == "init":
            with wb.lock():
                pm.init(wb, a.purpose or "")
            print(f"Created {pm.MAP_FILE}. Add sections with `wb map set \"<Section>\" \"<text>\"`: what this project "
                  "needs (e.g. Purpose, Current state, Map of where things live, Workflow, Next steps). Keep it slim; "
                  "rules and decisions go to `wb remember`.")
            return 0
        if a.action == "adopt":
            with wb.lock():
                changed = pm.adopt(wb)
            print(f"{pm.MAP_FILE} is now maintained with `wb map set` (one marker line added)." if changed
                  else f"{pm.MAP_FILE} is already maintained by Workbook.")
            return 0
        if a.action == "set":
            if not a.section:
                raise pm.MapError("usage: wb map set \"<Section>\" \"<text>\" (or - to read the text from stdin)")
            text = sys.stdin.read() if a.text == ["-"] else " ".join(a.text)
            if not text.strip() and not a.remove:
                raise pm.MapError("no text given; use --remove to drop a section")
            with wb.lock():
                result = pm.set_section(wb, a.section, text, remove=a.remove)
            print(f"{pm.MAP_FILE}: section \"{a.section}\" {result}." if result != "created"
                  else f"Created {pm.MAP_FILE} with section \"{a.section}\".")
            wb.journal("map-set", section=a.section[:80], result=result)
            broken = pm.broken_pointers(wb.root)
            if broken:
                print("  these paths in the map do not exist: " + ", ".join(f"`{b}`" for b in broken[:8]))
            return 0
    except pm.MapError as exc:
        raise SystemExit(f"wb: {exc}")
    st = pm.state(wb.root)
    if st == "absent":
        print(f"No {pm.MAP_FILE}. `wb map init` or `wb map set \"Purpose\" \"...\"` creates one.")
        return 0
    text = pm.read(wb.root) or ""
    print(f"{pm.MAP_FILE}: " + ("maintained by Workbook" if st == "owned" else "maintained by hand (not changed by "
                                "Workbook; `wb map adopt` to let it)"))
    for title, body in pm.sections(text):
        print(f"  ## {title}  ({len(body.splitlines())} lines)")
    broken = pm.broken_pointers(wb.root, text)
    if broken:
        print("  missing paths named in it: " + ", ".join(f"`{b}`" for b in broken[:12]))
    return 0


def cmd_list(wb, a):
    _warn_recovered(wb)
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
        enforce = f" BLOCK ({GUARD_SCOPE})" if e.get("enforce") == "block" else ""
        print(f"{e['id']}  {e['kind']}{scope}{enforce}{status}\n    {e['text']}"
              + (f"\n    why: {e['why']}" if e.get("why") else "")
              + f"\n    {e.get('who', '')}, {e.get('when', '')}; violations {e.get('violations', 0)}")
    return 0


def cmd_forget(wb, a):
    if a.why:
        _refuse_if_secret(wb, {"why": a.why})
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
    _refuse_if_secret(wb, {"why": a.why})
    if not 1 <= a.minutes <= ALLOW_MAX:
        raise SystemExit(f"wb: --minutes must be between 1 and {ALLOW_MAX}")
    nonce = secrets.token_hex(8)
    wb.journal("pending-grant", id=e["id"], why=a.why, minutes=a.minutes, nonce=nonce, rev=wb.revision(e))
    # The hooks bind the exception to the session whose `wb allow` command printed this grant and nonce.
    print(f"Exception for `{e['id']}` in this session for the next {a.minutes} minutes: {e['text']} [grant:{nonce}]\n"
          "The rule stays in force afterwards. Make only the change the user asked for.")
    return 0


def cmd_check(wb, a):
    print(lifecycle.session_report(wb, full=True, journal_offers=False) or "Nothing expired or stale.")
    return 0


def cmd_repair(wb, a):
    if not wb.damaged:
        print("The store is readable: nothing to repair.")
        return 0
    print("wb: " + wb.repair())
    render.render(wb)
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
            if has_secret(item, wb.root):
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
            if e["kind"] == "family" and item.get("id"):
                if not safe_id(item["id"]):
                    raise ValueError(f"family id {item['id']!r} must be lowercase letters, digits and hyphens")
                e["id"], e["status"] = item["id"], "active"
                wb.entries.append(e)
                continue
            e = wb.add(e)
            if item.get("supersedes_text"):
                for path in instruction_files(wb.root):
                    for n, line in human_lines(path):
                        if line.strip().lstrip("-* ").rstrip() == item["supersedes_text"].strip():
                            remove_line(path, n, line)
                            rel_p = f"{path.relative_to(wb.root)}:{n}"
                            if _is_local_only(path, wb.root):
                                e["supersedes"] = [{"ref": rel_p, "sha": line_digest(line), "local": True}]
                            else:
                                e["supersedes"] = [{"ref": rel_p, "text": wb.scrub(line.strip())[0]}]
    print(f"Seeded {len(data) - skipped} of {len(data)}" + (f" ({skipped} refused: they hold a secret)" if skipped else ""))
    return 0


def _link_args(p):
    p.add_argument("--terms", action="append", help="keywords, concepts or aliases someone might use for this "
                   "(comma-separated): how it is found later")
    p.add_argument("--part-of", metavar="FAMILY", help="family this belongs to (see `wb family`)")
    p.add_argument("--see", action="append", metavar="REF", help="a related doc, file, URL or entry id")
    p.add_argument("--evidence", action="append", metavar="PATH",
                   help="a file this rests on: when it changes, the entry is offered for review")
    p.add_argument("--always", action="store_true", help="keep it in CLAUDE.md in full even inside a family")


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
    r.add_argument("--until-date", metavar="WHEN",
                   help="ends when this day begins (YYYY-MM-DD, UTC) or at this moment (YYYY-MM-DDTHH:MMZ, or with +HH:MM)")
    r.add_argument("--until-gone", metavar="PATH", help="ends when PATH no longer exists")
    r.add_argument("--replaces", action="append", metavar="REF", help="entry id or FILE:LINE this replaces")
    r.add_argument("--new", action="store_true", help="record even though similar lines exist")
    _link_args(r)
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

    fa = sub.add_parser("family", help="group related entries under a one-line summary (loaded on demand)")
    fa.add_argument("name")
    fa.add_argument("summary", nargs="+")
    fa.add_argument("--terms", action="append")
    fa.add_argument("--members", nargs="*", help="existing entry ids to put in the family")
    fa.add_argument("--who")

    up = sub.add_parser("update", help="add a reason, terms, family, references or evidence to an entry")
    up.add_argument("id")
    up.add_argument("--why")
    up.add_argument("--reviewed", action="store_true", help="its evidence was checked and it still holds")
    up.add_argument("--not-always", action="store_true", help=argparse.SUPPRESS)
    _link_args(up)

    sh = sub.add_parser("show", help="an entry, or a family with its entries, in full")
    sh.add_argument("ids", nargs="+")
    sh.add_argument("--all", action="store_true", help="for a family: include ended/historical members")
    sh.add_argument("--brief", action="store_true", help="for a family: one line per member")

    fi = sub.add_parser("find", help="entries relevant to some words")
    fi.add_argument("words", nargs="+")
    fi.add_argument("--limit", type=int, default=8)
    fi.add_argument("--path", action="append", default=[], help="only entries that apply to this file (repeatable)")
    fi.add_argument("--explain", action="store_true", help="say why each entry matched (field, alias, scope)")

    mp = sub.add_parser("map", help="the project map (WORKBOOK.md): purpose, state, where things live")
    mp.add_argument("action", nargs="?", default="status", choices=("status", "init", "adopt", "set"))
    mp.add_argument("section", nargs="?", help="for set: the section title, e.g. \"Current state\"")
    mp.add_argument("text", nargs="*", help="for set: the section's new text (- reads it from stdin)")
    mp.add_argument("--purpose", help="for init: one or two lines on what the project is")
    mp.add_argument("--remove", action="store_true", help="for set: remove the section")

    sub.add_parser("check", help="run the lifecycle check (expiry, stale references)")
    sub.add_parser("repair", help="restore an unreadable or missing store from its last good copy")
    s = sub.add_parser("seed", help=argparse.SUPPRESS)
    s.add_argument("file", default="-", nargs="?")

    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 0
    if a.cmd == "remember" and a.enforce == "block" and not (a.paths and a.no_edit):
        raise SystemExit("wb: --enforce block needs --paths and --no-edit (it blocks edits to those files)")
    wb = Workbook()
    if wb.damaged and a.cmd not in ("list", "repair", "show", "find", "map"):
        raise SystemExit(f"wb: the store {wb.file.relative_to(wb.root)} is unreadable ({wb.damaged}). Nothing was "
                         f"changed. Guards keep working from {wb.recovered_from or 'nothing: no good copy was found'}. "
                         "Fix the file by hand, or run `wb repair` to restore that copy.")
    try:
        return {"remember": cmd_remember, "list": cmd_list, "forget": cmd_forget, "allow": cmd_allow,
                "check": cmd_check, "seed": cmd_seed, "repair": cmd_repair, "family": cmd_family,
                "update": cmd_update, "show": cmd_show, "find": cmd_find, "map": cmd_map}[a.cmd](wb, a)
    except Damaged as exc:
        raise SystemExit(f"wb: the store became unreadable ({exc}); nothing was changed. Run `wb repair`.")
    except (ValueError, OSError) as exc:  # bad seed value or symlink/storage containment violation: nothing stored
        raise SystemExit(f"wb: {exc}; nothing was stored")
