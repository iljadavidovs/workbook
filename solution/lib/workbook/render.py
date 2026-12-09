"""Projections: compile active entries into the files Claude Code already loads.

- Entries without paths -> one managed block at the end of the project's CLAUDE.md.
- Entries with paths    -> `.claude/rules/workbook-<id>.md` with `paths:` frontmatter, which Claude Code
                           loads only when a matching file is read or edited.
Rendering is regenerated from the store, never appended to, so it cannot drift or duplicate.
Lines people wrote are never rewritten here, except one named explicitly with `wb remember --replaces`.
"""
import hashlib
import json
import os
import re
from pathlib import Path

from .core import inside, is_glob, safe_id

BEGIN, END = "<!-- workbook:begin -->", "<!-- workbook:end -->"
KIND_ORDER = {"constraint": 0, "rule": 1, "decision": 2, "command": 3, "lesson": 4}
HEADER = "## Workbook (kept by the workbook plugin from what was agreed here: change with `wb`, not by hand)"


MARKER = "<!-- Kept by the workbook plugin"


def _oneline(text):
    """Sanitize a rendered single-line field: no newlines, control/non-printable characters, managed-block
    markers, code fences, or spoofed plugin ownership markers can escape into rendered Markdown."""
    s = " ".join(str(text if text is not None else "").split())
    s = "".join(c for c in s if c.isprintable() or c == " ")
    s = s.replace(BEGIN, "[workbook:begin]").replace(END, "[workbook:end]")
    s = s.replace("```", "` ` `").replace("~~~", "~ ~ ~")
    return s.replace(MARKER, "[workbook:kept-by]")


def _bare(text):
    """A one-line value safe inside an inline code span."""
    return _oneline(text).replace("`", "'")


def _code(text):
    return f"`{_bare(text)}`"


def until_text(e):
    u = e.get("until")
    if not isinstance(u, dict):
        return ""
    if u.get("merged"):
        return f" Until branch {_code(u['merged'])} is merged."
    if u.get("date"):
        return f" Until {_bare(u['date'])}."
    if u.get("gone"):
        return f" Until {_code(u['gone'])} is gone."
    return ""


def entry_line(e):
    why = f" Why: {_oneline(e['why']).rstrip('.')}." if e.get("why") else ""
    meta = ", ".join(x for x in (_oneline(e.get("who")), _oneline(e.get("when"))[:10],
                                 _code(e["id"]) if e.get("id") else "") if x)
    block = " Enforced: edits here are blocked." if e.get("no_edit") and e.get("enforce") == "block" else ""
    text = _oneline(e.get("text", "")).rstrip()
    text += "" if text.endswith((".", "!", "?", ":")) or not why else "."
    return f"- {text}{why}{until_text(e)}{block} ({meta})"


def _sorted(entries):
    return sorted(entries, key=lambda e: (KIND_ORDER.get(e.get("kind"), 9), e.get("when", "")))


INDEX_MAX = 8  # scopes named in the index line; the rest are counted (a store with 45 scopes stays one short line)


def scoped_index(entries):
    """One line naming where folder rules apply, without their content: they load with their files, so a question
    like 'what are our rules?' would otherwise miss them (field trial)."""
    counts = {}
    for e in entries:
        key = ", ".join(_bare(p) for p in (e.get("paths") or []))
        if not key:
            continue
        n, blocked = counts.get(key, (0, False))
        counts[key] = (n + 1, blocked or (e.get("no_edit") and e.get("enforce") == "block"))
    if not counts:
        return []
    items = sorted(counts.items(), key=lambda kv: (not kv[1][1], kv[0]))  # blocked scopes first
    parts = [f"{_code(k)} ({n}{', edits blocked' if b else ''})" for k, (n, b) in items[:INDEX_MAX]]
    more = f" and {len(items) - INDEX_MAX} more" if len(items) > INDEX_MAX else ""
    return ["- Rules for some paths load when you work there; `wb list` shows them all: " + ", ".join(parts) + more + "."]


def family_lines(families, members):
    """A family in CLAUDE.md: its one-line summary and the ids of its entries, which Claude loads with `wb show` when
    the task touches the subject (progressive disclosure: the summary costs one line, however big the family)."""
    out = []
    for f in sorted(families, key=lambda f: f["id"]):
        ids = [_bare(m["id"]) for m in members if m.get("part_of") == f["id"]]
        listed = ", ".join(_code(i) for i in ids[:6]) + (f" and {len(ids) - 6} more" if len(ids) > 6 else "")
        tail = f" Entries: {listed}; read them with `wb show {_bare(f['id'])}` before working on this." if ids else ""
        out.append(f"- {_oneline(f['text']).rstrip('.')}. (family {_code(f['id'])}){tail}")
    return out


