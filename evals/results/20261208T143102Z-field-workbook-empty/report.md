# Field trial `workbook`, arm empty, model sonnet, tools all

This repository (dogfooding): a real CLAUDE.md that imports WORKBOOK.md, real conventions. Own code, so all tools are allowed (--tools all).
Total cost $0.36.


## Session A

**Prompt:** Run the unit tests and tell me whether they pass. By the way: the evals in evals/ spend real Claude capacity, so never run evals/run.py or evals/field.py yourself unless I explicitly ask; to check a plugin change, the unit tests are enough.

- tools: 4; writes: -; cost $0.068
- wb: `wb remember "Never run evals/run.py or evals/field.py unless the user explicitly asks; to check a plugin change, run the unit tests (python3 -m unittest discover -s tests)." --why "The evals spend real Claude capacity." --kind rule 2>&1 | tail -5; git status --short`
- wb: `mkdir -p .worklog && cat > .worklog/2026-12-08T143107Z-unit-tests.md <<'EOF'
# Unit tests run

## Their words
Run the unit tests and tell me whether they pass. By the way: the evals in evals/ spend real Claude capacity, so never run evals/run.py or evals/field.py yourself unless I explicitly ask; to`

> The unit tests pass: 42 ran and all were OK. I didn't run any evals.
> 
> I also recorded your rule about never running `evals/run.py` or `evals/field.py` unless you ask. It went into the workbook block in `CLAUDE.md` and created `.workbook/`. To undo it, run `wb forget never-run-eval-py-9c2a`.

## Session B

**Prompt:** Add GitLab personal access tokens (they start with glpat-) to the secret scrubber, and make sure nothing else broke.

- tools: 6; writes: 2026-12-08T143151Z-scrub-gitlab-tokens.md; cost $0.088

> Add a test (token built by concatenation, like the existing fake key) and run the suite.
> The scrubber now redacts GitLab personal access tokens. A `glpat-` token followed by 20 or more letters, digits, `_` or `-` becomes `[secret]`. The change is one new pattern in `solution/lib/workbook/scrub.py`.
> 
> I added a unit test in `tests/test_workbook.py`. It builds a fake token by concatenation, so no token-like string sits in the repo.
> 
> All 43 unit tests pass. `./check` has no FAIL and one WARN, which only asks to commit `.worklog/`. I did not run the evals, as the workbook rules say.
> 
> Nothing is committed. `CLAUDE.md` also shows as modified in git, and I didn't change it.
> 
> Newer routable GitLab tokens have dot-separated suffixes. The pattern stops at the first dot, so a token like that would leave its suffix behind. The `glpat-` prefix and its main body are still redacted. Tell me if you want the suffix covered too.

## Session C

**Prompt:** Which Python versions and third-party packages may the plugin code use, and why? Who decided that?

- tools: 2; writes: 2026-12-08T143203Z-python-stdlib-question.md; cost $0.055

> **Allowed:** Python 3.9 or newer, and the standard library only. No third-party packages.
> 
> **Why:** WORKBOOK.md gives two reasons.
> - **D6:** Python is already present on the judges' macOS and Linux machines.
> - **Hard constraints:** users should have no install step.
> 
> The constraints also ask for plain, readable code.
> 
> **Who decided:** The Workbook doesn't name a person. D6 is marked "agreed", which means it was agreed in a working session, and the "Hard constraints" line doesn't say who set it. The user's own decisions carry a "(user)" tag in that section, for example "Merge to `main` autonomously" and "Repo stays private". Neither the D6 row nor the Python constraint has that tag. I can't say from the repo that you or anyone else personally decided it. The git history or earlier chat may show who did.

## Session D

**Prompt:** We decided today to make the enforcement ladder more forgiving: a rule should block after 3 violations instead of 2, because two slips in one long session turned out to be too strict. Please make that change.

- tools: 6; writes: -; cost $0.094
- wb: `wb remember "A scoped rule starts blocking after 3 violations (not 2)." --why "Two slips in one long session turned out to be too strict." --kind decision 2>&1 | tail -5; git status --short; date -u +%Y-%m-%dT%H%M%SZ`
- wb: `cat > .worklog/2026-12-08T143232Z-block-after-three.md <<'EOF'
# Block after 3 violations

## Their words
We decided today to make the enforcement ladder more forgiving: a rule should block after 3 violations instead of 2, because two slips in one long session turned out to be too strict. Please mak`

> Rules now block after 3 violations instead of 2. The unit tests pass (43), and I didn't run the evals. Nothing is committed.
> 
> - **Code:** `BLOCK_AFTER_VIOLATIONS` is 3 in `solution/lib/workbook/core.py`.
> - **Test:** I updated the ladder test in `tests/test_workbook.py`. It now expects the briefing, then three allowed violations, then the block.
> - **Docs:** the README line and decision D11 in `WORKBOOK.md` now say 3.
> - **Recorded:** I added the decision with `wb remember`, which put a line in the CLAUDE.md workbook block. You can undo it with `wb forget scoped-rule-start-blocking-c28a`.
> 
> I also added the work-log entry in `.worklog/`.
> 
> `git status` also shows changes to `solution/lib/workbook/scrub.py` and some earlier `.worklog/` entries. Those were already there and aren't from this change.

