"""Secret protection: structured detection, scrubbing, safe command skeletons and error categories.

Architecture (defense in depth):
1. Data minimization: operational logs (journal, trace) never persist raw prompts, raw commands
   or raw error bodies; `command_template` and `error_category` reduce them to allowlisted shapes.
2. Structured pre-serialization scanning: `scan_tree` and `scrub_tree` inspect Python dicts/lists/
   strings before JSON serialization, preventing JSON-escape bypasses and propagating any detected
   secret across every field of the same record.
3. Four detection layers with symbolic-reference allowlisting:
   - known provider/protocol token shapes (including password-only URLs, query params, webhooks, PEMs);
   - structured assignments and CLI credential flags (including quoted multi-word passphrases and `=`);
   - project `.env` values (bounded walk including hidden config dirs) plus URL/base64 derived forms;
   - entropy-calibrated opaque and hex tokens that spare paths, identifiers, git SHAs and digests.
   Safe symbolic references (`$VAR`, `os.environ[...]`, `op://...`, `vault:...`, `<placeholder>`) and
   non-secret configuration settings (`TOKEN_TTL_SECONDS=864000`, `PASSWORD_HASH_ROUNDS=120000`) pass.
"""
import base64
import math
import os
import re
import shlex
import urllib.parse
from pathlib import Path

MARK = "[secret]"

