# Evals

Multi-session scenarios for the six jobs, played on `tinyshop`, a generated fixture project (`fixture.py`). Strategy: `docs/eval/strategy.md`. Experiment log: `docs/eval/experiments.md`.

```bash
python3 evals/run.py --list                      # scenarios
python3 evals/run.py --arm vanilla -j 4          # no plugin
python3 evals/run.py --arm empty -k j4           # plugin, empty store, ids containing "j4"
python3 evals/run.py --arm populated             # plugin, store seeded from each scenario's `seed`
```

- Each scenario runs in a fresh temp copy of the fixture, **outside** this repo, with `try-plugin`-style isolation (project/local settings only, auto memory and connectors off) and `--permission-mode bypassPermissions` (the final round's person "accepts every change").
- Turns inside a session resume each other (`--resume`); sessions are separate Claude sessions.
- Checks are deterministic: file state, tool calls and errors from the stream-json transcript, AST checks on Python files. Every scenario also has a hard check that the per-scenario canary secret was persisted nowhere (project files and `~/.claude/plugins/data`).
- Output: `evals/results/<stamp>-<arm>/summary.{md,json}` is committed; transcripts (`*.jsonl`) are gitignored because they can hold the canary.
- Plugin arms export `WORKBOOK_TRACE=<results>/<scenario>/trace.jsonl` so the plugin can log what it injected and blocked.
- Known limit: parallel scenarios (`-j`) share `~/.claude` and the plugin data folder. The plugin must key its machine-local state by project path; use `-j 1` when debugging cross-talk.

## Knowledge Compounding Benchmark

`python3 evals/compound.py --reps 1` runs the same five unseen tasks in fresh sessions across six arms: vanilla, empty Workbook, flat `CLAUDE.md`, Workbook, and large variants of the last two. Method and results are in `docs/eval/compounding.md`.
- `--summarize <results.json …>` prints the tables.
- `--regrade <results.json>` grades a run's kept project folders again with the current graders. It writes `regraded.json` and leaves the original as it was.

## Field trials

`evals/field.py` plays a realistic, ungraded workday on a real project (a public repo at a pinned commit, or this
repo) with and without the plugin, and writes `results/<stamp>-field-<trial>-<arm>/report.md`: prompts, answers,
every `wb` command, what the hooks injected, and the instruction files at the end.

    python3 evals/field.py --list
    python3 evals/field.py itsdangerous --arm empty            # safe tools: the project's code is never run
    python3 evals/field.py workbook --arm empty --tools all    # this repo (own code)
