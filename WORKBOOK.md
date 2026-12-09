# Project Workbook

<!-- workbook:map: sections are kept with `wb map set`; edit freely, keep this line -->

> Entry point for any session. Slim project map kept with `wb map set`; details live in the linked artifacts and in Workbook entries.

## Purpose

A Claude Code plugin (`workbook`) that gives Claude a project memory that compounds: small typed entries with provenance, scope and lifetime, compiled into CLAUDE.md, path rules, skills and guard hooks. Built for the hackathon "Never say it twice" (scored on six jobs on an unseen project; spec in `docs/challenge/brief.md`).

## Current state

Release 0.2.0 on main, plugin revision `d53fc04` (fallback: the earlier release candidate, commit `744ea2f`). Final hardening ported from Astra C4.2: a vanished store is recovered from its copy, repair keeps no archive, exceptions follow the rule revision. Final Sonnet eval on `d53fc04` with the corrected (behavioural) CSV grader: populated 103/103, empty 102/102; Opus subset 37/37 (`docs/eval/experiments.md`, C5). Demo videos filmed from one real take: `demo/video/` (A 2:50, C 1:09). Eligibility of other AI models confirmed by the owner through the hackathon group (`docs/provenance.md`).

## Map

- Plugin: `solution/` (CLI `solution/bin/wb`, `solution/hooks/`, `solution/lib/`, `solution/skills/`)
- Project knowledge: `.workbook/entries.json` (`wb list`, `wb find`); rules and constraints are entries, not text here
- Challenge spec: `docs/challenge/brief.md`; platform research: `docs/research/capabilities.md`
- Concept: `docs/design/concept.md`; decisions D1–D23: `docs/design/decisions.md`
- Evaluation: `docs/eval/strategy.md`, `docs/eval/experiments.md`, `docs/eval/discoveries.md`; harness `evals/` (`evals/README.md`, field trials `evals/field.py`)
- Demo: `demo/harbor` (fixture), `demo/new-take` (copy a take), `demo/rehearse.py` (headless rehearsal), `demo/recording/` (screen recording and edit), videos `demo/video/`; runbook `docs/demo/recording-runbook.md`, evidence `docs/demo/rehearsals.md`
- Contributions and methods: `docs/provenance.md`
- Hand-in: `README.md`; checks `./check`; try on another project `./try-plugin <folder>`
- Handoff notes: `docs/handoff/2026-12-09-final-sprint-handoff.md`

## Workflow

Each checkpoint ends with: `./check` green, unit tests green, eval run recorded in `docs/eval/experiments.md`, `code-review` on the diff, Workbook updated, pushed. Merge to `main` after each verified checkpoint. Iterate evals on Sonnet, spot-check on Opus.

## Next steps

1. Owner reviews the two videos in `demo/video/` and submits.
2. Owner decides when to make the repository public (it stays private until then).
3. Later scope: version/lockfile end conditions, entry-local aliases, family pages, re-surfacing after revision, Recipes.