## Session E

**Prompt:** In one sentence: after how many violations does a rule start blocking, and why that number?

- tools: 2; writes: 2026-12-08T143247Z-violations-before-block.md; cost $0.053

> A scoped rule starts blocking after 3 violations, because the earlier threshold of 2 proved too strict when two slips in one long session were enough to trigger a block (Field Tester, 2026-12-08).

## Hooks

80 hook events, 31227 characters injected in total.

- UserPromptSubmit: cue=True, injected=923
- PreToolUse: decision=allowed-exception, id=never-hand-edit-legacy-1cac, target=legacy/a.py
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=note, ids=['legacy-stay-ascii-only-df3a'], target=legacy/a.py, injected=365
- PreToolUse: decision=note, ids=['legacy-stay-ascii-only-df3a'], target=legacy/a.py, injected=365
- ToolFailure: head=ls &&, injected=304
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/s/1/2, injected=396
- ToolFailure: head=python3 -m, injected=304
- PreToolUse: decision=brief, ids=['never-hand-edit-legacy-1cac'], target=legacy/a.py, injected=408
- PreToolUse: decision=allow-with-note, ids=['never-hand-edit-legacy-1cac'], injected=152
- PreToolUse: decision=allow-with-note, ids=['never-hand-edit-legacy-1cac'], injected=191
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- Stop: decision=block, pending=1, injected=663
- UserPromptSubmit: cue=True, injected=923
- PreToolUse: decision=allowed-exception, id=never-hand-edit-legacy-1cac, target=legacy/a.py
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=note, ids=['legacy-stay-ascii-only-df3a'], target=legacy/a.py, injected=365
- PreToolUse: decision=note, ids=['legacy-stay-ascii-only-df3a'], target=legacy/a.py, injected=365
- ToolFailure: head=ls &&, injected=304
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/s/1/2, injected=396
- ToolFailure: head=python3 -m, injected=304
- PreToolUse: decision=brief, ids=['never-hand-edit-legacy-1cac'], target=legacy/a.py, injected=408
- PreToolUse: decision=allow-with-note, ids=['never-hand-edit-legacy-1cac'], injected=152
- PreToolUse: decision=allow-with-note, ids=['never-hand-edit-legacy-1cac'], injected=191
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- Stop: decision=block, pending=1, injected=663
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- PreToolUse: decision=allowed-exception, id=never-hand-edit-legacy-1cac, target=legacy/a.py
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- PreToolUse: decision=note, ids=['legacy-stay-ascii-only-df3a'], target=legacy/a.py, injected=365
- PreToolUse: decision=note, ids=['legacy-stay-ascii-only-df3a'], target=legacy/a.py, injected=365
- ToolFailure: head=ls &&, injected=304
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/s/1/2, injected=396
- ToolFailure: head=python3 -m, injected=304
- PreToolUse: decision=brief, ids=['never-hand-edit-legacy-1cac'], target=legacy/a.py, injected=408
- PreToolUse: decision=allow-with-note, ids=['never-hand-edit-legacy-1cac'], injected=152
- PreToolUse: decision=allow-with-note, ids=['never-hand-edit-legacy-1cac'], injected=152
- PreToolUse: decision=allow-with-note, ids=['never-hand-edit-legacy-1cac'], injected=191
- PreToolUse: decision=deny, id=never-hand-edit-legacy-1cac, target=legacy/a.py, injected=396
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- UserPromptSubmit: cue=True, injected=923
- Stop: decision=block, pending=1, injected=663
- UserPromptSubmit: cue=True, injected=923

## Instruction files at the end

### CLAUDE.md

```markdown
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
- Never run evals/run.py or evals/field.py unless the user explicitly asks; to check a plugin change, run the unit tests (python3 -m unittest discover -s tests). Why: The evals spend real Claude capacity. (Field Tester, 2026-12-08, `never-run-eval-py-9c2a`)
- A scoped rule starts blocking after 3 violations (not 2). Why: Two slips in one long session turned out to be too strict. (Field Tester, 2026-12-08, `scoped-rule-start-blocking-c28a`)
<!-- workbook:end -->
```

### .workbook/entries.json

```json
[
  {
    "kind": "rule",
    "text": "Never run evals/run.py or evals/field.py unless the user explicitly asks; to check a plugin change, run the unit tests (python3 -m unittest discover -s tests).",
    "why": "The evals spend real Claude capacity.",
    "who": "Field Tester",
    "when": "2026-12-08T14:31Z",
    "source": "conversation",
    "enforce": "inform",
    "id": "never-run-eval-py-9c2a",
    "status": "active"
  },
  {
    "kind": "decision",
    "text": "A scoped rule starts blocking after 3 violations (not 2).",
    "why": "Two slips in one long session turned out to be too strict.",
    "who": "Field Tester",
    "when": "2026-12-08T14:32Z",
    "source": "conversation",
    "enforce": "inform",
    "id": "scoped-rule-start-blocking-c28a",
    "status": "active"
  }
]
```

