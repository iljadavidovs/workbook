# Compounding benchmark, polished videos, release preparation

## Their words

Please read the attachment fully and proceed.

Workbook — Final Validation, Production Polish & Release Preparation

Mission

Complete the final pre-publication sprint for Workbook 0.2.0.

The implementation has converged, the functional benchmark is green, and both demonstration videos have been produced.

The remaining objectives are:

1. Establish credible, measurable evidence of the incremental value of accumulated project knowledge.
2. Present that evidence clearly and convincingly in the README.
3. Improve the production quality of the existing videos.
4. Prepare the repository and submission for immediate publication after my review.

This is the final sprint before release. Do not reopen broad architectural research or unnecessary feature development.

1. Preserve the verified release

The last verified state:

* Main: 8ff8e60
* Evaluated and filmed implementation: d53fc04
* Previous fallback: 744ea2f
* Unit tests: 177/177
* Sonnet, empty store: 102/102
* Sonnet, populated store: 103/103
* Opus, selected scenarios: 37/37
* Treatment A: 2:50
* Treatment C: 1:09

Verify the current repository state.

Keep the existing functional benchmark, historical results, verified implementation and original videos intact.

Competition eligibility has already been confirmed through the hackathon Slack group and documented in docs/provenance.md. Do not reopen that question.

2. Knowledge Compounding Benchmark

Problem

The existing functional benchmark demonstrates that Workbook successfully acquires and applies knowledge, but it does not adequately measure the incremental benefit of accumulated project intelligence.

In several scenarios, the populated arm receives pre-seeded knowledge and is subsequently taught the same information again. By the time the decisive task occurs, the empty and populated arms possess substantially equivalent relevant knowledge.

Both arms therefore reach the evaluation ceiling.

This is a limitation of the experimental design, not necessarily a limitation of the product.

Objective

Design and execute a separate, focused Knowledge Compounding Benchmark that answers:

* Does an experienced Workbook-equipped project outperform an otherwise identical cold project?
* Does Workbook’s structured knowledge management provide advantages over conventional flat instruction files containing equivalent information?
* Does accumulated knowledge remain useful as its volume and complexity increase?
* Does prior knowledge reduce repeated exploration, failures, clarification requests and implementation effort?

The main objective is to identify real, empirically supported product benefits that we can confidently present in the README.

Do not manufacture favorable results through artificial task construction, selective reporting or grader adjustments that favor Workbook.

Experiment A — Cold versus experienced

Compare fresh Claude Code sessions working on identical project states and identical unseen tasks.

Use the following arms where practical:

* Vanilla Claude Code without accumulated project knowledge.
* Empty Workbook.
* Conventional flat CLAUDE.md containing accumulated project knowledge.
* Populated Workbook containing equivalent structured knowledge.

Do not repeat established decisions in the evaluation prompts.

Tasks should naturally require previously accumulated knowledge, including combinations of:

* Architectural decisions and their non-obvious reasons.
* Scoped conventions and exceptions.
* Previously discovered working procedures.
* Lessons from failures.
* Temporary restrictions and their current applicability.
* Relevant historical decisions that have since been superseded.
* Project orientation and authoritative artifact references.

Keep ordinary project documentation and source code equivalent across arms.

The populated-versus-flat comparison must preserve informational equivalence. Do not withhold useful facts from the flat-memory arm merely to make Workbook appear superior.

Measure the value of having accumulated knowledge separately from the value of Workbook’s representation, retrieval and maintenance mechanisms.

Experiment B — Knowledge density and selective retrieval

Evaluate how the system behaves as the amount of accumulated knowledge increases.

Use realistic knowledge collections containing relevant, irrelevant, scoped, historical and potentially confusing Entries.

Choose practical corpus sizes based on available capacity. Prefer a small number of meaningful comparisons over an unnecessarily large experimental matrix.

Measure:

* Actual task correctness.
* Relevant knowledge retrieved and applied.
* Irrelevant knowledge delivered.
* Context consumption.
* Retrieval and discovery precision.
* Model effort.
* Execution time and estimated inference cost.

