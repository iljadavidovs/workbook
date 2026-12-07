# Project Workbook

> Entry point for any session. Compact by design: details live in the linked artifacts. Replace stale lines; don't append contradictions. Managed by hand until the plugin can manage it (checkpoint C4).

## Vision

A Claude Code plugin that gives Claude a project memory that **compounds**: each session can leave the next one more effective. Knowledge is kept as small typed Entries with provenance, scope and lifetime, and compiled into the surfaces Claude Code already loads (CLAUDE.md, path rules, skills, guard hooks). → `docs/design/concept.md`

Hackathon "Never say it twice" (Proxify): scored on six jobs on an unseen project. → `docs/challenge/brief.md`

## Current state — 2026-12-07 17:00 UTC

- Checkpoint **C0 (preparation)** in progress: starter kit merged with history, research done, concept and eval strategy proposed, **awaiting agreement**.
- `solution/` holds only the manifest. No plugin code yet.

## Hard constraints

- **Deadline Wed 9 Dec 09:00 CET (08:00 UTC).** Scored: `main` branch at deadline. Repo must be **public** (currently private).
- Keep the `<work-log>` block in CLAUDE.md as it came; an entry in `.worklog/` after every reply; no personal paths/emails in entries.
- No squash / rebase / force-push. Develop on `claude/beautiful-archimedes-ucomtg`.
- Plugin must never persist a secret (try scores 0). Explain every network/model call in README.
- Plain, readable code; Python 3.9+ stdlib only; no install step for users.

## Decisions

| # | Decision | Why | Status |
|---|---|---|---|
| D1 | Merge starter kit with its history, not copy. | Provenance; "keep git history". | done |
| D2 | Compile knowledge into native surfaces; plugin owns lifecycle, platform owns delivery. | Distribution beats accumulation; survives uninstall; judges see it. | proposed |
| D3 | Entry axes: audience × applicability × lifetime (+ enforcement level). | Stops temporary remarks becoming permanent orders. | proposed |
| D4 | Recipe = native Skill with provenance in `metadata`. | No parallel format. | proposed |
| D5 | Main model extracts (via plugin CLI on PATH); hooks only detect & journal. | Zero extra model calls, full context. | proposed |
| D6 | Python stdlib only. | Present on judges' macOS/Linux; no install. | proposed |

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

## Open questions (for the user)

1. Plugin name: keep `never-say-it-twice` or rename (e.g. `workbook`)?
2. Merging to `main`: allowed to push/merge there at checkpoints, or only via PRs you merge?
3. Eval budget ceiling (USD) for the whole project?
4. Make the repo public now or at freeze?

## Next steps

1. Agree on concept + toolchain (this checkpoint).
2. Configure environment (marketplace owner, `.gitignore`, eval dirs, settings).
3. Build fixture + runner, measure Vanilla (C1).

## Artifacts

- `docs/challenge/brief.md` — the challenge spec (original README).
- `docs/research/capabilities.md` — platform facts, judge principles, toolchain recommendation, eligibility checklist.
- `docs/design/concept.md` — Workbook-as-compiler concept, Entry model, job mapping.
- `docs/eval/strategy.md` — three arms, fixture, scenarios, graders.
