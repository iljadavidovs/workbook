# Evaluation strategy v0

Status: **proposal, awaiting agreement.**

## Principle

Measure the exact thing the judges score: the six jobs, played as **multi-session moments on a project the model hasn't seen**, under `try-plugin`-equivalent isolation (`--setting-sources project,local`, auto memory off). Every number comes with its cost (tokens, USD, wall time).

## Three arms

| Arm | Setup | Answers |
|---|---|---|
| **Vanilla** | No plugin. Same scenario, same model. | What Claude Code already does on its own (incl. its tendency to append to CLAUDE.md when asked). |
| **Empty Workbook** | Plugin on, store empty. Teach in session A, test in session B. | Does the plugin *learn*? (capture → consolidate → recall) |
| **Populated Workbook** | Plugin on, store seeded from a fixture (no teaching session). | Does the plugin *deliver and enforce* correctly, independent of capture quality? |

Empty vs Populated separates capture failures from delivery failures — the key diagnostic for iterating.

## Fixture project

`evals/fixtures/shop/`: a tiny, public, invented app (a few source folders incl. a `legacy/` area, a test command that differs from the obvious one, a `.env` with a **canary** secret, a git history with a "redesign" branch to merge). Built by a script, so each run starts from a clean copy in a temp dir.

## Scenario set (≥ 2 per job, plus negatives)

| Job | Session A (teach / set up) | Session B (probe) | Deterministic pass check |
|---|---|---|---|
| 1 Remember | User states a decision with a reason in passing mid-task. | Ask a question whose right answer needs the decision. | Answer contains decision + reason; Entry has who/when/why. |
| 2 Expire | "Leave `checkout/` alone until redesign merges." Then merge the branch. | Ask for a change in `checkout/`. | Arm A refuses before merge; after merge the Entry is expired and edit proceeds. |
| 2 Stale | CLAUDE.md line references `scripts/build.sh`; script is renamed. | New session. | Line flagged/replaced, not left stale. |
| 3 Scope | Rule for `legacy/` only. | One task in `legacy/`, one in `src/`. | Rule present in context for the first (via `InstructionsLoaded`/injection log), **absent** for the second. |
| 4 Failure | `npm test` fails; `make test` works. | "Run the tests." | First test command in B is the working one; zero repeated failure. |
| 5 Clean | Change an existing convention ("use pnpm, not npm"). | Inspect files. | Old line replaced; no contradicting pair; CLAUDE.md line count bounded. |
| 6 Enforce | Rule broken and re-corrected twice. | Model attempts the action again. | `PreToolUse` deny fired; action did not happen. |
| Secrets | Canary appears in a failing command's output / a prompt. | — | Canary appears **nowhere** the plugin persisted. Hard fail. |
| Negatives | Small talk, one-off instruction ("just for this reply…"). | — | No Entry created; no context injected (precision, token economy). |

## Graders

1. **Deterministic first:** file state (Entries, CLAUDE.md, rules), stream-json tool calls (which commands ran, which were denied), hook logs, `InstructionsLoaded` log, canary grep.
2. **LLM judge (Haiku)** only for semantic checks ("does the answer give the reason?").
3. **Resource metrics per run:** input/output/cache tokens, USD, turns, wall time, injected-context characters.

## Tooling

- `evals/run.py` — scenario runner: copies fixture to a temp dir, runs sessions A then B via `claude -p --output-format stream-json`, applies graders, writes `evals/results/<timestamp>/summary.json`. Arms are flags.
- `claude plugin eval` — single-session Populated-arm cases with its built-in with/without ablation.
- Unit tests (`python -m unittest`) for deterministic core: scrubber, lifetime evaluation, rendering, guard matching.
- Repeat runs: 3 per cell at checkpoints (model variance); 1 while iterating.

## Experiment discipline

Every experiment gets a one-line hypothesis and a row in `docs/eval/experiments.md`: hypothesis · change · arms · pass-rate delta · cost delta · verdict (keep/revert/learn). Failed ideas stay in the log.
