# Project Workbook

<!-- workbook:map: sections are kept with `wb map set`; edit freely, keep this line -->

> Entry point for any session. Slim project map kept with `wb map set`; details live in the linked artifacts and in Workbook entries.

## Purpose

A Claude Code plugin (`workbook`) that gives Claude a project memory that compounds: small typed entries with provenance, scope and lifetime, compiled into CLAUDE.md, path rules, skills and guard hooks. Built for the hackathon "Never say it twice" (scored on six jobs on an unseen project; spec in `docs/challenge/brief.md`).

## Current state

C0–C4.1 done (concept, eval harness, plugin, field trials, audit fixes). Integration of C4.2/C4.3 is on branch claude/sharp-einstein-38n691: Neon C4.2 hardening, Astra reporting and relevance ports, exact end moments, and this project map. The Harbor recording rehearsal (run 2) passed all ten steps on the integrated build. The Harbor demo fixture is in `demo/harbor` (pristine recording fixture: never edit it; takes are copied outside the repo with `demo/new-take`).

## Map

- Plugin: `solution/` (CLI `solution/bin/wb`, `solution/hooks/`, `solution/lib/`, `solution/skills/`)
- Project knowledge: `.workbook/entries.json` (`wb list`, `wb find`); rules and constraints are entries, not text here
- Challenge spec: `docs/challenge/brief.md`; platform research: `docs/research/capabilities.md`
- Concept: `docs/design/concept.md`; decisions D1–D23: `docs/design/decisions.md`
- Evaluation: `docs/eval/strategy.md`, `docs/eval/experiments.md`, `docs/eval/discoveries.md`; harness `evals/` (`evals/README.md`, field trials `evals/field.py`)
- Demo: `demo/harbor` (fixture), `demo/new-take` (copy a take), `demo/rehearse.py` (headless rehearsal)
- Hand-in: `README.md`; checks `./check`; try on another project `./try-plugin <folder>`
- Handoff notes: `docs/handoff/2026-12-09-final-sprint-handoff.md`

## Workflow

Each checkpoint ends with: `./check` green, unit tests green, eval run recorded in `docs/eval/experiments.md`, `code-review` on the diff, Workbook updated, pushed. Merge to `main` after each verified checkpoint. Iterate evals on Sonnet, spot-check on Opus.

## Next steps

1. Final eval run, recorded in `docs/eval/experiments.md`.
2. Recording runbook for the Harbor demo (`demo/rehearse.py`, takes via `demo/new-take`).
3. README for hand-in.
4. Merge to `main`; ask the owner before making the repo public.
