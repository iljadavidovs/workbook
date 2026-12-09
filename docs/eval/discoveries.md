# Discoveries from the evaluations

> Moved verbatim from the old hand-kept WORKBOOK.md (Discoveries section).

- Vanilla Claude Code is strong at *explicit* memory (edits CLAUDE.md cleanly when told "remember"), weak at in-passing decisions, why/when, conditions, staleness and failure lessons.
- Code is memory: vanilla carried a decision across sessions via a docstring it wrote.
- Vanilla notices stale instructions but only offers to fix them.
- j6 (enforce) is variable for vanilla: right in one run, wrong in another. Use repeats there.
- Opus vanilla records in-passing decisions on its own, but still misses *when*, expiry and failure lessons.
- Populated arm is cheaper than empty: compiled knowledge saves exploration.
- Grader misses still happen (C2-R, C3-1, C3-4). Read the transcript before blaming the plugin.
- Exceptions need a session boundary: a time window alone leaked into the next session (C3-3).
- An outside audit finds boundary bugs (secrets in reasons, lost guards, deleted human files) that behavioural scenarios never exercise.
- Learning must be measured on an empty store; populated runs only show application.
- Real use found what 70 checks didn't: friction, invisible folder rules, imported instruction files, dialogue-made duplicates (C4-F1..F3).
- In a real repo, vanilla reworded an exception message the maintainer had said Flask depends on; the plugin prevented it.
- The dogfood never wrote to this repo's store: `evals/field.py` clones the repo into a temporary folder and deletes it. Check `git ls-files .workbook` before claiming a store is committed.
