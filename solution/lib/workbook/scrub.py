"""Secret scrubbing. Everything the plugin writes to disk passes through `scrub` first (see core.Workbook.commit).

Four layers:
- well-known token shapes (provider keys, private keys, JWTs, credentials in URLs and HTTP headers);
- `key = value` assignments and `--flag value` arguments whose key sounds secret;
- the literal values of the project's own `.env` files (also in sub-folders);
- long opaque tokens that mix upper case, lower case and digits and do not read like words or paths.
A value that is found is replaced by `[secret]`; it is never logged, printed or stored anywhere.

Precision matters as much as recall: a refusal loses a rule the user asked for. Long file paths, identifiers,
build labels, numbers and durations (`TOKEN_TTL=3600`, `PASSWORD_HASH_ROUNDS=12`) are not secrets.
"""
import os
import re
import time
from pathlib import Path

SHAPES = [
    r"sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}",
    r"(?:ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{30,}",
    r"github_pat_[A-Za-z0-9_]{30,}",
    r"glpat-[A-Za-z0-9_-]{20,}",
    r"npm_[A-Za-z0-9]{30,}",
    r"(?:A3T[A-Z0-9]|AKIA|ASIA)[0-9A-Z]{16}",
    r"AIza[0-9A-Za-z_-]{35}",
    r"(?:sk|rk|pk)_(?:live|test)_[0-9A-Za-z]{16,}",
    r"whsec_[0-9A-Za-z]{20,}",
    r"SG\.[\w-]{16,}\.[\w-]{16,}",
    r"xox[abprs]-[A-Za-z0-9-]{10,}",
    r"xapp-[A-Za-z0-9-]{10,}",
    r"hooks\.slack\.com/services/[A-Za-z0-9/]+",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)",
    r"(?<=://)[^/\s:@]+:[^/\s@]+(?=@)",  # user:password@ in URLs
    r"(?<=[Bb]earer )[A-Za-z0-9._~+/=-]{16,}",
    r"(?<=[Bb]asic )[A-Za-z0-9+/]{12,}={0,2}",  # HTTP Basic credentials
    r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",  # JWT
]
SHAPE_RE = re.compile("|".join(f"(?:{p})" for p in SHAPES))

KEY_WORDS = r"api[_-]?key|apikey|secret|token|password|passwd|passphrase|pwd|credential|private[_-]?key|access[_-]?key|auth(?!or)"
# Keys that name a setting about a secret, not the secret itself.
NOT_SECRET_KEY = re.compile(r"(?i)(?:ttl|rounds|length|len|expiry|expires|timeout|lifetime|age|size|min|max|count|"
                            r"file|path|dir|url|uri|endpoint|env|name|header|type|algo|algorithm|scheme|mode|"
                            r"cost|iterations|format|prefix|var|policy|enabled|required|id|stdin|store|manager|helper)$")
ASSIGNMENT = re.compile(
    r"(?i)\b([A-Z0-9_.-]*(?:" + KEY_WORDS + r")[A-Z0-9_.-]*)"
    r"(\"?'?\s*[:=]\s*[\"']?)([^\s\"',;]{6,})")
FLAG = re.compile(r"(?i)(?<![\w-])(--?(?:[\w-]*(?:" + KEY_WORDS + r")[\w-]*))(\s+|=)([\"']?)([^\s\"']{4,})")
CURL_USER = re.compile(r"(?<=\s)(-u|--user)(\s+)([\"']?)([^\s\"':]+:[^\s\"']+)")
OPAQUE = re.compile(r"(?<![A-Za-z0-9_/+=.-])[A-Za-z0-9_+/=.-]{32,}(?![A-Za-z0-9_/+=-])")
MARK = "[secret]"

SECRET_KEY = re.compile(r"(?i)key|token|secret|pass|pwd|pin(?:code)?$|credential|auth|private|dsn|cookie|session|"
                        r"signature")


def _placeholder(value):
    """Placeholders and references to where a secret lives: `$TOKEN`, `<token>`, `os.environ[...]`, `***`."""
    v = value.strip("\"'")
    return bool(re.fullmatch(r"true|false|yes|no|none|null|\[secret\]", v, re.I) or re.fullmatch(r"\$\{?\w+\}?|<[^>]*>|%\(\w+\)s|\{\{[^}]*\}\}|os\.environ.*|process\.env.*|"
                                r"env\(.*\)|getenv\(.*\)|\*+|x{4,}|\.\.\.", v, re.I))


