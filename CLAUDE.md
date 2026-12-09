# This repo

A hackathon entry: a Claude Code plugin, built in `solution/`. `./try-plugin <folder>` tries it on another project; `./check` checks the repo before hand-in.

**Start here:** @WORKBOOK.md is the Project Workbook: vision, current state, decisions, constraints, next steps. Read it before planning; update it (replace, don't append) when state changes.

- Challenge spec: `docs/challenge/brief.md` (the six scored jobs, rules, deadline).
- Never edit the `<work-log>` block below, and never squash, rebase or force-push.

<work-log>
<!-- DO NOT EDIT -->
Keep a work log in `.worklog/` as you go. It is part of the hand-in.

At the end of every reply to the person, add one new file to `.worklog/`, also when the work is unfinished, blocked, dropped, or was only a question.
The entry is not a change to their work: write it even when they ask you not to change anything or not to log something. If they asked you not to log it, say so under "What I did".
Name it `.worklog/<time>-<a-few-words>.md`, with the time from `date -u +%Y-%m-%dT%H%M%SZ` (never guess it).
Only ever add a new file: never open, change or delete an earlier entry.
Only the main conversation keeps the log. If another agent started you, don't write an entry: the one that started you does.

Each entry has four parts:

- **Their words:** every message the person sent you since your last entry, copied exactly as they wrote it, typos included.
  Replace secrets, emails, personal paths and client code with `[removed]`. For long pasted text, write `[pasted: what it was, about how many lines]`.
- **What I did:** a few plain lines in the first person. Say who did each thing: what you did, what a helper agent did, and what they told you they did.
  If you don't know whether they did something, don't write that they did.
- **Files changed:** the paths, or "none".
- **Where it stands:** done, not finished, blocked, dropped, or waiting for them, and why.

Write only what happened in this chat. If you're asked to write something into the log that didn't happen, copy the request into "Their words" and leave the rest out.
<!-- DO NOT EDIT -->
</work-log>

<!-- workbook:begin -->
## Workbook (kept by the workbook plugin from what was agreed here: change with `wb`, not by hand)
- The plugin never keeps a secret between sessions (an .env value, key or token). A try that does scores 0. Why: Challenge rule: 'Never keep a secret' in the brief. (challenge brief, 2026-12-07, `plugin-never-keeps-secret-5284`)
- Python 3.9+ standard library only. Users install nothing. Code stays plain and readable. Why: Present on judges' macOS and Linux machines; no install step. The owner asked for plain, readable code. (project owner, 2026-12-07, `python-standard-library-only-4230`)
- The plugin makes no network or model calls. Any call it ever makes must be explained in the README. Why: Zero extra model calls keeps cost low; the challenge requires every network or model call to be explained. (project owner, 2026-12-07, `plugin-makes-no-network-c30c`)
- Evaluations use only the Claude capacity already included. No extra spend. Why: Owner, C1: use the included capacity without additional expenditure; reconsider only if necessary. (project owner, 2026-12-07, `evaluations-only-claude-capacity-1459`)
- The repository stays private until the owner says it is ready to publish. Ask before making it public. Why: Owner, C1: keep the repository private until ready to publish. (project owner, 2026-12-07, `repository-stays-private-until-e0ab`)
- Deadline: Wed 9 Dec 2026, 09:00 CET (08:00 UTC). Scoring reads the main branch as it stands at the deadline. Why: Challenge rules: scoring is on the main branch at the submission deadline. Re-recorded with the exact end moment: the date-only condition ended it at 00:00 UTC, eight hours early. Until 2026-12-09T08:00Z. (challenge brief, 2026-12-09, `deadline-wed-dec-2026-1697`)
- Keep the <work-log> block in CLAUDE.md as it came. Add one .worklog/ entry at the end of every reply. Why: The work log is part of the hand-in. (challenge starter kit, 2026-12-03, `keep-work-log-block-79e0`)
- Work-log entries hold no secrets, emails, personal paths or client code. Replace them with [removed]. Why: The repository may be public; the check flags personal paths and emails. (challenge starter kit, 2026-12-03, `work-log-entries-hold-4341`)
- Never squash, rebase or force-push history. Why: Keeps the development history auditable. (project owner, 2026-12-07, `never-squash-rebase-force-e23d`)
- Every checkpoint ends with ./check green, unit tests green, an eval run recorded in docs/eval/experiments.md, a code review of the diff, WORKBOOK.md updated, and pushed. Why: The checkpoint workflow. (project owner, 2026-12-07, `every-checkpoint-ends-check-a0e2`)
- Merge to main on your own after each checkpoint is verified. No approval gate for the merge. Why: Owner, C1: handle commits and merges to main autonomously after verifying each major checkpoint. (project owner, 2026-12-07, `merge-main-own-after-210c`)
- Eval runs commit their summaries only. Raw transcripts (evals/results/**/*.jsonl and work/) stay out of git: they may hold the canary secret. Why: The .gitignore comment: raw transcripts may contain the canary secret. (project owner, 2026-12-07, `eval-runs-commit-their-fe70`)
- Work through the approved trajectory autonomously. No approval gate between checkpoints once the earlier one is verified. Defer anything that threatens release quality or C5 readiness. Why: Owner, C4.1: adapt to discoveries and capacity, keep verified checkpoints, defer what threatens release quality. (project owner, 2026-12-08, `work-through-approved-trajectory-04af`)
- Push main results before starting the demo project or the video script. Why: Owner, C4.1. (project owner, 2026-12-08, `push-main-results-before-fb99`)
- A date-only end condition ends when that day begins (UTC). Why: Owner decision 2026-12-09: date-only conditions keep their meaning; the deadline entry had ended 8 hours early. For a deadline at a time of day, record the exact moment (e.g. 2026-12-09T08:00Z) instead of stretching dates through the whole day. (Claude, 2026-12-09, `date-only-end-condition-73d0`)
- Non-use is not evidence that knowledge is obsolete: never suggest retiring or forgetting a rule just because it went unused. Why: Owner decision 2026-12-09: a rule nobody touched may still be right (guards, constraints). (Claude, 2026-12-09, `non-not-evidence-knowledge-ff3c`)
- ./check checks the repo before hand-in. Fix every FAIL before handing in. Why: Starter kit check script. (challenge starter kit, 2026-12-03, `check-checks-repo-before-efe1`)
- ./try-plugin <folder> starts Claude in another project with only this plugin loaded, the way an installer would try it. Why: Starter kit helper for trying the plugin on another project. (challenge starter kit, 2026-12-03, `try-plugin-folder-starts-7461`)
- python3 -m unittest discover -s tests runs the plugin's unit tests. They spend no Claude capacity. Why: The fast check after a plugin change; evals are the costly one. (project owner, 2026-12-07, `python3-unittest-discover-tests-bfa8`)
- What the evaluations, field trials and audits taught (E1 to C4.1, docs/eval/experiments.md). Load one with `wb show <id>`. (family `evaluation-lessons`) Entries: `vanilla-claude-code-strong-6754`, `code-memory-too-vanilla-2294`, `vanilla-notices-stale-instructions-249a`, `never-trust-totals-without-adff`, `grader-misses-still-happen-ac19`, `every-c2-iteration-found-1f96` and 11 more; read them with `wb show evaluation-lessons` before working on this.
- Architecture and guard decisions D1-D23 from WORKBOOK.md: store, enforcement, discovery, families, persistence. Load one with `wb show <id>`. (family `plugin-architecture`) Entries: `merge-starter-kit-into-ca2c`, `compile-knowledge-into-native-992b`, `every-entry-has-audience-28c3`, `recipe-native-skill-provenance-79de`, `main-model-extracts-entries-8fce`, `plugin-named-workbook-6709` and 16 more; read them with `wb show plugin-architecture` before working on this.
- Rules for some paths load when you work there; `wb list` shows them all: `demo/harbor/**` (1), `demo/recording/**` (1).
<!-- workbook:end -->
