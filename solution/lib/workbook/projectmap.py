"""The project map: WORKBOOK.md, a slim page that says what the project is, where it stands and where things live.

The map is not a second knowledge store. Rules, decisions, constraints and lessons stay Entries (CLAUDE.md block,
path rules, guards). The map holds orientation and pointers to the artifacts that hold the detail.

- Ownership: a map Workbook writes carries the marker line below. A WORKBOOK.md without it belongs to a person and
  is never changed, unless they adopt it (`wb map adopt`, which adds only the marker line).
- Composition: sections are whatever the project needs ("Purpose", "Current state", "Map", "Workflow", ...).
  Claude chooses them and writes their text; `wb map set` replaces one section and leaves the others byte for byte.
- Writes reuse the store's safety: secret scrubbing, project containment, atomic replace, no symlinks. Setting a
  section to the text it already has writes nothing.
- Pointers: backticked repo-relative paths in the map are checked; missing ones are reported, never invented.
"""
import re
import subprocess
from pathlib import Path

from .core import atomic_write, inside

MAP_FILE = "WORKBOOK.md"
MARKER = "<!-- workbook:map: sections are kept with `wb map set`; edit freely, keep this line -->"
MARKER_RE = re.compile(r"^<!-- workbook:map\b.*-->\s*$", re.M)
SECTION_RE = re.compile(r"^## +(.+?)[ \t]*$", re.M)
TITLE = "# Project Workbook"
INJECT_MAX = 4000  # characters of map put into context at session start; a longer map is summarized by headings
POINTER = re.compile(r"`((?:\./)?[\w.-]+(?:/[\w.-]+)*/?)`")
PATHLIKE = re.compile(r"^(?:\./)?[\w.-]+(?:/[\w.-]+)+/?$|^(?:\./)?[\w-]+\.[A-Za-z]{1,5}$")


class MapError(Exception):
    pass


def path(root):
    return Path(root) / MAP_FILE


def read(root):
    p = path(root)
    if not p.is_file() or not inside(root, p):
        return None
    try:
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def state(root):
    """'absent', 'owned' (Workbook may write it) or 'human' (left alone)."""
    text = read(root)
    if text is None:
        return "human" if path(root).exists() or path(root).is_symlink() else "absent"
    return "owned" if MARKER_RE.search(text) else "human"


def sections(text):
    """[(title, body)] in order. Text before the first `## ` heading is not a section."""
    heads = list(SECTION_RE.finditer(text))
    return [(m.group(1), text[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(text)].strip("\n"))
            for i, m in enumerate(heads)]


def _write(wb, text):
    p = path(wb.root)
    if p.is_symlink() or not inside(wb.root, p.parent):
        raise MapError(f"{MAP_FILE} is a symlink or outside the project; not written")
    atomic_write(p, text)


def _clean(wb, text):
    cleaned = wb.scrub(text)[0].replace("\r\n", "\n").strip("\n")
    if MARKER_RE.search(cleaned) or SECTION_RE.search(cleaned):
        raise MapError("section text cannot contain the map marker or a `## ` heading; set each section on its own")
    return cleaned


def init(wb, purpose=""):
    """Create an owned map. Refuses if WORKBOOK.md exists (adopt it instead)."""
    if state(wb.root) != "absent":
        raise MapError(f"{MAP_FILE} exists. `wb map adopt` lets Workbook maintain it (it adds one marker line); "
                       "otherwise it stays yours and is not touched.")
    body = f"{TITLE}\n\n{MARKER}\n"
    if purpose:
        body += f"\n## Purpose\n\n{_clean(wb, purpose)}\n"
    _write(wb, body)
    return body


def adopt(wb):
    text = read(wb.root)
    if text is None:
        raise MapError(f"no readable {MAP_FILE} to adopt; `wb map init` creates one")
    if MARKER_RE.search(text):
        return False
    lines = text.split("\n")
    at = 1 if lines and lines[0].startswith("# ") else 0  # after the title, if it has one
    lines.insert(at, MARKER if at == 0 else "\n" + MARKER)
    _write(wb, "\n".join(lines))
    return True