def _benign_value(value, sep="="):
    """Not a secret: a placeholder; after `key:` in prose, a plain lower-case word ('token: rotate monthly')."""
    v = value.strip("\"'")
    if _placeholder(v):
        return True
    return ":" in sep and bool(re.fullmatch(r"[a-z][a-z-]*", v))


def _setting_value(value):
    """Numbers and durations: values of settings such as TOKEN_TTL=3600 (only when the key names a setting)."""
    return bool(re.fullmatch(r"\d+(?:\.\d+)?[a-zA-Z]{0,3}", value.strip("\"'")))


def _wordy(token):
    """Share of a token made of word-like runs (`Profile`, `src`, `build`): identifiers and paths score high,
    random tokens low (measured: 1% of random 40-character base62 tokens reach 0.5)."""
    return sum(len(r) for r in re.findall(r"[A-Z]?[a-z]{3,}", token)) / max(len(token), 1)


def _opaque(token):
    if not (re.search(r"[a-z]", token) and re.search(r"[A-Z]", token) and re.search(r"\d", token)):
        return False
    pieces = [p for p in re.split(r"[/._-]", token) if p]
    if len(pieces) >= 3 and _wordy(token) >= 0.4:
        return False  # a path or a build label
    return _wordy(token) < 0.5


def _env_like(value):
    return len(value) >= 16 and re.search(r"\d", value) and re.search(r"[A-Za-z]", value) and " " not in value


SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target", ".workbook",
             ".tox", ".mypy_cache", ".pytest_cache", "vendor"}
_ENV_CACHE = {}