# Each tuple is (category_label, regex). Categories appear in refusal messages; secret values never do.
SHAPES = [
    ("provider key", r"sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}"),
    ("provider key", r"(?:ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{30,}"),
    ("provider key", r"github_pat_[A-Za-z0-9_]{30,}"),
    ("provider key", r"glpat-[A-Za-z0-9_-]{20,}"),
    ("provider key", r"npm_[A-Za-z0-9]{30,}"),
    ("provider key", r"(?:A3T[A-Z0-9]|AKIA|ASIA)[0-9A-Z]{16}"),
    ("provider key", r"AIza[0-9A-Za-z_-]{35}"),
    ("provider key", r"(?:sk|rk|pk)_(?:live|test)_[0-9A-Za-z]{16,}"),
    ("provider key", r"whsec_[0-9A-Za-z]{20,}"),
    ("provider key", r"SG\.[\w-]{16,}\.[\w-]{16,}"),
    ("provider key", r"xox[abprs]-[A-Za-z0-9-]{10,}"),
    ("provider key", r"xapp-[A-Za-z0-9-]{10,}"),
    ("provider key", r"hf_[A-Za-z0-9]{20,}"),
    ("provider key", r"pypi-[A-Za-z0-9_-]{20,}"),
    ("provider key", r"dop_v1_[0-9a-f]{32,}"),
    ("webhook or bot token", r"hooks\.slack\.com/services/[A-Za-z0-9/]+"),
    ("webhook or bot token", r"discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_-]{20,}"),
    ("webhook or bot token", r"api\.telegram\.org/bot\d+:[A-Za-z0-9_-]{20,}"),
    ("private key", r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|\Z)"),
    ("URL credentials", r"(?<=://)[^/\s:@]*:[^/\s@]+(?=@)"),  # user:pass@ and password-only :pass@
    ("auth header", r"(?<=[Bb]earer )[A-Za-z0-9._~+/=-]{16,}"),
    ("auth header", r"(?<=[Bb]asic )[A-Za-z0-9+/]{12,}={0,2}"),
    ("JWT token", r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
]
SHAPE_RES = [(cat, re.compile(pat)) for cat, pat in SHAPES]

URL_SECRET_PARAM = re.compile(
    r"(?i)([?&](?:api[_-]?key|apikey|access[_-]?token|refresh[_-]?token|id[_-]?token|token|secret|"
    r"password|passwd|pwd|auth|sig|signature|client[_-]?secret)=)([^&\s\"'#]{4,})"
)

KEY_WORDS = (r"api[_-]?key|apikey|secret|token|password|passwd|passphrase|pwd|credential|cred|"
             r"private[_-]?key|access[_-]?key|client[_-]?secret|signing[_-]?key|hmac|auth(?!or)")

# Suffixes that name a non-secret numeric/policy/location setting about a secret, never a credential value.
SETTING_KEY = re.compile(
    r"(?i)(?:^|[_.-])(?:ttl|ttl_seconds|seconds|secs|ms|millis|minutes|mins|hours|days|weeks|"
    r"rounds|length|len|expiry|expires|timeout|lifetime|age|size|min|max|count|limit|interval|"
    r"period|window|retries|retry|delay|backoff|cost|iterations|algo|algorithm|scheme|mode|"
    r"format|version|type|policy|enabled|disabled|required|optional|stdin|store|manager|helper)$"
)
# Location/metadata suffixes that are benign ONLY when their value looks like a safe path, header name or ref.
META_KEY = re.compile(r"(?i)(?:^|[_.-])(?:file|path|dir|env|var|prefix|name|header|url|uri|endpoint|id)$")
HEADER_NAME = re.compile(r"^(?:Authorization|X-[A-Za-z][A-Za-z0-9-]{2,}|[A-Z][a-z]+(?:-[A-Z][a-z]+)+)$")

# Quoted assignments first (handles multi-word passphrases), then unquoted single-token assignments.
QUOTED_ASSIGN = re.compile(
    r"(?i)\b([A-Z0-9_.-]*(?:" + KEY_WORDS + r")[A-Z0-9_.-]*)(\s*[:=]\s*)([\"'])([^\"'\n]{4,})\3"
)
UNQUOTED_ASSIGN = re.compile(
    r"(?i)\b([A-Z0-9_.-]*(?:" + KEY_WORDS + r")[A-Z0-9_.-]*)(\s*[:=]\s*)([^\s\"',;]{6,})"
)
QUOTED_FLAG = re.compile(
    r"(?i)(?<![\w-])(--?(?:[\w-]*(?:" + KEY_WORDS + r")[\w-]*))(\s+|=)([\"'])([^\"'\n]{4,})\3"
)
UNQUOTED_FLAG = re.compile(
    r"(?i)(?<![\w-])(--?(?:[\w-]*(?:" + KEY_WORDS + r")[\w-]*))(\s+|=)([^\s\"']{4,})"
)
CURL_USER = re.compile(r"(?<!\S)(-u|--user)(\s+|=)([\"']?)([^\s\"':]*:[^\s\"']+)\3")

# Token candidates for entropy-calibrated checks.
OPAQUE_LONG = re.compile(r"(?<![A-Za-z0-9_/+=.-])[A-Za-z0-9_+/=.-]{32,}(?![A-Za-z0-9_/+=-])")
OPAQUE_MED = re.compile(r"(?<![A-Za-z0-9_/+.-])[A-Za-z0-9_-]{20,31}(?![A-Za-z0-9_/+.-])")
HEX_TOKEN = re.compile(r"(?<![A-Za-z0-9_-])[0-9a-fA-F]{32,128}(?![A-Za-z0-9_-])")
UPPER_NUM_TOKEN = re.compile(r"(?<![A-Za-z0-9_-])[A-Z0-9]{24,64}(?![A-Za-z0-9_-])")

NON_SECRET_HASH_CTX = re.compile(
    r"(?i)(?:commit|rev|revision|sha(?:1|256|512)?|git|digest|checksum|integrity|etag|hash|tree|blob|ref)\s*[:=#@]?\s*$"
)
SECRET_NEAR_CTX = re.compile(
    r"(?i)(?:key|secret|token|pass|pwd|hmac|signing|totp|otp|seed|salt|pepper|webhook|api|auth|cred|bearer)\b[^.\n]{0,30}$"
)

ENV_SECRET_KEY = re.compile(
    r"(?i)key|token|secret|pass|pwd|pin(?:code)?$|credential|cred|auth|private|dsn|cookie|session|"
    r"signature|sig|hmac|salt|pepper|signing|webhook|cipher|encrypt|master|seed|cert|oauth|bearer"
)
SAFE_SYMBOLIC_RE = re.compile(
    r"^(?:"
    r"true|false|yes|no|none|null|\[secret\]|"
    r"\$\{?[A-Za-z_][A-Za-z0-9_]*\}?|"
    r"%[A-Za-z_][A-Za-z0-9_]*%|"
    r"<[^<>\s]{1,40}>|"
    r"%\(\w+\)s|"
    r"\{\{[^}]{1,60}\}\}|"
    r"os\.environ(?:\.get)?\([^)]*\)|os\.environ\[[^\]]+\]|os\.getenv\([^)]*\)|"
    r"process\.env\.[A-Za-z_]\w*|ENV\[[^\]]+\]|env\([^)]*\)|getenv\([^)]*\)|"
    r"(?:op|vault|aws-sm|gcp-sm|kv)://[^\s\"']+|"
    r"vault:[^\s\"']+|"
    r"arn:aws:secretsmanager:[^\s\"']+|"
    r"projects/[^\s\"']+/secrets/[^\s\"']+|"
    r"\*+|x{4,}|\.\.\.|REDACTED|CHANGEME|YOUR_[A-Z0-9_]+|your-[a-z0-9-]+-here"
    r")$",
    re.I,
)

SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target",
    ".workbook", ".claude", ".tox", ".mypy_cache", ".pytest_cache", "vendor",
}
ENV_MAX_DEPTH = 6


