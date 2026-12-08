# C3: lifetimes, staleness and enforcement, measured and merged

**Their words:**

> Excellent progress! I particularly like the selective context injection and the fact that the plugin doesn't require additional model calls.
>
> Proceed with C3.

**What I did:**

- I added three eval scenarios where knowledge stops being true or must bend: a rule that ends when a file is deleted (j2-gone), a rule for a folder that gets renamed (j2-moved), and a firm rule with one exception the user asks for (j6-override). I added a VAT constant to the fixture for them.
- I extended the plugin, still without any model call. Rules follow their code when git shows a rename, with the text and the reason rewritten and the history kept. Entries that name deleted files are reported at session start. `--until-gone` is in the cue. A new `wb allow` gives an exception the user asked for, and the rule stays.
- Evals found one real plugin bug: an exception leaked into the next session. I bound exceptions to the session that asked for them. They also found a harness bug (two runs collided on the results folder) and three grader issues, each fixed and recorded.
- I ran a code review of the C3 changes: 7 findings, all fixed, with regression tests (35 unit tests pass).
- Official C3 run, Sonnet, 15 scenarios: plain Claude Code 51/70, plugin with an empty store 70/70 (+8% cost), with a populated store 70/70 (+5%). Opus spot-check: 19/23 to 22/23.
- I recorded every run in docs/eval/experiments.md, updated WORKBOOK.md and the README, then committed, pushed and fast-forwarded `main`.

**Files changed:** solution/lib/workbook/ (cli.py, hooks.py, lifecycle.py, render.py), tests/test_workbook.py, evals/ (fixture.py, scenarios.py, run.py, results/), docs/eval/experiments.md, WORKBOOK.md, README.md, .worklog/

**Where it stands:** C3 is done and merged to `main`. Next is C4: dogfooding, retiring unused entries, trying it on a real project.