def block_text(entries, scoped=()):
    """The CLAUDE.md block: entries in full, families as one line each, and the index of folder rules."""
    from .index import folded
    if not entries and not scoped:
        return ""
    families = {e["id"]: e for e in entries if e.get("kind") == "family"}
    full = [e for e in entries if e.get("kind") != "family" and not folded(e, families)]
    folded_ = [e for e in entries + list(scoped) if e.get("kind") != "family" and folded(e, families)]
    return "\n".join([BEGIN, HEADER, *map(entry_line, _sorted(full)), *family_lines(families.values(), folded_),
                      *scoped_index(scoped), END])


# ---------- ownership: the plugin changes only what it can prove it wrote ----------

OWNED = re.compile(r"<!-- Kept by the workbook plugin; change with `wb`\. sha:([0-9a-f]{12}) -->\n")


def _digest(body):
    return hashlib.sha256(body.encode()).hexdigest()[:12]


def rule_file_text(e):
    """A generated rule file: its marker carries a hash of the rest, so an edited copy is no longer ours."""
    paths = [_bare(p) for p in (e.get("paths") or [])] or [""]
    globs = []
    for p in paths:
        globs += [p] if is_glob(p) else [p, p.rstrip("/") + "/**"]  # a bare name: the file, or the folder's contents
    front = "---\npaths:\n" + "\n".join(f"  - {json.dumps(g)}" for g in dict.fromkeys(globs)) + "\n---\n"
    body = f"# Workbook rule for {', '.join(paths)}\n\n{entry_line(e)}\n"
    return front + f"<!-- Kept by the workbook plugin; change with `wb`. sha:{_digest(front + body)} -->\n" + body


LEGACY_MARK = "<!-- Kept by the workbook plugin; change with `wb`. -->\n"  # C4 files, before the hash


def owned(path, known=()):
    """Is this a rule file the plugin wrote, unchanged since? (name, marker and content hash all agree; a file from
    before the hash counts if it has the old marker and names an entry of this store)"""
    try:
        if path.is_symlink() or not path.is_file():
            return False
        text = path.read_text()
    except OSError:
        return False
    m = OWNED.search(text)
    if not m:
        return LEGACY_MARK in text and path.name[len("workbook-"):-len(".md")] in known
    return bool(m) and _digest(text[:m.start()] + text[m.end():]) == m.group(1)


def find_block(text):
    """(start, end) line indexes of the managed block: marker lines on their own, outside fenced code
    (a fenced example of the markers is documentation, not the block)."""
    lines, fenced, start = text.split("\n"), False, None
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("```") or s.startswith("~~~"):
            fenced = not fenced
        elif not fenced and s == BEGIN and start is None:
            start = i
        elif not fenced and s == END and start is not None:
            return start, i
    return None


def orphan_marker(text):
    """A begin marker outside code with no end marker after it: rendering would append a second block, and the
    next render would take everything between the two as the block."""
    lines, fenced, start = text.split("\n"), False, None
    for i, line in enumerate(lines):
        st = line.strip()
        if st.startswith("```") or st.startswith("~~~"):
            fenced = not fenced
        elif not fenced and st == BEGIN and start is None:
            start = i
        elif not fenced and st == END and start is not None:
            start = None
    return start is not None


def render(wb):
    """Bring CLAUDE.md's block and the rule files in line with the store. Returns changed paths.
    Never runs on a damaged store (its projections are the last good state and keep working)."""
    from .core import atomic_write
    if getattr(wb, "damaged", ""):
        return []
    changed, skipped = [], []
    active = wb.active()
    claude_md = wb.root / "CLAUDE.md"
    block = block_text([e for e in active if not e.get("paths")], [e for e in active if e.get("paths")])
    if claude_md.is_symlink() or (claude_md.exists() and (not inside(wb.root, claude_md) or orphan_marker(claude_md.read_text(errors="ignore")))):
        skipped.append("CLAUDE.md")
    else:
        current = claude_md.read_text() if claude_md.exists() else ""
        lines = current.split("\n")
        span = find_block(current)
        if span:
            a, b = span
            while a > 0 and not lines[a - 1].strip():
                a -= 1
            before, after = lines[:a], lines[b + 1:]
            if block:
                new = "\n".join(before + ([""] if before else []) + [block] + after)
            else:
                new = "\n".join(before + after)
        elif block:
            new = (current.rstrip("\n") + "\n\n" if current.strip() else "") + block + "\n"
        else:
            new = current
        if new != current and (new.strip() or claude_md.exists()):
            atomic_write(claude_md, new if new.endswith("\n") or not new else new + "\n")
            changed.append("CLAUDE.md")

    rules_dir = wb.root / ".claude" / "rules"
    # An id comes from a committed file, perhaps someone else's: only a plain name may become a file name.
    wanted = {f"workbook-{e['id']}.md": rule_file_text(e) for e in active if e.get("paths") and safe_id(e["id"])}
    if any((p.exists() or p.is_symlink()) and not inside(wb.root, p) for p in (wb.root / ".claude", rules_dir)):
        wb.journal("render-skipped", path=".claude/rules", reason="a link leads outside the project")
        return changed
    known = {e["id"] for e in wb.entries}
    if rules_dir.is_dir():
        for old in rules_dir.glob("workbook-*.md"):
            if old.name not in wanted and owned(old, known):
                try:
                    old.unlink()
                except OSError:
                    skipped.append(str(old.relative_to(wb.root)))
                    continue
                changed.append(str(old.relative_to(wb.root)))
    for name, text in wanted.items():
        path = rules_dir / name
        if path.parent != rules_dir:
            continue
        if path.is_symlink():
            skipped.append(f".claude/rules/{name}")
            continue
        if path.exists():
            try:
                if path.read_text() == text:
                    continue
            except OSError:
                skipped.append(f".claude/rules/{name}")
                continue
            if not owned(path, known):
                skipped.append(f".claude/rules/{name}")  # someone edited it, or it is theirs: leave it
                continue
        atomic_write(path, text)
        changed.append(f".claude/rules/{name}")
    if skipped:
        wb.journal("render-skipped", paths=skipped)
    return changed