def is_symbolic_ref(value):
    """True for safe references to where a secret lives (`$TOKEN`, `os.environ[...]`, `op://...`, `<secret>`)."""
    v = (value or "").strip().strip("\"'")
    return bool(v and SAFE_SYMBOLIC_RE.fullmatch(v))


def _benign_key_value(key, value, sep="="):
    v = value.strip().strip("\"'")
    if is_symbolic_ref(v) or MARK in v:
        return True
    if SETTING_KEY.search(key):
        return True
    if META_KEY.search(key):
        # Location/metadata keys are safe when their value is a header name, plain word, path or ref,
        # NOT when it carries URL credentials or a high-entropy/non-word token.
        if HEADER_NAME.fullmatch(v) or re.fullmatch(r"[a-z][a-z0-9_./-]{0,40}", v):
            return not _looks_like_url_cred(v)
        if re.fullmatch(r"\d+(?:\.\d+)?[a-zA-Z]{0,3}", v):
            return True
    return ":" in sep and bool(re.fullmatch(r"[a-z][a-z-]*", v))


def _looks_like_url_cred(text):
    return bool(re.search(r"://[^/\s:@]*:[^/\s@]+@", text) or URL_SECRET_PARAM.search(text))


def _entropy(s):
    if not s:
        return 0.0
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def _transitions(s):
    def cls(c):
        return 0 if c.islower() else 1 if c.isupper() else 2 if c.isdigit() else 3
    return sum(cls(a) != cls(b) for a, b in zip(s, s[1:]))


def _wordy(token):
    return sum(len(r) for r in re.findall(r"[A-Z]?[a-z]{3,}", token)) / max(len(token), 1)


def _opaque_long(token):
    if not (re.search(r"[a-z]", token) and re.search(r"[A-Z]", token) and re.search(r"\d", token)):
        return False
    pieces = [p for p in re.split(r"[/._-]", token) if p]
    if len(pieces) >= 3 and _wordy(token) >= 0.4:
        return False  # file path or build label
    return _wordy(token) < 0.5


def _opaque_med(token):
    if "/" in token or "." in token:
        return False
    if not (re.search(r"[a-z]", token) and re.search(r"[A-Z]", token) and re.search(r"\d", token)):
        return False
    return _wordy(token) < 0.30 and _entropy(token) >= 3.8 and _transitions(token) >= 4


def _env_like(value):
    return len(value) >= 16 and re.search(r"\d", value) and re.search(r"[A-Za-z]", value) and " " not in value


def _env_files(root):
    out = []
    root_s = str(root)
    for here, dirs, files in os.walk(root_s):
        depth = here[len(root_s):].count(os.sep)
        if depth >= ENV_MAX_DEPTH:
            dirs[:] = []
        else:
            # Walk hidden config dirs (e.g. .config, .secrets) while skipping known VCS/build/cache dirs.
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for f in sorted(files):
            if (f.startswith(".env") or f.endswith(".env")) and not f.endswith((".example", ".sample", ".template")):
                out.append(os.path.join(here, f))
    return out


