"""Milestone B: the relevance index, reconciliation candidates, families with progressive disclosure, prompt-time
discovery and validity-based review."""
import json
import unittest

from test_audit import Hooked

from workbook import lifecycle  # noqa: E402
from workbook.core import Workbook  # noqa: E402
from workbook.index import Index  # noqa: E402


class Knowledge(Hooked):
    def seed(self, items):
        (self.root / "seed.json").write_text(json.dumps(items))
        self.wb("seed", str(self.root / "seed.json"))

    def payments(self):
        self.assertEqual(self.wb("family", "payments", "Payment integration: money, rounding, provider limits",
                                 "--terms", "billing,checkout")[0], 0)
        self.wb("remember", "Store money as integer cents.", "--why", "float drift", "--terms", "money,amount,price",
                "--part-of", "payments", "--new")
        self.wb("remember", "Round VAT per invoice line, half-up, before summing.", "--why", "the tax office checks lines",
                "--terms", "vat,tax,rounding,invoice", "--part-of", "payments", "--new")
        self.wb("remember", "Never log card numbers.", "--kind", "constraint", "--terms", "pan,card,logging",
                "--part-of", "payments", "--new")
        return {e["text"][:10]: e["id"] for e in Workbook(self.root).active()}

    def test_family_folds_members_but_keeps_constraints(self):
        ids = self.payments()
        md = (self.root / "CLAUDE.md").read_text()
        self.assertNotIn("Round VAT per invoice line", md)  # folded: one line for the family instead
        self.assertIn("family `payments`", md)
        self.assertIn(ids["Round VAT "], md)  # the member is referenced by id
        self.assertIn("Never log card numbers", md)  # a constraint stays in full
        code, out = self.wb("show", "payments")
        self.assertIn("Round VAT per invoice line", out)
        self.assertIn("the tax office checks lines", out)

    def test_discovery_names_relevant_folded_entries_once(self):
        ids = self.payments()
        out = self.run_hook("prompt_submit", {"prompt": "Add a tax line to the invoice total.", "session_id": "s"})
        text = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn(ids["Round VAT "], text)
        self.assertNotIn("[workbook] This message", text)  # a task, not a rule: no record cue
        again = self.run_hook("prompt_submit", {"prompt": "Now the VAT rounding on invoice lines.", "session_id": "s"})
        self.assertIsNone(again)  # already named in this session
        self.assertIsNone(self.run_hook("prompt_submit", {"prompt": "Fix the typo in the README title.",
                                                          "session_id": "t"}))

    def test_distractor_and_unfolded_entries_inject_nothing(self):
        self.wb("remember", "Use ruff for linting.", "--terms", "lint,style", "--new")
        self.assertIsNone(self.run_hook("prompt_submit", {"prompt": "Please lint the style of cart.py with ruff.",
                                                          "session_id": "s"}))  # already in CLAUDE.md in full

    def test_scoped_rule_is_discovered_before_its_file_is_read(self):
        self.wb("remember", "Exports in legacy/ write CSV with semicolons.", "--paths", "legacy",
                "--terms", "csv,export,delimiter", "--new")
        out = self.run_hook("prompt_submit", {"prompt": "Write a CSV export for the legacy report.", "session_id": "s"})
        self.assertIn("semicolons", out["hookSpecificOutput"]["additionalContext"])

    def test_paraphrase_is_caught_through_terms(self):
        self.wb("remember", "We log with structlog.", "--terms", "logging,logger", "--new")
        code, out = self.wb("remember", "Use the standard logging module for the logger setup.")
        self.assertEqual(code, 3)
        self.assertIn("structlog", out)

    def test_update_enriches_without_changing_the_claim(self):
        self.wb("remember", "Use ruff.", "--new")
        eid = Workbook(self.root).active()[0]["id"]
        self.assertEqual(self.wb("update", eid, "--why", "one fast tool", "--terms", "lint,format")[0], 0)
        e = Workbook(self.root).get(eid)
        self.assertEqual((e["text"], e["why"], e["terms"]), ("Use ruff.", "one fast tool", ["format", "lint"]))
        self.assertTrue(e["history"])

    def test_evidence_change_offers_review_once_and_never_expires(self):
        (self.root / "requirements.txt").write_text("requests==2.31\n")
        self.wb("remember", "Pin urllib3 below 2 for the old proxy.", "--evidence", "requirements.txt", "--new")
        eid = Workbook(self.root).active()[0]["id"]
        self.assertNotIn(eid, lifecycle.session_report(Workbook(self.root)))
        (self.root / "requirements.txt").write_text("requests==2.32\n")
        self.assertIn("changed since it was recorded", lifecycle.session_report(Workbook(self.root)))
        self.assertNotIn(eid, lifecycle.session_report(Workbook(self.root)))  # offered once per change
        self.assertEqual(Workbook(self.root).active()[0]["id"], eid)  # still active: review, not expiry
        self.wb("update", eid, "--reviewed")
        (self.root / "requirements.txt").write_text("requests==2.33\n")
        self.assertIn(eid, lifecycle.session_report(Workbook(self.root)))

    def test_find_ranks_and_suggests_family(self):
        self.payments()
        code, out = self.wb("find", "vat", "rounding")
        self.assertTrue(out.startswith(next(e["id"] for e in Workbook(self.root).active() if "VAT" in e["text"])))
        code, out = self.wb("remember", "Refunds are issued in cents to the original card.", "--terms", "refund,money",
                            "--new")
        self.assertIn("family `payments`", out)

    def test_index_ignores_ended_entries(self):
        self.wb("remember", "Use ruff for linting.", "--terms", "lint", "--new")
        eid = Workbook(self.root).active()[0]["id"]
        self.wb("forget", eid, "--why", "x")
        self.assertEqual(Index(Workbook(self.root).entries).rank("lint ruff linting"), [])


if __name__ == "__main__":
    unittest.main()