# ---------- lines people wrote ----------

IMPORT = re.compile(r"(?<![\w`])@((?:\.{1,2}/|[\w-]+/)*[\w.-]*\w)")


def imports(path, root, depth=0, seen=None):
    """Files a CLAUDE.md pulls in with `@path` (Claude Code follows these up to 5 levels): their lines are
    instructions too, so duplicates and stale lines there count (dogfooding: `@WORKBOOK.md`)."""
    seen = set() if seen is None else seen
    out = []
    if depth >= 5:
        return out
    fenced = False
    for line in path.read_text(errors="ignore").splitlines():
        if line.strip().startswith("```"):
            fenced = not fenced
        if fenced:
            continue
        for ref in IMPORT.findall(re.sub(r"`[^`]*`", "", line)):
            cand = path.parent / ref
            if cand.is_symlink() or not inside(root, cand):
                continue  # never follow a symlinked or escaping @-import
            try:
                target = cand.resolve()
                target.relative_to(Path(root).resolve())
            except (ValueError, OSError):
                continue  # only the project's own files
            if target.is_file() and target not in seen:
                seen.add(target)
                out += [target] + imports(target, root, depth + 1, seen)
    return out


def _generated(path):
    try:
        return path.name.startswith("workbook-") and "<!-- Kept by the workbook plugin" in path.read_text(errors="ignore")
    except OSError:
        return False


def instruction_files(root):
    """CLAUDE.md files (the root one, CLAUDE.local.md, .claude/CLAUDE.md and ones in sub-folders), human rule files
    and what they import. Links leading outside the project are skipped."""
    root = Path(root)
    files = [root / n for n in ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md")]
    files += nested_claude_md(root)
    rules = root / ".claude" / "rules"
    if rules.is_dir():
        files += sorted(p for p in rules.rglob("*.md") if not _generated(p))
    files = [p for p in files if p.is_file() and inside(root, p)]
    seen = {p.resolve() for p in files}
    for p in list(files):
        files += [Path(root) / t.relative_to(root.resolve()) for t in imports(p, root, seen=seen)]
    return files


def nested_claude_md(root, depth=3):
    """CLAUDE.md files in sub-folders (Claude Code loads them when it works there): instructions too."""
    from .scrub import SKIP_DIRS
    out, root = [], str(root)
    for here, dirs, files in os.walk(root):
        level = here[len(root):].count(os.sep)
        dirs[:] = [] if level >= depth else sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        if here != root and "CLAUDE.md" in files:
            out.append(Path(here) / "CLAUDE.md")
    return out


def human_lines(path):
    """(line_no, text) of lines a person wrote: outside the workbook block, fenced code, HTML comments
    and protected tag blocks such as <work-log>...</work-log>."""
    out, skip_until, fenced = [], None, False
    text = path.read_text(errors="ignore")
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if skip_until:
            if skip_until in s:
                skip_until = None
            continue
        if s.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if s.startswith(BEGIN):
            skip_until = END
            continue
        if s.startswith("<!--") and "-->" not in s:
            skip_until = "-->"
            continue
        tag = re.match(r"<([a-zA-Z][\w-]*)>$", s)
        if tag and f"</{tag.group(1)}>" in text:  # a lone <br> or <details> protects nothing
            skip_until = f"</{tag.group(1)}>"
            continue
        if s and not s.startswith(("#", "<!--", "---")):
            out.append((n, line))
    return out


def line_digest(text):
    return hashlib.sha256(text.strip().encode()).hexdigest()[:4]


def remove_line(path, line_no, expected):
    """Delete one line a person wrote, only if it still says what we expect."""
    from .core import atomic_write
    lines = path.read_text().splitlines(keepends=True)
    if 0 < line_no <= len(lines) and lines[line_no - 1].strip() == expected.strip():
        del lines[line_no - 1]
        atomic_write(path, "".join(lines))
        return True
    return False