def env_values(root):
    """Secret values from the project's `.env*` files, plus URL- and base64-encoded forms for values >= 8 chars.
    Plain settings (`APP_ENV=production`, `TOKEN_TTL=3600`, `AUTH_HEADER=X-Request-Id`) are excluded."""
    if not root or not Path(root).is_dir():
        return set()
    values = set()
    for p in _env_files(root):
        try:
            lines = Path(p).read_text(errors="ignore").splitlines()
        except OSError:
            continue
        for raw in lines:
            line = raw.strip()
            if line.startswith("export "):
                line = line[7:].strip()
            if "=" not in line or line.startswith("#"):
                continue
            key, val = line.split("=", 1)
            key, val = key.strip(), val.strip()
            if val[:1] in "\"'":
                val = val[1:].split(val[0], 1)[0]
            else:
                val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
            if not val or len(val) < 4 or is_symbolic_ref(val) or SETTING_KEY.search(key):
                continue
            if META_KEY.search(key) and not _looks_like_url_cred(val):
                # Exempt plain header names / paths / lowercase labels, but keep opaque/credential values.
                if HEADER_NAME.fullmatch(val) or re.fullmatch(r"[a-z][a-z0-9_./-]{0,40}", val):
                    continue
            if ENV_SECRET_KEY.search(key) or _env_like(val) or _looks_like_url_cred(val):
                values.add(val)
                if len(val) >= 8:
                    # Also harvest URL-encoded and base64 forms so encoded derivatives cannot slip past.
                    quoted = urllib.parse.quote(val, safe="")
                    if quoted != val:
                        values.add(quoted)
                    b64 = base64.b64encode(val.encode("utf-8", errors="ignore")).decode("ascii")
                    if len(b64) >= 12:
                        values.add(b64)
                        values.add(b64.rstrip("="))
    return values


def _scrub_text(text, env_vals, found, categories):
    if not text or not isinstance(text, str):
        return text, 0
    count = 0
    for value in env_vals:
        if value in text:
            count += text.count(value)
            text = text.replace(value, MARK)
            found.append(value)
            categories.add("project .env secret")

    for cat, rx in SHAPE_RES:
        def _shape(m, c=cat):
            val = m.group(0)
            if is_symbolic_ref(val):
                return val
            found.append(val)
            categories.add(c)
            return MARK
        text, n = rx.subn(_shape, text)
        count += n

    hits = []

    def _url_param(m):
        if is_symbolic_ref(m.group(2)) or MARK in m.group(2):
            return m.group(0)
        hits.append(1)
        found.append(m.group(2))
        categories.add("URL secret parameter")
        return m.group(1) + MARK

    def _inside_symbolic(m):
        # Protect URI/ARN symbolic references (`arn:aws:secretsmanager:...`, `vault:secret/...`, `op://...`)
        # from having an internal `secret:` segment misread as a key:value assignment.
        a = m.start()
        while a > 0 and not text[a - 1].isspace() and text[a - 1] not in "\"'()[]{}<>":
            a -= 1
        b = m.end()
        while b < len(text) and not text[b].isspace() and text[b] not in "\"'()[]{}<>":
            b += 1
        return is_symbolic_ref(text[a:b])

    def _quoted_assign(m):
        key, sep, q, val = m.group(1), m.group(2), m.group(3), m.group(4)
        if _inside_symbolic(m) or _benign_key_value(key, val, sep):
            return m.group(0)
        hits.append(1)
        found.append(val)
        categories.add("credential assignment")
        return f"{key}{sep}{q}{MARK}{q}"

    def _unquoted_assign(m):
        key, sep, val = m.group(1), m.group(2), m.group(3)
        if _inside_symbolic(m) or _benign_key_value(key, val, sep):
            return m.group(0)
        hits.append(1)
        found.append(val)
        categories.add("credential assignment")
        return f"{key}{sep}{MARK}"

    def _quoted_flag(m):
        flag, sep, q, val = m.group(1), m.group(2), m.group(3), m.group(4)
        if _benign_key_value(flag.lstrip("-"), val, sep):
            return m.group(0)
        hits.append(1)
        found.append(val)
        categories.add("CLI credential flag")
        return f"{flag}{sep}{q}{MARK}{q}"

    def _unquoted_flag(m):
        flag, sep, val = m.group(1), m.group(2), m.group(3)
        if _benign_key_value(flag.lstrip("-"), val, sep) or re.fullmatch(r"[a-z][a-z-]*", val):
            return m.group(0)
        hits.append(1)
        found.append(val)
        categories.add("CLI credential flag")
        return f"{flag}{sep}{MARK}"

    def _curl_user(m):
        val = m.group(4)
        if is_symbolic_ref(val) or MARK in val:
            return m.group(0)
        hits.append(1)
        found.append(val)
        if ":" in val and val.split(":", 1)[1]:
            found.append(val.split(":", 1)[1])
        categories.add("CLI credentials")
        q = m.group(3)
        return f"{m.group(1)}{m.group(2)}{q}{MARK}{q}"

    def _opaque_l(m):
        tok = m.group(0)
        if _opaque_long(tok):
            hits.append(1)
            found.append(tok)
            categories.add("opaque token")
            return MARK
        return tok

    def _opaque_m(m):
        tok = m.group(0)
        if _opaque_med(tok):
            hits.append(1)
            found.append(tok)
            categories.add("opaque token")
            return MARK
        return tok

    def _hex(m):
        tok = m.group(0)
        before = text[max(0, m.start() - 40):m.start()]
        if NON_SECRET_HASH_CTX.search(before):
            return tok
        if _entropy(tok.lower()) < 3.0:
            return tok
        if len(tok) >= 64 or SECRET_NEAR_CTX.search(before):
            hits.append(1)
            found.append(tok)
            categories.add("hex secret")
            return MARK
        return tok

    def _upper_num(m):
        tok = m.group(0)
        if not (re.search(r"[A-Z]", tok) and re.search(r"\d", tok)):
            return tok
        before = text[max(0, m.start() - 40):m.start()]
        if NON_SECRET_HASH_CTX.search(before):
            return tok
        if _entropy(tok) >= 3.4 and (len(tok) >= 32 or SECRET_NEAR_CTX.search(before)):
            hits.append(1)
            found.append(tok)
            categories.add("opaque token")
            return MARK
        return tok

    text = URL_SECRET_PARAM.sub(_url_param, text)
    text = CURL_USER.sub(_curl_user, text)
    text = QUOTED_ASSIGN.sub(_quoted_assign, text)
    text = UNQUOTED_ASSIGN.sub(_unquoted_assign, text)
    text = QUOTED_FLAG.sub(_quoted_flag, text)
    text = UNQUOTED_FLAG.sub(_unquoted_flag, text)
    text = OPAQUE_LONG.sub(_opaque_l, text)
    text = OPAQUE_MED.sub(_opaque_m, text)
    text = HEX_TOKEN.sub(_hex, text)
    text = UPPER_NUM_TOKEN.sub(_upper_num, text)
    return text, count + len(hits)


