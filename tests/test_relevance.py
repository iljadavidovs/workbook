"""Ported from the Astra C4.3 relevance patch (05+06); tests for its entry aliases, family pages and
revision-aware re-surfacing were left out with those features. Ranking is advisory. These tests use no provider, repository corpus or persistent index."""
import json
from unittest import TestCase

from test_audit import Hooked, FAKE_KEY, files_text
from workbook.core import Workbook
from workbook.index import Index
from workbook.vocabulary import tokens


def note(eid, text, **kwargs):
    return dict(id=eid, text=text, kind="rule", status="active", when="2020-03-01") | kwargs


def ids(entries, query, mode="find", **kwargs):
    return [e["id"] for _, e, _ in Index(entries, **kwargs).rank(query, mode=mode)]


class Relevance(TestCase):
    def test_variants(self):
        for phrase in ("parse_http_response", "parseHTTPResponse", "parse-http-response", "parse.http.response"):
            self.assertEqual(list(tokens(phrase)), ["parse", "http", "response"])
        self.assertEqual(list(tokens("MySQL PostgreSQL SQLite Node.js C# C++ .NET")),
                         ["mysql", "postgresql", "sqlite", "node.js", "c#", "c++", ".net"])
        self.assertEqual(ids([note("a", "Retain order42")], "order43"), [])

    def test_short_name_boundaries(self):
        for mixed in ("XPath", "OpenX", "WebP"):
            self.assertEqual(list(tokens(mixed)), [mixed.lower()])
        self.assertEqual(ids([note("a", "Install OpenX toolkit")], "open"), [])
        self.assertEqual(ids([note("a", "Use WebP output")], "webp"), ["a"])

    def test_single_compound_requires_all_components(self):
        es = [note("a", "Check atlas-runner queue")]
        for query in ("atlas-runner-enterprise", "atlas_runner_cloud", "atlas.runner.mobile"):
            self.assertEqual(ids(es, query), [])
            self.assertEqual(ids(es, query, "discover"), [])
        self.assertEqual(ids(es, "atlas_runner"), ["a"])

    def test_local_alias_and_no_vocabulary(self):
        es = [note("a", "PostgreSQL vacuum", aliases=["tidepool"])]
        self.assertEqual(ids(es, "tidepool"), ["a"])
        self.assertEqual(ids(es, "Postgres vacuum", aliases={}), [])
        self.assertEqual(ids(es, "PostgreSQL vacuum", aliases={}), ["a"])

    def test_literal_before_indirect_and_phrase_before_bag(self):
        es = [note("a", "Kubernetes rollback"), note("b", "k8s rollback")]
        self.assertEqual(ids(es, "k8s rollback"), ["b", "a"])
        es = [note("a", "rollback uses a safe window"), note("b", "window for safe rollback")]
        self.assertEqual(ids(es, "safe rollback")[0], "b")
        self.assertEqual(ids([note("b", "Discuss SQL"), note("sql-protocol", "notes")], "sql-protocol")[0],
                         "sql-protocol")

    def test_non_equivalence(self):
        for one, other in (("PostgreSQL", "MySQL"), ("SQL", "SQLite"), ("Docker", "Kubernetes"),
                           ("HTTP", "HTTPS"), ("C++", "C#"), ("JS", "Java"), ("GitHub", "GitLab"),
                           ("Redis", "PostgreSQL"), ("TypeScript", "JavaScript")):
            es = [note("a", one + " deployment recovery process")]
            for mode in ("discover", "find"):
                self.assertEqual(ids(es, other + " deployment recovery process", mode), [], other)

    def test_scope_and_history(self):
        es = [note("a", "CSV schema", paths=["src/**"]), note("b", "CSV schema", paths=["test/**"]),
              note("c", "CSV schema", status="expired")]
        self.assertEqual(ids(es, "CSV schema test/a.py"), ["b"])
        self.assertEqual(ids(es, "CSV schema src/a.py", "discover"), ["a"])

    def test_timestamp_is_a_tiebreaker(self):
        es = [note("b", "CSV header", when="2023-01-01"), note("a", "CSV header")]
        self.assertEqual(ids(es, "CSV header")[0], "b")
        es[1]["history"] = [{"when": "2024-01-01", "reviewed": True}]
        self.assertEqual(ids(es, "CSV header")[0], "a")
        es[0]["kind"] = "constraint"
        self.assertEqual(ids(es, "CSV header")[0], "b")

    def test_family_does_not_invent_sibling_claims(self):
        es = [note("pets", "Veterinary care", kind="family"),
              note("cats", "Choose wet food", terms=["cat"], part_of="pets"),
              note("dogs", "Avoid wheat", terms=["dog"], part_of="pets")]
        self.assertEqual(ids(es, "cat wheat"), [])
        self.assertEqual(ids(es, "wet food"), ["cats"])
        self.assertEqual(ids(es, "Veterinary care"), ["pets"])


class Integration(Hooked):
    def test_mature_condition_excluded_even_before_check(self):
        self.wb("remember", "Kubernetes readiness uses a delay", "--until-gone", "legacy/a.py", "--new")
        (self.root / "legacy/a.py").unlink()
        self.assertNotIn("delay", self.wb("find", "k8s readiness")[1])
        self.assertEqual(len(Workbook(self.root).active()), 1)  # discovery has no write authority

    def test_alias_paraphrase_prompts_reconciliation(self):
        self.wb("remember", "Gate cluster restarts.", "--terms", "Kubernetes,readiness", "--new")
        code, out = self.wb("remember", "K8s readiness should be bypassed for demos.")
        self.assertEqual(code, 3)
        self.assertEqual(len(Workbook(self.root).active()), 1)

    def test_only_applicable_scope_and_explicit_explanation(self):
        self.wb("remember", "CSV export uses tab", "--paths", "legacy", "--new")
        self.wb("remember", "CSV export uses pipe", "--paths", "scripts", "--new")
        out = self.wb("find", "CSV export", "--explain", "--path", "legacy/a.py")[1]
        self.assertIn("scope", out)
        self.assertIn("uses tab", out)
        self.assertNotIn("uses pipe", out)


class RehearsalRegressions(TestCase):
    """Found in the Harbor rehearsal: a hold on src/legacy waited for review because of a ticket rule in src/tickets."""

    def test_container_folders_do_not_make_entries_related(self):
        from workbook.index import Index
        tickets = {"id": "t", "kind": "rule", "paths": ["src/tickets/**"], "why": "scanner reads a fixed field",
                   "text": "Printed ticket numbers have four digits; digital tickets and the legacy export keep ordinary numbers."}
        idx = Index([tickets])
        self.assertEqual(idx.rank("Do not edit src/legacy/ while legacy-hold.txt exists.", mode="related"), [])
        self.assertTrue(idx.rank("Printed tickets in src/tickets use five digits", mode="related"))