Compare Workbook against equivalent conventional instruction-file approaches.

Where possible, include a reasonably organized conventional baseline, not exclusively an intentionally inefficient wall of instructions.

Do not infer context efficiency solely from file size. Measure what actually reaches the model and distinguish initial context, hook injection, retrieved content and subsequent model activity.

Experiment C — Cumulative development

Where feasible, include a compact continuous development sequence across genuinely fresh sessions.

For example:

1. Establish architectural conventions.
2. Discover environmental requirements.
3. Resolve an implementation failure.
4. Introduce a scoped exception.
5. Revise an earlier decision.
6. Perform an unseen task combining previously acquired knowledge.

Preserve the evolving project state rather than resetting it between sessions.

Compare the resulting trajectory against an equivalent conventional Claude Code workflow.

The objective is to establish whether earlier development sessions make later sessions more effective, not merely whether an agent can recall stored facts.

If full execution of all three experiments is impractical, prioritize a smaller, well-controlled experiment that provides genuinely discriminating evidence.

3. Experimental integrity

Treat this as a scientific engineering experiment, not a marketing exercise.

Before executing the model runs:

* Define the hypotheses, experimental arms, tasks, expected behavioral checks and comparison methodology.
* Freeze the implementation revision, fixtures and grading criteria.
* Verify that the tasks do not accidentally reveal their expected answers.
* Establish that the grading logic accepts alternative correct implementations and rejects incorrect ones.

Use existing evaluation infrastructure wherever practical. Do not create another elaborate evaluation framework.

Use consistent models, settings, tool availability, project states and execution conditions across compared arms.

Where capacity permits, repeat important comparisons to distinguish a reproducible effect from a single favorable model run.

Preserve all valid experimental outcomes, including negative results.

Do not repeatedly adjust scenarios, prompts or scoring until Workbook wins. Any correction to an actual experimental defect must be documented, justified and applied consistently to every affected arm.

Distinguish synthetic seeded knowledge from organically accumulated knowledge.

Prefer execution-based verification and observable project outcomes over source-code pattern matching or self-reported model success.

Metrics

Collect relevant measurements from the existing evaluation infrastructure, including:

* Behavioral correctness.
* First-attempt success.
* Repeated failures.
* Clarification requests.
* Unnecessary exploration.
* Tool calls.
* Model turns.
* Actual context consumption.
* Execution time.
* Estimated inference cost.
* Relevant and irrelevant knowledge retrieval.

Report individual results and meaningful aggregates. Do not hide trade-offs behind a composite score.

The previously observed reductions in execution time for j4-tests and j7-variant are interesting preliminary observations, not established performance guarantees.

Investigate whether comparable advantages emerge under a better-controlled experimental design.

Evidence standard

A successful experiment is one that produces trustworthy information, even if some of our hypotheses are not confirmed.

If Workbook demonstrates a substantial advantage, quantify it accurately.

If the results are mixed, identify where Workbook helps and where its overhead outweighs the benefit.

If an important advantage is not demonstrated, do not claim it in the README.

Use included model capacity only. No additional paid usage.

Keep the new benchmark separate from the existing functional benchmark and preserve the frozen plugin implementation.

4. README — communicate actual product value

The README is a major final deliverable.

It should clearly communicate why a developer should install Workbook, rather than merely showing that it passes our tests.

Present two complementary dimensions of evidence:

Functional reliability

Preserve the verified existing benchmark:

* Empty Workbook: 102/102.
* Populated Workbook: 103/103.
* Opus subset: 37/37.

Keep the distinction between behavioral checks, infrastructure checks and historical baseline results.

Incremental value of accumulated knowledge

Add the most compelling genuinely confirmed findings from the new Knowledge Compounding Benchmark.

Prefer concise, interpretable comparisons demonstrating actual developer-facing value, such as:

