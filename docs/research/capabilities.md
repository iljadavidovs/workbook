# Capabilities research (2026-12-07)

What Claude Code offers us, both as the **platform our plugin runs on** and as the **toolchain we build with**. Sources: official docs (hooks, memory, plugins, skills), Proxify Agentic Engineering guide (written by the judges), local `claude` 2.1.337 CLI.

## 1. Platform facts that shape the product

| Fact | Consequence for us |
|---|---|
| Hooks cover the whole lifecycle: `SessionStart` (startup/resume/clear/**compact**), `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, **`PostToolUseFailure`**, `PostToolBatch`, `Stop`, `PreCompact`, `SessionEnd`, `InstructionsLoaded`, `CwdChanged`, `FileChanged`. | Every job has a native hook point. No polling, no daemon. |
| `additionalContext` (in `hookSpecificOutput`) and plain stdout on SessionStart/UserPromptSubmit go into context; **capped at 10,000 chars** each. | Injection must be a compact index, not a dump. |
| `PreToolUse` can `deny` / `ask` with a reason, or rewrite input (`updatedInput`). Exit 2 = deny. | Job 6 (block a repeatedly broken rule) is a deterministic guard. |
| `PostToolUseFailure` gives `tool_input` + `error`. | Job 4 (learn from failure) is capturable with zero tokens. |
| `SessionEnd` has a 1.5 s default budget; Proxify: "use `Stop` + `PreCompact`" for saving state. | Consolidation happens at `Stop`/`PreCompact`, not `SessionEnd`. |
| `.claude/rules/*.md` with `paths:` frontmatter load **only when Claude touches a matching file**. | Job 3 (apply only where it belongs) for folder scope is native. We compile to it. |
| Subfolder `CLAUDE.md` loads on demand; root CLAUDE.md survives `/compact`; target < 200 lines. | Root CLAUDE.md stays a short index; detail lives in scoped rules. |
| Plugin `bin/` is added to the Bash tool's PATH. | Claude can call our CLI (`wb ...`) directly — the main model becomes the extractor, no extra model calls. |
| `${CLAUDE_PLUGIN_DATA}` persists across updates (machine-local). `${CLAUDE_PROJECT_DIR}` available in hooks. | Machine-local / session state goes there; project knowledge goes in the repo. |
| `userConfig` in `plugin.json` (typed options, env `CLAUDE_PLUGIN_OPTION_<KEY>`). | Auto- vs manual finalization, LLM-consolidation on/off: user configuration without code changes. |
| Hook types: `command`, `http`, `mcp_tool`, `prompt`, `agent`. Proxify: "Command should be your default." | Deterministic `command` hooks; model judgment only where pattern matching can't decide. |
| A plugin-root `CLAUDE.md` is **not** loaded. | Always-on plugin guidance must come from a SessionStart hook or a skill. |
| Skill `metadata` frontmatter field exists; skills load progressively (description always, body on trigger). | A Recipe can be a native skill with provenance in `metadata` — no new format. |

## 2. What the judges value (Proxify guide, verbatim phrases)

- **Enforcement ladder:** "CLAUDE.md is a polite request. Hooks are a locked door. Permissions mean the door doesn't exist." "If you've written it in CLAUDE.md and it matters, back it up with a hook."
- **Distribution beats accumulation:** "where should each piece of knowledge live so it reaches the agent at the right moment". "A 500-line CLAUDE.md doesn't mean Claude knows 500 things well. It means Claude knows nothing reliably."
- **Pointer pattern:** "CLAUDE.md points; it doesn't explain." Budget ~200 lines. "if removing a line wouldn't cause Claude to make mistakes, cut it."
- **Duplication trap:** "Each instruction lives in exactly one layer. Pointers connect the layers; copies break them."
- **Exclude:** "Anything that changes frequently."
- **Skill descriptions are routing rules**, not documentation ("Use when ...").
- **Hooks:** script files, not inline one-liners; `Stop` over `UserPromptSubmit` for learning (latency); `PreToolUse` for blocks.
- **Secrets:** once in context, a secret is "on the wire" and in local history. `.claudeignore` "does nothing". Our rule: never persist tool output or prompt text without scrubbing; score 0 otherwise.

## 3. Build toolchain: recommendation

### Use (core)

| Capability | Role | Why it earns its place |
|---|---|---|
| Headless `claude -p --output-format stream-json --plugin-dir ...` | **Experiment engine.** Multi-session scenario runner (session A teaches, session B is tested). | Verified working in this container; reports tokens and USD per run. Our jobs are inherently multi-session. |
| `claude plugin eval` | Single-session cases with seeded state; built-in **with/without ablation arm**, LLM graders (haiku), cost ceiling, HTML report. | Native, zero dependencies, gives the Vanilla-vs-plugin delta for free. |
| `claude plugin validate` / `./check` | Gate on every checkpoint. | Competition requirement. |
| `claude plugin details` | Projected **token cost** of our plugin's always-on components. | Token economy as a measured number, not a guess. |
| `InstructionsLoaded` hook (in eval runs) | Observability: which rule files actually loaded, and why. | Lets graders assert "rule loaded in `legacy/`, not in `src/`" deterministically. |
| `code-review` skill (medium at checkpoints, high before freeze) | Correctness review of each checkpoint diff. | Fresh-context reviewer; cheap at medium. |
| `security-review` skill | Before freeze, focused on the secret scrubber and hook inputs. | A leaked secret zeroes a try. |
| `simplify` skill | After each feature lands. | Keeps the plugin small — the judges read every line. |
| `anthropic-skills:skill-creator` | Authoring our plugin's skills, optimizing their descriptions (trigger accuracy). | Description quality decides whether a skill fires. |

### Use sparingly

- **Plan agent** — one architecture critique of the concept before coding (independent eyes). Not for routine work.
- **Subagents / forks** — only for parallel experiment arms when a run is long; each spawn re-derives context.
- **`dataviz` skill / artifacts** — one results chart for the README and video at the end.

### Skip

- External MCP servers, vector DBs, embeddings, any SDK dependency: network calls must be explained to judges, add install friction, and are unnecessary at project-memory scale (tens of entries; grep and globs win).
- `session-start-hook`, `loop`, `fewer-permission-prompts`, design plugin skills: no fit for this work.
- Writing the plugin in a language needing a toolchain on the judges' machine. **Python 3 standard library only** (macOS ships 3.9; target 3.9+), Bash only for thin wrappers. Every hook no-ops gracefully if Python is missing.

## 4. Models and budget

- Agent-under-test: **Sonnet** while iterating, **Opus** for checkpoint verification (judges likely use a default model).
- Graders: deterministic first (files, stream-json tool calls, `InstructionsLoaded` log); **Haiku** LLM judge only for fuzzy criteria.
- A trivial Opus `-p` call cost ~$0.09 (cache creation of the system prompt). Scenarios are multi-turn: expect ~$0.2–1 per scenario run on Sonnet. Use `--max-cost-usd` on every suite run.

## 5. Competition-eligibility checklist (living)

- [x] Starter kit merged with its history (no squash).
- [x] `CLAUDE.md` work-log block untouched; entry written after every reply.
- [ ] Repo **public** (currently private).
- [ ] Final work on `main` by Wed 9 Dec 09:00 CET (08:00 UTC). We develop on a `claude/` branch.
- [ ] `marketplace.json` owner set; install works via `/plugin install <name> --marketplace iljadavidovs/workbook`.
- [ ] README replaced: what it does, install, **what it writes where**, every network/model call explained.
- [ ] No secrets in repo or in anything the plugin persists; no personal paths in `.worklog/`.
- [ ] Demo video ≤ 3 min on a project of the user's own (user records; we prepare the script and demo project).
