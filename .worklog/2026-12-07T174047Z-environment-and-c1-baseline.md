# Environment configuration and C1: eval harness and Vanilla baseline

## Their words

I like the proposed direction, particularly the knowledge-compiler concept and the Session Workbook lifecycle.

1. Rename the plugin to `workbook`.
2. Handle commits and merges to `main` autonomously after verifying each major checkpoint.
3. Let's use our included Claude capacity for now, without additional expenditure. We can reconsider if necessary.
4. Keep the repository private until we're ready to publish.
5. I agree with the proposed concept. Let's allow the architecture to evolve naturally through implementation, experimentation and actual usage.


Proceed with the environment configuration and C1.

## What I did

- I renamed the plugin to `workbook` in `plugin.json` and `marketplace.json`, set the marketplace owner and description, and added a `.gitignore`. Both manifests validate cleanly.
- I checked how headless runs behave here: `bypassPermissions` works, and a failing Bash command shows up as `is_error` in stream-json. I also found two environment variables that would load extra CLAUDE.md files into eval runs; the runner removes them.
- I built the eval harness: `evals/fixture.py` (an invented `tinyshop` project with a trap per job and a canary secret made at run time), `evals/run.py` (isolated multi-session runner with deterministic graders and cost/token metrics) and `evals/scenarios.py` (12 scenarios: two for job 1, two for job 2, one each for jobs 3, 4 and 6, two for job 5, two secrets, one negative).
- I ran the Vanilla arm several times. The first run scored high because Claude could infer most "memory" from the code, and because my graders had bugs. I read the transcripts, revised the scenarios so the knowledge can't be inferred from code, and fixed the graders. Each step is recorded in `docs/eval/experiments.md`.
- I ran the built-in code-review skill (medium) on `evals/`. I reviewed the code myself in this conversation, without helper agents. It reported 8 findings. I fixed 7 and documented 1 as a known limit, then reran the baseline.
- Official baseline B1: 40/52 checks (28/40 behavioural plus 12 setup checks), $1.02 list price for the whole suite on Sonnet.
- I updated the Workbook (state, agreed decisions, discoveries, next steps for C2), committed, and merged C1 into `main`.

## Files changed

- .gitignore
- .claude-plugin/marketplace.json
- solution/.claude-plugin/plugin.json
- evals/README.md, evals/fixture.py, evals/run.py, evals/scenarios.py
- evals/results/*/summary.md and summary.json (6 runs)
- docs/eval/experiments.md
- WORKBOOK.md

## Where it stands

Done: C1 is complete and merged to `main`. The repo is still private, as asked. Next is C2 (the plugin MVP), which waits for their go-ahead.
