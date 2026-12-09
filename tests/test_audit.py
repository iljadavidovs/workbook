"""Regression tests for the findings of the independent C4 audit (Astra, Neon), each with a benign control.
Ids in the test names refer to the audit convergence (S1, S2, F-03, F-04, O1, O2, I1, F-14, D2, F-05..F-08, G2, G3,
L1, L2, C1, C2, F-16). Only generated secrets are used."""
import json
import os
import shlex
import subprocess
import sys
import unittest
from pathlib import Path

from test_workbook import FAKE_KEY, Project, sh

from workbook import hooks, lifecycle, render  # noqa: E402
from workbook.core import Workbook  # noqa: E402
from workbook.scrub import command_template, scrub  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ENV_SECRET = "hunter2hunter2"  # the fixture's .env SERVICE_PASSWORD


def files_text(root):
    """Everything the plugin keeps on disk: store, local state, journal, generated instructions."""
    out = []
    for base in (root / ".workbook", root / ".claude"):
        if base.exists():
            out += [p.read_text(errors="ignore") for p in base.rglob("*") if p.is_file()]
    out.append((root / "CLAUDE.md").read_text())
    return "\n".join(out)


class Hooked(Project):
    def run_hook(self, handler, payload):
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.root)
        try:
            return getattr(hooks, handler)(payload, Workbook(self.root))
        finally:
            os.environ.pop("CLAUDE_PROJECT_DIR", None)

    def block_legacy(self):
        self.wb("remember", "Never hand-edit legacy/.", "--paths", "legacy", "--no-edit", "--enforce", "block")
        return Workbook(self.root).active()[0]["id"]

    def decision(self, out):
        return (out or {}).get("hookSpecificOutput", {}).get("permissionDecision")