def _forget(text, found):
    for value in sorted({v for v in found if len(v) >= 6}, key=len, reverse=True):
        if isinstance(text, str):
            text = text.replace(value, MARK)
    return text


def _scrub_node(value, env_vals, found, categories):
    if isinstance(value, str):
        return _scrub_text(value, env_vals, found, categories)
    if isinstance(value, list):
        out, n = [], 0
        for item in value:
            c, k = _scrub_node(item, env_vals, found, categories)
            out.append(c)
            n += k
        return out, n
    if isinstance(value, dict):
        out, n = {}, 0
        for k, v in value.items():
            cv, mv = _scrub_node(v, env_vals, found, categories)
            ck, mk = _scrub_text(k, env_vals, found, categories) if isinstance(k, str) else (k, 0)
            out[ck] = cv
            n += mv + mk
        return out, n
    return value, 0


def _forget_node(value, found):
    if not found:
        return value
    if isinstance(value, str):
        return _forget(value, found)
    if isinstance(value, list):
        return [_forget_node(v, found) for v in value]
    if isinstance(value, dict):
        return {_forget_node(k, found): _forget_node(v, found) for k, v in value.items()}
    return value


def inspect_tree(value, root=None):
    """Scrub a Python structure before serialization. Returns (clean_value, redaction_count, sorted_categories)."""
    env_vals = sorted(env_values(root), key=len, reverse=True)
    found, categories = [], set()
    clean, n = _scrub_node(value, env_vals, found, categories)
    return _forget_node(clean, found), n, sorted(categories)


def scrub_tree(value, root=None):
    """Return (clean_value, redaction_count) for any JSON-like Python value."""
    clean, n, _ = inspect_tree(value, root)
    return clean, n


def scrub(text, root=None):
    """Return (clean_text, redaction_count) for one string."""
    clean, n, _ = inspect_tree(text, root)
    return clean, n


def has_secret(value, root=None):
    """True if any string in `value` (str, list, or dict) contains a detected secret."""
    return inspect_tree(value, root)[1] > 0


# ---------- Operational log minimization: strict command skeletons & error categories ----------

