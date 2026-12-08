"""Projections: compile active entries into the files Claude Code already loads.

- Entries without paths -> one managed block at the end of the project's CLAUDE.md.
- Entries with paths    -> `.claude/rules/workbook-<id>.md` with `paths:` frontmatter, which Claude Code
                           loads only when a matching file is read or edited.
Rendering is regenerated from the store, never appended to, so it cannot drift or duplicate.
Lines people wrote are never rewritten here, except one named explicitly with `wb remember --replaces`.
"""
import re
from pathlib import Path

BEGIN, END = "<!-- workbook:begin -->", "<!-- workbook:end -->"
KIND_ORDER = {"constraint": 0, "rule": 1, "decision": 2, "command": 3, "lesson": 4}
HEADER = "## Workbook (kept by the workbook plugin from what was agreed here: change with `wb`, not by hand)"


def until_text(e):
    u = e.get("until") or {}
    if u.get("merged"):
        return f" Until branch `{u['merged']}` is merged."
    if u.get("date"):
        return f" Until {u['date']}."
    if u.get("gone"):
        return f" Until `{u['gone']}` is gone."
    return ""


def entry_line(e):
    why = f" Why: {e['why'].rstrip('.')}." if e.get("why") else ""
    meta = ", ".join(x for x in (e.get("who"), (e.get("when") or "")[:10], f"`{e['id']}`") if x)
    block = " Enforced: edits here are blocked." if e.get("no_edit") and e.get("enforce") == "block" else ""
    text = e["text"].rstrip()
    text += "" if text.endswith((".", "!", "?", ":")) or not why else "."
    return f"- {text}{why}{until_text(e)}{block} ({meta})"


def _sorted(entries):
    return sorted(entries, key=lambda e: (KIND_ORDER.get(e.get("kind"), 9), e.get("when", "")))


def scoped_index(entries):
    """One line naming where folder rules apply, without their content: they load with their files, so a question
    like 'what are our rules?' would otherwise miss them (field trial)."""
    counts = {}
    for e in entries:
        key = ", ".join(e["paths"])
        n, blocked = counts.get(key, (0, False))
        counts[key] = (n + 1, blocked or (e.get("no_edit") and e.get("enforce") == "block"))
    if not counts:
        return []
    parts = [f"`{k}` ({n}{', edits blocked' if b else ''})" for k, (n, b) in sorted(counts.items())]
    return ["- Rules for some paths load when you work there; `wb list` shows them all: " + ", ".join(parts) + "."]


def block_text(entries, scoped=()):
    if not entries and not scoped:
        return ""
    return "\n".join([BEGIN, HEADER, *map(entry_line, _sorted(entries)), *scoped_index(scoped), END])


def _write_if_changed(path, text):
    if path.exists() and path.read_text() == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return True


def render(wb):
    """Bring CLAUDE.md's block and the rule files in line with the store. Returns changed paths."""
    changed = []
    active = wb.active()
    claude_md = wb.root / "CLAUDE.md"
    current = claude_md.read_text() if claude_md.exists() else ""
    block = block_text([e for e in active if not e.get("paths")], [e for e in active if e.get("paths")])
    pattern = re.compile(r"\n*" + re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", re.S)
    if pattern.search(current):
        new = pattern.sub(("\n\n" + block + "\n") if block else "\n", current, count=1)
    elif block:
        new = (current.rstrip("\n") + "\n\n" if current.strip() else "") + block + "\n"
    else:
        new = current
    if new.lstrip("\n").startswith(BEGIN):  # the block alone: no blank lines above it
        new = new.lstrip("\n")
    if new != current and (new.strip() or claude_md.exists()):
        claude_md.write_text(new)
        changed.append("CLAUDE.md")

    rules_dir = wb.root / ".claude" / "rules"
    wanted = {}
    for e in active:
        if e.get("paths"):
            globs = "\n".join(f'  - "{p}"' for p in e["paths"])
            wanted[f"workbook-{e['id']}.md"] = (
                f"---\npaths:\n{globs}\n---\n<!-- Kept by the workbook plugin; change with `wb`. -->\n"
                f"# Workbook rule for {', '.join(e['paths'])}\n\n{entry_line(e)}\n")
    if rules_dir.is_dir():
        for old in rules_dir.glob("workbook-*.md"):
            if old.name not in wanted:
                old.unlink()
                changed.append(str(old.relative_to(wb.root)))
    for name, text in wanted.items():
        if _write_if_changed(rules_dir / name, text):
            changed.append(f".claude/rules/{name}")
    return changed


# ---------- lines people wrote ----------

IMPORT = re.compile(r"(?<![\w`])@((?:\.{1,2}/|[\w-]+/)*[\w.-]+\.md)\b")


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
            target = (path.parent / ref).resolve()
            try:
                target.relative_to(Path(root).resolve())
            except ValueError:
                continue  # only the project's own files
            if target.is_file() and target not in seen:
                seen.add(target)
                out += [target] + imports(target, root, depth + 1, seen)
    return out


def instruction_files(root):
    root = Path(root)
    files = [root / n for n in ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md")]
    rules = root / ".claude" / "rules"
    if rules.is_dir():
        files += sorted(p for p in rules.rglob("*.md") if not p.name.startswith("workbook-"))
    files = [p for p in files if p.is_file()]
    seen = {p.resolve() for p in files}
    for p in list(files):
        files += [Path(root) / t.relative_to(root.resolve()) for t in imports(p, root, seen=seen)]
    return files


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


def remove_line(path, line_no, expected):
    """Delete one line a person wrote, only if it still says what we expect."""
    lines = path.read_text().splitlines(keepends=True)
    if 0 < line_no <= len(lines) and lines[line_no - 1].strip() == expected.strip():
        del lines[line_no - 1]
        path.write_text("".join(lines))
        return True
    return False
