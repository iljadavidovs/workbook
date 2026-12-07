"""Secret scrubbing. Everything the plugin writes to disk passes through `scrub` first.

Three layers: well-known token shapes, `key = value` assignments with secret-sounding keys,
and the literal values of the project's own `.env` files. A value that is found is replaced
by `[secret]`; it is never logged, printed or stored anywhere.
"""
import re
from pathlib import Path

SHAPES = [
    r"sk-(?:ant-)?[A-Za-z0-9_-]{20,}",
    r"(?:ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{30,}",
    r"github_pat_[A-Za-z0-9_]{30,}",
    r"npm_[A-Za-z0-9]{30,}",
    r"AKIA[0-9A-Z]{16}",
    r"xox[abprs]-[A-Za-z0-9-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)",
    r"(?<=://)[^/\s:@]+:[^/\s@]+(?=@)",  # user:password@ in URLs
    r"(?<=[Bb]earer )[A-Za-z0-9._~+/-]{20,}",
    r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",  # JWT
]
ASSIGNMENT = re.compile(
    r"(?i)\b([A-Z0-9_]*(?:api[_-]?key|secret|token|password|passwd|pwd|credential|private[_-]?key)[A-Z0-9_]*)"
    r"(\"?'?\s*[:=]\s*[\"']?)([^\s\"',;]{6,})")
# Long tokens mixing upper case, lower case and digits (not hex hashes, not words).
OPAQUE = re.compile(r"(?<![A-Za-z0-9_/+=-])(?=[A-Za-z0-9_+/=-]*[a-z])(?=[A-Za-z0-9_+/=-]*[A-Z])"
                    r"(?=[A-Za-z0-9_+/=-]*[0-9])[A-Za-z0-9_+/=-]{32,}(?![A-Za-z0-9_/+=-])")
SHAPE_RE = re.compile("|".join(f"(?:{p})" for p in SHAPES))
MARK = "[secret]"


SECRET_KEY = re.compile(r"(?i)key|token|secret|pass|pwd|credential|auth|private|dsn|cookie|session|signature")


def _opaque(value):
    return len(value) >= 16 and re.search(r"\d", value) and re.search(r"[A-Za-z]", value) and " " not in value


def env_values(root):
    """Values from the project's .env files that are secrets: under a secret-sounding key, or opaque-looking.
    Plain settings such as TINYSHOP_ENV=production are not secrets and stay readable."""
    values = set()
    if not root:
        return values
    for p in Path(root).glob(".env*"):
        if not p.is_file() or p.name.endswith((".example", ".sample", ".template")):
            continue
        try:
            for line in p.read_text(errors="ignore").splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    key, value = line.split("=", 1)
                    value = value.strip().strip("\"'")
                    if len(value) >= 6 and (SECRET_KEY.search(key) or _opaque(value)):
                        values.add(value)
        except OSError:
            pass
    return values


def scrub(text, root=None):
    """Return (clean_text, number_of_redactions)."""
    if not text:
        return text, 0
    count = 0
    for value in sorted(env_values(root), key=len, reverse=True):
        if value in text:
            count += text.count(value)
            text = text.replace(value, MARK)
    text, n = SHAPE_RE.subn(MARK, text)
    count += n

    hits = []

    def _assign(m):
        if m.group(3) == MARK:
            return m.group(0)
        hits.append(1)
        return m.group(1) + m.group(2) + MARK
    text = ASSIGNMENT.sub(_assign, text)
    count += len(hits)
    text, n = OPAQUE.subn(MARK, text)
    count += n
    return text, count


def has_secret(text, root=None):
    return scrub(text, root)[1] > 0
