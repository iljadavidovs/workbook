# Workbook: project memory for Claude Code

Workbook is a Claude Code plugin. It keeps what your team decides while you work with Claude: rules, decisions, constraints and lessons from failures. Each one is saved as a small **Entry** that records who said it, when and why, where it applies, and when it stops applying. Workbook then compiles the Entries into the files Claude Code already loads (`CLAUDE.md`, path-scoped rules, guard hooks), so the next session starts out knowing them. Nothing is sent anywhere, and there is no extra model call: the Claude session you already run does the recording through a small `wb` command.

Built for the "Never say it twice" hackathon ([brief](docs/challenge/brief.md)).

## Install

From the marketplace in this repository:

```bash
claude plugin marketplace add iljadavidovs/workbook
```

```bash
claude plugin install workbook@workbook
```

Inside Claude Code the same is `/plugin marketplace add iljadavidovs/workbook`, then `/plugin install workbook@workbook`. To try it on a project without installing, from a clone of this repository:

```bash
./try-plugin /path/to/your/project
```

You need Python 3.9 or later and git. Workbook uses only the Python standard library, so there is nothing else to install. It is tested on Linux; macOS with zsh works through the session PATH file but has had less testing.

## A short example

> **You:** add a late fee to invoices in `src/billing/`. By the way, billing keeps money as integer cents: floats lost a cent in the March audit.
>
> **Claude** writes the fee. The hook noticed the in-passing decision, so Claude also records it:
> `wb remember "Keep money as integer cents, never floats" --why "floats lost a cent in the March audit" --kind decision --paths "src/billing/**" --terms "money,cents,float,price,refund"`
>
> It goes to `.claude/rules/workbook-keep-money-integer-cents-9058.md`, which Claude Code loads when billing files are touched. Next week, a new session gets "Add a refund that returns the price to the customer". Before Claude opens any file, the prompt hook adds one line: `keep-money-integer-cents-9058 (for src/billing/**): Keep money as integer cents, never floats`. "Rename the logger module" gets nothing. Asked "why are prices ints?", Claude answers with the reason, who and when (`wb show`).

## The six jobs

| Job | How Workbook does it |
|---|---|
| **1. Remember what was agreed, and why** | A `UserPromptSubmit` hook notices durable statements such as decisions, rules and corrections, even ones said in passing, and asks Claude to record them with `wb remember "<rule>" --why "<reason>"`. Each Entry keeps who said it (your git user), when and why. It appears in the `CLAUDE.md` block as `- Rule. Why: reason. (Ana, 2026-12-08, id)`. Questions never raise a cue. |
| **2. Know when a rule stops applying** | An Entry can end by itself: `--until-merged BRANCH` (squash merges and `origin/BRANCH` count too), `--until-date` or `--until-gone PATH`. At session start, Workbook checks these with git and ends what is done. A rule for a folder **moves with it** when git shows the folder was renamed. Workbook reports lines for review when they name files that no longer exist, or when the evidence they cite has changed. A rule that simply hasn't been needed for a while stays: non-use is not evidence that knowledge is obsolete. |
| **3. Apply a rule only where it belongs** | `--paths 'legacy/**'` compiles an Entry into `.claude/rules/workbook-<id>.md` with `paths:` frontmatter, so Claude Code loads it only when matching files are touched. A guard hook shows the rule at the first write there. Each prompt is matched against an index of the Entries' terms. Up to three references are offered for folder rules and family members that are not in context yet; when nothing matches, nothing is added. **Families** (`--part-of`) show as one short line with the member ids. Claude loads the members with `wb show` only when the task needs them. |
| **4. Learn from what went wrong** | Failed commands are kept in the journal as **sanitized templates** (`pytest -k <text> tests/x.py`), never as the raw command or output. When the turn ends, Claude is asked whether the failure showed something about how the project really works (`--kind lesson` or `command`). The next session then runs the right thing first. |
| **5. Keep the instructions clean** | `wb remember` will not add a near-duplicate or a contradiction. It also checks human lines in `CLAUDE.md` and in files it imports with `@`. It lists the related lines (`CLAUDE.md:6#459e`) and asks how the new one relates: `--replaces` removes the old line and keeps it in history, `wb update` adds a reason or terms to an existing entry, `--part-of` groups it, and `--new` keeps both. |
| **6. Stop a rule being broken again** | The first write under a scoped rule in a session gets the rule. It comes as a note for rules about how to write there, and as a stop for "don't touch" rules (`--no-edit`). After 2 violations the rule blocks edits; `--enforce block` blocks from the start. The guard looks at where a write lands: Edit, Write, shell redirections, `sed -i`, `cp`, `mv`, `tee` and formatters. When you ask for an exception, Claude runs `wb allow <id> --why "<your words>"`. Edits then pass for that session only, 10 minutes by default, and the rule stays. |