* Higher correctness on tasks requiring prior project knowledge.
* Fewer repeated failures.
* Less redundant exploration.
* Reduced clarification requirements.
* Lower context consumption for equivalent knowledge.
* Faster completion.
* Reduced inference effort or cost.

These are candidate outcomes, not predetermined claims. Include only what the experiment actually establishes.

Where helpful, use a small comparison table or a clean visual representation of the measured results.

Link to the detailed benchmark methodology and committed evidence so technically curious readers can inspect the experiment.

Make sample sizes, comparison conditions and limitations accessible without turning the main README into a research paper.

Avoid exaggerated claims, artificial percentages, official judge-score implications or conclusions unsupported by the experiment.

The README should remain concise, elegant and product-oriented.

Preserve accurate installation instructions, architecture explanations, network and model usage disclosures, contribution provenance and product limitations.

5. Final video production polish

Review the original 1080p versions of both videos:

* Treatment A — The next shift.
* Treatment C — I told it once.

The existing footage is authentic, technically credible and sufficient as a fallback.

The main opportunity is visual craft. The current videos feel more like edited technical demonstrations than polished product films.

Improve their presentation through editing rather than repeating the entire recording process.

Consider:

* Selective zooming and cropping into the actual evidence.
* Larger, more readable terminal text.
* More effective use of screen space.
* Clear visual hierarchy.
* Better caption sizing and placement.
* Tighter transitions and less redundant tool output.
* Stronger emphasis on the session boundary, remembered reason, actual denial, expiry and changed convention.

Preserve the central creative proposition:

The session ended. The project kept what mattered.

Do not sacrifice clarity or authenticity for decorative effects.

Keep Treatment A within the three-minute competition limit and preserve the screen-recording format.

Treatment C should work as a concise standalone product-launch film, with a compelling opening and a clear payoff.

Use genuine recorded footage, actual tool results and truthful chronology. Retain the appropriate speed-up and controlled-probe labels.

Check that no account details, private paths, credentials or unrelated private information appear in either final cut.

Preserve the original verified videos. Produce polished alternatives rather than destructively replacing the existing deliverables.

If a proposed visual improvement does not actually make the video clearer or more compelling, retain the original treatment.

Do not initiate another large production workflow.

6. Final publication preparation

Prepare everything necessary for immediate release after my review.

Complete:

* Updated README with verified functional and incremental-value evidence.
* New benchmark definitions, methodology and results.
* Final polished video alternatives, if meaningfully improved.
* Accurate WORKBOOK.md and experiment ledger.
* Complete provenance and worklog documentation.
* Concise hackathon submission description.
* Concise product-launch description.
* Final publication checklist.

Verify that the repository contains no unintended private information, credentials, client material or sensitive recording artifacts.

Review ./check and run the relevant deterministic tests.

Preserve Git history and the established verified-checkpoint workflow.

Commit and push the verified deliverables to main.

Keep the repository private until I explicitly authorize publication.

Once publication is authorized, the remaining operational steps should be limited to making the repository public, verifying marketplace installation in a clean project, hosting the chosen video, updating its README link and submitting the entry.

Do not claim that public installation or video hosting has been verified before it actually has.

7. Execution strategy

Proceed autonomously.

Parallelize the independent benchmark and production-polish work where useful.

Prioritize experimental integrity and meaningful evidence over the quantity of new tests.

Do not modify the verified plugin merely to improve benchmark numbers. If an actual release-critical defect emerges, report it separately and evaluate its implications.

Do not delay submission for an ambitious experiment, marginal visual improvement or unfinished optional extension.

Preserve the existing working release and videos as fallbacks.

Adapt the scope dynamically to actual progress and the submission deadline: December 9, 2026, 08:00 UTC / 09:00 CET.

8. Final report

At completion, provide:

1. The final repository commit and confirmation that the verified implementation remains intact.
2. The new benchmark results, including the experimental arms, measured differences, limitations and whether the hypotheses were supported.
3. The strongest product benefits that can now be stated confidently in the README.
4. A summary of README improvements.
5. The final video files and meaningful differences from the original versions.
6. The final submission description.
7. The exact remaining owner actions required for publication and submission.

