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
import tempfile
import unicodedata
from contextlib import contextmanager
from pathlib import Path

from .scrub import inspect_tree, scrub, scrub_tree

STORE_DIR = ".workbook"
KINDS = ("decision", "rule", "constraint", "lesson", "command")
WRITE_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
BLOCK_AFTER_VIOLATIONS = 2  # the enforcement ladder: inform, then block once broken this often


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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


_CI_CACHE = {}


def case_insensitive(path):
    """Is the volume holding `path` case-insensitive (macOS APFS is, Linux ext4 is not)? Cached per resolved root."""
    try:
        probe = Path(path).resolve()
    except (OSError, RuntimeError):
        return False
    key = str(probe)
    if key in _CI_CACHE:
        return _CI_CACHE[key]
    found = False
    for _ in range(16):
        name = probe.name
        if name and any(c.isalpha() for c in name):
            alt = name.swapcase()
            try:
                twin = probe.with_name(alt)
                found = bool(alt != name and twin.exists() and os.path.samefile(str(probe), str(twin)))
            except (OSError, ValueError):
                found = False
            break
        if probe.parent == probe:
            break
        probe = probe.parent
    _CI_CACHE[key] = found
    return found


def relpath(path, root, cwd=None):
    """A project-relative path with forward slashes ('' if outside the project).

    Relative paths are resolved from `cwd` (else `root`), then normalized lexically and through symlinks so
    `src/../protected/core.py`, a subdirectory `cwd` + relative `file_path`, and `alias.py -> protected/core.py`
    all normalize to `protected/core.py`. If a project-side symlink points outside the project, return its
    project-side relative name so path guards still see it."""
    if not path:
        return ""
    try:
        root_p = Path(root).resolve()
    except (OSError, RuntimeError):
        root_p = Path(root)
    try:
        base_p = Path(cwd or root).resolve()
    except (OSError, RuntimeError):
        base_p = Path(cwd or root)
    p = Path(os.path.expanduser(str(path)))
    full = p if p.is_absolute() else base_p / p
    try:
        return str(full.resolve().relative_to(root_p)).replace(os.sep, "/")
    except (ValueError, OSError, RuntimeError):
        pass
    norm = Path(os.path.normpath(str(full)))
    for candidate_root in (root_p, Path(root)):
        try:
            return str(norm.relative_to(candidate_root)).replace(os.sep, "/")
        except (ValueError, OSError, RuntimeError):
            continue
    return ""


# ---------- matching ----------
# Glob semantics, the same as Claude Code's `paths:` rules: `*` (within a folder), `**` (any depth), `?`,
# `[abc]` / `[!abc]`, `{ts,tsx}`. A pattern without wildcards is a file *or* a folder: `legacy` covers
# `legacy/x.py`, `Makefile` covers `Makefile` (extensionless files are not folders).

def _glob_re(pattern, ci=False):
    p = pattern.strip()
    if p.startswith("./"):
        p = p[2:]
    if p.endswith("/"):
        p += "**"
    out, i = "", 0
    while i < len(p):
        c = p[i]
        if p.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif p.startswith("**", i):
            out, i = out + ".*", i + 2
        elif c == "*":
            out, i = out + "[^/]*", i + 1
        elif c == "?":
            out, i = out + "[^/]", i + 1
        elif c == "[" and "]" in p[i + 2:]:
            j = p.index("]", i + 2)
            body = p[i + 1:j]
            neg = body[:1] in "!^"
            body = body[1:] if neg else body
            out += "[" + ("^" if neg else "") + body.replace("\\", "\\\\").replace("[", "\\[") + "]"
            i = j + 1
        elif c == "{" and "}" in p[i:]:
            j = p.index("}", i)
            out += "(?:" + "|".join(re.escape(x) for x in p[i + 1:j].split(",")) + ")"
            i = j + 1
        else:
            out, i = out + re.escape(c), i + 1
    return re.compile(out + r"\Z", re.IGNORECASE if ci else 0)