SAFE_ENV_VAL = re.compile(r"^[a-z0-9_.-]{1,16}$")
SAFE_SUBCMD = re.compile(r"^[a-z][a-z0-9_-]{0,24}$")
SAFE_FLAG = re.compile(r"^--?[A-Za-z][A-Za-z0-9_-]{0,30}$")
SAFE_PATH_TOK = re.compile(r"^(?:\./)?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*$")
SAFE_SRC_PATH = re.compile(
    r"^(?:\./)?[a-z0-9_.-]+(?:/[a-z0-9_.-]+)+\.(?:py|js|ts|tsx|jsx|mjs|cjs|go|rs|rb|java|c|cpp|h|sh|md|json|ya?ml|toml|sql|txt)$"
)


def _is_repo_path(tok, root):
    if not SAFE_PATH_TOK.fullmatch(tok) or ".." in tok.split("/"):
        return False
    if SAFE_SRC_PATH.fullmatch(tok):
        return True
    if not root:
        return False
    try:
        p = (Path(root) / tok).resolve()
        p.relative_to(Path(root).resolve())
        return p.exists()
    except (ValueError, OSError):
        return False


def command_template(command, root=None):
    """Strict allowlist command skeleton for machine-local operational logs.

    Keeps only program names, plain lowercase subcommands, flag names, safe project-relative paths,
    and tiny safe non-secret env values (e.g. `TINYSHOP_ENV=test`). Every URL, quoted string, secret,
    flag value or unrecognized argument becomes a placeholder so arbitrary command data never persists.
    """
    clean, _ = scrub(command or "", root)
    out = []
    for seg in re.split(r"(\s*(?:&&|\|\||;|\|)\s*)", clean):
        if re.fullmatch(r"\s*(?:&&|\|\||;|\|)\s*", seg or ""):
            out.append(seg.strip())
            continue
        try:
            tokens = shlex.split(seg)
        except ValueError:
            tokens = seg.split()
        tpl = []
        seen_prog = False
        expect_flag_val = False
        for tok in tokens:
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*|--?[A-Za-z][\w-]*)=(.*)$", tok)
            if m:
                k, v = m.group(1), m.group(2)
                if MARK in v or ENV_SECRET_KEY.search(k):
                    tpl.append(f"{k}=<secret>")
                elif not k.startswith("-") and not seen_prog and SAFE_ENV_VAL.fullmatch(v) and not re.fullmatch(r"\d{5,}", v):
                    tpl.append(f"{k}={v}")
                else:
                    tpl.append(f"{k}=<value>")
                expect_flag_val = False
                continue
            if MARK in tok:
                tpl.append("<secret>")
                expect_flag_val = False
                continue
            if not seen_prog:
                prog = os.path.basename(tok)
                tpl.append(prog if SAFE_SUBCMD.fullmatch(prog.lower()) else "<cmd>")
                seen_prog = True
                continue
            if SAFE_FLAG.fullmatch(tok):
                tpl.append(tok)
                expect_flag_val = True
                continue
            if " " in tok or "\n" in tok:
                tpl.append("<text>")
            elif re.match(r"^[a-z][a-z0-9+.-]*://", tok, re.I):
                tpl.append("<url>")
            elif _is_repo_path(tok, root):
                tpl.append(tok)
            elif not expect_flag_val and SAFE_SUBCMD.fullmatch(tok) and len(tpl) <= 3:
                tpl.append(tok)
            else:
                tpl.append("<arg>")
            expect_flag_val = False
        if tpl:
            out.append(" ".join(tpl))
    return " ".join(x for x in out if x)[:180]


ERROR_PATTERNS = [
    (re.compile(r"\b([A-Z][A-Za-z]+Error|Exception)\b"), None),
    (re.compile(r"command not found", re.I), "command_not_found"),
    (re.compile(r"No such file or directory", re.I), "file_not_found"),
    (re.compile(r"Permission denied|EACCES|EPERM", re.I), "permission_denied"),
    (re.compile(r"unauthorized|401|403|forbidden|invalid.*token|auth.*fail", re.I), "auth_error"),
    (re.compile(r"^FAILED\b|\b\d+ failed\b", re.M), "test_failure"),
    (re.compile(r"npm ERR!", re.I), "npm_error"),
    (re.compile(r"^fatal:", re.M), "git_or_fatal_error"),
]


def error_category(error_text):
    """Map raw tool error text to a fixed safe category token (never persists raw error prose)."""
    text = str(error_text or "")
    for rx, label in ERROR_PATTERNS:
        m = rx.search(text)
        if m:
            return label or m.group(1)
    return "nonzero_exit"