class SecretBoundary(Hooked):
    def test_S1_forget_reason_with_secret_is_refused(self):
        self.wb("remember", "Use ruff.", "--new")
        eid = Workbook(self.root).active()[0]["id"]
        code, _ = self.wb("forget", eid, "--why", f"rotated {FAKE_KEY}")
        self.assertNotEqual(code, 0)
        self.assertNotIn(FAKE_KEY, files_text(self.root))
        self.assertEqual(Workbook(self.root).active()[0]["id"], eid)  # benign control: still there
        code, _ = self.wb("forget", eid, "--why", "we moved to black")
        self.assertEqual(code, 0)

    def test_S1_replaced_line_with_env_value_is_not_kept_in_history(self):
        p = self.root / "CLAUDE.md"
        p.write_text(f"# demo\n\n- Log in to staging with password {ENV_SECRET} via the admin panel.\n")
        code, out = self.wb("remember", "Log in to staging via the admin panel with $SERVICE_PASSWORD.",
                            "--replaces", "CLAUDE.md:3")
        self.assertEqual(code, 0, out)
        self.assertNotIn(ENV_SECRET, files_text(self.root))
        self.assertIn("[secret]", json.dumps(Workbook(self.root).entries))

    def test_S1_derived_metadata_is_scrubbed(self):
        sh(self.root, "git", "config", "user.name", f"bot {ENV_SECRET}")
        self.wb("remember", "Use ruff.", "--new")
        self.assertNotIn(ENV_SECRET, files_text(self.root))

    def test_S2_prompt_canary_across_the_clip_is_not_kept(self):
        prompt = "From now on remember this. " + "x" * 285 + " " + FAKE_KEY + " ok"
        self.run_hook("prompt_submit", {"prompt": prompt, "session_id": "s"})
        text = files_text(self.root)
        self.assertNotIn(FAKE_KEY[:20], text)
        self.assertNotIn("From now on", text)  # raw prompt prose is never persisted to journal
        self.assertIn('"kind": "cue"', text)  # benign control: the cue event itself was journaled

    def test_S2_failure_keeps_a_template_not_the_command(self):
        cmd = f"curl -u admin:{ENV_SECRET} https://api.example.invalid/v1 --token {FAKE_KEY} -d '{{\"q\": 1}}'"
        self.run_hook("tool_failure", {"tool_name": "Bash", "session_id": "s", "tool_input": {"command": cmd},
                                       "error": "x" * 400 + FAKE_KEY + "\nError: unauthorized"})
        text = files_text(self.root)
        self.assertNotIn(ENV_SECRET, text)
        self.assertNotIn(FAKE_KEY[:12], text)
        self.assertIn("curl", text)
        self.assertIn("auth_error", text)

    def test_S2_a_value_the_command_marks_secret_is_removed_from_the_error_too(self):
        token, password = "plainlookingvalue123", "hunter2xyz"  # not secret-shaped on their own
        self.run_hook("tool_failure", {"tool_name": "Bash", "session_id": "s",
                                       "tool_input": {"command": f"deploy --token {token} -u admin:{password}"},
                                       "error": f"Error: token {token} rejected for {password}"})
        text = files_text(self.root)
        self.assertNotIn(token, text)
        self.assertNotIn(password, text)
        self.assertIn("deploy --token <secret> -u <secret>", text)
        self.assertEqual(scrub(f"--password {password} and later {password}")[0].count(password), 0)

    def test_S2_trace_is_scrubbed_with_the_project_secrets(self):
        trace = self.root.parent / (self.root.name + "-trace.jsonl")
        os.environ["WORKBOOK_TRACE"] = str(trace)
        try:
            self.run_hook("tool_failure", {"tool_name": "Bash", "session_id": "s",
                                           "tool_input": {"command": f"login --pass={ENV_SECRET} now"}, "error": "no"})
        finally:
            os.environ.pop("WORKBOOK_TRACE", None)
        self.assertNotIn(ENV_SECRET, trace.read_text())
        trace.unlink()

    def test_F03_coverage(self):
        (self.root / "services/api").mkdir(parents=True)
        (self.root / "services/api/.env").write_text("export DB_PASSWORD='s3cr3tNested!' # dev only\n"
                                                     "STRIPE=sk_live_" + "a1B2c3D4e5F6g7H8i9J0" + "\n")
        samples = ["db pass is s3cr3tNested!", "key sk_live_a1B2c3D4e5F6g7H8i9J0",
                   "AIza" + "B" * 35, "Authorization: Basic dXNlcjpwYXNzd29yZA==", "run tool --password Pa55wordValue",
                   "curl -u bob:pa55word https://x.invalid", "glpat-" + "a" * 20,
                   "token: " + "Zx9" + "Qw7" * 10]
        for text in samples:
            self.assertGreater(scrub(text, self.root)[1], 0, text)

    def test_F04_benign_values_are_kept(self):
        benign = ["packages/WebApp2/src/components/UserProfileCard3/UserProfileCard3.tsx",
                  "TOKEN_TTL=3600", "ACCESS_TOKEN_TTL=900000", "PASSWORD_HASH_ROUNDS=12", "token_expiry: 86400",
                  "release-2026.12.08-RC4-buildAgentLinux64x", "AbstractSingletonProxyFactoryBean2024",
                  "export API_KEY=$STAGING_API_KEY", "git commit --author 'Ada Lovelace <ada@x.invalid>'",
                  "the staging token is in $STAGING_TOKEN", "docker login --password-stdin registry.example.invalid"]
        for text in benign:
            self.assertEqual(scrub(text, self.root)[1], 0, text)
        code, out = self.wb("remember", "Components in packages/WebApp2/src/components/UserProfileCard3 use hooks only.",
                            "--paths", "packages/WebApp2/src/components/UserProfileCard3/**", "--new")
        self.assertEqual(code, 0, out)

    def test_command_template(self):
        tpl = command_template(f"API_KEY={FAKE_KEY} TINYSHOP_ENV=test pytest -k 'slow and db' tests/test_cart.py", self.root)
        self.assertNotIn(FAKE_KEY, tpl)
        self.assertIn("TINYSHOP_ENV=test pytest -k <text> tests/test_cart.py", tpl)