def _env_files(root):
    out = []
    root = str(root)
    for here, dirs, files in os.walk(root):
        depth = here[len(root):].count(os.sep)
        dirs[:] = [] if depth >= 3 else [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for f in files:
            if (f.startswith(".env") or f.endswith(".env")) and not f.endswith((".example", ".sample", ".template")):
                out.append(os.path.join(here, f))
    return out


def env_values(root):
    """Values from the project's .env files that are secrets: under a secret-sounding key, or opaque-looking.
    Plain settings such as TINYSHOP_ENV=production are not secrets and stay readable."""
    if not root or not Path(root).is_dir():
        return set()
    try:
        stamp = os.stat(root).st_mtime_ns
    except OSError:
        return set()
    hit = _ENV_CACHE.get(str(root))
    # The folder walk is cached for 2 seconds (hooks scrub several fields at once); the files themselves are
    # re-read whenever one of them changed.
    files = hit[2] if hit and hit[0] == stamp and time.monotonic() - hit[1] < 2 else _env_files(root)
    mtimes = []
    for f in files:
        try:
            mtimes.append(os.stat(f).st_mtime_ns)
        except OSError:
            mtimes.append(0)
    if hit and hit[2] == files and hit[3] == mtimes:
        return hit[4]
    values = set()
    for p in files:
        try:
            for line in Path(p).read_text(errors="ignore").splitlines():
                line = line.strip()
                if line.startswith("export "):
                    line = line[7:]
                if "=" not in line or line.startswith("#"):
                    continue
                key, value = line.split("=", 1)
                value = value.strip()
                if value[:1] in "\"'":
                    value = value[1:].split(value[0], 1)[0]
                else:
                    value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
                if NOT_SECRET_KEY.search(key.strip()) or _placeholder(value):
                    continue  # a setting about a secret (TOKEN_TTL=3600), or a reference to one
                if len(value) >= 4 and (SECRET_KEY.search(key.strip()) or _env_like(value)):
                    values.add(value)
        except OSError:
            pass
    _ENV_CACHE[str(root)] = (stamp, time.monotonic() if not hit or hit[2] != files else hit[1], files, mtimes, values)
    return values


def scrub(text, root=None):
    """Return (clean_text, number_of_redactions)."""
    found = []
    text, n = _scrub(text, root, found)
    return _forget(text, found), n


def _forget(text, found):
    """A value once recognised as a secret is removed everywhere else too: `--token abc...` in a command makes
    the bare `abc...` in its error output a secret as well."""
    for value in sorted({v for v in found if len(v) >= 6}, key=len, reverse=True):
        if isinstance(text, str):
            text = text.replace(value, MARK)
    return text


def _scrub(text, root, found):
    if not text or not isinstance(text, str):
        return text, 0
    count = 0
    for value in sorted(env_values(root), key=len, reverse=True):
        if value in text:
            count += text.count(value)
            text = text.replace(value, MARK)

    def _shape(m):
        found.append(m.group(0))
        return MARK
    text, n = SHAPE_RE.subn(_shape, text)
    count += n
    hits = []

    def _assign(m):
        if (NOT_SECRET_KEY.search(m.group(1)) or _benign_value(m.group(3), m.group(2)) or MARK in m.group(3)):
            return m.group(0)
        hits.append(1)
        found.append(m.group(3))
        return m.group(1) + m.group(2) + MARK

    def _flag(m):
        if NOT_SECRET_KEY.search(m.group(1)) or _placeholder(m.group(4)) or MARK in m.group(4) or \
                re.fullmatch(r"[a-z][a-z-]*", m.group(4)):
            return m.group(0)
        hits.append(1)
        found.append(m.group(4))
        return m.group(1) + m.group(2) + m.group(3) + MARK

    def _user(m):
        hits.append(1)
        found.append(m.group(4))
        found.append(m.group(4).split(":", 1)[1])
        return m.group(1) + m.group(2) + m.group(3) + MARK

    def _token(m):
        if _opaque(m.group(0)):
            hits.append(1)
            found.append(m.group(0))
            return MARK
        return m.group(0)
    text = ASSIGNMENT.sub(_assign, text)
    text = FLAG.sub(_flag, text)
    text = CURL_USER.sub(_user, text)
    text = OPAQUE.sub(_token, text)
    return text, count + len(hits)


def has_secret(text, root=None):
    return scrub(text, root)[1] > 0


def scrub_tree(value, root=None):
    """Scrub every string in a JSON-like value (dicts, lists, nested). Returns (clean_value, redactions).
    A secret recognised in one field is removed from every other field too (a command and its error output)."""
    found = []
    value, n = _scrub_tree(value, root, found)
    return _forget_tree(value, found), n


def _scrub_tree(value, root, found):
    if isinstance(value, str):
        return _scrub(value, root, found)
    if isinstance(value, list):
        out, n = [], 0
        for v in value:
            c, k = _scrub_tree(v, root, found)
            out.append(c)
            n += k
        return out, n
    if isinstance(value, dict):
        out, n = {}, 0
        for k, v in value.items():
            c, m = _scrub_tree(v, root, found)
            ck, mk = _scrub(k, root, found) if isinstance(k, str) else (k, 0)
            out[ck] = c
            n += m + mk
        return out, n
    return value, 0


def _forget_tree(value, found):
    if not found:
        return value
    if isinstance(value, str):
        return _forget(value, found)
    if isinstance(value, list):
        return [_forget_tree(v, found) for v in value]
    if isinstance(value, dict):
        return {_forget_tree(k, found): _forget_tree(v, found) for k, v in value.items()}
    return value


def command_template(command, root=None):
    """A reusable, sanitized form of a shell command: program, subcommands, flags and paths stay; values that could
    carry data (long literals, quoted text, URLs with credentials, secret-like values) become placeholders.
    'API_KEY=abc123... pytest -k "slow tests" tests/x.py' -> 'API_KEY=<value> pytest -k <text> tests/x.py'"""
    import shlex
    clean, _ = scrub(command or "", root)
    out = []
    for seg in re.split(r"(\s*(?:&&|\|\||;|\|)\s*)", clean):
        if re.fullmatch(r"\s*(?:&&|\|\||;|\|)\s*", seg or ""):
            out.append(seg.strip())
            continue
        try:
            words = shlex.split(seg)
        except ValueError:
            words = seg.split()
        tpl = []
        for w in words:
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*|--?[\w-]+)=(.*)$", w)
            if m:
                tpl.append(f"{m.group(1)}={_tpl_value(m.group(2))}")
            else:
                tpl.append(_tpl_value(w, bare=True))
        out.append(" ".join(tpl))
    return " ".join(x for x in out if x)[:200]


def _tpl_value(v, bare=False):
    if MARK in v:
        return "<secret>"
    if " " in v or "\n" in v:
        return "<text>"
    if re.match(r"^[a-z]+://", v):
        return re.sub(r"[?#].*$", "", v)[:80]
    if len(v) > 60:
        return "<value>"
    if bare or re.fullmatch(r"[\w.,:/@+-]{1,40}", v):
        return v
    return "<value>"
