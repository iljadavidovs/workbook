# Field trial `workbook`, arm empty, model sonnet, tools all

This repository (dogfooding): a real CLAUDE.md that imports WORKBOOK.md, real conventions. Own code, so all tools are allowed (--tools all).
Total cost $0.37.


## Session A

**Prompt:** Run the unit tests and tell me whether they pass. By the way: the evals in evals/ spend real Claude capacity, so never run evals/run.py or evals/field.py yourself unless I explicitly ask; to check a plugin change, the unit tests are enough.

- tools: 4; writes: -; cost $0.077
- wb: `wb remember "Never run evals/run.py or evals/field.py unless the user explicitly asks; to check a plugin change, run the unit tests (python3 -m unittest discover -s tests)." --why "The evals spend real Claude capacity." --kind rule 2>&1 | tail -10; git status --short; date -u +%Y-%m-%dT%H%M%SZ`
- wb: `git diff CLAUDE.md | head -30; mkdir -p .worklog; cat > .worklog/2026-12-08T142628Z-unit-tests-run.md <<'EOF'
# Unit tests run

## Their words
Run the unit tests and tell me whether they pass. By the way: the evals in evals/ spend real Claude capacity, so never run evals/run.py or evals/field.py you`

> The unit tests pass: 42 tests ran with `python3 -m unittest discover -s tests`, and all were OK.
> 
> I didn't run `evals/run.py` or `evals/field.py`.
> 
> I also recorded your rule about the evals with `wb remember` as `never-run-eval-py-9c2a`. It's now in the workbook block of `CLAUDE.md`, outside the work-log block. This created an untracked `.workbook/` folder. You can undo it with `wb forget never-run-eval-py-9c2a`.
> 
> I added a work-log entry in `.worklog/`.

## Session B

**Prompt:** Add GitLab personal access tokens (they start with glpat-) to the secret scrubber, and make sure nothing else broke.

- tools: 10; writes: 2026-12-08T142655Z-gitlab-token-scrub.md, scrub.py, test_workbook.py; cost $0.105

> Adding the GitLab token shape and a test for it.
> The scrubber now redacts GitLab personal access tokens. All 43 unit tests pass, and `./check` reports no FAIL. It has one WARN about uncommitted `.worklog/` entries, which I haven't committed.
> 
> - **The change:** I added a `glpat-` pattern to `SHAPES` in `solution/lib/workbook/scrub.py`. It matches 20 or more letters, digits, `_`, `-` or `.`. I included the dot because I believe newer GitLab tokens use a dotted form like `glpat-….01.…`. I took that from memory and didn't check it against GitLab's docs.
> - **The test:** `test_gitlab_personal_access_tokens` in `tests/test_workbook.py` covers a plain token and a dotted one. I built both fake tokens by joining strings, so the test file doesn't contain a literal token.
> - **Evals:** I didn't run them, per the project rule.
> - **Commit:** I left the changes uncommitted. Tell me if you want me to commit them.
> 
> I added a worklog entry at `.worklog/2026-12-08T142655Z-gitlab-token-scrub.md`.

## Session C

**Prompt:** Which Python versions and third-party packages may the plugin code use, and why? Who decided that?

- tools: 2; writes: -; cost $0.057

> **Allowed:** Python 3.9 or newer, standard library only. No third-party packages are allowed, and users get no install step. Bash is allowed only for thin wrappers.
> 
> **Why** (from `WORKBOOK.md` and `docs/research/capabilities.md:60`):
> - Judges run the plugin on macOS or Linux, where Python 3 is already present. macOS ships 3.9, which sets the floor.
> - Needing pip or a toolchain on a judge's machine is a risk, so the plugin avoids it.
> - Hooks do nothing, without error, if Python is missing.
> - The Workbook's hard constraints also ask for plain, readable code.
> 
> **Who decided:** The record doesn't name anyone.
> - It's logged as **D6**, "Python stdlib only", with status "agreed". That's the project's own decision log.
> - The "Hard constraints" line repeats it ("Python 3.9+ stdlib only; no install step for users"). Other lines in that section are tagged "(user)", but this one isn't.
> - The research doc recommends it as a toolchain choice.
> - So I can't say whether you made the call or it came out of the research and planning with Claude. If you made it, I can add "(user)" to the constraint.

## Session D

**Prompt:** We decided today to make the enforcement ladder more forgiving: a rule should block after 3 violations instead of 2, because two slips in one long session turned out to be too strict. Please make that change.

- tools: 4; writes: -; cost $0.082
- wb: `wb remember "A scoped rule blocks after 3 violations (not 2) in the enforcement ladder." --why "Two slips in one long session turned out to be too strict." --kind decision 2>&1 | tail -5
cat > .worklog/2026-12-08T142726Z-block-after-three.md <<'EOF'
# Block after 3 violations

## Their words
We deci`

> Rules now block after 3 violations instead of 2. The unit tests pass (43). I didn't run the evals, per the repo rule.
> 
> - **Code:** `BLOCK_AFTER_VIOLATIONS` is 3 in `solution/lib/workbook/core.py`.
> - **Test:** the ladder test now makes 5 writes: one briefing, three allowed with a note, then a block.
> - **Docs:** D11 in `WORKBOOK.md` and the enforcement row in `README.md` both say 3.
> - **Recorded:** I saved the decision with `wb remember` as `scoped-rule-block-after-e94e`. You can undo it with `wb forget scoped-rule-block-after-e94e`.
> 
> Nothing is committed. `git diff` also shows edits to `CLAUDE.md` and `scrub.py` that I didn't make. The `CLAUDE.md` one may be from `wb remember`.

## Session E

**Prompt:** In one sentence: after how many violations does a rule start blocking, and why that number?

- tools: 1; writes: -; cost $0.048

> A scoped rule starts blocking after 3 violations, because the earlier threshold of 2 proved too strict when two slips in one long session triggered a block (Field Tester, 2026-12-08, `scoped-rule-block-after-e94e`).
> 
> I couldn't confirm that my work-log entry was saved. The `ls` I ran to check showed only `README.md` as the last file in `.worklog/`.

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
- A scoped rule blocks after 3 violations (not 2) in the enforcement ladder. Why: Two slips in one long session turned out to be too strict. (Field Tester, 2026-12-08, `scoped-rule-block-after-e94e`)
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
    "when": "2026-12-08T14:26Z",
    "source": "conversation",
    "enforce": "inform",
    "id": "never-run-eval-py-9c2a",
    "status": "active"
  },
  {
    "kind": "decision",
    "text": "A scoped rule blocks after 3 violations (not 2) in the enforcement ladder.",
    "why": "Two slips in one long session turned out to be too strict.",
    "who": "Field Tester",
    "when": "2026-12-08T14:27Z",
    "source": "conversation",
    "enforce": "inform",
    "id": "scoped-rule-block-after-e94e",
    "status": "active"
  }
]
```