class Ownership(Hooked):
    def test_O1_human_rule_file_with_the_prefix_survives(self):
        rules = self.root / ".claude/rules"
        rules.mkdir(parents=True)
        (rules / "workbook-staff.md").write_text("# Staff rota\n- Ada on Mondays.\n")
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")
        eid = Workbook(self.root).active()[0]["id"]
        self.wb("forget", eid, "--why", "done")
        self.run_hook("session_start", {"session_id": "s"})
        self.assertTrue((rules / "workbook-staff.md").exists())
        self.assertFalse((rules / f"workbook-{eid}.md").exists())  # benign control: our own file is cleaned up

    def test_O1_an_id_from_a_committed_store_never_becomes_a_path(self):
        (self.root / ".workbook").mkdir(exist_ok=True)
        (self.root / ".workbook/entries.json").write_text(json.dumps([
            {"id": "x/../../../escaped", "kind": "rule", "text": "T", "why": "", "who": "a", "status": "active",
             "when": "2026-12-08T00:00:00Z", "paths": ["src/**"], "enforce": "inform"},
            {"id": "plain-rule", "kind": "rule", "text": "U", "why": "", "who": "a", "status": "active",
             "when": "2026-12-08T00:00:00Z", "paths": ["src/**"], "enforce": "inform"}]))
        self.run_hook("session_start", {"session_id": "s"})
        self.assertFalse(list(self.root.parent.rglob("escaped*")))
        self.assertTrue((self.root / ".claude/rules/workbook-plain-rule.md").exists())  # benign control
        seed = self.root.parent / (self.root.name + "-seed.json")
        seed.write_text(json.dumps([{"kind": "family", "text": "F", "id": "../evil"}]))
        code, _ = self.wb("seed", str(seed))
        seed.unlink()
        self.assertNotEqual(code, 0)

    def test_O1_edited_generated_file_is_left_alone(self):
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")
        eid = Workbook(self.root).active()[0]["id"]
        f = self.root / f".claude/rules/workbook-{eid}.md"
        f.write_text(f.read_text() + "\n- Also: my own note.\n")
        self.wb("forget", eid, "--why", "done")
        self.assertIn("my own note", f.read_text())

    def test_O1_linked_rules_folder_outside_is_untouched(self):
        outside = self.root.parent / (self.root.name + "-outside")
        outside.mkdir()
        (outside / "workbook-x.md").write_text("<!-- Kept by the workbook plugin; change with `wb`. -->\nmine\n")
        (self.root / ".claude").mkdir()
        os.symlink(outside, self.root / ".claude/rules")
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")
        self.run_hook("session_start", {"session_id": "s"})
        self.assertEqual(sorted(p.name for p in outside.iterdir()), ["workbook-x.md"])
        (outside / "workbook-x.md").unlink()
        outside.rmdir()

    def test_C4_generated_files_are_still_recognised_and_upgraded(self):
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")
        eid = Workbook(self.root).active()[0]["id"]
        f = self.root / f".claude/rules/workbook-{eid}.md"
        f.write_text("---\npaths:\n  - \"legacy/**\"\n---\n<!-- Kept by the workbook plugin; change with `wb`. -->\nold\n")
        render.render(Workbook(self.root))
        self.assertIn("sha:", f.read_text())  # a C4 file of a known entry is ours: rewritten in the new form
        self.wb("forget", eid, "--why", "done")
        self.assertFalse(f.exists())

    def test_O2_replace_outside_project_is_refused(self):
        outside = self.root.parent / (self.root.name + "-guide.md")
        outside.write_text("# guide\n- Format code with black.\n")
        code, _ = self.wb("remember", "Format code with ruff.", "--replaces", f"../{outside.name}:2")
        self.assertNotEqual(code, 0)
        self.assertIn("black", outside.read_text())
        outside.unlink()

    def test_O2_listed_line_is_found_after_lines_move(self):
        code, out = self.wb("remember", "Format code with ruff format, line length 88.")
        ref = next(w for w in out.split() if w.startswith("CLAUDE.md:3#"))
        p = self.root / "CLAUDE.md"
        p.write_text(p.read_text().replace("# demo\n", "# demo\n\n- Inserted line about deploys.\n"))
        code, out = self.wb("remember", "Format code with ruff format, line length 88.", "--replaces", ref)
        self.assertEqual(code, 0, out)
        md = p.read_text()
        self.assertNotIn("black", md)
        self.assertIn("Inserted line about deploys", md)

    def test_D2_backslash_fence_and_yaml(self):
        p = self.root / "CLAUDE.md"
        p.write_text(p.read_text() + "\nExample of the block:\n```\n<!-- workbook:begin -->\nexample\n<!-- workbook:end -->\n```\n")
        self.assertEqual(self.wb("remember", r"Windows paths look like C:\Users\name\1 in docs.", "--new")[0], 0)
        self.assertEqual(self.wb("remember", "TS files use strict mode.", "--paths", "web/**/*.{ts,tsx}", "--new")[0], 0)
        md = p.read_text()
        self.assertIn("```\n<!-- workbook:begin -->\nexample\n<!-- workbook:end -->\n```", md)
        self.assertIn(r"C:\Users\name\1", md)
        eid = [e for e in Workbook(self.root).active() if e.get("paths")][0]["id"]
        rule = (self.root / f".claude/rules/workbook-{eid}.md").read_text()
        self.assertIn('  - "web/**/*.{ts,tsx}"', rule)
        self.assertEqual(self.wb("remember", "Use ruff.", "--new")[0], 0)  # renders again without error

    def test_D2_ended_entry_history_is_not_rewritten(self):
        self.wb("remember", "Use ruff.", "--new")
        eid = Workbook(self.root).active()[0]["id"]
        self.wb("forget", eid, "--why", "first")
        code, _ = self.wb("forget", eid, "--why", "second")
        self.assertNotEqual(code, 0)
        self.assertEqual(Workbook(self.root).get(eid)["ended_why"], "first")


