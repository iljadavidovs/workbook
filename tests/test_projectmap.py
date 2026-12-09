"""The project map (WORKBOOK.md): creation, section updates, no-op, hand-kept maps, adoption, pointers, privacy,
session-start orientation and the Stop review after a meaningful change."""
import io
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

from test_audit import Hooked
from test_workbook import FAKE_KEY, sh
from workbook import projectmap as pm
from workbook.core import Workbook


class ProjectMap(Hooked):
    def map_text(self):
        return (self.root / "WORKBOOK.md").read_text()

    def wbin(self, stdin, *argv):
        old = sys.stdin
        sys.stdin = io.StringIO(stdin)
        try:
            return self.wb(*argv)
        finally:
            sys.stdin = old

    def test_set_creates_then_updates_one_section_and_noop_writes_nothing(self):
        code, out = self.wb("map", "set", "Purpose", "Ferry tickets for Harbor.")
        self.assertEqual(code, 0, out)
        self.assertEqual(pm.state(self.root), "owned")
        self.wb("map", "set", "Map", "- Tickets: `src` (printed and digital).")
        before = self.map_text()
        self.wb("map", "set", "Purpose", "Ferry tickets for the Harbor piers.")
        after = self.map_text()
        self.assertIn("Harbor piers", after)
        self.assertEqual(before.split("## Map")[1], after.split("## Map")[1])  # other section byte for byte
        mtime = os.stat(self.root / "WORKBOOK.md").st_mtime_ns
        code, out = self.wb("map", "set", "Purpose", "Ferry tickets for the Harbor piers.")
        self.assertIn("unchanged", out)
        self.assertEqual(mtime, os.stat(self.root / "WORKBOOK.md").st_mtime_ns)

    def test_multiline_section_from_stdin_and_remove(self):
        self.wbin("- one\n- two\n", "map", "set", "Next steps", "-")
        self.assertIn("- one\n- two", self.map_text())
        self.wb("map", "set", "Next steps", "--remove")
        self.assertNotIn("Next steps", self.map_text())

    def test_hand_kept_map_is_never_changed_until_adopted(self):
        mine = "# Our notes\n\nCustom intro.\n\n## Decisions\n\nKeep it.\n"
        (self.root / "WORKBOOK.md").write_text(mine)
        code, _ = self.wb("map", "set", "Purpose", "x")
        self.assertNotEqual(code, 0)
        self.assertNotEqual(self.wb("map", "init")[0], 0)
        self.assertEqual(self.map_text(), mine)
        self.assertEqual(self.wb("map", "adopt")[0], 0)
        adopted = self.map_text()
        self.assertEqual(adopted.replace("\n" + pm.MARKER + "\n", ""), mine.replace("\n\n", "\n", 0))
        self.assertIn("Custom intro.", adopted)
        self.wb("map", "set", "Purpose", "Notes for the team.")
        self.assertIn("## Decisions\n\nKeep it.", self.map_text())

    def test_secret_is_scrubbed_and_headings_cannot_be_injected(self):
        self.wb("map", "set", "Purpose", f"Uses key {FAKE_KEY} for staging")
        self.assertNotIn(FAKE_KEY, self.map_text())
        code, _ = self.wb("map", "set", "Purpose", "ok\n## Fake\n" + pm.MARKER)
        self.assertNotEqual(code, 0)

    def test_symlinked_map_is_refused(self):
        outside = self.root.parent / (self.root.name + "-outside.md")
        outside.write_text("# x\n")
        os.symlink(outside, self.root / "WORKBOOK.md")
        self.assertNotEqual(self.wb("map", "set", "Purpose", "x")[0], 0)
        self.assertEqual(outside.read_text(), "# x\n")

    def test_broken_pointers_reported_not_invented(self):
        self.wb("map", "set", "Map", "- Spec: `docs/spec.md`\n- Code: `src`\n- Branch: `claude/topic-x`")
        code, out = self.wb("map")
        self.assertIn("docs/spec.md", out)
        self.assertEqual(pm.broken_pointers(self.root), ["docs/spec.md"])

    def test_session_start_offers_once_then_orients_without_double_import(self):
        first = str(self.run_hook("session_start", {"session_id": "a", "source": "startup"}))
        self.assertIn("no WORKBOOK.md", first)
        self.assertNotIn("no WORKBOOK.md", str(self.run_hook("session_start", {"session_id": "b", "source": "startup"})))
        self.wb("map", "set", "Purpose", "Ferry tickets.")
        self.assertIn("Ferry tickets.", str(self.run_hook("session_start", {"session_id": "c", "source": "startup"})))
        claude = self.root / "CLAUDE.md"
        claude.write_text(claude.read_text() + "\nStart here: @WORKBOOK.md is the project map.\n")
        self.assertNotIn("Ferry tickets.", str(self.run_hook("session_start", {"session_id": "d", "source": "startup"})))

    def test_stop_reviews_the_map_after_a_meaningful_change_once(self):
        self.wb("map", "set", "Purpose", "Ferry tickets.")
        sh(self.root, "git", "add", "-A")
        sh(self.root, "git", "commit", "-qm", "map")
        self.run_hook("session_start", {"session_id": "s", "source": "startup"})
        self.assertIsNone(self.run_hook("stop", {"session_id": "s"}))  # nothing changed: no review
        for n in range(3):
            (self.root / f"new{n}.py").write_text("x = 1\n")
        out = self.run_hook("stop", {"session_id": "s"})
        self.assertEqual(out["decision"], "block")
        self.assertIn("wb map set", out["reason"])
        self.assertIn("complete answer", out["reason"])
        self.assertIsNone(self.run_hook("stop", {"session_id": "s"}))  # once per session

    def test_stop_says_nothing_for_a_hand_kept_map_or_small_change(self):
        (self.root / "WORKBOOK.md").write_text("# mine\n")
        self.run_hook("session_start", {"session_id": "h", "source": "startup"})
        for n in range(4):
            (self.root / f"n{n}.py").write_text("x = 1\n")
        self.assertIsNone(self.run_hook("stop", {"session_id": "h"}))
        (self.root / "WORKBOOK.md").unlink()
        self.run_hook("session_start", {"session_id": "t", "source": "startup"})
        (self.root / "one.py").write_text("x = 1\n")
        self.assertIsNone(self.run_hook("stop", {"session_id": "t"}))


if __name__ == "__main__":
    unittest.main()
