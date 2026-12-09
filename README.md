# Workbook: project memory for Claude Code

**Tell Claude once. The next session knows: what was decided, why, where it applies, and when it stops applying.**

Workbook is a Claude Code plugin. While you work, it keeps your team's decisions, rules, constraints and lessons from failures. Each is a small **Entry** recording who said it, when and why, where it applies, and when it ends. Workbook compiles the Entries into the files Claude Code already loads (`CLAUDE.md`, path-scoped rules, guard hooks), so every new session starts out knowing them.

Built for the "Never say it twice" hackathon ([brief](docs/challenge/brief.md)).

## What it does

- **Remembers what was agreed, and why.** Say a decision in passing ("from now on printed tickets use four digits: the scanner reads a fixed-width field") and Claude records it with your name, the date and the reason. Questions never trigger it.
- **Applies a rule only where it belongs.** A rule for `src/legacy/**` loads when Claude works in `src/legacy/`, and nowhere else. Related entries are grouped in **families**: one line in `CLAUDE.md`, with the details loaded on demand.
- **Knows when a rule stops applying.** A rule can end when a branch merges, a date or moment passes, or a file is removed. It follows its folder when git shows a rename. A new convention replaces the old one, and the history is kept.
- **Learns from what went wrong.** Failed commands are kept as sanitized templates. A failure that shows how the project really works becomes a lesson, so the next session runs the right thing first.
- **Keeps the instructions clean.** It won't add a near-duplicate or a contradiction. Instead it shows the related lines, including hand-written ones in `CLAUDE.md`, and asks how the new rule relates to them.
- **Stops a rule being broken again.** A "don't touch" rule stops the write before it happens: Edit, Write, shell redirections, `sed -i`, `cp`, `mv`, `tee` and formatters. When you ask for an exception, Claude grants it for that session only, and the rule stays.

### A living `WORKBOOK.md`

`WORKBOOK.md` is a slim orientation page: what the project is, where it stands, where things live, how work is done, what comes next. Claude writes it one section at a time (`wb map set "<Section>" "<text>"`). After a session that really changed the project, Claude is asked to update the affected section. Rules stay Entries; the map only points to them. A `WORKBOOK.md` you keep by hand is never changed (`wb map adopt` hands it over).

## Install

```bash
claude plugin marketplace add iljadavidovs/workbook
```

```bash
claude plugin install workbook@workbook
```

Requirements: Python 3.9 or later and git. Workbook uses only the Python standard library. It is tested on Linux; macOS works but has had less testing.

To try it on a project without installing, run this from a clone of the repository:

```bash
./try-plugin /path/to/your/project
```

The repository is private until publication, so the marketplace install has not yet been tested from GitHub. The plugin was validated with `claude plugin validate`, `--plugin-dir` and `./try-plugin`.

Claude runs `wb` itself, guided by the plugin's Skill. You can run it too:
- `wb list`: everything active, with who, when and why;
- `wb show <id>`: one entry or a family;
- `wb find <words>`: the entries relevant to a task;
- `wb forget <id> --why "…"`: end a rule; it stays in history.

## Privacy and architecture

- **No network or model calls.** The hooks and `wb` run locally with Python and git. Matching, lifecycle checks and rendering are deterministic: no model, no embeddings, no service. Your existing Claude Code session reads what Workbook adds to its context and decides what to record by calling `wb`. That context goes only where your session already sends its context.
- **Never keeps a secret.** Everything written passes through a scrubber: known token shapes, secret-looking values, the values in the project's `.env*` files. Input containing a secret is refused, and Claude records where the secret lives instead (`the token is in $STAGING_TOKEN`).
- **Everything stays in your project:**
  - `.workbook/entries.json` (the source of truth; commit it);
  - one managed block in `CLAUDE.md`;
  - `.claude/rules/workbook-<id>.md`;
  - optionally `WORKBOOK.md`;
  - a local journal that git ignores.

  Outside the project, Workbook writes one `PATH` line to the session's environment file.
- **Safe by construction:**
  - One transactional write path (lock, reload, scrub, atomic write, backup).
  - Guards keep working from the last good copy if the store is damaged.
  - Hooks that fail stay quiet instead of breaking a session.
  - Workbook only rewrites files it generated itself.

## Demo

Two short videos, filmed from one real Claude Code take on the demo app Harbor (captions only; sped-up parts are labelled):
- **[The next shift](demo/video/workbook-A-the-next-shift-polished.mp4)** (2:52). A rule said in passing is applied in a new session with its reason. A temporary hold blocks an edit until its file is removed. A changed convention replaces the old rule, and the history is kept.
- **[I told it once](demo/video/workbook-C-i-told-it-once-polished.mp4)** (0:56). The same story, starting from the payoff.

The first cuts of the same take are in [`demo/video/`](demo/video/). To try the story yourself:

```bash
demo/new-take /tmp/harbor-take
```

```bash
./try-plugin /tmp/harbor-take
```

The prompts are in [`docs/demo/recording-runbook.md`](docs/demo/recording-runbook.md). `demo/rehearse.py` plays them headless.

## Evaluation

| Benchmark | Claude Code | Empty Workbook | Populated Workbook |
|---|---:|---:|---:|
| Functional checks | 79/102* | **102/102** | **103/103** |
| Unseen tasks | 60% | 60% | **100%** |

\* *Functional checks:* 18 multi-session scenarios covering the six jobs, run on Sonnet. Graders read the transcripts and files. The Workbook columns are the final build `d53fc04`. The Claude Code column is the historical baseline from the previous revision (C4.1), which was not re-run. *Unseen tasks:* a separate protocol, the Knowledge Compounding Benchmark. Five tasks never seen before, run in fresh sessions, three runs each, graded by running the code. "Populated" means the project's accumulated knowledge is stored as Workbook entries.

The unseen-tasks row comes from a 90-run experiment. It also compared the same knowledge written as a well-organised `CLAUDE.md`. The accumulated knowledge is what improved correctness: without it, Claude added VAT to prices that already included it, and edited a file frozen on main. With the same knowledge, Workbook matched the organised `CLAUDE.md`, at some extra inference cost. Its distinguishing value lies elsewhere: acquiring that knowledge from conversation, then maintaining, scoping and enforcing it.

Also tested: 37/37 checks on the hardest scenarios with Opus, and 183 passing unit tests (`python3 -m unittest discover -s tests`). The methods, every run, the alternative configurations, costs and limits are documented in:
- [`docs/eval/experiments.md`](docs/eval/experiments.md);
- [`docs/eval/compounding.md`](docs/eval/compounding.md).

## Limits

- Shell writes are judged from the command text. A program that writes files some other way is not covered.
- Discovery matches words, identifiers, terms and a small alias table, not meaning. A pure paraphrase with no shared words may not be found.
- End conditions are a merge, a date or moment, a file going away, and review when evidence changes. Conditions based on versions or lockfiles are not shipped.
- On Windows, concurrent sessions are not serialised (writes stay atomic).

## How it was built

Built in Claude Code sessions in this repository; the work log is in `.worklog/`. The final integration reused code from independent candidate implementations by other AI models, which the hackathon group confirmed are allowed. [`docs/provenance.md`](docs/provenance.md) lists what came from where and how it was checked.

The repository is organised as follows:
- `solution/`: the plugin.
- `tests/`: unit and regression tests.
- `evals/`: the harnesses.
- `docs/`: design, evaluation and demo.
- `demo/`: Harbor and its scripts.
- `WORKBOOK.md`: this project's own map, kept with `wb map`.