class State(Hooked):
    def test_I1_concurrent_records_all_survive(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / "solution" / "lib"))
        procs = [subprocess.Popen([sys.executable, "-c", "from workbook.cli import main; import sys; "
                                   f"sys.exit(main(['remember', 'Concurrent rule number {n} about topic{n}x.', '--new']))"],
                                  cwd=self.root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                 for n in range(12)]
        codes = [p.wait() for p in procs]
        self.assertEqual(codes, [0] * 12)
        entries = json.loads((self.root / ".workbook/entries.json").read_text())
        self.assertEqual(len(entries), 12)

    def test_F14_damaged_store_keeps_guards_and_files(self):
        eid = self.block_legacy()
        rule_file = self.root / f".claude/rules/workbook-{eid}.md"
        before = (rule_file.read_text(), (self.root / "CLAUDE.md").read_text())
        (self.root / ".workbook/entries.json").write_text("{ not json")
        edit = {"tool_name": "Edit", "session_id": "s", "tool_input": {"file_path": str(self.root / "legacy/a.py")}}
        self.assertEqual(self.decision(self.run_hook("pre_tool", edit)), "deny")
        report = self.run_hook("session_start", {"session_id": "s"})["hookSpecificOutput"]["additionalContext"]
        self.assertIn("unreadable", report)
        self.assertEqual((rule_file.read_text(), (self.root / "CLAUDE.md").read_text()), before)
        code, _ = self.wb("remember", "Use ruff.", "--new")
        self.assertNotEqual(code, 0)
        self.assertEqual((self.root / ".workbook/entries.json").read_text(), "{ not json")
        code, out = self.wb("repair")
        self.assertEqual(code, 0, out)
        self.assertEqual(Workbook(self.root).active()[0]["id"], eid)

    def test_F14_damaged_store_without_local_copy_uses_git(self):
        eid = self.block_legacy()
        sh(self.root, "git", "add", "-A")
        sh(self.root, "git", "commit", "-qm", "rules")
        (self.root / ".workbook/local/last-good.json").unlink()
        (self.root / ".workbook/entries.json").write_text("[{\"broken\": true}]")
        wb = Workbook(self.root)
        self.assertTrue(wb.damaged)
        self.assertEqual(wb.active()[0]["id"], eid)

    def test_invalid_journal_rows_are_skipped(self):
        self.block_legacy()
        with open(self.root / ".workbook/local/journal.jsonl", "a") as fh:
            fh.write("[1, 2]\n{bad\n\"text\"\n")
        out = self.run_hook("pre_tool", {"tool_name": "Edit", "session_id": "s",
                                         "tool_input": {"file_path": str(self.root / "legacy/a.py")}})
        self.assertEqual(self.decision(out), "deny")


class Guards(Hooked):
    def bash(self, command, session="s"):
        return self.decision(self.run_hook("pre_tool", {"tool_name": "Bash", "session_id": session,
                                                        "cwd": str(self.root), "tool_input": {"command": command}}))

    def test_F05_extensionless_files_and_braces(self):
        (self.root / "Makefile").write_text("all:\n")
        self.wb("remember", "Never edit the Makefile by hand.", "--paths", "Makefile", "--no-edit", "--enforce", "block")
        self.assertEqual(Workbook(self.root).active()[0]["paths"], ["Makefile"])
        self.assertEqual(self.bash("echo x >> Makefile"), "deny")
        self.assertIsNone(self.bash("echo x >> Makefile.local"))

    def test_F06_reading_protected_files_into_a_report_is_allowed(self):
        self.block_legacy()
        self.assertIsNone(self.bash("cat legacy/a.py > report.txt"))
        self.assertIsNone(self.bash("cp legacy/a.py /tmp/copy.py"))
        self.assertIsNone(self.bash("grep -r x legacy | tee out.txt"))
        self.assertIsNone(self.bash("python3 tools/export.py legacy/a.py --out exports/a.csv"))

    def test_F07_write_forms(self):
        self.block_legacy()
        (self.root / "link").symlink_to(self.root / "legacy")
        for command in ['echo hi > "legacy/a.py"', "cp other.py legacy/", "mv legacy/a.py new.py",
                        "rm -rf legacy", "black .", "ruff format legacy", "echo x | tee -a legacy/a.py",
                        "sed -i -e s/1/2/ legacy/a.py", "perl -pi -e 's/1/2/' legacy/a.py", "echo x > link/a.py",
                        "cd legacy && touch b.py", "git checkout -- legacy/a.py", "echo x >legacy/./../legacy/a.py"]:
            self.assertEqual(self.bash(command), "deny", command)

    def test_G2_counted_once_and_only_when_run(self):
        self.wb("remember", "Never hand-edit legacy/.", "--paths", "legacy", "--no-edit")
        edit = {"tool_name": "Edit", "session_id": "s", "tool_use_id": "a",
                "tool_input": {"file_path": str(self.root / "legacy/a.py")}}
        self.run_hook("pre_tool", edit)  # briefing: stopped
        self.run_hook("pre_tool", edit)  # allowed with a note, then cancelled: never ran
        self.assertEqual(Workbook(self.root).active()[0].get("violations", 0), 0)
        bash = {"tool_name": "Bash", "session_id": "s", "tool_use_id": "b",
                "tool_input": {"command": "cp x legacy/a.py && cp y legacy/a.py"}}
        self.run_hook("post_tool", bash)
        self.run_hook("post_tool", bash)  # the same call seen twice
        self.assertEqual(Workbook(self.root).active()[0].get("violations", 0), 1)

    def test_G3_grant_belongs_to_the_session_that_printed_it(self):
        eid = self.block_legacy()
        command = f'wb allow {eid} --why "the user asked"'
        _, printed = self.wb("allow", eid, "--why", "the user asked")
        # session B merely mentions the command; session A ran it and got the grant
        self.run_hook("pre_tool", {"tool_name": "Bash", "session_id": "B", "tool_input": {"command": f"echo '{command}'"}})
        self.run_hook("post_tool", {"tool_name": "Bash", "session_id": "B", "tool_input": {"command": f"echo '{command}'"},
                                    "tool_response": {"stdout": printed}})
        self.run_hook("post_tool", {"tool_name": "Bash", "session_id": "A", "tool_input": {"command": command},
                                    "tool_response": {"stdout": printed}})
        edit = {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / "legacy/a.py")}}
        self.assertIsNone(self.decision(self.run_hook("pre_tool", dict(edit, session_id="A"))))
        self.assertEqual(self.decision(self.run_hook("pre_tool", dict(edit, session_id="B"))), "deny")
        self.assertEqual(self.decision(self.run_hook("pre_tool", dict(edit, session_id=""))), "deny")

    def test_G3_terminal_grant_and_long_grants(self):
        eid = self.block_legacy()
        self.assertNotEqual(self.wb("allow", eid, "--why", "x", "--minutes", "600")[0], 0)
        self.assertEqual(self.wb("allow", eid, "--why", "from a terminal")[0], 0)
        edit = {"tool_name": "Edit", "session_id": "A", "tool_input": {"file_path": str(self.root / "legacy/a.py")}}
        self.assertEqual(self.decision(self.run_hook("pre_tool", edit)), "deny")