Be explicit about anything that was not verified or completed.

We are not trying to squeeze another perfect score out of an already successful functional evaluation.

We are trying to establish whether Workbook genuinely makes experienced AI-assisted development better, communicate that value convincingly, and finish the release.

This is the final run before publication.

Proceed.

## What I did

- **Checked the release.** I confirmed main at `8ff8e60`. The plugin in `solution/` is unchanged since `d53fc04`, and the earlier results, functional benchmark and original videos are untouched.
- **Designed and froze the benchmark before any model run.** That is the Knowledge Compounding Benchmark (`evals/compound.py`, `docs/eval/compounding.md`, `tests/test_compound_graders.py`).
  - Four hypotheses.
  - Six arms: vanilla, empty Workbook, flat `CLAUDE.md`, Workbook, and large variants with 38 look-alike, scoped and superseded items.
  - Five unseen tasks with executed graders.
  - The knowledge is synthetic, and each arm holds the same facts.
- **Ran 90 runs on Sonnet:** 3 repetitions, on included capacity.
- **Found and corrected a grader error.** After r0, every arm failed t1. I read the answers. The knowledge arms had returned 2609, which is the half-up rounding the project's own money rule asks for. The grader accepted only 2610. I widened it to accept both, added a test for the case, and regraded r0 from its kept folders, keeping the original `results.json`. I disclosed this in the method, the ledger and the README.
- **Results.**
  - Every arm with the knowledge: 15/15. Cold arms: 9/15. They added VAT twice and edited a frozen file, 6 of 6 runs each.
  - Workbook equals the flat file on correctness and costs about 14 % more per run.
  - The large Workbook arm is the most expensive.
  - I kept these negative findings as they came out.
- **Left out Experiment C (multi-session chain), and said so.**
- **README.** I added a short, limited section with the compounding table. I also added a note that the marketplace install has not been tested from GitHub, because the repository is private.
- **Made polished cuts of the same take** (`demo/recording/polish.py`). The originals are kept.
  - Evidence spotlights with word-for-word pull quotes.
  - Zoomed shell output.
  - Larger captions with session badges.
  - A stronger session-boundary card.
  - C now opens on the session-2 answer.
  - I checked every hold frame by eye, and colour-scanned every frame at 4 per second for the usage-limit banner. None was found.
- **Wrote the release documents** (`docs/release/submission.md`): submission description, product-launch description, owner checklist.
- **Updated the project files.** WORKBOOK.md (via `wb map set`), provenance, `evals/README.md`, the runbook (section 7), and experiments.md (row C6 and its lessons).
- **Removed a local absolute path** from the new results files.
- **Reviewed the harness diff myself.** I didn't use the review skill, because the plugin wasn't touched.
- **Verified:** unit tests 183 OK (1 skipped), `./check` all good.
- **Committed and pushed** to the branch and fast-forwarded main.

## Files changed

- `README.md`, `WORKBOOK.md`
- `docs/eval/compounding.md`, `docs/eval/experiments.md`, `docs/demo/recording-runbook.md`, `docs/provenance.md`, `docs/release/submission.md`
- `evals/compound.py`, `evals/README.md`, `tests/test_compound_graders.py`
- `evals/results/20261209T043617Z-compound/{results,regraded}.json`, `evals/results/20261209T043907Z-compound/results.json`
- `demo/recording/polish.py`, `demo/video/workbook-A-the-next-shift-polished.mp4`, `demo/video/workbook-C-i-told-it-once-polished.mp4`
- this entry

## Where it stands

Done from my side, and waiting for the owner. The owner still needs to:
- choose between the original and polished cuts;
- upload the videos (hosting not tested);
- decide when to make the repository public;
- after that, test the marketplace install from GitHub.

Not done: Experiment C, and Opus runs of the compounding benchmark.
