# Project Workbook

<!-- workbook:map: sections are kept with `wb map set`; edit freely, keep this line -->

> Entry point for any session. Slim project map kept with `wb map set`; details live in the linked artifacts and in Workbook entries.

## Purpose

A Claude Code plugin (`workbook`) that gives Claude a project memory that compounds: small typed entries with provenance, scope and lifetime, compiled into CLAUDE.md, path rules, skills and guard hooks. Built for the hackathon "Never say it twice" (scored on six jobs on an unseen project; spec in `docs/challenge/brief.md`).

## Current state

Release 0.2.0 on main, plugin revision `d53fc04` (fallback: the earlier release candidate, commit `744ea2f`). Functional benchmark on `d53fc04`, Sonnet: populated 103/103, empty 102/102; Opus subset 37/37 (`docs/eval/experiments.md`, C5). Knowledge Compounding Benchmark (C6, `docs/eval/compounding.md`), 90 runs: every arm with the project's knowledge 15/15, cold arms 9/15. Workbook equals a well-organised flat CLAUDE.md on correctness and costs about 14 % more per run (negative result kept). Demonstration: "The next shift" (polished, 2:52), hosted at https://youtu.be/p8c5V10zTyQ and linked from the README. MP4 cuts and the recording tools are archived in git history (commit `671528a`; runbook sections 6 to 8). Eligibility of other AI models confirmed by the owner (`docs/provenance.md`).

## Map

- Plugin: `solution/` (CLI `solution/bin/wb`, `solution/hooks/`, `solution/lib/`, `solution/skills/`)
- Project knowledge: `.workbook/entries.json` (`wb list`, `wb find`); rules and constraints are entries, not text here
- Challenge spec: `docs/challenge/brief.md`; platform research: `docs/research/capabilities.md`
- Concept: `docs/design/concept.md`; decisions D1–D23: `docs/design/decisions.md`
- Evaluation: `docs/eval/strategy.md`, `docs/eval/experiments.md`, `docs/eval/discoveries.md`, compounding benchmark `docs/eval/compounding.md`; harness `evals/` (`evals/README.md`, field trials `evals/field.py`)
- Demo: `demo/harbor` (fixture), `demo/new-take` (copy a take), `demo/rehearse.py` (headless rehearsal), take timeline `demo/video/take-events.jsonl`; runbook `docs/demo/recording-runbook.md`, evidence `docs/demo/rehearsals.md`
- Contributions and methods: `docs/provenance.md`
- Hand-in: `README.md`; checks `./check`; try on another project `./try-plugin <folder>`
- Handoff notes: `docs/handoff/2026-12-09-final-sprint-handoff.md`

## Workflow

Each checkpoint ends with: `./check` green, unit tests green, eval run recorded in `docs/eval/experiments.md`, `code-review` on the diff, Workbook updated, pushed. Merge to `main` after each verified checkpoint. Iterate evals on Sonnet, spot-check on Opus.

## Next steps

1. Owner decides when to make the repository public (it stays private until then); then test the marketplace install from GitHub.
2. Later scope: a multi-session compounding experiment (Experiment C), version/lockfile end conditions, entry-local aliases, family pages.
