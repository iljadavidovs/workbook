# Project Workbook

> Entry point for any session. Compact by design: details live in the linked artifacts. Replace stale lines; don't append contradictions. Managed by hand until the plugin can manage it (checkpoint C4).

## Vision

A Claude Code plugin that gives Claude a project memory that **compounds**: each session can leave the next one more effective. Knowledge is kept as small typed Entries with provenance, scope and lifetime, and compiled into the surfaces Claude Code already loads (CLAUDE.md, path rules, skills, guard hooks). → `docs/design/concept.md`

Hackathon "Never say it twice" (Proxify): scored on six jobs on an unseen project. → `docs/challenge/brief.md`

## Current state — 2026-12-07, C1 done

- **C0 done:** concept and toolchain agreed; plugin renamed `workbook`; marketplace owner set; validates clean.
- **C1 done:** eval harness in `evals/` (fixture `tinyshop`, 12 multi-session scenarios, deterministic graders, canary check). **Vanilla baseline B1: 40/52 checks (28/40 behavioural), $1.02 per suite run** → `docs/eval/experiments.md`.
- `solution/` holds only the manifest. Next: C2 (MVP).

## Hard constraints

- **Deadline Wed 9 Dec 09:00 CET (08:00 UTC).** Scored: `main` branch at deadline. Repo stays **private until we are ready to publish** (user), then public.
- Merge to `main` autonomously after each verified checkpoint (user). Evals use included Claude capacity only, no extra spend (user).
- Keep the `<work-log>` block in CLAUDE.md as it came; an entry in `.worklog/` after every reply; no personal paths/emails in entries.
- No squash / rebase / force-push. Develop on `claude/beautiful-archimedes-ucomtg`.
- Plugin must never persist a secret (try scores 0). Explain every network/model call in README.
- Plain, readable code; Python 3.9+ stdlib only; no install step for users.

## Decisions

| # | Decision | Why | Status |
|---|---|---|---|
| D1 | Merge starter kit with its history, not copy. | Provenance; "keep git history". | done |
| D2 | Compile knowledge into native surfaces; plugin owns lifecycle, platform owns delivery. | Distribution beats accumulation; survives uninstall; judges see it. | agreed |
| D3 | Entry axes: audience × applicability × lifetime (+ enforcement level). | Stops temporary remarks becoming permanent orders. | agreed |
| D4 | Recipe = native Skill with provenance in `metadata`. | No parallel format. | agreed |
| D5 | Main model extracts (via plugin CLI on PATH); hooks only detect & journal. | Zero extra model calls, full context. | agreed |
| D6 | Python stdlib only. | Present on judges' macOS/Linux; no install. | agreed |
| D7 | Plugin name `workbook`. | User's choice. | done |
| D8 | Scenarios must hold knowledge the code can't reveal; graders read transcripts, not only exit codes. | E1–E3: vanilla inferred "memory" from code; 3 of 4 revisions were grader/fixture bugs. | done |
| D9 | Plugin value targets what vanilla can't do: in-passing capture, provenance, conditions, staleness, failure lessons, guarantees. | B0: vanilla already handles explicit "remember this" well. | agreed |

## Trajectory and checkpoints

Each checkpoint ends with: `./check` green, unit tests green, eval run recorded in `docs/eval/experiments.md`, `code-review` on the diff, Workbook updated, pushed.

| CP | Target (UTC) | Exit criterion |
|---|---|---|
| C0 | Dec 7 18:00 | Approach agreed; environment configured. |
| C1 | Dec 7 23:00 | Fixture project + runner + scenarios for all six jobs; **Vanilla baseline measured**. |
| C2 | Dec 8 08:00 | MVP: Entry store, `wb` CLI, scrubber, SessionStart index, capture (prompts, failures), CLAUDE.md block + path rules. Jobs 1, 3, 4, 5 beat Vanilla. |
| C3 | Dec 8 14:00 | Lifetimes & staleness (job 2), enforcement ladder & guards (job 6). All three arms measured. |
| C4 | Dec 8 20:00 | Iterate on failures; **dogfood** (plugin manages this Workbook); extensions (replay A/B, retire unused). |
| C5 | Dec 9 06:00 | Freeze: README, security review, demo project + video script, merge to `main`, repo public. |

## Discoveries

- Vanilla Claude Code is strong at *explicit* memory (edits CLAUDE.md cleanly when told "remember"), weak at in-passing decisions, why/when, conditions, staleness and failure lessons.
- Code is memory: vanilla carried a decision across sessions via a docstring it wrote.
- Vanilla notices stale instructions but only offers to fix them.
- j6 (enforce) is variable for vanilla: right in one run, wrong in another. Use repeats there.

## Open questions

- Model for checkpoint verification runs: Sonnet (cheap, used so far) vs Opus (closer to judges?). Decide at C2 by one Opus spot-check.

## Next steps (C2)

1. Entry store + `wb` CLI (`solution/bin/wb`, Python stdlib): remember / list / seed / render; secret scrubber on every write.
2. Hooks: SessionStart (compact index + lifecycle checks), UserPromptSubmit (decision cue → ask Claude to record it), PostToolUseFailure (journal), PreToolUse (path rules + guards).
3. Projections: CLAUDE.md managed block, `.claude/rules/workbook-*.md` with `paths:`.
4. Run empty + populated arms; unit tests for scrubber, rendering, matching.

## Artifacts

- `docs/challenge/brief.md` — the challenge spec (original README).
- `docs/research/capabilities.md` — platform facts, judge principles, toolchain recommendation, eligibility checklist.
- `docs/design/concept.md` — Workbook-as-compiler concept, Entry model, job mapping.
- `docs/eval/strategy.md` — three arms, fixture, scenarios, graders.
- `docs/eval/experiments.md` — every eval run: hypothesis, result, cost, verdict.
- `evals/README.md` — how to run the harness.