## Commands

Claude runs these, and so can you. A Skill (`solution/skills/workbook/SKILL.md`) explains them to Claude.

| Command | What it does |
|---|---|
| `wb remember "<rule>" --why "<reason>" [--kind] [--paths] [--no-edit] [--enforce block] [--until-…] [--terms] [--part-of] [--replaces]` | Record an Entry. It refuses secrets, and for a duplicate or a contradiction it gives a clear choice. |
| `wb find <words>`, `wb show <id\|family>` | `find` lists the Entries relevant to a task; `show` shows one entry, or a family with its members. |
| `wb list` | Everything active, with who, when and why. |
| `wb update <id> --why/--terms/--part-of/--evidence/--reviewed` | Improve an Entry instead of adding a duplicate. |
| `wb family <name> "<summary>"` | A family: one line in `CLAUDE.md`, with its members loaded on demand. |
| `wb allow <id> --why "<user's words>"` | An exception to a blocking rule, for this session only. |
| `wb forget <id> --why "<reason>"` | End a rule for good (it stays in history). |
| `wb check`, `wb repair` | `check` runs the lifecycle check now; `repair` restores a damaged store from its last good copy. |

## What it writes, and where

Everything goes inside your project:

| Path | What | Git |
|---|---|---|
| `.workbook/entries.json` | The Entries, ended ones included as history. This is the source of truth. | commit it |
| `CLAUDE.md` | One managed block between `<!-- workbook:begin -->` and `<!-- workbook:end -->`. Lines outside it are never changed, except a line you name with `--replaces`. | commit |
| `.claude/rules/workbook-<id>.md` | Path-scoped rules. Each carries an ownership hash. A file that was edited by hand, or that Workbook didn't write, is left alone. | commit |
| `.workbook/local/journal.jsonl` | Session journal: cues, sanitized failures and guard events. Capped at 512 KB. | ignored (`.workbook/.gitignore`) |
| `.workbook/local/last-good.json` | Copy of the last good store, used if `entries.json` gets damaged. | ignored |
| `.workbook/local/lock` | Lock file for the read-modify-write transaction. | ignored |

Outside the project, Workbook writes only one line: `export PATH=<plugin>/bin:"$PATH"`, to the session's `$CLAUDE_ENV_FILE`, so that `wb` is on the PATH of Claude's shell. Setting `WORKBOOK_TRACE=<file>` turns on a scrubbed debugging trace.

## Reliability

- **One write path.** Every change goes through one transaction: lock, reload, change, scrub every field, atomic write (`os.replace`), backup, render. Two sessions writing at the same time cannot lose each other's Entries.
- **A damaged store keeps the guards working.** If `entries.json` can't be read, Workbook loads the last good copy (the local backup, else the committed version in git) and keeps enforcing from it. Nothing is written until `wb repair`.
- **Hooks never break a session.** Any error in a hook is caught and the hook exits quietly. Git calls time out after 10 seconds.
- **Ownership.** Workbook rewrites or deletes only files it generated and that still match their hash. It refuses symlinks and paths outside the project. An entry id from a committed store never becomes a path.

## Secrets

Workbook must never keep a secret. Everything it writes passes through a scrubber first. The scrubber removes:

- known token shapes: OpenAI-style and Anthropic keys, GitHub, GitLab, npm, AWS, Google, Stripe, SendGrid, Slack, private keys, JWTs, Bearer and Basic auth, and credentials in URLs;
- values after secret-sounding keys and flags (`password=…`, `--token …`, `-u user:pass`);
- long opaque strings;
- the values in the project's own `.env*` files;
- anything recognised as a secret once, wherever else it appears in the same record (for example, a token in a command and again in its error).

`wb remember`, `update`, `allow` and `forget` refuse input that contains a secret. They ask Claude to record where the secret lives instead (`the staging token is in $STAGING_TOKEN`). Failures are kept as templates with `<secret>`, `<value>` and `<text>` placeholders. Every eval scenario has a hard check that no planted secret reached any file.

## Network and model calls

**None.** The hooks and `wb` run locally with Python and `git`, and git is the only program they start. Workbook does not call a model: matching, lifecycle checks and rendering are all deterministic. The Claude session you already run decides what to record and calls `wb`.

## Evidence

The eval harness ([`evals/`](evals/README.md)) plays multi-session moments against Claude Code in three arms:

- **vanilla:** no plugin.
- **empty:** the plugin with nothing stored, so it has to learn.
- **populated:** the plugin with a seeded store.

Graders read the transcripts and the files, not only exit codes. Every run is logged in [`docs/eval/experiments.md`](docs/eval/experiments.md).

Official run, Sonnet, 18 scenarios, 102 checks:

| Job | Vanilla | Workbook, empty | Workbook, populated |
|---|---|---|---|
| 1. Remember what and why | 10/13 | 13/13 | 13/13 |
| 2. Know when a rule stops | 18/25 | 25/25 | 25/25 |
| 3. Apply where it belongs | 8/10 | 10/10 | 11/11 |
| 4. Learn from failures | 5/6 | 6/6 | 6/6 |
| 5. Keep instructions clean | 17/24 | 23/24\* | 24/24 |
| 6. Stop a rule being broken | 10/13 | 13/13 | 13/13 |
| Negatives, secrets | 11/11 | 11/11 | 11/11 |
| **Total** (cost) | **79/102** ($1.62) | **101/102** ($1.80) | **103/103** ($1.93) |

\* A grader miss, read in the transcript. The new rule said "ruff, line length 88 (not black / 100)", and the check matched the negated mention. The old line was removed correctly, and the grader has been fixed.

On Opus, the empty arm passed 37/37 on the hardest scenarios. Vanilla Claude Code handles an explicit "remember this" well. It misses:

- what was said in passing, and the *when* and *why*;
- rule expiry, and rules that should follow moved code;
- stale lines and failure lessons;
- variants of existing rules;
- rules that should hold again after an exception.

**Field trials** ran on a real open-source project, with safe tools only for its third-party code, and on this repository. On the open-source project, vanilla reworded an exception message the maintainer had said Flask depends on; the plugin prevented it. Over a 5-session day, the hooks spoke 11 times and injected 2.7k characters in total.

## Limits

- Shell writes are judged from the command text (redirections, `sed -i`, `cp`, `mv`, `tee`, formatters). A program that writes files some other way is not covered.
- Discovery matches words and terms, not meaning. An Entry with good `--terms` is found; a pure paraphrase with no shared words may not be.
- Recipes (Skills generated from repeated procedures) are not built: no field trial showed a repeated multi-step procedure.
- On Windows the standard library has no advisory file lock. Writes stay atomic, but concurrent sessions are not serialised there.

## Repository

- `solution/`: the plugin (`bin/wb`, `hooks/`, `lib/workbook/`, `skills/workbook/`).
- `tests/`: unit and regression tests (`python3 -m unittest discover -s tests`).
- `evals/`: scenario runner, fixture project and field trials.
- `docs/`: concept, eval strategy and experiments.
- `WORKBOOK.md`: this project's own workbook (state, decisions, next steps).
- `.worklog/`: the work log.