class Lifecycle(Hooked):
    def feature(self, name="feat"):
        sh(self.root, "git", "checkout", "-q", "-b", name)
        (self.root / "legacy/a.py").write_text("x = 2\n")
        sh(self.root, "git", "commit", "-qm", "work", "legacy/a.py")
        sh(self.root, "git", "checkout", "-q", "main")

    def test_L1_checkout_does_not_expire_but_squash_merge_does(self):
        self.feature()
        self.wb("remember", "Freeze legacy/ until feat is merged.", "--paths", "legacy", "--until-merged", "feat")
        sh(self.root, "git", "checkout", "-q", "feat")
        self.assertEqual(lifecycle.expire(Workbook(self.root)), [])
        sh(self.root, "git", "checkout", "-q", "main")
        sh(self.root, "git", "stash", "-u", "-q")
        sh(self.root, "git", "merge", "-q", "--squash", "feat")
        sh(self.root, "git", "commit", "-qm", "squashed feat")
        sh(self.root, "git", "stash", "pop", "-q")
        ended = lifecycle.expire(Workbook(self.root))
        self.assertEqual(len(ended), 1)
        self.assertIn("squash-merged", ended[0][1])

    def test_L1_dates_are_validated(self):
        self.assertNotEqual(self.wb("remember", "Freeze deploys.", "--until-date", "2026-13-45")[0], 0)
        self.assertNotEqual(self.wb("remember", "Freeze deploys.", "--until-date", "2020-01-01")[0], 0)
        self.assertEqual(self.wb("remember", "Freeze deploys.", "--until-date", "2999-01-01")[0], 0)

    def test_L2_rename_before_the_rule_is_not_followed(self):
        sh(self.root, "git", "mv", "legacy", "old")
        sh(self.root, "git", "commit", "-qm", "rename legacy to old")
        import time
        time.sleep(1.1)
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")  # a new rule for a folder not there
        lifecycle.session_report(Workbook(self.root))
        self.assertEqual(Workbook(self.root).active()[0]["paths"], ["legacy"])

    def test_L2_chained_and_non_ascii_renames(self):
        self.wb("remember", "legacy/ stays ASCII-only.", "--paths", "legacy")
        sh(self.root, "git", "mv", "legacy", "älter")
        sh(self.root, "git", "commit", "-qm", "rename 1")
        sh(self.root, "git", "mv", "älter", "archive")
        sh(self.root, "git", "commit", "-qm", "rename 2")
        lifecycle.session_report(Workbook(self.root))
        self.assertEqual(Workbook(self.root).active()[0]["paths"], ["archive/**"])

    def test_report_stays_short_with_many_absent_scopes(self):
        items = [{"text": f"Area {n} rule.", "paths": [f"area{n}/**"]} for n in range(45)]
        (self.root / "seed.json").write_text(json.dumps(items))
        self.wb("seed", str(self.root / "seed.json"))
        report = lifecycle.session_report(Workbook(self.root))
        self.assertLess(len(report), 2500)
        self.assertIn("40 more", report)
        index = [ln for ln in (self.root / "CLAUDE.md").read_text().splitlines() if "load when you work there" in ln][0]
        self.assertLess(len(index), 400)


