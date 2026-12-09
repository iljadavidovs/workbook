"""Relevance: one deterministic scorer for finding knowledge, used everywhere an Entry has to be found.

- Discovery: a prompt is matched against entries that are *not* already in context (family members, scoped rules);
  when something matches well, the UserPromptSubmit hook names it in a line or two. Nothing matches: nothing injected.
- Acquisition and reconciliation: `wb remember` uses the same scorer to list entries a new one may duplicate,
  refine, belong with or contradict; Claude decides which relation holds.
- `wb find`: the same ranking, on request.

Identifier-aware tokens (vocabulary.py): snake_case, camelCase and names like C++ or .NET split or kept whole;
a small set of true aliases (postgres = postgresql) counts slightly less than the word itself, and related
concepts only break ties. Three modes: `discover` (automatic, needs corroboration), `find` (explicit, broader),
`related` (reconciliation candidates; never replaces anything on its own).

Each entry is indexed by its words, weighted by where they come from: the terms Claude gave it when recording
(keywords, concepts, aliases: strongest), its family's name and terms, path segments, its text, its reason.
Rare words count more than common ones (inverse document frequency over the store). The index is rebuilt from
`.workbook/entries.json` on every call: there is no second copy to go stale. No model, no service, no embeddings.
"""
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone

from .core import path_matches

try:
    from .vocabulary import tokens, DISTINCT, EQUIVALENTS, NEIGHBOURS
except ImportError:  # an incomplete optional vocabulary must not disable lexical retrieval
    from .core import words

    def tokens(text):
        return sorted(words(text))

    DISTINCT, EQUIVALENTS, NEIGHBOURS = set(), {}, {}

GENERIC = set(tokens("add added adds make change update fix write create remove new old file files function functions "
                     "code project please now also just one two first last get set put run show tell need want like "
                     "always never every each all any other same thing things way work done keep"))
# Folder names that say where code sits, not what it is about: `src/legacy` is about legacy, not about src.
CONTAINER_DIRS = set(tokens("src source sources lib libs app apps pkg packages internal cmd test tests spec specs "
                            "docs doc scripts script bin main code"))
WEIGHTS = {"terms": 3.0, "paths": 2.2, "text": 2.4, "why": 1.0, "aliases": 1.7, "family": .7}
FILE = re.compile(r"(?<![\w./])(?:\./)?((?:[\w.-]+/)+[\w.-]+\.[a-zA-Z0-9]+)\b")


def recency(entry):
    """Tie-break only. An edit or review changes the revision, a lookup does not."""
    stamps = [entry.get("when")] + [h.get("when") for h in entry.get("history") or [] if isinstance(h, dict)]

    def parse(stamp):
        try:
            dt = datetime.fromisoformat(str(stamp or "").replace("Z", "+00:00"))
        except ValueError:
            return 0
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).timestamp()

    return max(map(parse, stamps))


