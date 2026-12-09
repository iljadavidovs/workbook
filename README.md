# Workbook: project memory for Claude Code

Workbook is a Claude Code plugin. It keeps what your team decides while you work with Claude: rules, decisions, constraints and lessons from failures. Each one is saved as a small **Entry** that records who said it, when and why, where it applies, and when it stops applying. Workbook then compiles the Entries into the files Claude Code already loads (`CLAUDE.md`, path-scoped rules, guard hooks), so the next session starts out knowing them. Workbook itself sends nothing anywhere and makes no model call: the Claude session you already run decides what to record, through a small `wb` command. A slim project map, `WORKBOOK.md`, gives each new session its orientation.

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

The marketplace install has not yet been tested from GitHub: the repository is private until publication. The plugin itself was validated with `claude plugin validate`, `--plugin-dir` and `./try-plugin`.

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
| **2. Know when a rule stops applying** | An Entry can end by itself: `--until-merged BRANCH` (squash merges and `origin/BRANCH` count too), `--until-date` (a date ends when its day begins, UTC; a deadline at a time is given as a moment, `2026-12-09T08:00Z`) or `--until-gone PATH`. At session start, Workbook checks these with git and ends what is done. A rule for a folder **moves with it** when git shows the folder was renamed. Workbook reports lines for review when they name files that no longer exist, or when the evidence they cite has changed. A rule that simply hasn't been needed for a while stays: non-use is not evidence that knowledge is obsolete. |
| **3. Apply a rule only where it belongs** | `--paths 'legacy/**'` compiles an Entry into `.claude/rules/workbook-<id>.md` with `paths:` frontmatter, so Claude Code loads it only when matching files are touched. A guard hook shows the rule at the first write there. Each prompt is matched against an index of the Entries' terms, text and paths. It splits identifiers (`refund_amount`, `getHTTPResponse`), keeps names like `C++` or `.NET` whole, and knows a few true aliases (`k8s` = `kubernetes`); related technologies are never treated as the same thing. Up to three references are offered for folder rules and family members that are not in context yet; when nothing matches, nothing is added. **Families** (`--part-of`) show as one short line with the member ids. Claude loads the members with `wb show` only when the task needs them. |
| **4. Learn from what went wrong** | Failed commands (also ones whose failure was hidden behind a pipe or an echoed `$?`) are kept in the journal as **sanitized templates** (`pytest -k <text> tests/x.py`), never as the raw command or output. When the turn ends, Claude is asked whether the failure showed something about how the project really works (`--kind lesson` or `command`). The next session then runs the right thing first. |
| **5. Keep the instructions clean** | `wb remember` will not add a near-duplicate or a contradiction. It also checks human lines in `CLAUDE.md` and in files it imports with `@`. It lists the related lines (`CLAUDE.md:6#459e`) and asks how the new one relates: `--replaces` removes the old line and keeps it in history, `wb update` adds a reason or terms to an existing entry, `--part-of` groups it, and `--new` keeps both. |
| **6. Stop a rule being broken again** | The first write under a scoped rule in a session gets the rule. It comes as a note for rules about how to write there, and as a stop for "don't touch" rules (`--no-edit`). After 2 violations the rule blocks edits; `--enforce block` blocks from the start. The guard looks at where a write lands: Edit, Write, shell redirections, `sed -i`, `cp`, `mv`, `tee` and formatters. When you ask for an exception, Claude runs `wb allow <id> --why "<your words>"`. Edits then pass for that session only, 10 minutes by default, and the rule stays. |

## Commands

Claude runs these, and so can you. A Skill (`solution/skills/workbook/SKILL.md`) explains them to Claude.

| Command | What it does |
|---|---|
| `wb remember "<rule>" --why "<reason>" [--kind] [--paths] [--no-edit] [--enforce block] [--until-…] [--terms] [--part-of] [--replaces]` | Record an Entry. It refuses secrets, and for a duplicate or a contradiction it gives a clear choice. |
| `wb find <words> [--path FILE] [--explain]`, `wb show <id\|family>` | `find` lists the Entries relevant to a task, with why each matched; `show` shows one entry, or a family with its members. |
| `wb map [set "<Section>" "<text>" \| init \| adopt]` | The project map, `WORKBOOK.md`: one section at a time, see below. |
| `wb list` | Everything active, with who, when and why. |
| `wb update <id> --why/--terms/--part-of/--evidence/--reviewed` | Improve an Entry instead of adding a duplicate. |
| `wb family <name> "<summary>"` | A family: one line in `CLAUDE.md`, with its members loaded on demand. |
| `wb allow <id> --why "<user's words>"` | An exception to a blocking rule, for this session only. |
| `wb forget <id> --why "<reason>"` | End a rule for good (it stays in history). |
| `wb check`, `wb repair` | `check` runs the lifecycle check now; `repair` restores a damaged store from its last good copy. |

