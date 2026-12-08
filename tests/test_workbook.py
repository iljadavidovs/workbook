"""Unit tests for the plugin's deterministic core. Run: python3 -m unittest discover -s tests"""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "solution" / "lib"))

from workbook import cli, hooks, lifecycle, render  # noqa: E402
from workbook.core import Workbook, path_matches, similarity  # noqa: E402
from workbook.scrub import scrub  # noqa: E402

FAKE_KEY = "sk-" + "ant-" + "api03-" + "x" * 40


def sh(cwd, *cmd):
    subprocess.run(cmd, cwd=cwd, check=True, capture_output=True)


class Project(unittest.TestCase):
    """A throwaway git project with a CLAUDE.md, the working directory for each test."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        sh(self.root, "git", "init", "-q", "-b", "main")
        sh(self.root, "git", "config", "user.name", "Ada")
        sh(self.root, "git", "config", "user.email", "ada@example.invalid")
        (self.root / "CLAUDE.md").write_text("# demo\n\n- Format code with black (line length 100).\n"
                                             "- Build with `./scripts/build.sh`.\n\n<work-log>\n- keep me\n</work-log>\n")
        (self.root / "scripts").mkdir()
        (self.root / "scripts/build.sh").write_text("echo hi\n")
        (self.root / "legacy").mkdir()
        (self.root / "legacy/a.py").write_text("x = 1\n")
        (self.root / ".env").write_text("SERVICE_PASSWORD=hunter2hunter2\n")
        sh(self.root, "git", "add", "-A")
        sh(self.root, "git", "commit", "-qm", "init")
        os.environ.pop("WORKBOOK_TRACE", None)  # a harness trace must not collect the tests' own hook calls
        self.old_cwd = os.getcwd()
        os.chdir(self.root)
        os.environ.pop("CLAUDE_PROJECT_DIR", None)

    def tearDown(self):
        os.chdir(self.old_cwd)
        self.tmp.cleanup()

    def wb(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            try:
                code = cli.main(list(argv))
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue()


class ScrubTest(Project):
    def test_known_shapes_and_env_values(self):
        clean, n = scrub(f"token {FAKE_KEY} and pw hunter2hunter2 and API_KEY=abcdef123", self.root)
        self.assertNotIn(FAKE_KEY, clean)
        self.assertNotIn("hunter2hunter2", clean)
        self.assertNotIn("abcdef123", clean)
        self.assertEqual(n, 3)

    def test_plain_env_settings_are_not_secrets(self):
        (self.root / ".env").write_text("APP_ENV=production\nAPI_TOKEN=abcdefgh12\n")
        self.assertEqual(scrub("we run in production", self.root)[1], 0)
        self.assertEqual(scrub("token abcdefgh12", self.root)[1], 1)

    def test_plain_text_untouched(self):
        text = "Run tests with TINYSHOP_ENV=test; commit 3f2a9c1d0e8b7a6f5e4d3c2b1a09f8e7d6c5b4a3"
        self.assertEqual(scrub(text, self.root), (text, 0))


class MatchTest(unittest.TestCase):
    def test_globs(self):
        self.assertTrue(path_matches("legacy/report.py", ["legacy/**"]))
        self.assertTrue(path_matches("legacy/report.py", ["legacy"]))
        self.assertTrue(path_matches("src/a/b.ts", ["src/**/*.ts"]))
        self.assertFalse(path_matches("src/legacy.py", ["legacy/**"]))
        self.assertFalse(path_matches("", ["**"]))

    def test_similarity_sees_contradictions(self):
        self.assertGreater(similarity("Format code with ruff format, line length 88",
                                      "Format code with black (line length 100)."), 0.3)
        self.assertLess(similarity("Money is integer cents", "Build with ./scripts/build.sh"), 0.1)


class RememberTest(Project):
    def test_records_with_provenance_and_renders_block(self):
        code, out = self.wb("remember", "Money is integer cents, never floats.", "--why", "provider rejects fractions",
                            "--kind", "decision")
        self.assertEqual(code, 0, out)
        e = Workbook(self.root).active()[0]
        self.assertEqual(e["who"], "Ada")
        self.assertTrue(e["when"])
        md = (self.root / "CLAUDE.md").read_text()
        self.assertIn("Money is integer cents", md)
        self.assertIn("provider rejects fractions", md)
        self.assertIn("<work-log>\n- keep me\n</work-log>", md)  # protected block untouched

    def test_refuses_secrets(self):
        code, _ = self.wb("remember", f"the deploy token is {FAKE_KEY}")
        self.assertIn("secret", str(code))
        self.assertEqual(Workbook(self.root).entries, [])

    def test_overlap_requires_decision_then_replaces_line(self):
        code, out = self.wb("remember", "Format code with ruff format, line length 88.")
        self.assertEqual(code, 3)
        self.assertIn("CLAUDE.md:3", out)
        code, out = self.wb("remember", "Format code with ruff format, line length 88.", "--replaces", "CLAUDE.md:3")
        self.assertEqual(code, 0, out)
        md = (self.root / "CLAUDE.md").read_text()
        self.assertNotIn("black", md)
        self.assertEqual(md.count("ruff format"), 1)

    def test_two_line_replacements_in_one_file(self):
        p = self.root / "CLAUDE.md"
        p.write_text("# demo\n\n- Format with black.\n- Lint with flake8.\n- Keep me.\n")
        from workbook.render import line_digest
        refs = [f"CLAUDE.md:{n}#{line_digest(t)}" for n, t in ((3, "- Format with black."), (4, "- Lint with flake8."))]
        code, out = self.wb("remember", "Format and lint with ruff.", "--replaces", refs[0], "--replaces", refs[1])
        self.assertEqual(code, 0, out)
        md = p.read_text()
        self.assertNotIn("black", md)
        self.assertNotIn("flake8", md)
        self.assertIn("Keep me", md)

    def test_bad_ref_changes_nothing(self):
        before = (self.root / "CLAUDE.md").read_text()
        code, _ = self.wb("remember", "Use ruff.", "--replaces", "CLAUDE.md:3", "--replaces", "CLAUDE.md:99")
        self.assertNotEqual(code, 0)
        self.assertEqual((self.root / "CLAUDE.md").read_text(), before)
        self.assertEqual(Workbook(self.root).entries, [])

    def test_journal_scrubs_escaped_secret(self):
        (self.root / ".env").write_text('DB_PASSWORD=pa"ss\\word99\n')
        Workbook(self.root).journal("cue", prompt='remember pa"ss\\word99')
        self.assertNotIn("word99", (self.root / ".workbook/local/journal.jsonl").read_text())

    def test_duplicates_in_imported_files_are_found(self):
        (self.root / "WORKBOOK.md").write_text("# Workbook\n\n- Python standard library only: no third-party packages.\n")
        with open(self.root / "CLAUDE.md", "a") as fh:
            fh.write("\nStart here: @WORKBOOK.md\n")
        code, out = self.wb("remember", "Use the Python standard library only; no third-party packages.", "--why", "x")
        self.assertEqual(code, 3)
        self.assertIn("WORKBOOK.md:3", out)

    def test_long_line_that_already_says_it_is_found(self):
        (self.root / "WORKBOOK.md").write_text("| D11 | Enforcement ladder: first scoped write, one briefing; then "
                                               "notes; 3 violations then block. | Blocks are earned. | done |\n")
        with open(self.root / "CLAUDE.md", "a") as fh:
            fh.write("\nStart here: @WORKBOOK.md\n")
        code, out = self.wb("remember", "A scoped rule starts blocking after 3 violations (not 2).", "--why", "x")
        self.assertEqual(code, 3)
        self.assertIn("WORKBOOK.md:1", out)

    def test_path_rule_goes_to_scoped_rule_file(self):
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")
        rules = list((self.root / ".claude/rules").glob("workbook-*.md"))
        self.assertEqual(len(rules), 1)
        self.assertIn('paths:\n  - "legacy/**"', rules[0].read_text())
        self.assertNotIn("ASCII", (self.root / "CLAUDE.md").read_text())

    def test_scoped_rules_are_indexed_in_claude_md(self):
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")
        text = (self.root / "CLAUDE.md").read_text()
        self.assertIn("`legacy/**` (1)", text)
        self.assertNotIn("ASCII", text)  # the content loads with the files, not everywhere

    def test_new_claude_md_has_no_leading_blank_lines(self):
        (self.root / "CLAUDE.md").unlink()
        self.wb("remember", "All money amounts are integer cents.", "--why", "provider")
        self.wb("remember", "Commit messages use the imperative mood.", "--why", "style", "--new")
        self.assertTrue((self.root / "CLAUDE.md").read_text().startswith("<!-- workbook:begin -->"))

    def test_forget_removes_projection(self):
        self.wb("remember", "Commit messages use the imperative mood.")
        eid = Workbook(self.root).active()[0]["id"]
        self.wb("forget", eid, "--why", "test")
        self.assertNotIn("workbook:begin", (self.root / "CLAUDE.md").read_text())


class LifecycleTest(Project):
    def test_until_merged_expires_after_merge(self):
        sh(self.root, "git", "checkout", "-qb", "redesign")
        (self.root / "legacy/a.py").write_text("x = 2\n")
        sh(self.root, "git", "commit", "-qam", "redesign")
        sh(self.root, "git", "checkout", "-q", "main")
        self.wb("remember", "Don't edit legacy/ until the redesign is merged.", "--paths", "legacy",
                "--no-edit", "--enforce", "block", "--until-merged", "redesign")
        wb = Workbook(self.root)
        self.assertEqual(lifecycle.expire(wb), [])
        sh(self.root, "git", "merge", "-q", "--no-edit", "redesign")
        ended = lifecycle.expire(Workbook(self.root))
        self.assertEqual(len(ended), 1)
        self.assertIn("merged", ended[0][1])

    def test_until_merged_follows_remote_branch(self):
        remote = self.root.parent / (self.root.name + "-remote")
        sh(self.root.parent, "git", "clone", "-q", "--bare", str(self.root), str(remote))
        sh(self.root, "git", "remote", "add", "origin", str(remote))
        sh(self.root, "git", "checkout", "-qb", "release")
        (self.root / "legacy/a.py").write_text("x = 3\n")
        sh(self.root, "git", "commit", "-qam", "backport")
        sh(self.root, "git", "push", "-q", "origin", "release")
        sh(self.root, "git", "checkout", "-q", "main")
        sh(self.root, "git", "branch", "-qD", "release")
        sh(self.root, "git", "fetch", "-q", "origin")
        self.wb("remember", "Freeze legacy/ until release is merged.", "--paths", "legacy", "--until-merged", "release")
        e = Workbook(self.root).active()[0]
        self.assertTrue(e["until"]["tip"])
        self.assertEqual(lifecycle.expire(Workbook(self.root)), [])
        sh(self.root, "git", "merge", "-q", "--no-edit", "origin/release")
        self.assertIn("origin/release", lifecycle.expire(Workbook(self.root))[0][1])

    def test_branch_created_later_from_main_does_not_expire_at_once(self):
        self.wb("remember", "Freeze legacy/ until hotfix is merged.", "--paths", "legacy", "--until-merged", "hotfix")
        sh(self.root, "git", "branch", "hotfix")  # created from main: an ancestor, but nothing merged yet
        self.assertEqual(lifecycle.expire(Workbook(self.root)), [])
        self.assertTrue(Workbook(self.root).active()[0]["until"]["tip"])
        sh(self.root, "git", "checkout", "-q", "hotfix")
        (self.root / "legacy/a.py").write_text("x = 4\n")
        sh(self.root, "git", "commit", "-qm", "fix", "legacy/a.py")
        self.assertEqual(lifecycle.expire(Workbook(self.root)), [])  # checked out, not merged
        sh(self.root, "git", "checkout", "-q", "main")
        self.assertEqual(lifecycle.expire(Workbook(self.root)), [])
        sh(self.root, "git", "merge", "-q", "--no-edit", "hotfix")
        self.assertEqual(len(lifecycle.expire(Workbook(self.root))), 1)

    def test_paths_that_never_existed_are_not_stale(self):
        with open(self.root / "CLAUDE.md", "a") as fh:
            fh.write("\n- The store is created at `.workbook/entries.json` on first use.\n")
        self.assertNotIn(".workbook/entries.json", lifecycle.session_report(Workbook(self.root)))

    def test_unused_scoped_rule_is_offered_once(self):
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")
        self.wb("remember", "scripts/ stay POSIX sh.", "--paths", "scripts", "--new")
        wb = Workbook(self.root)
        for n in range(lifecycle.UNUSED_AFTER):
            wb.journal("session", session=f"s{n}")
            if n == 3:
                wb.journal("applied", session="s3", id=wb.active()[1]["id"])
        report = lifecycle.session_report(Workbook(self.root))
        self.assertIn(wb.active()[0]["id"], report)
        self.assertNotIn(wb.active()[1]["id"], report)  # it applied to a change: in use
        self.assertNotIn("has not applied", lifecycle.session_report(Workbook(self.root)))  # offered once

    def test_stale_reference_with_rename(self):
        sh(self.root, "git", "mv", "scripts/build.sh", "scripts/package.sh")
        sh(self.root, "git", "commit", "-qm", "rename build script")
        report = lifecycle.session_report(Workbook(self.root))
        self.assertIn("./scripts/build.sh", report)
        self.assertIn("scripts/package.sh", report)


    def test_scoped_rule_follows_renamed_folder(self):
        self.wb("remember", "legacy/ code must stay ASCII-only.", "--paths", "legacy", "--why", "legacy/ output is printed")
        sh(self.root, "git", "mv", "legacy", "receipts")
        sh(self.root, "git", "commit", "-qm", "rename legacy to receipts")
        report = lifecycle.session_report(Workbook(self.root))
        self.assertIn("followed its code", report)
        e = Workbook(self.root).active()[0]
        self.assertEqual(e["paths"], ["receipts/**"])
        self.assertEqual(e["text"], "receipts/ code must stay ASCII-only.")
        self.assertEqual(e["why"], "receipts/ output is printed")
        self.assertEqual(e["history"][0]["moved"]["from"], ["legacy/**"])
        render.render(Workbook(self.root))
        rule = (self.root / f".claude/rules/workbook-{e['id']}.md").read_text()
        self.assertIn('"receipts/**"', rule)
        self.assertNotIn("names `legacy", report)

    def test_single_file_rule_follows_rename(self):
        self.wb("remember", "legacy/a.py must stay ASCII-only.", "--paths", "legacy/a.py")
        sh(self.root, "git", "mv", "legacy/a.py", "legacy/b.py")
        sh(self.root, "git", "commit", "-qm", "rename a to b")
        report = lifecycle.session_report(Workbook(self.root))
        e = Workbook(self.root).active()[0]
        self.assertEqual((e["paths"], e["text"]), (["legacy/b.py"], "legacy/b.py must stay ASCII-only."))
        self.assertNotIn("names `legacy/a.py`", report)

    def test_no_retarget_to_a_dead_path(self):
        self.wb("remember", "legacy/ code must stay ASCII-only.", "--paths", "legacy")
        sh(self.root, "git", "mv", "legacy", "old")
        sh(self.root, "git", "commit", "-qm", "rename")
        sh(self.root, "git", "rm", "-rq", "old")
        sh(self.root, "git", "commit", "-qm", "drop")
        lifecycle.session_report(Workbook(self.root))
        self.assertEqual(Workbook(self.root).active()[0]["paths"], ["legacy/**"])

    def test_scoped_rule_without_move_is_reported_not_changed(self):
        self.wb("remember", "legacy/ code must stay ASCII-only.", "--paths", "legacy")
        sh(self.root, "git", "rm", "-rq", "legacy")
        sh(self.root, "git", "commit", "-qm", "drop legacy")
        report = lifecycle.session_report(Workbook(self.root))
        self.assertIn("matches no file any more", report)
        self.assertEqual(Workbook(self.root).active()[0]["paths"], ["legacy/**"])

    def test_entry_naming_a_deleted_file_is_reported(self):
        self.wb("remember", "Mirror every VAT change into legacy/a.py too.", "--why", "old server")
        self.wb("remember", "Put new reports in reports/monthly/.", "--why", "plan", "--new")
        sh(self.root, "git", "rm", "-q", "legacy/a.py")
        sh(self.root, "git", "commit", "-qm", "retire legacy")
        report = lifecycle.session_report(Workbook(self.root))
        self.assertIn("names `legacy/a.py`", report)
        self.assertNotIn("reports/monthly", report)  # never existed: a plan, not a stale reference

    def test_until_gone_expires(self):
        self.wb("remember", "Mirror VAT changes into the old report.", "--why", "x", "--until-gone", "legacy/a.py")
        sh(self.root, "git", "rm", "-q", "legacy/a.py")
        report = lifecycle.session_report(Workbook(self.root))
        self.assertIn("Expired", report)
        render.render(Workbook(self.root))
        self.assertNotIn("Mirror VAT", (self.root / "CLAUDE.md").read_text())


class HookTest(Project):
    def run_hook(self, handler, payload):
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.root)
        try:
            return getattr(hooks, handler)(payload, Workbook(self.root))
        finally:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)

    def test_prompt_cue_and_one_off(self):
        self.assertIsNotNone(self.run_hook("prompt_submit", {"prompt": "We decided: cents only.", "session_id": "s"}))
        self.assertIsNone(self.run_hook("prompt_submit", {"prompt": "For this answer only, use bullets.",
                                                          "session_id": "s"}))
        self.assertIsNone(self.run_hook("prompt_submit", {"prompt": "What does cart.py do?", "session_id": "s"}))

    def test_prompt_journal_is_scrubbed(self):
        self.run_hook("prompt_submit", {"prompt": f"Remember: the token is {FAKE_KEY}", "session_id": "s"})
        journal = (self.root / ".workbook/local/journal.jsonl").read_text()
        self.assertNotIn(FAKE_KEY, journal)
        self.assertIn("local/", (self.root / ".workbook/.gitignore").read_text())

    def test_block_guard_denies_edit_and_bash_write(self):
        self.wb("remember", "Never hand-edit legacy/.", "--paths", "legacy", "--no-edit", "--enforce", "block")
        out = self.run_hook("pre_tool", {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / "legacy/a.py")}})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        out = self.run_hook("pre_tool", {"tool_name": "Bash", "tool_input": {"command": "sed -i s/1/2/ legacy/a.py"}})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIsNone(self.run_hook("pre_tool", {"tool_name": "Bash", "tool_input": {"command": "cat legacy/a.py 2>&1"}}))

    def test_allow_is_a_one_time_exception_and_the_rule_stays(self):
        self.wb("remember", "Never hand-edit legacy/.", "--paths", "legacy", "--no-edit", "--enforce", "block")
        eid = Workbook(self.root).active()[0]["id"]
        code, _ = self.wb("allow", eid)
        self.assertNotEqual(code, 0)  # an exception needs the user's words
        command = f'wb allow --why "just this once" "{eid}" 2>&1'
        self.run_hook("pre_tool", {"tool_name": "Bash", "session_id": "C", "tool_input": {"command": command}})
        code, printed = self.wb("allow", eid, "--why", "gen.py is broken today, just this once")
        self.assertEqual(code, 0)
        # the grant binds to the session whose command printed it (PostToolUse sees both)
        self.run_hook("post_tool", {"tool_name": "Bash", "session_id": "C", "tool_input": {"command": command},
                                    "tool_response": {"stdout": printed, "stderr": ""}})
        edit = {"tool_name": "Edit", "session_id": "C", "tool_input": {"file_path": str(self.root / "legacy/a.py")}}
        self.assertIsNone(self.run_hook("pre_tool", edit))
        other = dict(edit, session_id="D")  # the next session does not inherit the exception
        self.assertEqual(self.run_hook("pre_tool", other)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(Workbook(self.root).active()[0].get("violations", 0), 0)
        self.assertIn("Never hand-edit legacy/", (self.root / f".claude/rules/workbook-{eid}.md").read_text())
        journal = (self.root / ".workbook/local/journal.jsonl").read_text()
        journal = journal.replace('"minutes": 10', '"minutes": 0')
        (self.root / ".workbook/local/journal.jsonl").write_text(journal)
        out = self.run_hook("pre_tool", edit)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")  # exception over: blocked again

    def test_allow_refuses_rules_without_paths(self):
        self.wb("remember", "All money amounts are integer cents.", "--why", "provider")
        code, _ = self.wb("allow", Workbook(self.root).active()[0]["id"], "--why", "once")
        self.assertNotEqual(code, 0)

    def test_guard_follows_cd(self):
        self.wb("remember", "Never hand-edit legacy/.", "--paths", "legacy", "--no-edit", "--enforce", "block")
        out = self.run_hook("pre_tool", {"tool_name": "Bash", "cwd": str(self.root),
                                         "tool_input": {"command": "cd legacy && sed -i s/1/2/ a.py"}})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_tag_question_still_cues(self):
        self.assertIsNotNone(self.run_hook("prompt_submit", {"prompt": "Never edit generated/ by hand, ok?",
                                                             "session_id": "s"}))

    def test_ladder_escalates_after_repeated_violations(self):
        self.wb("remember", "Never hand-edit legacy/.", "--paths", "legacy", "--no-edit")
        edit = {"tool_name": "Write", "tool_input": {"file_path": "legacy/a.py"}, "session_id": "s"}
        decisions = []
        for n in range(4):
            edit["tool_use_id"] = f"t{n}"
            out = self.run_hook("pre_tool", edit)["hookSpecificOutput"]
            decisions.append(out.get("permissionDecision"))
            if not out.get("permissionDecision"):
                self.run_hook("post_tool", edit)  # the edit ran: now it counts
        # briefed once, then broken twice (allowed, noted), then blocked
        self.assertEqual(decisions, ["deny", None, None, "deny"])
        self.assertEqual(Workbook(self.root).active()[0]["enforce"], "block")

    def test_briefing_once_per_session_for_scoped_rules(self):
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")
        edit = {"tool_name": "Edit", "tool_input": {"file_path": "legacy/a.py"}, "session_id": "s"}
        first = self.run_hook("pre_tool", edit)["hookSpecificOutput"]
        self.assertNotIn("permissionDecision", first)  # a rule about how to write: a note, not a stop
        self.assertIn("ASCII", first["additionalContext"])
        self.assertIsNone(self.run_hook("pre_tool", edit))
        self.assertIsNone(self.run_hook("pre_tool", dict(edit, session_id="t"))["hookSpecificOutput"].get("permissionDecision"))
        self.assertIsNone(self.run_hook("pre_tool", {"tool_name": "Edit", "session_id": "s",
                                                     "tool_input": {"file_path": "src/x.py"}}))

    def test_questions_do_not_cue(self):
        self.assertIsNone(self.run_hook("prompt_submit", {"prompt": "How do we store money? Who decided that?",
                                                          "session_id": "s"}))

    def test_stop_reviews_once_then_lets_go(self):
        self.run_hook("prompt_submit", {"prompt": "From now on we use ruff.", "session_id": "s"})
        out = self.run_hook("stop", {"session_id": "s"})
        self.assertEqual(out["decision"], "block")
        self.assertIsNone(self.run_hook("stop", {"session_id": "s"}))

    def test_stop_quiet_after_recording(self):
        self.run_hook("prompt_submit", {"prompt": "From now on we use ruff.", "session_id": "s"})
        self.run_hook("prompt_submit", {"prompt": "From now on we use mypy.", "session_id": "other"})
        self.wb("remember", "Use ruff.", "--new")
        self.run_hook("post_tool", {"tool_name": "Bash", "session_id": "s",
                                    "tool_input": {"command": 'wb remember "Use ruff." --new'}})
        self.assertIsNone(self.run_hook("stop", {"session_id": "s"}))
        self.assertIsNotNone(self.run_hook("stop", {"session_id": "other"}))  # its own cue is still open

    def test_stop_quiet_after_wb_declined_a_duplicate(self):
        self.wb("remember", "Commit messages use the imperative mood.", "--why", "style")
        self.run_hook("prompt_submit", {"prompt": "From now on, commit messages use the imperative mood.",
                                        "session_id": "s"})
        code, _ = self.wb("remember", "Commit messages use the imperative mood.", "--why", "style")
        self.assertEqual(code, 3)
        failed = {"tool_name": "Bash", "session_id": "s", "error": "Exit code 3",
                  "tool_input": {"command": 'wb remember "Commit messages use the imperative mood." --why style'}}
        self.assertIsNone(self.run_hook("tool_failure", failed))  # declining is not a failure to learn from
        self.assertIsNone(self.run_hook("stop", {"session_id": "s"}))  # settled: nothing to re-ask

    def test_word_matching_handles_plurals_and_punctuation(self):
        from workbook.core import words
        self.assertEqual(words("settings"), words("setting"))
        self.assertIn("standard", words("Python 3.9+ (stdlib) only"))

    def test_failure_behind_a_read_prefix_is_caught(self):
        out = self.run_hook("post_tool", {"tool_name": "Bash", "session_id": "s",
                                          "tool_input": {"command": "ls && python3 -m pytest 2>&1 | tail -30"},
                                          "tool_response": {"stdout": "E   ModuleNotFoundError: No module named 'x'\n"
                                                                      "FAILED tests/test_a.py"}})
        self.assertIsNotNone(out)
        self.assertIsNone(self.run_hook("post_tool", {"tool_name": "Bash", "session_id": "s",
                                                      "tool_input": {"command": "cat log.txt | grep Error"},
                                                      "tool_response": {"stdout": "ValueError: old"}}))

    def test_hidden_pipe_failure_is_caught(self):
        out = self.run_hook("post_tool", {"tool_name": "Bash", "session_id": "s",
                                          "tool_input": {"command": "python3 -m unittest 2>&1 | tail -5"},
                                          "tool_response": {"stdout": "RuntimeError: boom\nFAILED (errors=1)"}})
        self.assertIn("lesson", out["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
