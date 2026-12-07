# Project Workbook

> Entry point for any session. Compact by design: details live in the linked artifacts. Replace stale lines; don't append contradictions. Managed by hand until the plugin can manage it (checkpoint C4).

## Vision

A Claude Code plugin that gives Claude a project memory that **compounds**: each session can leave the next one more effective. Knowledge is kept as small typed Entries with provenance, scope and lifetime, and compiled into the surfaces Claude Code already loads (CLAUDE.md, path rules, skills, guard hooks). → `docs/design/concept.md`

Hackathon "Never say it twice" (Proxify): scored on six jobs on an unseen project. → `docs/challenge/brief.md`

## Current state — 2026-12-07, C2 done

- **C0, C1 done:** concept, toolchain, eval harness (`evals/`, fixture `tinyshop`, 12 scenarios, canary check). Vanilla baseline B1 40/52.
- **C2 done:** plugin MVP in `solution/`: Entry store `.workbook/entries.json`, `wb` CLI (remember / list / forget / check), secret scrubber on every write, hooks (SessionStart lifecycle + index, decision cues, failure journal, Stop review, path-rule briefing and block ladder), projections (CLAUDE.md managed block, `.claude/rules/workbook-*.md`). 27 unit tests; `code-review` done (9 findings, all fixed).
- **Official C2 (Sonnet): Vanilla 38/52 → Empty 52/52 (+9% cost) / Populated 52/52 (+5%).** Opus subset: 20–21/24 → 24/24. → `docs/eval/experiments.md`
- Next: C3 (harder lifetime/staleness and enforcement scenarios; vanilla already loses there, but the scenarios are thin).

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
| D10 | Store lives in the project (`.workbook/entries.json`, committed); session journal in `.workbook/local/` (gitignored). | Knowledge travels with the repo and survives uninstall; journal is noise. | done |
| D11 | Enforcement ladder: first scoped write → one briefing (deny with explanation); then notes; 2 violations → block; `--enforce block` blocks at once. | Briefing teaches without stalling; blocks are earned or explicit. | done |
| D12 | Hooks speak only on cues, failures, scoped writes and lifecycle events; questions never raise cues. | Keep cost overhead <10%; avoid meta-answers. | done |
| D13 | Iterate on Sonnet; Opus spot-check per checkpoint. | C2 Opus subset agrees with Sonnet (plugin 24/24). | done |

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
- Opus vanilla records in-passing decisions on its own, but still misses *when*, expiry and failure lessons.
- Populated arm is cheaper than empty: compiled knowledge saves exploration.
- Grader misses still happen (C2-R: "dated" not accepted). Read the transcript before blaming the plugin.

## Open questions

- Does the briefing deny annoy real users? Watch it while dogfooding (C4).

## Next steps (C3)

1. Harder scenarios for job 2 (branch merged mid-session, date passed, code moved under a scoped rule) and job 6 (rule broken twice across sessions → block; override with `wb forget`).
2. Retire / review: surface entries never matched by a write (orphaned) and offer `wb forget`.
3. Measure all three arms on the new scenarios; Opus spot-check.
4. Then C4: dogfood the plugin on this repo (it manages WORKBOOK.md's decisions).

## Artifacts

- `docs/challenge/brief.md` — the challenge spec (original README).
- `docs/research/capabilities.md` — platform facts, judge principles, toolchain recommendation, eligibility checklist.
- `docs/design/concept.md` — Workbook-as-compiler concept, Entry model, job mapping.
- `docs/eval/strategy.md` — three arms, fixture, scenarios, graders.
- `docs/eval/experiments.md` — every eval run: hypothesis, result, cost, verdict.
- `evals/README.md` — how to run the harness.