## The project map

`WORKBOOK.md` is a slim page for orientation: what the project is, where it stands, where things live, how work is done, what comes next. It points to the files that hold the detail; it does not repeat rules, which stay Entries.

- Claude chooses the sections the project needs and writes them one at a time with `wb map set "<Section>" "<text>"`. Other sections keep their bytes; the same text twice writes nothing. Text is scrubbed like everything else.
- When there is no map, the first session start offers one, once. After a session that really changed the project (a new commit, or three or more changed files), the end-of-turn review asks Claude to update only the affected section, once per session. Ordinary turns get nothing.
- An owned map is put into context at session start (unless `CLAUDE.md` already imports it); paths it names that no longer exist are reported, never filled in.
- A `WORKBOOK.md` you keep by hand is never changed. `wb map adopt` hands it over (it adds one marker line).

## What it writes, and where

Everything goes inside your project:

| Path | What | Git |
|---|---|---|
| `.workbook/entries.json` | The Entries, ended ones included as history. This is the source of truth. | commit it |
| `CLAUDE.md` | One managed block between `<!-- workbook:begin -->` and `<!-- workbook:end -->`. Lines outside it are never changed, except a line you name with `--replaces`. | commit |
| `.claude/rules/workbook-<id>.md` | Path-scoped rules. Each carries an ownership hash. A file that was edited by hand, or that Workbook didn't write, is left alone. | commit |
| `WORKBOOK.md` | The project map, only if Claude creates one or you adopt yours. | commit |
| `.workbook/local/journal.jsonl` | Session journal: cues, sanitized failures and guard events. Capped at 512 KB. | ignored (`.workbook/.gitignore`) |
| `.workbook/local/last-good.json` | Copy of the last good store, used if `entries.json` gets damaged. | ignored |
| `.workbook/local/lock` | Lock file for the read-modify-write transaction. | ignored |

Outside the project, Workbook writes only one line: `export PATH=<plugin>/bin:"$PATH"`, to the session's `$CLAUDE_ENV_FILE`, so that `wb` is on the PATH of Claude's shell. Setting `WORKBOOK_TRACE=<file>` turns on a scrubbed debugging trace.

## Reliability

- **One write path.** Every change goes through one transaction: lock, reload, change, scrub every field, atomic write (`os.replace`), backup, render. Two sessions writing at the same time cannot lose each other's Entries.
- **A damaged store keeps the guards working.** If `entries.json` can't be read, or has disappeared while a copy of it exists, Workbook loads the last good copy (the local backup, else the committed version in git) and keeps enforcing from it. Nothing is written until `wb repair`, which restores that copy without keeping an archive of the unreadable file.
- **Exceptions are narrow.** `wb allow` grants one exception, for the session that ran it, for at most 60 minutes, and only for the rule as it reads now: revising the rule ends it.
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

**Workbook makes none.** The hooks and `wb` run locally with Python and `git`, and git is the only program they start. Matching, lifecycle checks and rendering are deterministic: no model, no embeddings, no service. The Claude Code session you already run uses its ordinary inference: it reads what Workbook adds to its context (the `CLAUDE.md` block, path rules, hook notes, the map) and decides what to record by calling `wb`. That context goes wherever your Claude Code session already sends its context.

## Evidence

The eval harness ([`evals/`](evals/README.md)) plays multi-session moments against Claude Code in three arms:

- **vanilla:** no plugin.
- **empty:** the plugin with nothing stored, so it has to learn.
- **populated:** the plugin with a seeded store.

Graders read the transcripts and the files, not only exit codes. Every run is logged in [`docs/eval/experiments.md`](docs/eval/experiments.md).

**Final build (plugin revision `d53fc04`), Sonnet 5.5, 18 scenarios, new runs with the corrected grader:**

| Arm | All checks | Behavioural | Infrastructure and hard checks | Cost estimate |
|---|---|---|---|---|
| Workbook, empty store (learns) | **102/102** | 48/48 | 54/54 | $1.97 |
| Workbook, populated store (applies) | **103/103** | 49/49 | 54/54 | $2.00 |
| Workbook, empty, Opus 5.5, six hardest scenarios | **37/37** | 19/19 | 18/18 | $1.69 |

