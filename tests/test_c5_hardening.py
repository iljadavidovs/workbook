"""Final hardening, ported from the Astra C4.2 candidate onto the integrated build: a vanished store is recovered
from its copy instead of starting empty, repair keeps no archive of unreadable bytes, and an exception lapses
when its rule is revised in place."""
import json

from test_audit import Hooked, files_text
from test_workbook import FAKE_KEY, sh

from workbook.core import Workbook  # noqa: E402


class MissingStore(Hooked):
    def test_vanished_store_is_recovered_from_the_local_copy_and_repair_restores_it(self):
        eid = self.block_legacy()
        (self.root / ".workbook/entries.json").unlink()
        wb = Workbook(self.root)
        self.assertTrue(wb.damaged)
        self.assertEqual(wb.recovered_from, "the last good copy on this machine")
        edit = {"tool_name": "Edit", "session_id": "s", "tool_input": {"file_path": str(self.root / "legacy/a.py")}}
        self.assertEqual(self.decision(self.run_hook("pre_tool", edit)), "deny")  # the guard still holds
        code, _ = self.wb("remember", "Use ruff.", "--new")
        self.assertNotEqual(code, 0)  # nothing is written over the copy
        code, out = self.wb("repair")
        self.assertEqual(code, 0, out)
        self.assertEqual(Workbook(self.root).active()[0]["id"], eid)
        self.assertFalse(Workbook(self.root).damaged)

    def test_vanished_store_is_recovered_from_git_when_no_local_copy(self):
        eid = self.block_legacy()
        sh(self.root, "git", "add", "-A")
        sh(self.root, "git", "commit", "-qm", "rules")
        (self.root / ".workbook/entries.json").unlink()
        (self.root / ".workbook/local/last-good.json").unlink()
        wb = Workbook(self.root)
        self.assertTrue(wb.damaged)
        self.assertEqual(wb.active()[0]["id"], eid)

    def test_new_project_is_not_damaged(self):
        wb = Workbook(self.root)
        self.assertFalse(wb.damaged)
        self.assertEqual(wb.entries, [])

    def test_unreadable_copy_and_missing_store_start_empty(self):
        self.block_legacy()
        (self.root / ".workbook/entries.json").unlink()
        (self.root / ".workbook/local/last-good.json").write_text("{ not json")
        wb = Workbook(self.root)
        self.assertFalse(wb.damaged)
        self.assertEqual(wb.entries, [])


class RepairKeepsNoArchive(Hooked):
    def test_repair_replaces_unreadable_bytes_without_an_archive(self):
        self.wb("remember", "Use ruff.", "--new")
        (self.root / ".workbook/entries.json").write_text(f"{{corrupted {FAKE_KEY}")
        code, out = self.wb("repair")
        self.assertEqual(code, 0, out)
        self.assertEqual(list((self.root / ".workbook/local").glob("entries.damaged-*")), [])
        self.assertNotIn(FAKE_KEY, files_text(self.root))
        self.assertEqual(len(Workbook(self.root).active()), 1)

    def test_repair_without_any_good_copy_changes_nothing(self):
        (self.root / ".workbook").mkdir(exist_ok=True)
        (self.root / ".workbook/entries.json").write_text("{ not json")
        code, _ = self.wb("repair")
        self.assertNotEqual(code, 0)
        self.assertEqual((self.root / ".workbook/entries.json").read_text(), "{ not json")


class ExceptionFollowsRevision(Hooked):
    def grant(self, eid, session="A"):
        command = f'wb allow {eid} --why "the user asked"'
        _, printed = self.wb("allow", eid, "--why", "the user asked")
        self.run_hook("post_tool", {"tool_name": "Bash", "session_id": session, "tool_input": {"command": command},
                                    "tool_response": {"stdout": printed}})

    def test_exception_lapses_when_the_rule_is_revised_in_place(self):
        eid = self.block_legacy()
        self.grant(eid)
        edit = {"tool_name": "Edit", "session_id": "A", "tool_input": {"file_path": str(self.root / "legacy/a.py")}}
        self.assertIsNone(self.decision(self.run_hook("pre_tool", edit)))  # control: the exception works
        store = self.root / ".workbook/entries.json"
        data = json.loads(store.read_text())
        data[0]["paths"] = ["legacy", "vendor"]  # same id, wider rule
        store.write_text(json.dumps(data))
        self.assertEqual(self.decision(self.run_hook("pre_tool", edit)), "deny")

    def test_grant_journal_records_the_revision(self):
        eid = self.block_legacy()
        self.grant(eid)
        wb = Workbook(self.root)
        granted = [ev for ev in wb.read_journal() if ev.get("kind") == "granted"]
        self.assertEqual(granted[-1].get("rev"), wb.revision(wb.get(eid)))