WILD = "*?[{"


def is_glob(p):
    return any(c in p for c in WILD)


def path_matches(rel, patterns, is_dir=False, ci=False):
    """Does a project-relative path fall under any of the patterns? A plain name matches itself and, if it is a
    folder, its contents. With is_dir, `rel` is a folder being written as a whole (`rm -r`, `cp -r x rel`,
    `black rel`): it matches if any pattern can match something inside it."""
    if not rel and not is_dir:
        return False
    rel = unicodedata.normalize("NFC", rel) if isinstance(rel, str) else ""
    r = rel.lower() if ci else rel
    for pat in patterns or []:
        if not isinstance(pat, str):
            continue
        pat = unicodedata.normalize("NFC", pat)
        bare = pat.strip().rstrip("/")
        if bare.startswith("./"):
            bare = bare[2:]
        bare_cmp = bare.lower() if ci else bare
        try:
            matched = bool(r) and bool(_glob_re(pat, ci).match(rel))
        except re.error:
            matched = False
        if matched or (r and not is_glob(bare_cmp) and (r == bare_cmp or r.startswith(bare_cmp + "/"))):
            return True
        if is_dir:
            prefix = literal_prefix(bare_cmp)
            inside_dir = (r + "/") if r else ""
            if prefix.startswith(inside_dir) or inside_dir.startswith(prefix.rstrip("/") + "/") or not prefix:
                return True
    return False


def literal_prefix(pattern):
    """'legacy/**' -> 'legacy/', 'src/*.py' -> 'src/', 'a/b.py' -> 'a/b.py' (no wildcard: the whole path)."""
    cut = min([pattern.find(c) for c in WILD if c in pattern] or [len(pattern)])
    return pattern[:cut] if cut == len(pattern) else pattern[:pattern.rfind("/", 0, cut) + 1]


def split_paths(chunks):
    """'a/**,b/*.{ts,tsx}' -> ['a/**', 'b/*.{ts,tsx}']: commas inside braces belong to the pattern."""
    out = []
    for chunk in chunks or []:
        depth, cur = 0, ""
        for c in chunk:
            depth += (c == "{") - (c == "}")
            if c == "," and depth == 0:
                out.append(cur)
                cur = ""
            else:
                cur += c
        out.append(cur)
    return [p.strip() for p in out if p.strip()]


BAD_PATH = re.compile(r'(?:^|/)\.\.(?:/|$)|^/|^~|["\\\n\r]')


def normalize_paths(paths, root=None):
    """Project-relative patterns. An existing folder or a trailing slash -> 'dir/**'; anything else stays as written
    (a bare name covers a file or a folder). Paths leaving the project, or with quotes or backslashes, are refused."""
    out = []
    for p in paths or []:
        p = p.strip()
        if p.startswith("./"):
            p = p[2:]
        if not p:
            continue
        if BAD_PATH.search(p):
            raise ValueError(f"path {p!r} must be inside the project, relative, without quotes or backslashes")
        if not is_glob(p) and (p.endswith("/") or (root and (Path(root) / p).is_dir())):
            p = p.rstrip("/") + "/**"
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


def file_seen(root, rel):
    """A short fingerprint of a file's content, to notice later that the evidence for an entry changed."""
    p = root / rel
    try:
        return hashlib.sha256(p.read_bytes()).hexdigest()[:12] if p.is_file() else "missing"
    except OSError:
        return "unreadable"


# ---------- store ----------

class Damaged(Exception):
    """The store file exists but cannot be read: nothing may be written until it is repaired."""


SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}")  # ids name files under .claude/rules/: never a path


def safe_id(eid):
    return isinstance(eid, str) and bool(SAFE_ID.fullmatch(eid))


def inside(root, path):
    """The path, with every link resolved, is inside the project, and is not itself a symlink."""
    try:
        if Path(path).is_symlink():
            return False
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except (ValueError, OSError, RuntimeError):
        return False