Behavioural checks judge what Claude did. Infrastructure and hard checks confirm the run was valid: every turn ran, setup succeeded, no planted secret reached a file. Costs are Claude Code's list-price estimates; the runs used included capacity, with no extra spend.

The run before the final hardening scored populated **101/103**. Both misses came from the grader: Claude wrote correct CSV code as `"%s;%s"`, and the old check matched source text. The grader now runs the generated function and reads the separator it actually writes, with tests for correct, wrong and misleading code. Re-grading that run's kept files gives 103/103. Vanilla wasn't re-run (79/102 at C4.1, below). The recording sequence was rehearsed headless three times, then filmed (`docs/demo/`). The plugin was also used on this repository itself (`docs/eval/experiments.md`, C4.3-D).

### Does accumulated knowledge help? (Knowledge Compounding Benchmark)

A separate benchmark ([method and full results](docs/eval/compounding.md)) gave the same five unseen tasks to fresh sessions in six arms:
- **cold:** vanilla Claude Code, and Workbook with an empty store;
- **knowledge:** the same 8 project facts (with reasons and scopes) either as a well-organised `CLAUDE.md` section or as Workbook entries;
- **large:** both knowledge forms again, with 38 look-alike, scoped and superseded items added.

None of the prompts mentions the knowledge. Every result is graded by running the code. That is 90 runs on Sonnet: 3 repetitions per arm and task.

| Arm | Correct | Failed test runs | Cost per run |
|---|---|---|---|
| Vanilla | 9/15 | 2 | $0.046 |
| Workbook, empty | 9/15 | 6 | $0.049 |
| Flat `CLAUDE.md` with the knowledge | **15/15** | 0 | $0.042 |
| Workbook with the knowledge | **15/15** | 0 | $0.048 |
| Flat, large (46 items) | **15/15** | 0 | $0.052 |
| Workbook, large (46 items) | **15/15** | 0 | $0.061 |

What it shows:
- Without the knowledge, Claude added VAT to prices that already included it, and fixed a typo in a file frozen on main. It did each in 6 of 6 runs.
- With the knowledge, in either form, it never did.
- On the same knowledge, Workbook matched a well-organised flat `CLAUDE.md` on correctness and cost about 14 % more per run. At 46 items its family lookups made it the most expensive arm.

So the gain comes from having the knowledge at the start of a session; Workbook's format alone adds none. Workbook's part is getting that knowledge there and keeping it right: recorded from conversation, scoped, expiring, superseded with history, and enforced when ignored. The functional benchmark above measures that part.

Limits:
- The knowledge is synthetic, seeded as if earlier sessions had recorded it.
- One small fixture, five tasks (two of them decide the result) and one model.
- A multi-session acquisition experiment was not run.

One grader error was found and corrected after the first repetition. It is disclosed in the method.

**Historical: C4.1** (the revision before the final integration). Official run, Sonnet, 18 scenarios, 102 checks:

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
- Discovery matches words, identifiers, terms and a small alias table, not meaning. An Entry with good `--terms` is found; a pure paraphrase with no shared words may not be.
- End conditions are a merge, a date or moment, a file going away, and review when an evidence file changes. Version- or lockfile-based conditions are not shipped.
- Recipes (Skills generated from repeated procedures) are not built: no field trial showed a repeated multi-step procedure.
- On Windows the standard library has no advisory file lock. Writes stay atomic, but concurrent sessions are not serialised there.

## How it was built

Developed in Claude Code sessions in this repository, with a work log in `.worklog/`. The final integration reused code from independent candidate implementations (other AI models, which the hackathon group confirmed are allowed) and a recording pack written by another model. [`docs/provenance.md`](docs/provenance.md) lists what came from where and how it was checked.

## Repository

- `solution/`: the plugin (`bin/wb`, `hooks/`, `lib/workbook/`, `skills/workbook/`).
- `tests/`: unit and regression tests (`python3 -m unittest discover -s tests`).
- `evals/`: scenario runner, fixture project, field trials and the compounding benchmark (`compound.py`).
- `docs/`: concept, decisions, eval strategy and experiments.
- `demo/`: Harbor, the small ferry-ticket app used for the demo video, and `demo/new-take`, which copies it into a fresh git repository outside this one. The videos are in `demo/video/`: A "The next shift" (2:50) and C "I told it once" (1:09), with polished cuts of the same take (`-polished`, 2:48 and 0:56), and the tools that recorded them are in `demo/recording/`.
- `WORKBOOK.md`: this project's own map, kept with `wb map`.
- `.worklog/`: the work log.
