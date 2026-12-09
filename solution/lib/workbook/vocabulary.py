"""Small hand-written technical vocabulary. Equivalence is symmetric, never transitive across entries."""
import re

from .core import STOP, _stem

GROUPS = (("postgres", "postgresql"), ("k8s", "kubernetes"), ("js", "javascript"),
          ("ts", "typescript"), ("nodejs", "node.js"), ("dotnet", ".net"),
          ("yml", "yaml"), ("regex", "regexp"), ("repo", "repository"),
          ("config", "configuration"), ("docs", "documentation"),
          ("deps", "dependency", "dependencies"), ("golang", "go"),
          ("cpp", "c++"), ("csharp", "c#"), ("py", "python"))
EQUIVALENTS = {s: frozenset(group) - {s} for group in GROUPS for s in group}
# Neighbours can break a tie after independent lexical qualification. No expansion through them.
NEIGHBOURS = {"docker": {"container"}, "kubernetes": {"container", "pod"},
              "postgresql": {"sql"}, "mysql": {"sql"}, "http": {"transport"}, "tls": {"certificate"}}
TECH = set(EQUIVALENTS) | set(NEIGHBOURS) | {
    "mysql", "sqlite", "redis", "java", "rust", "sql", "http", "https", "html", "css", "xml",
    "json", "tcp", "udp", "ssh", "ssl", "graphql", "grpc", "rest", "react", "vue.js", "next.js",
    "oauth", "oauth2", "ipv4", "ipv6", "http2", "http3", "s3", "asp.net", "github", "gitlab", "npm", "pnpm", "yarn", "nginx", "openssl", "docker", "webpack",
}
# Keep products intact before splitting identifiers. In particular MySQL is not a bare SQL mention.
# Incidental verbs and generic configuration terms should not veto an otherwise precise prompt.
DISTINCT = TECH - set("go py repo repository config configuration docs documentation deps dependency "
                      "dependencies rest".split())
TOKEN = re.compile(r"(?<![A-Za-z0-9])(?:c\+\+|c#|\.net|(?:node|next|vue)\.js|asp\.net)(?![A-Za-z0-9])"
                   r"|[^\W_]+", re.I)
PART = re.compile(r"[A-Z]+(?=[A-Z][a-z]|[0-9]|$)|[A-Z]?[a-z]+|[A-Z]+|[0-9]+")


def tokens(text):
    """Preserve order for phrase matching. Keep suffixes together (crane37 must not match crane38)."""
    for m in TOKEN.finditer(text):
        ident = m[0]
        lower = ident.casefold()
        if lower == "stdlib":
            yield from ("standard", "library")
            continue
        if lower in TECH or not ident.isascii():
            yield lower
            continue
        parts = PART.findall(ident) if not ident.islower() and not ident.isdigit() else [ident]
        # A lone initial or trailing capital is part of the name (e.g. XPath or OpenX).
        # Dropping it would turn the name into an unrelated common word.
        if len(parts) == 2 and any(len(x) == 1 and x.isupper() for x in parts):
            yield lower
            continue
        if len(parts) > 1 and parts[-1].isdigit():
            parts[-2:] = ["".join(parts[-2:])]
        for part in parts:
            term = part.lower()
            if term not in STOP and (len(term) > 1 or term.isdigit()):
                yield term if term in TECH else _stem(term)
