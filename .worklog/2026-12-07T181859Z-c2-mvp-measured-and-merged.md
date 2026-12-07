# C2: plugin MVP built, measured, reviewed, merged

**Their words:**

> Great progress!
>
> Proceed with C2.

> Continue

**What I did:**

- I built the plugin MVP in `solution/`: an Entry store, the `wb` command (remember, list, forget, check), a secret scrubber on every write, hooks (lifecycle at session start, decision cues, failure journal, end-of-turn review, path-rule briefing and block ladder), and projections into a CLAUDE.md block and `.claude/rules/workbook-*.md`.
- I ran the empty and populated arms several times, read the transcripts and fixed the plugin bugs they showed: cues on questions, an over-eager `.env` scrub, missed failures, rule wording.
- I ran an Opus spot-check on 5 scenarios: vanilla 20–21/24, with the plugin 24/24.
- I ran a code review of `solution/`: 9 findings. I fixed all of them and added regression tests (27 unit tests pass).
- I re-ran both plugin arms after the fixes: empty 51/52, populated 52/52. The one miss was a grader bug ("dated" not accepted as stating when), which I fixed.
- I recorded every run in `docs/eval/experiments.md`, updated WORKBOOK.md for C2, and replaced README.md with a first plugin README so `./check` passes.
- I committed, pushed the branch and fast-forwarded `main` to it, as agreed for verified checkpoints.

**Files changed:** solution/ (lib/workbook/*.py, hooks/, bin/wb), tests/test_workbook.py, evals/scenarios.py, evals/run.py, evals/results/ (summaries), docs/eval/experiments.md, WORKBOOK.md, README.md, .worklog/

**Where it stands:** C2 is done and merged to `main`. Next is C3: harder scenarios for lifetimes, staleness and enforcement.