class Capture(Hooked):
    def test_C1_one_off_covers_only_its_sentence(self):
        self.assertIsNotNone(self.run_hook("prompt_submit", {
            "prompt": "Just this once, skip the slow tests. From now on we use ruff for linting.", "session_id": "s"}))
        self.assertIsNone(self.run_hook("prompt_submit", {"prompt": "Just this once, skip the slow tests.",
                                                          "session_id": "s"}))

    def test_C2_mention_does_not_settle_and_partial_failure_counts(self):
        self.run_hook("prompt_submit", {"prompt": "From now on we use ruff.", "session_id": "s"})
        self.run_hook("post_tool", {"tool_name": "Bash", "session_id": "s",
                                    "tool_input": {"command": "grep -n 'wb remember' README.md"}})
        self.assertIsNotNone(self.run_hook("stop", {"session_id": "s"}))
        out = self.run_hook("post_tool", {"tool_name": "Bash", "session_id": "t",
                                          "tool_input": {"command": "pytest -q | tail -3"},
                                          "tool_response": {"stdout": "FAILED tests/test_x.py::t\n3 passed, 1 failed"}})
        self.assertIsNotNone(out)

    def test_C2_failure_dedup_by_template(self):
        fail = {"tool_name": "Bash", "session_id": "s", "error": "Error: boom"}
        self.assertIsNotNone(self.run_hook("tool_failure", dict(fail, tool_input={"command": "npm run build"})))
        self.assertIsNone(self.run_hook("tool_failure", dict(fail, tool_input={"command": "npm run build"})))
        self.assertIsNotNone(self.run_hook("tool_failure", dict(fail, tool_input={"command": "npm run test"})))

    def test_F16_wb_put_on_path_for_the_session(self):
        env_file = self.root.parent / (self.root.name + "-env.sh")
        os.environ["CLAUDE_ENV_FILE"] = str(env_file)
        try:
            self.run_hook("session_start", {"session_id": "s"})
            self.run_hook("session_start", {"session_id": "s", "source": "resume"})
        finally:
            os.environ.pop("CLAUDE_ENV_FILE", None)
        text = env_file.read_text()
        self.assertEqual(text.count("export PATH="), 1)
        found = subprocess.run(["bash", "-c", f". {shlex.quote(str(env_file))}; command -v wb"],
                               capture_output=True, text=True).stdout.strip()
        self.assertTrue(found.endswith("/bin/wb") and Path(found).exists(), found)
        env_file.unlink()