ENTRY_STR = ("kind", "status", "why", "who", "when", "enforce", "part_of", "source", "ended", "ended_why")
ENTRY_STRS = ("paths", "terms")
ENTRY_DICTS = ("until",)
ENTRY_DICT_LISTS = ("links", "history", "supersedes")
ENTRY_BOOLS = ("no_edit", "always")


def _valid_entries(data):
    """Validate every Entry field type so hand-edited or partially corrupted stores trigger backup recovery
    instead of failing open inside hooks."""
    if not isinstance(data, list):
        return False
    for e in data:
        if not isinstance(e, dict):
            return False
        eid, text = e.get("id"), e.get("text")
        if not (isinstance(eid, str) and eid and isinstance(text, str)):
            return False
        for k in ENTRY_STR:
            if k in e and e[k] is not None and not isinstance(e[k], str):
                return False
        for k in ENTRY_STRS:
            v = e.get(k)
            if v is not None and not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
                return False
        for k in ENTRY_DICTS:
            v = e.get(k)
            if v is not None:
                if not isinstance(v, dict):
                    return False
                for uk in ("merged", "date", "gone", "into", "tip"):
                    if uk in v and v[uk] is not None and not isinstance(v[uk], str):
                        return False
                if "ahead" in v and v["ahead"] is not None and (isinstance(v["ahead"], bool) or not isinstance(v["ahead"], int)):
                    return False
        for k in ENTRY_DICT_LISTS:
            v = e.get(k)
            if v is not None and not (isinstance(v, list) and all(isinstance(x, dict) for x in v)):
                return False
        for k in ENTRY_BOOLS:
            if k in e and not isinstance(e[k], bool):
                return False
        v = e.get("violations")
        if v is not None and (isinstance(v, bool) or not isinstance(v, int)):
            return False
    return True


try:
    import fcntl
except ImportError:  # Windows: no advisory locks in the standard library; writes stay atomic
    fcntl = None


