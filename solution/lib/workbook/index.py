"""Relevance: one deterministic scorer for finding knowledge, used everywhere an Entry has to be found.

- Discovery: a prompt is matched against entries that are *not* already in context (family members, scoped rules);
  when something matches well, the UserPromptSubmit hook names it in a line or two. Nothing matches: nothing injected.
- Acquisition and reconciliation: `wb remember` uses the same scorer to list entries a new one may duplicate,
  refine, belong with or contradict; Claude decides which relation holds.
- `wb find`: the same ranking, on request.

Each entry is indexed by its words, weighted by where they come from: the terms Claude gave it when recording
(keywords, concepts, aliases: strongest), its family's name and terms, path segments, its text, its reason.
Rare words count more than common ones (inverse document frequency over the store). The index is rebuilt from
`.workbook/entries.json` on every call: there is no second copy to go stale. No model, no service, no embeddings.
"""
import math
import re

from .core import words

# Words that say what to do, not what it is about: they never make two things related.
GENERIC = words("add added adds make change update fix write create remove new old file files function functions "
                "code project please now also just one two first last get set put run show tell need want like "
                "always never every each all any other same thing things way work done keep")

WEIGHTS = {"terms": 3.0, "paths": 2.0, "family": 1.5, "text": 2.0, "why": 1.0}


def _path_words(paths):
    return words(" ".join(re.sub(r"[*{}\[\]/._-]+", " ", p) for p in paths or []))


def fields(e, families=None):
    """{field: set of words} for an entry."""
    fam = (families or {}).get(e.get("part_of") or "")
    out = {"terms": words(" ".join(e.get("terms") or [])),
           "paths": _path_words(e.get("paths")),
           "family": words(" ".join([fam.get("text", ""), *fam.get("terms", [])])) if fam else set(),
           "text": words(e.get("text", "")),
           "why": words(e.get("why", ""))}
    return out


class Index:
    def __init__(self, entries):
        self.entries = [e for e in entries if e.get("status", "active") == "active"]
        self.families = {e["id"]: e for e in self.entries if e.get("kind") == "family"}
        self.fields = {e["id"]: fields(e, self.families) for e in self.entries}
        self.explicit_terms = {e["id"]: words(" ".join(e.get("terms") or [])) for e in self.entries}
        self.term_df = {}
        self.claim_df = {}
        self.n_claims = 0
        for e in self.entries:
            if e.get("kind") == "family":
                continue
            self.n_claims += 1
            for w in self.explicit_terms[e["id"]]:
                self.term_df[w] = self.term_df.get(w, 0) + 1
            for w in set().union(*self.fields[e["id"]].values()):
                self.claim_df[w] = self.claim_df.get(w, 0) + 1
        for e in self.entries:  # a family is found by what its members are about, too
            if e.get("part_of") in self.families:
                f, m = self.fields[e["part_of"]], self.fields[e["id"]]
                f["terms"] |= m["terms"]
                f["why"] |= m["text"]
        df = {}
        for f in self.fields.values():
            for w in set().union(*f.values()):
                df[w] = df.get(w, 0) + 1
        n = max(len(self.entries), 1)
        self.idf = {w: math.log(1 + n / c) for w, c in df.items()}

    def score(self, e, query_words):
        """(score, matched words, strong words): strong ones come from the entry's terms or paths."""
        f = self.fields[e["id"]]
        total, matched, strong = 0.0, set(), set()
        for w in query_words:
            weight = max([WEIGHTS[k] for k, ws in f.items() if w in ws] or [0])
            if weight:
                total += weight * self.idf.get(w, 1.0)
                matched.add(w)
                if w in f["terms"] or w in f["paths"]:
                    strong.add(w)
        return total, matched, strong

    def _single_term_ok(self, eid, w):
        """Allow a single matched word only when it is an explicit `--terms` keyword on this entry,
        at least 4 chars long, and specific across the store (prevents broad-tag noise)."""
        if len(w) < 4 or w not in self.explicit_terms.get(eid, set()):
            return False
        tdf = self.term_df.get(w, 0)
        if not tdf:
            return False
        n = max(self.n_claims, 1)
        cdf = self.claim_df.get(w, tdf)
        if n <= 3:
            return tdf == 1 and cdf <= 1
        return tdf <= max(1, n // 8) and math.log(1 + n / max(cdf, 1)) >= 1.5

    def rank(self, query, candidates=None, limit=5, single_terms=True):
        """Entries meaningfully related to the query, best first: [(score, entry, matched words)].
        Meaningful = two distinct words in common (at least one term/path), three words, or (when
        `single_terms=True`) one high-specificity explicit `--terms` keyword."""
        q = words(query) - GENERIC
        out = []
        for e in self.entries if candidates is None else candidates:
            s, matched, strong = self.score(e, q)
            hit = (strong and len(matched) >= 2) or len(strong) >= 2 or len(matched) >= 3
            if not hit and single_terms and len(matched) == 1:
                hit = self._single_term_ok(e["id"], next(iter(matched)))
            if hit:
                s *= 0.8 if e.get("kind") == "family" else 1  # the specific entry before the subject that holds it
                out.append((round(s, 2), e, sorted(matched)))
        out.sort(key=lambda x: -x[0])
        return out[:limit]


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
