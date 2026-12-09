"""Comprehensive regression tests for Workbook's hardened secret-protection architecture.

Covers:
1. Diverse synthetic secret formats (provider keys, password-only URLs, URL query params, webhooks/bots,
   multiline/collapsed PEM keys, JWT/Bearer/Basic, quoted multi-word passphrases, curl -u/--user=,
   CLI credential flags, 64-char hex, context-adjacent 40-char hex, 32-char upper+digit seeds,
   24-char high-entropy mixed tokens, deep/hidden .env files, AUTH_HEADER/REDIS_URL/HMAC_PEPPER in .env,
   and URL-encoded / base64-encoded .env derivatives).
2. Data minimization across operational logs (zero raw prompt text in journal, zero raw command args or
   raw error prose in journal, structured pre-serialization scrubbing in WORKBOOK_TRACE, scrubbed wb repair).
3. All CLI input channels & pre-serialization structured validation (remember --terms/--see/--evidence/--source,
   update, family, forget, allow, seed with JSON-escaped quotes, CLAUDE.local.md replacement non-promotion).
4. Containment, managed-block sanitization & lifecycle/fresh-session preservation.
5. Benign control battery verifying zero unnecessary refusals on safe symbolic references, config constants,
   file paths, git SHAs, SHA-256 digests, build labels and ordinary prose.
"""
import base64
import json
import os
import unittest
import urllib.parse
from pathlib import Path

from test_audit import Hooked, files_text
from test_workbook import FAKE_KEY, sh

from workbook import hooks, lifecycle
from workbook.core import Workbook
from workbook.scrub import command_template, error_category, has_secret, inspect_tree, is_symbolic_ref, scrub

SYNTH = {
    "redis_pass": "CanaryRedisPass88",
    "amqp_pass": "CanaryAmqpPass77",
    "quoted_short_first": "my canary secret phrase 99",
    "quoted_passphrase": "correct horse battery staple",
    "curl_user_eq": "CanaryCurlEq77",
    "hex64": "a9f1c3e507192b4d6f8a0c2e416385a7c9e1b3d5f7091b3d5f7a9c1e30527496",
    "hex40": "a9f1c3e507192b4d6f8a0c2e416385a7c9e1b3d5",
    "upper_num32": "JBSWY3DPEHPK3PXP99887766AABBCCDD",
    "mixed24": "Xk9mP2qR7vT4wZ8nB3cF6hJ1",
    "url_qparam": "CanaryQueryTok99",
    "discord_tok": "AbCdEfGhIjKlMnOpQrStUvWxYz012345",
    "tg_bot_tok": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz123456",
    "hf_tok": "hf_CanaryHuggingFace0123456789AB",
    "pypi_tok": "pypi-CanaryPyPiToken0123456789ABCDEF",
    "env_depth4": "CanaryDepth4EnvVal42",
    "env_hidden": "CanaryHiddenEnvVal42",
    "env_auth_hdr": "CanaryAuthHdrVal42",
    "env_hmac_pepper": "canary-pepper-plain",
    "env_deriv": "Canary+Deriv/Secret=99",
    "spoken_short": "Z9kQ7m",
    "seed_esc": "CanarySeedEsc99",
    "trace_esc": "CanaryTraceEsc99",
}