class Workbook:
    """The entry store. Every change goes through `transaction()`, which holds a lock for the whole
    read-modify-write, scrubs every field, writes atomically and re-renders the projections.

    A store that exists but cannot be read is *damaged*, not empty: the last good copy (machine-local backup,
    else the committed version in git) keeps the guards working, and nothing is written or deleted until
    `wb repair`."""

    def __init__(self, root=None):
        self.root = Path(root) if root else project_root()
        self.dir = self.root / STORE_DIR
        self.file = self.dir / "entries.json"
        self.damaged = ""  # why the store could not be read ('' when fine)
        self.recovered_from = ""
        self._depth = 0
        self._load()

    def _check_dirs(self):
        """Ensure `.workbook` and `.workbook/local` are real directories inside the project root, never symlinks."""
        for d in (self.dir, self.dir / "local"):
            if (d.exists() or d.is_symlink()) and not inside(self.root, d):
                raise OSError(f"{STORE_DIR} storage is a symlink or escapes project root: {d}")

    def _load(self):
        self.damaged, self.recovered_from = "", ""
        if (self.dir.exists() or self.dir.is_symlink()) and not inside(self.root, self.dir):
            self.damaged = f"SymlinkError: {STORE_DIR} is a symlink or escapes project root"
            self.entries = []
            self._recover(allow_local=False)
            return
        if not self.file.exists():
            self.entries = []
            if self.file.is_symlink():
                self.damaged = "SymlinkError: entries.json is a dangling symlink"
                self._recover()
            elif self._snapshot_exists():
                # The store vanished but a copy of it exists: a missing file is not an empty project.
                self.damaged = "FileNotFoundError: entries.json is missing"
                self._recover()
                if not self.recovered_from:
                    self.damaged = ""  # no readable copy either: start empty, as in a new project
            return
        if not inside(self.root, self.file):
            self.damaged = "SymlinkError: entries.json is a symlink or escapes project root"
            self.entries = []
            self._recover()
            return
        try:
            data = json.loads(self.file.read_text())
            if not _valid_entries(data):
                raise ValueError("invalid entry schema")
            self.entries = data
            return
        except (OSError, ValueError) as exc:
            self.damaged = f"{type(exc).__name__}: {str(exc)[:120]}"
        self.entries = []
        self._recover()

    def _snapshot_exists(self):
        backup = self.dir / "local" / "last-good.json"
        if backup.is_file() and inside(self.root, backup):
            return True
        return git_ok(self.root, "cat-file", "-e", f"HEAD:{STORE_DIR}/entries.json")

    def _recover(self, allow_local=True):
        backup = self.dir / "local" / "last-good.json"
        sources = []
        if allow_local and (backup.exists() or backup.is_symlink()) and inside(self.root, backup):
            sources.append(("the last good copy on this machine", lambda: backup.read_text()))
        sources.append(("the committed version (git HEAD)",
                        lambda: git(self.root, "show", f"HEAD:{STORE_DIR}/entries.json") or ""))
        for source, read in sources:
            try:
                data = json.loads(read() or "null")
            except (OSError, ValueError):
                continue
            if _valid_entries(data):
                self.entries, self.recovered_from = data, source
                return

    def _ensure_dir(self):
        self._check_dirs()
        (self.dir / "local").mkdir(parents=True, exist_ok=True)
        self._check_dirs()
        ignore = self.dir / ".gitignore"
        if not (ignore.exists() or ignore.is_symlink()) and inside(self.root, ignore):
            atomic_write(ignore, "# Session journal and machine-local state: never committed.\nlocal/\n")

    @contextmanager
    def lock(self):
        """An exclusive lock on the store for the duration (re-entrant within one process)."""
        if self._depth:
            self._depth += 1
            try:
                yield
            finally:
                self._depth -= 1
            return
        self._ensure_dir()
        fh = open(self.dir / "local" / "lock", "a")
        try:
            if fcntl:
                fcntl.flock(fh, fcntl.LOCK_EX)
            self._depth = 1
            yield
        finally:
            self._depth = 0
            if fcntl:
                fcntl.flock(fh, fcntl.LOCK_UN)
            fh.close()

    @contextmanager
    def transaction(self, render=True):
        """Read the current store under the lock, let the caller change `self.entries`, then commit.
        An exception inside leaves the store as it was. Nested transactions join the outer one."""
        if self._depth:
            with self.lock():
                yield self
            return
        with self.lock():
            self._load()
            if self.damaged:
                raise Damaged(self.damaged)
            yield self
            self._commit()
            if render:
                from .render import render as _render
                _render(self)

    def _commit(self):
        """The single persistence boundary: every string in every entry (history, reasons, derived metadata)
        is scrubbed as a Python structure before JSON serialization, verified inside the project root,
        and replaced atomically."""
        self._check_dirs()
        if (self.file.exists() or self.file.is_symlink()) and not inside(self.root, self.file):
            raise OSError("entries.json is a symlink or escapes project root")
        backup = self.dir / "local" / "last-good.json"
        if (backup.exists() or backup.is_symlink()) and not inside(self.root, backup):
            raise OSError("last-good.json is a symlink or escapes project root")
        clean, _, _ = inspect_tree(self.entries, self.root)
        # Defense-in-depth post-check: no recognized secret may survive scrubbing.
        clean, leftover, _ = inspect_tree(clean, self.root)
        if leftover:
            raise ValueError("secret detected after scrubbing")
        self.entries = clean
        text = json.dumps(self.entries, indent=2, ensure_ascii=False) + "\n"
        atomic_write(self.file, text)
        atomic_write(backup, text)

    def save(self):
        """Commit the entries as they are now (callers that already hold a transaction use that instead)."""
        with self.lock():
            if self.damaged:
                raise Damaged(self.damaged)
            self._commit()

    def repair(self):
        """Restore a damaged store from its last good copy. The unreadable file is replaced, never copied into an
        archive: it may hold something that should not be kept twice (git still has any committed version)."""
        with self.lock():
            self._check_dirs()
            self._load()
            if not self.damaged:
                return ""
            if not self.recovered_from:
                raise Damaged(f"{self.damaged}; no readable copy to restore from. Fix .workbook/entries.json by hand")
            self.damaged = ""
            # Exceptions granted against the damaged store must not carry over to the restored one.
            journal = self.dir / "local" / "journal.jsonl"
            if journal.is_file() and inside(self.root, journal):
                atomic_write(journal, "")
            self._commit()
            return f"restored {len(self.entries)} entries from {self.recovered_from}"

    @staticmethod
    def revision(entry):
        """A short fingerprint of what a rule says and enforces: an exception granted for one wording lapses when
        the rule is revised in place."""
        import hashlib
        keys = ("text", "paths", "no_edit", "enforce", "until", "status")
        raw = json.dumps({k: entry.get(k) for k in keys}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()[:12]

    def active(self):
        return [e for e in self.entries if e.get("status", "active") == "active"]

    def get(self, eid, active=False):
        return next((e for e in self.entries if e["id"] == eid
                     and (not active or e.get("status", "active") == "active")), None)

    def add(self, entry):
        safe_text, _ = self.scrub(entry["text"])
        entry["id"] = make_id(safe_text, {e["id"] for e in self.entries})
        entry.setdefault("status", "active")
        self.entries.append(entry)
        return entry

    def end(self, entry, status, reason):
        entry["status"], entry["ended"], entry["ended_why"] = status, now(), self.scrub(reason)[0]

    def scrub(self, text):
        return scrub(text, self.root)

    # session journal: cues, failures, records, reviews
    CLIP = 300

    def journal(self, kind, **fields):
        """Scrub each field whole, then clip it: a secret cut in half by a clip would escape detection.
        Never raises: a journal that cannot be written must not take a guard decision down with it."""
        try:
            self._journal(kind, fields)
        except (OSError, ValueError, TypeError):
            pass

    def _journal(self, kind, fields):
        self._ensure_dir()
        jpath = self.dir / "local" / "journal.jsonl"
        with self.lock():
            if (jpath.exists() or jpath.is_symlink()) and not inside(self.root, jpath):
                return
            fields, _ = scrub_tree(fields, self.root)
            fields = {k: (v[:self.CLIP] if isinstance(v, str) else v) for k, v in fields.items()}
            event = {"t": dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds"), "kind": kind, **fields}
            line = json.dumps(event, ensure_ascii=False)
            with open(jpath, "a") as fh:
                fh.write(line + "\n")

    JOURNAL_MAX = 512 * 1024  # bytes; older events are dropped (the journal is machine-local working memory)

    def read_journal(self):
        try:
            return self._read_journal()
        except OSError:
            return []

    def _read_journal(self):
        path = self.dir / "local" / "journal.jsonl"
        out = []
        if (path.exists() or path.is_symlink()) and not inside(self.root, path):
            return out
        if path.exists() and path.stat().st_size > self.JOURNAL_MAX:
            with self.lock():
                if path.exists() and inside(self.root, path) and path.stat().st_size > self.JOURNAL_MAX:
                    lines = path.read_text(errors="ignore").splitlines()
                    atomic_write(path, "\n".join(lines[len(lines) // 2:]) + "\n")  # keep the newer half
        if path.exists():
            for line in path.read_text(errors="ignore").splitlines():
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if isinstance(ev, dict) and isinstance(ev.get("t"), str):
                    out.append(ev)
        return out


def atomic_write(path, text):
    """Write a whole file or nothing: a temporary file in the same folder, then an atomic rename.
    Never overwrites or replaces a symlink."""
    path = Path(path)
    if path.is_symlink():
        raise OSError(f"refusing to replace a symlink: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(text)
        if path.exists():
            os.chmod(tmp, path.stat().st_mode & 0o777)
        else:
            mask = os.umask(0)
            os.umask(mask)
            os.chmod(tmp, 0o666 & ~mask)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
