# Project Workbook

<!-- workbook:map: sections are kept with `wb map set`; edit freely, keep this line -->

> Entry point for any session. Slim project map kept with `wb map set`; details live in the linked artifacts and in Workbook entries.

## Purpose

A Claude Code plugin (`workbook`) that gives Claude a project memory that compounds: small typed entries with provenance, scope and lifetime, compiled into CLAUDE.md, path rules, skills and guard hooks. Built for the hackathon "Never say it twice" (scored on six jobs on an unseen project; spec in `docs/challenge/brief.md`).

## Current state

C4.2/C4.3 release candidate on branch claude/sharp-einstein-38n691, merged to main at the final checkpoint: Neon C4.2 hardening, Astra reporting and relevance ports, exact end moments (`--until-date` with a time), no non-use retirement, the living project map (`wb map`). Final Sonnet eval: empty 102/102, populated 101/103 (two grader misses, fixed and re-run 7/7). Harbor rehearsals 2 and 3 passed all ten recording steps (`docs/demo/rehearsals.md`). Dogfooding: sessions A1 and B1 (`docs/eval/experiments.md`, C4.3-D). Contributions and methods: `docs/provenance.md`.

## Map

- Plugin: `solution/` (CLI `solution/bin/wb`, `solution/hooks/`, `solution/lib/`, `solution/skills/`)
- Project knowledge: `.workbook/entries.json` (`wb list`, `wb find`); rules and constraints are entries, not text here
- Challenge spec: `docs/challenge/brief.md`; platform research: `docs/research/capabilities.md`
- Concept: `docs/design/concept.md`; decisions D1–D23: `docs/design/decisions.md`
- Evaluation: `docs/eval/strategy.md`, `docs/eval/experiments.md`, `docs/eval/discoveries.md`; harness `evals/` (`evals/README.md`, field trials `evals/field.py`)
- Demo: `demo/harbor` (fixture), `demo/new-take` (copy a take), `demo/rehearse.py` (headless rehearsal); runbook `docs/demo/recording-runbook.md`, evidence `docs/demo/rehearsals.md`
- Contributions and methods: `docs/provenance.md`
- Hand-in: `README.md`; checks `./check`; try on another project `./try-plugin <folder>`
- Handoff notes: `docs/handoff/2026-12-09-final-sprint-handoff.md`

## Workflow

Each checkpoint ends with: `./check` green, unit tests green, eval run recorded in `docs/eval/experiments.md`, `code-review` on the diff, Workbook updated, pushed. Merge to `main` after each verified checkpoint. Iterate evals on Sonnet, spot-check on Opus.

## Next steps

1. Owner records the video from `docs/demo/recording-runbook.md` (Treatment A, then the C cut).
2. Owner decides the open eligibility question in `docs/provenance.md`, and when to make the repository public.
3. Later scope: version/lockfile end conditions, entry-local aliases, family pages, Recipes.
