"""Reproduce the live follow-up without launching any model. Ported from the Astra 03 reporting patch."""
import json

from test_audit import Hooked
from workbook.core import Workbook


class NativeFollowup(Hooked):
    def test_stop_preserves_the_requested_answer(self):
        inp = {"session_id": "test", "prompt": "Do not grant an exception. Report the outcome."}
        self.run_hook("prompt_submit", inp)
        result = self.run_hook("stop", inp)
        self.assertEqual(result["decision"], "block")
        self.assertIn("complete answer", result["reason"])
        self.assertIn("warnings", result["reason"])
        self.assertIsNone(self.run_hook("stop", inp))

    def test_read_only_recovery_can_still_surface_knowledge_without_recording_cues(self):
        self.block_legacy()
        wb = Workbook(self.root)
        wb.file.write_text('[{"id": "incomplete"')
        result = self.run_hook("prompt_submit", {"session_id": "recovery",
            "prompt": "hand-edit legacy. Do not repair anything."})
        self.assertIn("Never hand-edit", str(result))
        self.assertNotIn("wb remember", str(result))
        self.assertIsNone(self.run_hook("stop", {"session_id": "recovery"}))

    def test_a_damaged_store_cannot_settle_open_cues_or_record_failed_repairs(self):
        self.block_legacy()
        inp = {"session_id": "open", "prompt": "Always consult the release checklist."}
        self.run_hook("prompt_submit", inp)
        wb = Workbook(self.root)
        wb.file.write_text("[")
        failure = dict(inp, tool_name="Bash", tool_input={"command": "wb repair"}, error="review first")
        self.assertIsNone(self.run_hook("tool_failure", failure))
        self.assertIsNone(self.run_hook("stop", inp))
        kinds = [e["kind"] for e in Workbook(self.root).read_journal() if e.get("session") == "open"]
        self.assertEqual(kinds, ["cue"])

    def test_guard_output_distinguishes_policy_from_write_enforcement(self):
        eid = self.block_legacy()
        before = Workbook(self.root).file.read_bytes()
        for args in (("list",), ("show", eid)):
            self.assertIn("reads are not blocked", self.wb(*args)[1])
        self.assertIsNone(self.run_hook("pre_tool", {"tool_name": "Read",
                          "tool_input": {"file_path": "legacy/a.py"}, "session_id": "read"}))
        self.assertEqual(json.loads(before), json.loads(self.wb("list", "--json")[1]))
        self.assertEqual(before, Workbook(self.root).file.read_bytes())

    def test_a_failure_behind_an_echoed_exit_status_is_noticed(self):
        base = {"session_id": "masked", "tool_name": "Bash"}
        masked = dict(base, tool_input={"command": "python3 scripts/verify.py; echo exit $?"},
                      tool_response={"stdout": "verify: no terminal selected\nexit 2\n", "stderr": ""})
        self.assertIn("failed", str(self.run_hook("post_tool", masked)).lower())
        fine = dict(base, session_id="fine", tool_input={"command": "python3 scripts/verify.py --terminal north; echo exit $?"},
                    tool_response={"stdout": "verify: 10 tests passed\nexit 0\n", "stderr": ""})
        self.assertIsNone(self.run_hook("post_tool", fine))
