"""Workbook core: where things live, the entry store, path matching and similarity.

An Entry is one piece of project knowledge (a decision, rule, constraint, lesson or command) with
provenance (who, when, why), applicability (paths), lifetime (until) and enforcement level.
Entries live in `<project>/.workbook/entries.json`; session events in `.workbook/local/` (gitignored).
"""
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from .scrub import scrub

STORE_DIR = ".workbook"
KINDS = ("decision", "rule", "constraint", "lesson", "command")
WRITE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
BLOCK_AFTER_VIOLATIONS = 2  # the enforcement ladder: inform, then block once broken this often


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def project_root(start=None):
    """The project folder: $CLAUDE_PROJECT_DIR in hooks, else the nearest folder with .workbook or .git."""
    if start is None and os.environ.get("CLAUDE_PROJECT_DIR"):
        return Path(os.environ["CLAUDE_PROJECT_DIR"])
    here = Path(start or os.getcwd()).resolve()
    for d in [here, *here.parents]:
        if (d / STORE_DIR).is_dir() or (d / ".git").exists():
            return d
    for d in [here, *here.parents]:  # not a git project: the outermost folder with a CLAUDE.md
        if (d / "CLAUDE.md").exists() and not (d.parent / "CLAUDE.md").exists():
            return d
    return here


def git(root, *args):
    """stdout of a git command, or None if it failed."""
    try:
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def git_ok(root, *args):
    try:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def relpath(path, root):
    """A project-relative path with forward slashes ('' if outside the project)."""
    if not path:
        return ""
    p = Path(path)
    if not p.is_absolute():
        s = str(p).replace(os.sep, "/")
        return s[2:] if s.startswith("./") else s
    try:
        return str(p.resolve().relative_to(Path(root).resolve())).replace(os.sep, "/")
    except (ValueError, OSError):
        return ""


# ---------- matching ----------

def _glob_re(pattern):
    p = pattern.strip()
    if p.startswith("./"):
        p = p[2:]
    if p.endswith("/"):
        p += "**"
    out, i = "", 0
    while i < len(p):
        if p.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif p.startswith("**", i):
            out, i = out + ".*", i + 2
        elif p[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif p[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(p[i]), i + 1
    return re.compile(out + r"\Z")


def path_matches(rel, patterns):
    """Does a project-relative path fall under any of the globs? A plain folder name matches its contents."""
    if not rel:
        return False
    for pat in patterns or []:
        bare = pat.strip().rstrip("/")
        if bare.startswith("./"):
            bare = bare[2:]
        if _glob_re(pat).match(rel) or (not any(c in bare for c in "*?[") and (rel == bare or rel.startswith(bare + "/"))):
            return True
    return False


def normalize_paths(paths):
    """'legacy' or 'legacy/' -> 'legacy/**'; globs stay as they are."""
    out = []
    for p in paths or []:
        p = p.strip()
        if p.startswith("./"):
            p = p[2:]
        if p and not any(c in p for c in "*?[") and "." not in Path(p).name:
            p = p.rstrip("/") + "/**"
        if p:
            out.append(p)
    return out


STOP = set("the a an and or of to in for with is are be it its this that these we our you your on at by as from "
           "use uses used using do does should must can e g eg ie like such than rather instead".split())


SAME = {"stdlib": "standard library", "deps": "dependencies", "dependency": "dependencies", "repo": "repository",
        "docs": "documentation", "config": "configuration", "dont": "never", "don't": "never"}


def _stem(w):
    """blocks, blocking, blocked, settings, setting -> block, sett: the same subject, no dictionary needed.
    The plural goes first, so singular and plural always end up the same."""
    if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    for end in ("ing", "ed"):
        if len(w) > len(end) + 3 and w.endswith(end):
            return w[:-len(end)]
    return w


def words(text):
    tokens = re.findall(r"[a-z0-9_']+", text.lower())
    tokens = " ".join(SAME.get(t, t) for t in tokens).replace("'", " ").split()
    return {_stem(w) for w in tokens if w not in STOP and len(w) > 1}


def similarity(a, b):
    """Word overlap (Jaccard). 'always X' and 'never X' score high on purpose: that's a contradiction."""
    wa, wb = words(a), words(b)
    return len(wa & wb) / len(wa | wb) if wa and wb else 0.0


def covered(new, line):
    """How much of a new entry a line already says (share of the new entry's words, at least 3 shared). Finds a
    long line that repeats a short rule among other facts, which Jaccard misses (dogfooding: WORKBOOK.md D11)."""
    wa, wb = words(new), words(line)
    shared = len(wa & wb)
    return shared / len(wa) if wa and shared >= 3 else 0.0


def make_id(text, taken):
    raw = [w for w in dict.fromkeys(re.findall(r"[a-z0-9_]+", text.lower())) if w not in STOP and len(w) > 1]
    slug = "-".join(raw[:4]) or "entry"  # the words as written, not stemmed: ids are read by people
    slug = re.sub(r"[^a-z0-9-]", "", slug)[:40].strip("-") or "entry"
    eid = f"{slug}-{hashlib.sha1(text.encode()).hexdigest()[:4]}"
    while eid in taken:
        eid = f"{slug}-{hashlib.sha1((eid + 'x').encode()).hexdigest()[:4]}"
    return eid


def who_default(root):
    name = (git(root, "config", "user.name") or "").strip()
    return name or "user"


# ---------- store ----------

class Workbook:
    def __init__(self, root=None):
        self.root = Path(root) if root else project_root()
        self.dir = self.root / STORE_DIR
        self.file = self.dir / "entries.json"
        try:
            self.entries = json.loads(self.file.read_text()) if self.file.exists() else []
        except (OSError, ValueError):
            self.entries = []

    def _ensure_dir(self):
        (self.dir / "local").mkdir(parents=True, exist_ok=True)
        ignore = self.dir / ".gitignore"
        if not ignore.exists():
            ignore.write_text("# Session journal and machine-local state: never committed.\nlocal/\n")

    def save(self):
        self._ensure_dir()
        self.file.write_text(json.dumps(self.entries, indent=2, ensure_ascii=False) + "\n")

    def active(self):
        return [e for e in self.entries if e.get("status", "active") == "active"]

    def get(self, eid):
        return next((e for e in self.entries if e["id"] == eid), None)

    def add(self, entry):
        entry["id"] = make_id(entry["text"], {e["id"] for e in self.entries})
        entry.setdefault("status", "active")
        self.entries.append(entry)
        return entry

    def end(self, entry, status, reason):
        entry["status"], entry["ended"], entry["ended_why"] = status, now(), reason

    def scrub(self, text):
        return scrub(text, self.root)

    # session journal: cues, failures, records, reviews
    def journal(self, kind, **fields):
        self._ensure_dir()
        fields = {k: self.scrub(v)[0] if isinstance(v, str) else v for k, v in fields.items()}
        event = {"t": dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds"), "kind": kind, **fields}
        line = json.dumps(event, ensure_ascii=False)
        with open(self.dir / "local" / "journal.jsonl", "a") as fh:
            fh.write(line + "\n")

    JOURNAL_MAX = 512 * 1024  # bytes; older events are dropped (the journal is machine-local working memory)

    def read_journal(self):
        path = self.dir / "local" / "journal.jsonl"
        out = []
        if path.exists() and path.stat().st_size > self.JOURNAL_MAX:
            lines = path.read_text(errors="ignore").splitlines()
            path.write_text("\n".join(lines[len(lines) // 2:]) + "\n")  # keep the newer half
        if path.exists():
            for line in path.read_text(errors="ignore").splitlines():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
        return out
