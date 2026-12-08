# C4.1 built, verified and merged to main

## Their words

I approve the overall A → B → C → D trajectory, with adaptive scope and C4.1-A as the verified fallback. I particularly like the unified links abstraction. However, I'd like to clarify several aspects of our intended architecture before implementation.

**Indexed relevance** `wb find` is useful, but I also want automatic knowledge discovery through UserPromptSubmit. Consider assigning Entries relevant keywords, concepts and aliases during acquisition, with a lightweight rebuildable index. A deterministic hook could match the prompt against this index and provide concise ranked references when meaningful matches exist. Claude would then decide which Entries to retrieve. No additional model calls are required for matching, and no context should be injected when nothing relevant is found. Reuse the same matching mechanism for acquisition, reconciliation and revalidation.

**Knowledge families** I agree with using `part-of` relationships rather than introducing a complex hierarchy. However, the purpose of families is progressive disclosure, not simply grouping instructions under headings in CLAUDE.md. A family should expose a very slim description and references to its subcomponents. Claude should selectively load their contents when needed. A separate master document is not necessary if the same effect can be achieved through the Entry model or generated views. Preserve essential always-on instructions and deterministic guards independently of retrieval.

**Reliability** Ensure that corrupt-store recovery actually preserves functioning guards, not merely their Markdown projections. Concurrency protection should cover the complete read-modify-write transaction. Prefer preserving sanitized, reusable command templates rather than arbitrary raw commands and failure output.

**Evaluation** Include targeted Empty Workbook tests for acquisition and reconciliation changes. A populated store can demonstrate application, but not whether the plugin successfully learns.

Proceed autonomously through the proposed trajectory. Adapt the implementation to discoveries and available capacity, preserve verified checkpoints, and defer anything that threatens release quality or C5 readiness. I don't want another approval gate between A and B if A is successfully verified. Keep the implementation elegant and prioritize the most meaningful outcomes.

Please push main results before demo project and video script.

## What I did

- **A (audit fixes):** I put every write through one locked transaction (scrub, atomic write, last-good backup, render). A damaged store now keeps enforcing guards from the last good copy until `wb repair`. I also added ownership hashes on generated files, guards that look only at write destinations, violations counted after execution, exceptions bound only when `wb allow` really ran, and failures kept as sanitized command templates. A smoke run (empty arm, 6 risky scenarios) passed 34/34, and I merged it to `main` as the fallback.
- **B (learning):** I added terms recorded with each Entry and a rebuildable relevance index. On each prompt, the hook offers up to 3 references to knowledge not yet in context, and nothing when nothing matches. `remember`, `find` and revalidation use the same matcher. Families (`part-of`) show as one slim line, and members load with `wb show`. I also added evidence links, a Skill, and 3 new scenarios (j7: variant, paraphrase, family). On those, the empty arm passed 17/17 and vanilla 12/17.
- **C (verification):** I ran the official Sonnet comparison on 18 scenarios: vanilla 79/102, empty 101/102, populated 103/103. I read the transcript of the empty arm's one miss: it was a grader miss (the new rule said "not black / 100"), and I fixed the grader. An Opus empty-arm subset passed 37/37. A code review found 10 issues, and I fixed all of them. In a security review I planted synthetic secrets at every output boundary. It found 2 more problems, which I fixed: a token from a command survived in its error text, and an entry id from a committed store could name a path outside `.claude/rules/`. 99 unit tests pass and `./check` is green.
- **D (docs):** I rewrote the README for hand-in and checked its example against the real hook. I also added the C4.1 rows and lessons to `docs/eval/experiments.md` and updated `WORKBOOK.md` (state, decisions D19–D23, next steps).
- As asked, I pushed these results to `main` (fast-forward) before starting the demo project and video script.

## Files changed

- `solution/lib/workbook/` (core.py, cli.py, hooks.py, lifecycle.py, render.py, scrub.py, new index.py), `solution/hooks/hooks.json`, new `solution/skills/workbook/SKILL.md`
- `tests/test_workbook.py`, new `tests/test_audit.py`, new `tests/test_knowledge.py`
- `evals/run.py`, `evals/scenarios.py`, new result summaries in `evals/results/`
- `README.md`, `docs/eval/experiments.md`, `WORKBOOK.md`

## Where it stands

C4.1 is done and on `main`. Next is the demo project and video script under 3 minutes (C5), which I'll dry-run headless before handing it over. The repo stays private until you say otherwise.