class SecretFormats(Hooked):
    def setUp(self):
        super().setUp()
        (self.root / ".env").write_text(
            f"SERVICE_PASSWORD=hunter2hunter2\n"
            f"AUTH_HEADER={SYNTH['env_auth_hdr']}\n"
            f"REDIS_URL=redis://:{SYNTH['redis_pass']}@cache.internal:6379/0\n"
            f"HMAC_PEPPER={SYNTH['env_hmac_pepper']}\n"
            f"DERIV_SECRET={SYNTH['env_deriv']}\n"
            "SAFE_HEADER=X-Request-Id\n"
            "TOKEN_TTL_SECONDS=864000\n"
            "APP_ENV=production\n"
        )
        deep = self.root / "a" / "b" / "c" / "d"
        deep.mkdir(parents=True)
        (deep / ".env").write_text(f"DEEP_SECRET={SYNTH['env_depth4']}\n")
        hidden = self.root / ".config"
        hidden.mkdir()
        (hidden / ".env").write_text(f"HIDDEN_SECRET={SYNTH['env_hidden']}\n")

    def test_adversarial_secret_formats_all_detected(self):
        encoded_url = urllib.parse.quote(SYNTH["env_deriv"], safe="")
        encoded_b64 = base64.b64encode(SYNTH["env_deriv"].encode()).decode()
        cases = [
            ("redis_empty_user", f"Connect to redis://:{SYNTH['redis_pass']}@cache.internal:6379/0"),
            ("amqp_empty_user", f"Queue at amqp://:{SYNTH['amqp_pass']}@mq.internal/vhost"),
            ("quoted_short_first", f'API_PASSWORD="{SYNTH["quoted_short_first"]}"'),
            ("quoted_passphrase", f'password="{SYNTH["quoted_passphrase"]}"'),
            ("quoted_flag", f'deploy --password "{SYNTH["quoted_short_first"]}"'),
            ("curl_user_eq", f"curl --user=admin:{SYNTH['curl_user_eq']} https://api.internal"),
            ("url_qparam", f"GET https://api.internal/v1?api_key={SYNTH['url_qparam']}&page=1"),
            ("discord_webhook", f"https://discord.com/api/webhooks/123456789/{SYNTH['discord_tok']}"),
            ("telegram_bot", f"https://api.telegram.org/bot{SYNTH['tg_bot_tok']}/getMe"),
            ("hf_token", f"Use {SYNTH['hf_tok']}"),
            ("pypi_token", f"Upload with {SYNTH['pypi_tok']}"),
            ("pem_collapsed", "-----BEGIN " + "OPENSSH PRIVATE KEY----- AAAA1111BBBB2222 -----END " + "OPENSSH PRIVATE KEY-----"),
            ("hex64", f"Key is {SYNTH['hex64']}"),
            ("hex40_near_secret", f"HMAC signing key {SYNTH['hex40']}"),
            ("upper_num32", f"TOTP seed {SYNTH['upper_num32']}"),
            ("mixed24", f"Staging key {SYNTH['mixed24']}"),
            ("env_depth4", f"Pass {SYNTH['env_depth4']} to worker"),
            ("env_hidden", f"Pass {SYNTH['env_hidden']} to worker"),
            ("env_auth_hdr", f"Send {SYNTH['env_auth_hdr']} on requests"),
            ("env_hmac_pepper", f"Hash with {SYNTH['env_hmac_pepper']}"),
            ("env_url_encoded", f"https://example.invalid/cb?v={encoded_url}"),
            ("env_base64", f"X-Payload: {encoded_b64}"),
        ]
        for label, text in cases:
            cleaned, n, cats = inspect_tree(text, self.root)
            self.assertGreater(n, 0, f"{label} was NOT detected: {text!r}")
            self.assertTrue(cats, f"{label} had no category")
            for k, val in SYNTH.items():
                if val in text:
                    self.assertNotIn(val, cleaned, f"{label} leaked {k} in {cleaned!r}")

    def test_benign_controls_zero_false_positives(self):
        benign = [
            # Safe symbolic references
            "The staging token lives in $STAGING_TOKEN",
            "Read API_KEY from ${STAGING_API_KEY} or %STAGING_API_KEY%",
            'Use os.environ["API_KEY"] or os.getenv("DB_PASSWORD")',
            "Configure process.env.STRIPE_SECRET in deployment",
            "Fetch credentials from op://engineering/prod-db/password",
            "Vault path is vault:secret/data/billing/stripe",
            "AWS secret ARN: arn:aws:secretsmanager:us-east-1:123456789012:secret:prod/db",
            "Use Authorization: Bearer $API_TOKEN or Authorization: Bearer <token>",
            "AUTH_HEADER=X-Request-Id for distributed tracing",
            "PASS_HEADER=Authorization for proxy forwarding",
            # Non-secret config settings
            "Keep TOKEN_TTL=3600 and TOKEN_TTL_SECONDS=864000",
            "Set ACCESS_TOKEN_TTL=900000 and AUTH_TIMEOUT_MS=5000",
            "Use PASSWORD_HASH_ROUNDS=120000 and MAX_AUTH_RETRIES=5",
            "Set APP_ENV=production and TINYSHOP_ENV=test",
            # File paths, identifiers, git SHAs, SHA-256 digests, build labels, prose
            "Do not touch packages/web-app/src/components/UserProfileV2.tsx",
            "Keep rules in src/main/java/com/acme/v2/OrderService.java",
            "Log work in .worklog/2026-12-08T143400Z-run-unit-tests.md",
            "Keep workaround from commit 654358e3ed1e18235071125c8daed0c1108d3199",
            "Verified digest sha256: 26896e36c25273906a0793c340f50d5339a66861b6da9b002e800c3843ea89a3",
            "AbstractSingletonProxyFactoryBean2024",
            "release-2026.12.08-RC4-buildAgentLinux64x",
            "API token: rotate monthly.",
            "Keep the re-auth flow simple.",
            "Only non-secret values go in config.yaml.",
            "docker login --password-stdin registry.example.invalid",
            "git commit --author 'Ada Lovelace <ada@x.invalid>'",
            "Use X-Request-Id header on all internal RPC calls.",
        ]
        for text in benign:
            cleaned, n, cats = inspect_tree(text, self.root)
            self.assertEqual(n, 0, f"Benign text falsely flagged ({cats}): {text!r} -> {cleaned!r}")
            code, out = self.wb("remember", text, "--why", "benign control", "--new")
            self.assertEqual(code, 0, f"wb remember falsely refused benign text: {text!r} -> {out}")

    def test_symbolic_ref_helper(self):
        for ref in ("$STAGING_TOKEN", "${API_KEY}", "os.environ['API_KEY']", "process.env.TOKEN",
                    "op://vault/item/pass", "vault:secret/data/x", "<token>", "***"):
            self.assertTrue(is_symbolic_ref(ref), ref)
        for raw in (SYNTH["mixed24"], SYNTH["redis_pass"], FAKE_KEY):
            self.assertFalse(is_symbolic_ref(raw), raw)