class Index:
    def __init__(self, entries, root=None, aliases=None):
        self.root = root
        self.aliases = EQUIVALENTS if aliases is None else aliases
        self.entries = [e for e in entries if e.get("status", "active") == "active"]
        self.families = {e["id"]: e for e in self.entries if e.get("kind") == "family"}
        self.members = defaultdict(list)
        self.fields, self.phrases, self.reasons = {}, {}, {}
        freq = Counter()
        for e in self.entries:
            eid = e["id"]
            parts = {k: list(tokens(" ".join(e.get(k) or []))) for k in ("terms", "paths", "aliases")}
            parts["paths"] = [t for t in parts["paths"] if t not in CONTAINER_DIRS]
            parts.update({k: list(tokens(e.get(k, ""))) for k in ("text", "why")})
            self.phrases[eid] = " " + " ".join(parts["text"]) + " "
            fields = self.fields[eid] = {k: set(v) for k, v in parts.items()}
            freq.update(set().union(*fields.values()))
        for e in self.entries:
            fam = e.get("part_of")
            if fam in self.families:
                self.members[fam].append(e)
                master = self.fields[fam]
                self.fields[e["id"]]["family"] = master["terms"] | master["text"]
        # A single explicit keyword is enough when it is specific to few entries (Neon C4.2): "refund" finds the
        # money rule tagged `refund`, while a broad tag shared by many entries never fires alone.
        self.term_df, self.claim_df, self.n_claims = Counter(), Counter(), 0
        for e in self.entries:
            if e.get("kind") != "family":
                self.n_claims += 1
                self.term_df.update(self.fields[e["id"]]["terms"])
                self.claim_df.update(set().union(*(v for k, v in self.fields[e["id"]].items() if k != "family")))
        # Count equivalents together so a rare spelling never outvotes the same direct keyword.
        self.idf = {k: math.log1p(len(self.entries) / (n + sum(freq[a] for a in self.aliases.get(k, ()))))
                    for k, n in freq.items()}

    def _matches(self, eid, query):
        weights = self.fields[eid]
        found = {}
        for term in query:
            options = (term, *self.aliases.get(term, ()))
            hits = [(WEIGHTS[k] * (1 if term == opt else .72), k, opt)
                    for opt in options for k, values in weights.items() if opt in values]
            if hits:
                found[term] = max(hits)
        return found

    def _specific_term(self, eid, found):
        """One direct hit on an explicit `--terms` keyword (4+ letters) that few entries share."""
        if len(found) != 1:
            return False
        term, (_, field, opt) = next(iter(found.items()))
        if field != "terms" or opt != term or len(term) < 4:
            return False
        n, tdf, cdf = max(self.n_claims, 1), self.term_df.get(term, 0), self.claim_df.get(term, 0)
        if not tdf:
            return False
        if n <= 3:
            return tdf == 1 and cdf <= 1
        return tdf <= max(1, n // 8) and math.log(1 + n / max(cdf, 1)) >= 1.5

    def _valid(self, entry, cache):
        if self.root is None or not (entry.get("until") or entry.get("watch")):
            return True
        from .lifecycle import condition_met
        key = entry.get("id")
        if key not in cache:
            cache[key] = not condition_met(self.root, entry)
        return cache[key]

    def rank(self, query, candidates=None, limit=5, *, mode="related", paths=()):
        """Explicit lookup admits one word. Discovery requires corroboration. Reconciliation invites review."""
        query = query.strip()
        selected = paths or FILE.findall(query)
        named = set(re.findall(r"(?<![\w-])[a-z0-9]+(?:[-_][a-z0-9]+)+(?![\w-])", query.lower()))
        text = FILE.sub(" ", query)
        seq = list(tokens(text))
        q = set(seq) - GENERIC
        if mode == "find" and not q:
            q = set(seq)
        compound = bool(re.fullmatch(r"[\w]+(?:[.-][\w]+)+", query) or re.fullmatch(r"\w+_\w+", query))
        phrase = " " + " ".join(seq) + " "
        cache, out = {}, []
        pool = self.entries if candidates is None else candidates
        for e in pool:
            eid = e["id"]
            if eid not in self.fields or e.get("status", "active") != "active":
                continue
            exact = query.casefold() == eid or eid in named
            scoped = bool(selected and e.get("paths"))
            if not exact and scoped and not any(path_matches(p, e["paths"]) for p in selected):
                continue
            found = self._matches(eid, q)
            if not found and not exact and not (scoped and not q):
                continue
            own = {k for k, (_, field, _) in found.items() if field != "family"}
            anchors = {k for k in own if found[k][1] != "why"}
            fields = self.fields[eid]
            strong = {k for k in anchors if found[k][1] in ("terms", "paths", "aliases")
                      or any(k in fields[f] for f in ("terms", "paths", "aliases"))}
            direct = {k for k in own if found[k][2] == k and found[k][1] != "aliases"}
            literal = len(seq) > 1 and phrase in self.phrases[eid]
            if not exact:
                if not own and not (scoped and not q):
                    continue
                if mode != "related" and self._specific_term(eid, found) and not (q & DISTINCT) - own:
                    pass
                elif mode == "related":
                    # Same subject: the entry's own terms, scope or a true alias, or the same phrase. Shared text
                    # words alone ("legacy export") are not enough to make a new entry wait for review.
                    if not (len(anchors) >= 2 and (strong or literal)):
                        continue
                else:
                    # An explicitly named technology needs its own evidence, even in a long matching phrase.
                    # Standalone compound identifiers require every significant component.
                    if (q & DISTINCT) - own or (compound and q - own):
                        continue
                    if len(found) * 3 < 2 * len(q) and len(anchors) < 3 and not scoped:
                        continue
                    if mode == "discover" and not (len(anchors) >= 2 or scoped or
                            (len(q) == 1 and anchors & DISTINCT and strong)):
                        continue
            if not self._valid(e, cache):
                continue
            score = sum(w * self.idf.get(t, 1) for w, _, t in found.values())
            score += 1.5 * len(direct) + 4 * literal + 5 * scoped
            if exact:
                score += 1000
            neighbours = any(NEIGHBOURS.get(t, set()) & self.fields[eid]["text"] for t in q)
            score += .15 * neighbours
            details = [f"{k}={field}" + (f" via {t}" if k != t else "")
                       for k, (_, field, t) in sorted(found.items())]
            details += [key for key, yes in (("id", exact), ("phrase", literal), ("scope", scoped),
                                             ("related context", neighbours)) if yes]
            self.reasons[eid] = ", ".join(details)
            out.append((round(score, 3), e, sorted(found)))
        # Guard priority and time decide equal scores only. Stable identifiers settle remaining ties.
        out.sort(key=lambda hit: (-hit[0], hit[1].get("enforce") != "block",
                                  hit[1].get("kind") != "constraint", -recency(hit[1]), hit[1]["id"]))
        return out[:limit]

    def suggest_family(self, query):
        """Consolidation hint only. Siblings never pool evidence in search or automatic discovery."""
        q = set(tokens(query)) - GENERIC
        best, count = None, 1
        for eid, family in self.families.items():
            shared = set(self._matches(eid, q))
            for member in self.members[eid]:
                shared.update(q & self.fields[member["id"]]["terms"])
            if len(shared) > count:
                best, count = family, len(shared)
        return best

    def navigation(self, family, query, paths=()):
        hits = self.rank(query, self.members[family], mode="find", limit=3, paths=paths)
        return [e["id"] for _, e, _ in hits]


def folded(e, families):
    """Is the entry kept out of CLAUDE.md (its family's one-line summary points to it)? Guards, constraints and
    entries marked `always` stay in full: essential knowledge never depends on retrieval."""
    return (bool(e.get("part_of")) and e.get("part_of") in families and not e.get("always")
            and not e.get("no_edit") and e.get("kind") != "constraint" and e.get("kind") != "family")


def lifetime(e):
    """How long an entry holds: until a condition (expires by itself), until its evidence changes (then reviewed),
    or until revised (the default: true until someone decides otherwise)."""
    if e.get("until"):
        return "conditional"
    if any(link.get("rel") == "evidence" for link in e.get("links") or []):
        return "review on change"
    return "until revised"