def set_section(wb, title, body, remove=False):
    """Replace (or add, or remove) one `## title` section. Returns 'created', 'added', 'updated', 'removed' or
    'unchanged'. Other sections and any text the person wrote around them keep their bytes."""
    title = _clean(wb, title).strip().lstrip("#").strip()
    if not title or "\n" in title:
        raise MapError("a section title is one line")
    st = state(wb.root)
    created = st == "absent"
    if st == "human":
        raise MapError(f"{MAP_FILE} is maintained by hand (no workbook:map marker); not changed. "
                       "`wb map adopt` lets Workbook maintain it.")
    text = read(wb.root) if not created else f"{TITLE}\n\n{MARKER}\n"
    body = "" if remove else _clean(wb, body)
    heads = [m for m in SECTION_RE.finditer(text) if m.group(1).strip().lower() == title.lower()]
    if heads:
        m = heads[0]
        nxt = SECTION_RE.search(text, m.end())
        end = nxt.start() if nxt else len(text)
        if remove:
            new = text[:m.start()] + text[end:]
        else:
            new = text[:m.end()] + "\n\n" + body + ("\n\n" if nxt else "\n") + text[end:]
    elif remove:
        return "unchanged"
    else:
        new = text.rstrip("\n") + f"\n\n## {title}\n\n{body}\n"
    if new == text:
        return "unchanged"
    _write(wb, new)
    return "created" if created else "removed" if remove else "updated" if heads else "added"


def broken_pointers(root, text=None):
    """Backticked repo-relative paths in the map that do not exist: [path]."""
    text = read(root) if text is None else text
    out = []
    for raw in POINTER.findall(text or ""):
        rel = raw[2:] if raw.startswith("./") else raw
        if not PATHLIKE.match(raw) or (Path(root) / rel).exists() or rel in out:
            continue
        # A path, not a branch or package name: it has a file extension, or its first folder exists here.
        last, first = rel.rstrip("/").split("/")[-1], rel.split("/")[0]
        if re.search(r"\.[A-Za-z0-9]{1,5}$", last) or ("/" in rel and (Path(root) / first).is_dir()):
            out.append(rel)
    return out


def orientation(root):
    """What SessionStart puts in context: the owned map (slim), or its headings if long. '' when not applicable,
    including when CLAUDE.md already imports it (no double loading)."""
    if state(root) != "owned":
        return ""
    claude = Path(root) / "CLAUDE.md"
    try:
        if claude.is_file() and re.search(r"(?<![\w/@])@(?:\./)?WORKBOOK\.md\b", claude.read_text(encoding="utf-8")):
            return ""
    except (OSError, UnicodeDecodeError):
        pass
    text = re.sub(r"\n{3,}", "\n\n", MARKER_RE.sub("", read(root))).strip()
    if len(text) > INJECT_MAX:
        heads = ", ".join(t for t, _ in sections(text))
        return (f"[workbook] Project map: {MAP_FILE} (sections: {heads}). Read it for purpose, state and where "
                "things live.")
    return f"[workbook] Project map ({MAP_FILE}):\n{text}"


# ---------- noticing a meaningful change (for the Stop review) ----------

IGNORED = (".workbook/", ".claude/", "CLAUDE.md", "CLAUDE.local.md", MAP_FILE)
CHANGED_FILES_MIN = 3  # files changed in a session (or a new commit) before the map is offered for an update


def snapshot(root):
    """HEAD and the set of changed files, for comparing at Stop. None outside git."""
    try:
        head = subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD"], cwd=root, capture_output=True,
                              text=True, timeout=5).stdout.strip()
        status = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=root, capture_output=True,
                                text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if status.returncode:
        return None
    files = sorted({line[3:].split(" -> ")[-1].strip('"') for line in status.stdout.splitlines() if len(line) > 3})
    return {"head": head, "files": [f for f in files if not f.startswith(IGNORED)]}


def meaningful_change(root, before):
    """A short description if the project changed meaningfully since `before`, else ''."""
    after = snapshot(root)
    if not after or not before:
        return ""
    if after["head"] and after["head"] != before.get("head"):
        return "new commits"
    new = set(after["files"]) - set(before.get("files") or [])
    return f"{len(new)} files changed" if len(new) >= CHANGED_FILES_MIN else ""