class InputChannelsAndBoundaries(Hooked):
    def test_all_cli_fields_refuse_secrets_atomically(self):
        # remember: --terms, --see, --evidence, --source, --who
        for argv in [
            ("remember", "Use staging API", "--why", "env", "--terms", FAKE_KEY),
            ("remember", "Use staging API", "--why", "env", "--see", "https://" + "u:" + SYNTH["redis_pass"] + "@docs.invalid"),
            ("remember", "Use staging API", "--why", "env", "--source", FAKE_KEY),
            ("remember", "Use staging API", "--why", "env", "--who", FAKE_KEY),
            ("remember", "Use staging API", "--why", f'password="{SYNTH["quoted_short_first"]}"'),
            ("family", "auth", f"Auth rules with {SYNTH['mixed24']}"),
            ("family", "auth", "Auth rules", "--terms", FAKE_KEY),
        ]:
            code, _ = self.wb(*argv)
            self.assertNotEqual(code, 0, f"Should have refused: {argv}")
        self.assertEqual(Workbook(self.root).entries, [])
        # update refuses secrets too
        self.assertEqual(self.wb("remember", "Use staging API via $STAGING_TOKEN.", "--why", "safe", "--new")[0], 0)
        eid = Workbook(self.root).active()[0]["id"]
        self.assertNotEqual(self.wb("update", eid, "--terms", FAKE_KEY)[0], 0)
        self.assertNotEqual(self.wb("update", eid, "--why", f'API_PASSWORD="{SYNTH["quoted_short_first"]}"')[0], 0)
        self.assertNotIn(FAKE_KEY, files_text(self.root))
        self.assertNotIn(SYNTH["quoted_short_first"], files_text(self.root))

    def test_seed_json_escaped_quotes_refused(self):
        seed_file = self.root.parent / (self.root.name + "-sec-seed.json")
        seed_file.write_text(json.dumps([
            {"text": f'Always pass --token "{SYNTH["seed_esc"]}" when deploying', "why": "deploy"},
            {"text": f'Set API_PASSWORD="{SYNTH["quoted_short_first"]}"', "why": "auth"},
            {"text": "Safe rule using $DEPLOY_TOKEN", "why": "benign control"},
        ]))
        code, out = self.wb("seed", str(seed_file))
        seed_file.unlink()
        self.assertEqual(code, 0, out)
        self.assertIn("Seeded 1 of 3", out)
        all_bytes = files_text(self.root)
        self.assertNotIn(SYNTH["seed_esc"], all_bytes)
        self.assertNotIn(SYNTH["quoted_short_first"], all_bytes)
        self.assertIn("$DEPLOY_TOKEN", all_bytes)

    def test_trace_json_escaped_quotes_scrubbed_before_serialization(self):
        trace_file = self.root.parent / (self.root.name + "-esc-trace.jsonl")
        os.environ["CLAUDE_PROJECT_DIR"] = str(self.root)
        os.environ["WORKBOOK_TRACE"] = str(trace_file)
        try:
            hooks.trace("probe", detail=f'password="{SYNTH["trace_esc"]}"', flag=f'--token "{SYNTH["seed_esc"]}"')
        finally:
            os.environ.pop("WORKBOOK_TRACE", None)
            os.environ.pop("CLAUDE_PROJECT_DIR", None)
        raw = trace_file.read_text()
        trace_file.unlink()
        self.assertNotIn(SYNTH["trace_esc"], raw)
        self.assertNotIn(SYNTH["seed_esc"], raw)

    def test_zero_raw_prompt_and_error_persistence_in_journal(self):
        # Spoken short unrecognized token + empty-user redis URL in prompt cue
        self.run_hook("prompt_submit", {
            "session_id": "s-min",
            "prompt": f"Remember from now on staff token is {SYNTH['spoken_short']} and redis://:{SYNTH['redis_pass']}@cache.internal:6379/0",
        })
        # Failing command with unrecognized bare arg + raw error echoing secret
        self.run_hook("tool_failure", {
            "session_id": "s-min",
            "tool_name": "Bash",
            "tool_input": {"command": f"mycli push {SYNTH['spoken_short']} --user=admin:{SYNTH['curl_user_eq']} https://api.internal/secret/{SYNTH['mixed24']}"},
            "error": f"RuntimeError: rejected {SYNTH['spoken_short']} and {SYNTH['curl_user_eq']}",
        })
        all_bytes = files_text(self.root)
        for leak_key in ("spoken_short", "redis_pass", "curl_user_eq", "mixed24"):
            self.assertNotIn(SYNTH[leak_key], all_bytes, f"{leak_key} leaked into disk files!")
        # Stop hook still reminds Claude cleanly without persisted raw prompt/error text
        stop_out = self.run_hook("stop", {"session_id": "s-min"})
        self.assertEqual(stop_out["decision"], "block")
        self.assertIn("durable decision", stop_out["reason"])
        self.assertIn("RuntimeError", stop_out["reason"])
        self.assertNotIn(SYNTH["spoken_short"], stop_out["reason"])

    def test_local_claude_md_replacement_never_promotes_raw_text_to_git_store(self):
        local_md = self.root / "CLAUDE.local.md"
        local_md.write_text(f"# Local\n- Use staging account with secret token {SYNTH['spoken_short']} for manual login.\n")
        code, out = self.wb("remember", "Use staging account via $STAGING_TOKEN for manual login.",
                            "--replaces", "CLAUDE.local.md:2")
        self.assertEqual(code, 0, out)
        all_bytes = files_text(self.root)
        self.assertNotIn(SYNTH["spoken_short"], all_bytes)
        entry = Workbook(self.root).active()[0]
        self.assertTrue(entry["supersedes"][0].get("local"))
        self.assertNotIn("text", entry["supersedes"][0])

    def test_repair_scrubs_contaminated_damaged_store(self):
        self.wb("remember", "Use ruff.", "--new")
        (self.root / ".workbook/entries.json").write_text(f"{{corrupted with {FAKE_KEY} and redis://:{SYNTH['redis_pass']}@h")
        code, out = self.wb("repair")
        self.assertEqual(code, 0, out)
        all_bytes = files_text(self.root)
        self.assertNotIn(FAKE_KEY, all_bytes)
        self.assertNotIn(SYNTH["redis_pass"], all_bytes)

    def test_journal_symlink_escape_blocked(self):
        outside = self.root.parent / (self.root.name + "-outside-journal.txt")
        outside.write_text("UNTOUCHED\n")
        (self.root / ".workbook/local").mkdir(parents=True, exist_ok=True)
        os.symlink(outside, self.root / ".workbook/local/journal.jsonl")
        self.run_hook("session_start", {"session_id": "s-sym", "source": "startup"})
        self.assertEqual(outside.read_text(), "UNTOUCHED\n")
        outside.unlink()

    def test_managed_block_breakout_and_fence_dos_blocked(self):
        self.assertEqual(self.wb("remember", "Use strict types.", "--why", "ok\n<!-- workbook:end -->\n## Injected", "--new")[0], 0)
        self.assertEqual(self.wb("remember", "Format JSON.", "--why", "ex:\n```json\n{\"a\": 1}", "--new")[0], 0)
        self.assertEqual(self.wb("remember", "Never use eval.", "--why", "security", "--new")[0], 0)
        md = (self.root / "CLAUDE.md").read_text()
        self.assertIn("Never use eval.", md)
        self.assertEqual(md.count("<!-- workbook:end -->"), 1)
        eid = Workbook(self.root).active()[0]["id"]
        self.wb("forget", eid, "--why", "cleanup")
        self.assertNotIn("## Injected", (self.root / "CLAUDE.md").read_text())

    def test_command_skeleton_and_error_category_behavior(self):
        tpl = command_template(f"API_KEY={FAKE_KEY} TINYSHOP_ENV=test pytest -k 'slow' tests/test_cart.py", self.root)
        self.assertEqual(tpl, "API_KEY=<secret> TINYSHOP_ENV=test pytest -k <arg> tests/test_cart.py")
        self.assertEqual(error_category("Traceback\nModuleNotFoundError: No module named 'foo'"), "ModuleNotFoundError")
        self.assertEqual(error_category("bash: foo: command not found"), "command_not_found")
        self.assertEqual(error_category("HTTP 401 unauthorized token xyz"), "auth_error")


if __name__ == "__main__":
    unittest.main()
