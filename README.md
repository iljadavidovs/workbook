# Workbook: project memory for Claude Code

Workbook is a Claude Code plugin. It keeps what your team decides while you work with Claude: rules, decisions, constraints and lessons from failures. Each one is saved as a small **Entry** that records who said it, when and why, and also where it applies and when it stops applying. Workbook then compiles the Entries into the files Claude Code already loads, so the next session starts out knowing them.

> Status: work in progress for the "Never say it twice" hackathon. The challenge brief is in [`docs/challenge/brief.md`](docs/challenge/brief.md).

## What it does

| Job | How |
|---|---|
| Remember decisions with who, when and why | When you state a rule or decision, even in passing, a hook asks Claude to record it with `wb remember "..." --why "..."`. The author defaults to your git user and the date is recorded. |
| Know when a rule stops applying | An Entry can carry an end condition: `--until-merged BRANCH`, `--until-date`, or `--until-gone PATH`. At session start, Workbook checks these with git and the file system, ends Entries whose condition is met, and points out instruction lines that name files which have moved (it follows the rename in git). A rule for a folder that git shows was renamed moves with it; `--until-merged` also watches `origin/<branch>`; a folder rule that hasn't applied to any change for 10 sessions is offered for retirement. |
| Apply a rule only where it belongs | With `--paths src/legacy/`, an Entry becomes `.claude/rules/workbook-<id>.md` with `paths:` frontmatter, so Claude Code loads it only when matching files are touched. One line in the CLAUDE.md block names where such rules exist, so "what are our rules?" still finds them (`wb list`). |
| Learn from failures | Failed commands are logged in a journal. At the end of the turn, Claude is asked whether the failure taught a lesson worth keeping, such as the right test command. |
| Keep instructions clean | `wb remember` refuses to add a near-duplicate, also of lines in files CLAUDE.md imports with `@`. It shows the similar lines and asks for `--replaces <id or FILE:LINE>`, which replaces the old line instead of adding to it. |
| Block a repeatedly broken rule | The first time in a session Claude writes under a scoped rule, it is shown the rule: as a note for rules about how to write there, as a stop for rules that forbid touching the files. After 2 violations the rule blocks edits; `--enforce block` blocks them from the start. When you ask for an exception, Claude runs `wb allow <id> --why "<your words>"`: edits pass in that session for 10 minutes and the rule stays. `wb forget <id> --why ...` removes the rule for good. |

## Install

```bash
claude plugin marketplace add iljadavidovs/workbook
```

```bash
claude plugin install workbook@workbook
```

Or try it without installing, from a clone of this repo:

```bash
./try-plugin /path/to/your/project
```

You need Python 3.9 or later. Workbook uses only the standard library, so there is nothing else to install.

## What it writes, and where

All of it goes inside your project:

- `.workbook/entries.json`: the Entries, including ended ones, which are kept as history. Commit it.
- `.workbook/local/journal.jsonl`: the session journal (cues and failures). It is ignored by git through `.workbook/.gitignore`.
- `CLAUDE.md`: a managed block between `<!-- workbook:begin -->` and `<!-- workbook:end -->`. Workbook regenerates the block and never edits other lines, except one you name with `--replaces`.
- `.claude/rules/workbook-<id>.md`: the path-scoped rules.

## Secrets

Everything Workbook writes passes through a scrubber first. It catches known token shapes, `key = value` lines whose key sounds secret, and secret values from the project's `.env` files, and puts `[secret]` in their place. `wb remember` refuses any Entry that contains a secret, and asks you to record where the secret is kept instead.

## Network and model calls

None. The hooks and `wb` run locally with Python and git. Workbook does not call a model itself: the Claude session you are already running does the recording, through the `wb` command.

## Evidence

The eval harness is in [`evals/`](evals/README.md) and every run is logged in [`docs/eval/experiments.md`](docs/eval/experiments.md). On 12 multi-session scenarios with Sonnet, plain Claude Code passes 38 of 52 checks. With Workbook it passes 52 of 52, starting from an empty store or a populated one, at 5–9% extra cost.
