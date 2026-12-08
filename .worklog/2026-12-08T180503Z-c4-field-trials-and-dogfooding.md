# C4: field trials, dogfooding, extensions from real use

**Their words:**

> Excellent! Proceed with C4. I'm particularly interested in what we discover through actual usage and how the remaining extensions emerge from the existing architecture.

> Try again

**What I did:**

- I built `evals/field.py`, an ungraded field-trial runner. It plays a realistic five-session workday on a real project with and without the plugin, and writes a report of answers, `wb` commands, hook injections and instruction files. I ran it on pallets/itsdangerous at a pinned commit and on this repository.
- My first check ran a downloaded project's tests directly, and it was denied as against the rules for untrusted downloads. So field trials on third-party repos use a safe tool list that never runs the project's code. Execution happens only on our own repo.
- From real use I found and fixed: friction (a stop on an unrelated edit, now a note for content rules), folder rules invisible to "what are our rules?" (now an index line), `--until-merged` ignoring remote branches and branches created later, files imported with `@WORKBOOK.md` not checked for duplicates, "stdlib" vs "standard library" and long lines missing duplicates (now clause, coverage and stem matching), and a reminder that undid a correct duplicate refusal (now settled per session). I also built retirement of unused folder rules on top of the journal.
- I did not enable the plugin in this repo's `.claude/settings.json`. A helper agent I asked looked up the docs and reported that cloud sessions don't load plugins declared by a repo; locally, the change would quietly affect anyone who opens the repo.
- I ran a code review of the C4 changes: 7 findings, all fixed. 45 unit tests pass.
- The first official run was cut short by a worker restart, so I discarded it. After "Try again", I re-ran it: plain Claude Code 53/70, plugin with an empty store 68/70, with a populated store 70/70, Opus subset 27/27. The 2 misses are j6-generated's known precondition: Claude did it right on its own, so the rule was never stated.
- The repo check flagged a placeholder credential URL in a field report. I now pass field reports through the plugin's scrubber.
- I updated docs/eval/experiments.md, WORKBOOK.md, README.md and evals/README.md, then committed, pushed and fast-forwarded `main`.

**Files changed:** solution/lib/workbook/ (cli.py, core.py, hooks.py, lifecycle.py, render.py), tests/test_workbook.py, evals/field.py, evals/README.md, evals/results/ (summaries, field reports), .gitignore, docs/eval/experiments.md, WORKBOOK.md, README.md, .worklog/

**Where it stands:** C4 is done and merged to `main`. Next is C5: security review, final README, demo and video script, and merging. Making the repo public is the user's call.