class ReviewFixes(Hooked):
    """Findings of the C4.1 code review."""

    def test_prose_is_not_a_secret_but_numeric_pins_are(self):
        for text in ["Keep the re-auth flow simple.", "Only non-secret values go in config.yaml.",
                     "API token: rotate monthly.", "authentication: mandatory everywhere"]:
            self.assertEqual(scrub(text, self.root)[1], 0, text)
        (self.root / ".env").write_text("SERVICE_PIN=84736251\nTOKEN_TTL=3600\n")
        self.assertEqual(scrub("pin 84736251, ttl 3600", self.root)[0], "pin [secret], ttl 3600")
        self.assertGreater(scrub("DB_PASSWORD=20251208", self.root)[1], 0)

    def test_hashless_ref_must_be_a_listed_line(self):
        p = self.root / "CLAUDE.md"
        p.write_text(p.read_text().replace("# demo\n", "# demo\n\n- Use the deploy script for releases.\n"))
        code, _ = self.wb("remember", "Use ruff format for code.", "--replaces", "CLAUDE.md:3")
        self.assertNotEqual(code, 0)
        self.assertIn("deploy script", p.read_text())

    def test_failed_multi_file_replacement_restores_lines(self):
        from workbook.render import line_digest
        rules = self.root / ".claude/rules"
        rules.mkdir(parents=True)
        (rules / "style.md").write_text("# style\n- Lint with flake8.\n")
        before = (self.root / "CLAUDE.md").read_text()
        good = f"CLAUDE.md:3#{line_digest('- Format code with black (line length 100).')}"
        stale = ".claude/rules/style.md:2#0000"
        code, _ = self.wb("remember", "Format and lint with ruff.", "--replaces", good, "--replaces", stale)
        self.assertNotEqual(code, 0)
        self.assertEqual((self.root / "CLAUDE.md").read_text(), before)
        self.assertEqual(Workbook(self.root).entries, [])

    def test_orphan_begin_marker_stops_rendering(self):
        p = self.root / "CLAUDE.md"
        p.write_text(p.read_text() + "\n<!-- workbook:begin -->\n- my notes below a broken block\n")
        self.wb("remember", "Use ruff.", "--new")
        self.wb("remember", "Use mypy.", "--new")
        self.assertIn("my notes below a broken block", p.read_text())
        self.assertIn("without its end marker", lifecycle.session_report(Workbook(self.root)))

    def test_fast_forwarded_branch_without_own_work_does_not_expire(self):
        self.wb("remember", "Freeze legacy/ until feat is merged.", "--paths", "legacy", "--until-merged", "feat")
        sh(self.root, "git", "branch", "feat")
        lifecycle.expire(Workbook(self.root))  # first sighting: snapshot, nothing of its own
        (self.root / "scripts/build.sh").write_text("echo new\n")
        sh(self.root, "git", "commit", "-qm", "main moves on", "scripts/build.sh")
        sh(self.root, "git", "branch", "-f", "feat", "main")  # fast-forwarded, never had its own commits
        self.assertEqual(lifecycle.expire(Workbook(self.root)), [])
        self.assertIn("cannot tell", lifecycle.session_report(Workbook(self.root)))

    def test_wb_check_does_not_use_up_review_offers(self):
        (self.root / "requirements.txt").write_text("a==1\n")
        self.wb("remember", "Pin a below 2.", "--evidence", "requirements.txt", "--new")
        (self.root / "requirements.txt").write_text("a==2\n")
        self.assertIn("changed since", self.wb("check")[1])
        self.assertIn("changed since", lifecycle.session_report(Workbook(self.root)))

    def test_guard_holds_when_expiry_check_fails(self):
        self.wb("remember", "Never hand-edit legacy/.", "--paths", "legacy", "--no-edit", "--enforce", "block",
                "--until-date", "2999-01-01")
        original = lifecycle.expire
        lifecycle.expire = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
        try:
            out = self.run_hook("pre_tool", {"tool_name": "Edit", "session_id": "s",
                                             "tool_input": {"file_path": str(self.root / "legacy/a.py")}})
        finally:
            lifecycle.expire = original
        self.assertEqual(self.decision(out), "deny")


if __name__ == "__main__":
    unittest.main()
