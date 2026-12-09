# Clean-installation smoke test (marketplace install from GitHub)

## Their words

Perform a final clean-installation smoke test of Workbook 0.2.0, following the hackathon’s installation and evaluation requirements.

Keep iljadavidovs/workbook private and preserve the scheduled publication automation.

Use the actual GitHub marketplace installation path, authenticated if necessary, rather than loading the development plugin directly through –plugin-dir.

Create a fresh disposable Git project with no existing Workbook knowledge, personal instructions, unrelated plugins or agent memory.

Verify:

1. Marketplace registration and plugin installation succeed.
2. Native hooks and the Workbook Skill load correctly.
3. The wb command is available inside Claude Code.
4. An incidental project decision is captured with its reason and scope.
5. A genuinely fresh Claude Code session retrieves and applies that decision.
6. Generated instruction files and the Entry store are correct.

Use the same isolation principles as the official challenge’s try-plugin helper.

Do not modify the verified repository or installed implementation. If a concrete installation defect is discovered, report it separately.

Use existing included capacity only. Clean up the disposable test environment afterwards, without affecting my personal Claude Code configuration.

Report the exact installation method, observed results and any remaining limitations.

## What I did

- **Isolation.** I used a fresh, disposable `CLAUDE_CONFIG_DIR`, so no personal settings, CLAUDE.md, plugins, skills or memory came along. I set `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` and `ENABLE_CLAUDEAI_MCP_SERVERS=false`, as try-plugin does. I unset the plugin-dir and extra-CLAUDE.md variables, and switched off this container's org plugin and skill sync. In the disposable config I disabled the four built-in plugins this Claude Code build enables.
- **Installation.** `claude plugin marketplace add iljadavidovs/workbook` cloned the private repository over the session's authenticated GitHub access. `claude plugin install workbook@workbook` then installed version 0.2.0, user scope, from commit `eaa8137`. The installed files are identical to `solution/`.
- **Disposable project.** A fresh git project, "ledger" (a small billing module and one test), with a local git user "Smoke Tester".
- **Session 1** (`claude -p`, Sonnet).
  - All five hook types ran without error: SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, Stop.
  - The `workbook:workbook` Skill was listed.
  - `which wb` inside Claude's Bash returned the installed plugin's `bin/wb`.
  - The prompt held a decision in passing ("everything in src/billing keeps money as integer cents… a float total lost a cent in the March audit"). Claude recorded it as rule `money-src-billing-always-2d4e`, scoped to `src/billing/**`, with that reason.
- **Session 2**, a new process with no resume, asked for `partial_refund` without mentioning cents.
  - Claude used integer math (`amount * percent // 100`) and tested that the result is an int.
  - It named the rule and the March-audit reason when asked which conventions applied.
  - The guard hook showed the rule at the first write to `src/billing/invoice.py`.
- **Files checked.** The `CLAUDE.md` managed block points to `src/billing/**`. The rule file has `paths:` frontmatter, an ownership hash, and who, when and why. `entries.json` holds the entry with kind, text, why, who, when, source, paths and status. `.workbook/.gitignore` ignores `local/`.
- **Observation, not an install defect.** In session 2, the prompt-time discovery hook added nothing (`discovered: false`). The prompt's words (partial refund, payment) didn't match the entry's words, and Claude had recorded no `--terms`. The rule still reached the session through the instruction files and the first-write note. This is the documented word-matching limit.
- **Cleanup.** I deleted the disposable config and project. My own `~/.claude` still has no Workbook marketplace or plugin, and its settings are unchanged. I touched no repository code, visibility or scheduled task.

## Files changed

- this entry only

## Where it stands

Done. All six checks passed. Limits:
- Claude Code was driven headless (`claude -p`, bypass permissions), not through the interactive `/plugin` UI.
- Only one model (Sonnet) and one small project.
- The install used this session's GitHub access to the private repository; a public install remains to be tested after publication.
