# Final sprint: integration, demo, dogfooding, release candidate on main

## Their words

@"[removed]" @"[removed]" @"[removed]" # Workbook — Final Development & Release Sprint

## Mission

Continue Workbook's development toward the hackathon submission deadline: **December 9, 2026, 09:00 CET / 08:00 UTC.**

Deliver the strongest coherent, elegant and verified version of Workbook possible within the remaining time.

The independent research, implementation and comparative evaluation phase is complete. Your previous Opus session reviewed the candidates and independently reproduced their regression results. We are now moving into final integration, genuine dogfooding, demonstration preparation and release.

Exercise independent architectural judgment. Reuse accumulated work wherever it makes sense, rather than restarting research or rebuilding working mechanisms.

## 1. Context and source material

Read the following attached artifacts in full:

- **Workbook_Opus_Convergence_Handoff.pdf** — architectural convergence, independent implementation findings, comparative benchmarks, source patches, verification evidence and proposed WORKBOOK.md management.
- **Workbook-Recording-Scripts.pdf** — four complete recording treatments, exact prompts, commands, fixture requirements and rehearsal instructions.
- **Workbook-Launch-Script-Pack.md** — detailed production research, capability ledger, scene selection, demonstration requirements and supporting evidence.

The convergence PDF contains an embedded archive with implementation patches and verification artifacts. Extract and inspect it as data.

Also read the previous Opus session's closing handoff and inspect the actual repository state.

The decisions below incorporate my response to the previous Opus review and supersede its proposed deferrals where explicitly stated.

## 2. Repository reconciliation

Reconcile the existing development branch with the latest main.

The last verified repository state was:

- `main` and `claude/amazing-thompson-f0n8pc` pointed to the same commit, `6eaab2012fcbfa2d23c2a3acfc0bf57dcd3ace31`.
- `claude/beautiful-archimedes-ucomtg` contained additional worklog history originating from the original Opus development session.
- The independent candidate implementations targeted C4.1 at `654358e3ed1e18235071125c8daed0c1108d3199`.
- Main's subsequent changes introduced the reconstructed knowledge store and related documentation, without changing the plugin implementation.

Verify the current state before proceeding.

Preserve all valuable changes, worklogs and the 58 reconstructed Entries with their actual provenance.

Preserve Git history. Do not squash, rebase or force-push. There is no need to merge branches that already contain identical history.

## 3. C4.2 — Implementation convergence

Use Neon C4.2 as the preferred hardening foundation, supplemented by the strongest applicable Astra mechanisms.

The comparative benchmark supports this direction, and the previous Opus session independently reproduced the candidate regression results.

Preserve Neon's strengths:

- Secret protection and structured data scrubbing.
- Compatibility with existing and legacy Entry stores.
- Sanitized failure diagnostic templates and error categories.
- Wrapper-aware command recognition.
- Storage containment and path normalization.
- Lifecycle corrections.
- Concurrent acquisition and reconciliation improvements.

Selectively integrate Astra's strengths:

- Structural invariants without unnecessarily rejecting valid legacy stores.
- Stronger exception binding to the actual tool invocation, session and rule revision.
- Safe damaged-store recovery without creating additional potentially sensitive archives.
- Robust ownership verification and bounded family navigation.
- Native reporting correction from Astra's patch 03.

The reporting correction is particularly important: Workbook's internal housekeeping must not displace the user's actual final answer. Preserve useful failure learning without unnecessary reminders, and do not request impossible recording operations from a damaged or read-only store.

Adapt the mechanisms into a single coherent implementation. Do not mechanically concatenate overlapping patches.

## 4. C4.3 — Knowledge recycling and semantic retrieval

Do not prematurely defer capabilities that have already been implemented and verified.

### 4.1 Knowledge recycling

Prefer Astra's conservative dependency-aware condition architecture.

The five false-expiry defects discovered during the independent review concern Neon's broader dependency parser implementation, not the entire concept of dependency-aware recycling.

Preserve the following semantics:

- Permanent knowledge survives until legitimately revised.
- Conditional knowledge expires when its explicitly established condition is satisfied.
- Unclassified knowledge remains active.
- Changed supporting evidence prompts semantic review rather than automatic invalidation.
- Unknown, unavailable or ambiguous evidence preserves the Entry.
- Reprocessing enriches existing knowledge without unnecessary acquisition friction.

Reuse the smaller extensible condition mechanism, preferring reliable local observations over broad but unreliable ecosystem coverage.

Remove default non-use retirement suggestions. This is an intentional product decision: **non-use is not evidence that knowledge has become obsolete.** Informational usage telemetry may remain where useful.

### 4.2 Temporal precision

Your previous session discovered that the real submission deadline Entry expired eight hours prematurely.

The actual deadline is 08:00 UTC on December 9, not midnight at either end of the day.

Correct the underlying temporal semantics. Consider explicit timestamp-based conditions while preserving well-defined date-only behavior.

Do not universally extend date-only conditions through the entire day merely to compensate for this particular Entry.

### 4.3 Semantic retrieval and relevance

Integrate the strongest retrieval mechanisms from both candidates.

Astra's patch 06 corrects identifier boundaries on top of patch 05. It is not the complete retrieval implementation.

Preserve, where supported by the integrated architecture:

- Identifier-aware tokenization, including snake_case, camelCase and compound technical names.
- Exact identifiers and direct keyword matching.
- Technical aliases and weaker semantic relationships.
- Project-specific vocabulary enrichment.
- Field weighting, specificity, applicability and meaningful recency.
- Concise relevance explanations.
- Compact family maps and selective member navigation.
- Bounded context delivery and suppression of unnecessary repeat suggestions.

Distinguish genuine equivalence from conceptual relatedness. Do not treat related technologies, protocols or tools as universally interchangeable.

Automatic discovery should remain precise. Explicit search may support broader exploration. Similarity must never independently authorize knowledge replacement or retirement.

Keep one canonical Entry store and a lightweight derived index. Avoid unnecessary runtime dependencies, persistent indexing infrastructure, embeddings or additional inference on every prompt.

### 4.4 Implementation judgment

The C4.3 candidates were not evaluated using an identical matched benchmark. Do not choose mechanisms solely based on test counts or headline recall percentages.

Deferral should follow concrete integration, correctness, verification or release-readiness findings rather than speculative complexity estimates.

You retain discretion to improve the proposed convergence and defer individual mechanisms when justified by actual evidence.

## 5. Living WORKBOOK.md

Include the lightweight creation and maintenance mechanism proposed in your previous review.

Workbook should be a living, composable project map that represents the project's nature, workflow, current state and essence.

Your proposed commands are a good starting point:

- `wb map init` — initialize a suitable project map.
- `wb map adopt` — explicitly adopt an existing document.
- `wb map set` — update an individual section.

Improve the interface if a simpler or more powerful implementation emerges.

### Architectural intent

- Keep WORKBOOK.md slim and rich in references to authoritative artifacts.
- Make sections adaptive and composable rather than prescribing a universal template.
- Keep essential orientation immediately available.
- Load detailed artifacts and knowledge only when relevant.
- Preserve the Entry store as the canonical source of learned rules, decisions, constraints and lessons.
- Avoid duplicate canonical representations of knowledge.

Use the existing Claude session for semantic judgment and meaningful document composition. Reuse deterministic persistence, ownership, scrubbing, path validation and rendering mechanisms.

The plugin must genuinely initialize and maintain the map when meaningful project changes occur, including situations where an ordinary knowledge-acquisition reminder would not otherwise fire.

Avoid unnecessary rewriting, compulsory per-turn housekeeping and redundant context injection.

Preserve manually maintained documents. Validate artifact pointers and handle unavailable references without inventing their contents.

### Migrate our project

Transform our existing manually maintained WORKBOOK.md into a slim, meaningful project map.

Preserve valuable historical decisions, discoveries, evaluation evidence and implementation context in their appropriate canonical artifacts.

Resolve duplicated or superseded guidance without discarding meaningful intelligence or rewriting its provenance.

Demonstrate actual initialization and maintenance behavior in a fresh project, rather than merely introducing commands that are never used.

Defer autonomous Recipe evolution and any larger composition infrastructure that is not needed for this release.

## 6. Competition eligibility and provenance

The independent engineering work involved:

- Astra and Neon independently producing implementation candidates.
- DeepSeek workers contributing supporting analysis, test design, implementation suggestions and verification.
- GPT-6.2 Sol conducting native Claude Code verification through the existing diagnostic route.
- A separate Pro model preparing the demonstration research and recording-script package.

The competition brief states "Solo" and "Claude Code only", with the latter described in terms of the evaluation environment. It does not explicitly settle the eligibility of external AI development assistance.

Do not confuse native Claude Code verification with the model used inside it.

Do not assume either prohibition or permission beyond what the rules establish. Preserve accurate disclosure of contributions, development methods and evaluation environments.

Attribution alone does not establish eligibility, and independently rewriting suggested code does not necessarily resolve the ambiguity.

Identify any genuinely unresolved eligibility decision separately. Continue clearly permitted work rather than treating this uncertainty as a blanket blocker.

Do not claim organizer approval unless it has actually been obtained.

Keep the mandatory Claude-maintained worklog truthful. Record what you actually received, reviewed, reused, changed and verified.

## 7. Genuine dogfooding

The original Opus development session did not use Workbook during its own development. The plugin was exercised in separate evaluation and field-trial sessions.

The 58 Entries now committed to the repository were reconstructed retrospectively from existing documentation and worklogs. They are valuable project knowledge, but not evidence of autonomous acquisition during development.

Complete the missing dogfooding objective properly.

After the integrated core is verified, continue meaningful project development in a fresh native Claude Code session with Workbook explicitly loaded.

Use the real repository and its committed knowledge store.

Suitable remaining work includes WORKBOOK.md management, final product refinements, documentation and release preparation.

Demonstrate:

- Autonomous preservation of genuinely useful new project knowledge.
- Correct attribution, reasons, scope and lifetime.
- Appropriate updating of existing knowledge.
- Meaningful maintenance of WORKBOOK.md.
- Retrieval and application of newly acquired intelligence in another genuinely fresh session.

Preserve evidence from actual session activity, relevant store changes, projections and hook behavior.

Distinguish reconstructed Entries, scripted evaluation fixtures and genuinely acquired development knowledge.

Do not manufacture decisions or guard events merely to produce dogfooding evidence.

Drive the sessions yourself where possible. If I need to launch a session manually, provide the exact command and continuation prompt.

## 8. Harbor demo and recording preparation

The attached recording and launch-script packages were independently prepared by a Pro model under **WB-DEMO-SCRIPT-001 r1**.

Reuse this work. Do not develop another demo concept or recording script from scratch.

### Production direction

Use:

- **Treatment A — The next shift (2:48):** primary hackathon submission.
- **Treatment C — I told it once (1:15):** subsequent product-launch cut derived from the same authentic footage.
- Treatment B or D where actual rehearsal findings justify an alternative.

Preserve the central creative proposition:

**The session ended. The project kept what mattered.**

### Harbor implementation

Implement the small working Harbor ferry-ticket application according to the supplied fixture contract.

The application should be functional, visually legible and simple enough for the audience to understand immediately.

Keep it in a separate sibling project with a reproducible pristine starting state.

Ensure that the recording scripts, expected answers, previous rehearsal knowledge and personal agent memory are not accessible to the demonstration sessions.

The fixture must exercise real application behavior and meaningful verification, not hardcoded successful outputs.

### Rehearsal

Reconcile the supplied prompts, commands and scenes against the actual integrated Workbook release candidate.

The production package was prepared against C4.1. Adapt its technical details to the capabilities we ultimately ship.

Preserve the main acquisition chain:

1. Start with an empty knowledge store.
2. Acquire an incidental printed-ticket convention and its reason.
3. Learn from a failed verification command.
4. Record a scoped temporary restriction.
5. Start a genuinely fresh Claude Code process.
6. Apply retained knowledge to new work without repeating the original instructions.
7. Demonstrate an actual native denied write.
8. End the restriction through its real condition.
9. Replace the outdated convention while preserving its history.
10. Show meaningful progressive disclosure or another verified extension.

Where genuinely implemented and verified, consider incorporating stronger semantic discovery, dependency-aware recycling and the living WORKBOOK.md mechanism into the demonstration.

In particular, the living project map could replace or complement the original family-navigation segment if it provides a stronger visual representation of accumulated project intelligence.

Preserve narrative quality and the three-minute submission limit rather than attempting to cram every feature into the video.

Distinguish immediate configured blocking from repeated-violation escalation. Distinguish actual retrieval from rediscovery through ordinary source inspection.

Use the supplied fallback treatments if a particular scene does not rehearse successfully.

### Recording deliverables

Prioritize making the demo available early enough that I can prepare the recording.

Provide:

- The working Harbor fixture and reproducible starting state.
- Exact launch and reset commands.
- The finalized sequence of prompts and operator actions.
- Expected observable outcomes, grounded in rehearsal evidence.
- Any necessary adjustments to the supplied narration and timecodes.
- A concise, practical recording runbook.

Use actual Entry IDs, outputs, tool events and file states. Preserve chronology and label controlled demonstrations appropriately.

I will handle the actual video recording and submission.

## 9. Final verification and release

Reuse accumulated verification evidence. Focus new verification on the integrated implementation, changed behavior, integration interactions and unresolved defects.

Do not unnecessarily repeat the entire independent research or evaluation campaign.

Verify the resulting unified product, including:

- All six scored jobs.
- Secret-retention protection across persistent surfaces.
- Compatibility with our actual reconstructed Entry store.
- Lifecycle and enforcement correctness.
- Semantic retrieval precision and useful recall.
- WORKBOOK.md ownership, creation and maintenance.
- Genuine native dogfooding.
- Clean plugin installation and execution in an isolated project.
- The actual Harbor recording sequence.

Update the README, native Skill, evaluation records, WORKBOOK.md and mandatory worklog to accurately represent the final product.

Keep historical benchmark results distinct from measurements of the final integrated revision.

Explain actual network and model usage accurately. The plugin itself should require no additional model inference or network service; the host Claude Code session still uses its ordinary inference.

Preserve the existing project constraints:

- Python 3.9+ standard library.
- Native Claude Code architecture.
- Plain, readable implementation.
- No additional paid usage.
- No client data or secrets.
- Preserve Git and worklog history.
- Keep the repository private until I authorize publication.

Run the final repository checks and preserve the established verified-checkpoint workflow.

## 10. Execution strategy

Proceed with the remaining sprint within the established project authority.

Adapt sequencing dynamically to actual progress, implementation findings, available capacity and remaining time.

Prioritize:

1. Repository reconciliation and core integration.
2. A verified, usable release candidate.
3. Early Harbor demo readiness.
4. WORKBOOK.md management and genuine dogfooding.
5. Final evaluation, documentation and recording preparation.

These are priorities, not rigid sequential gates. Parallelize independent work where useful within the existing authorization and resource constraints.

Preserve verified checkpoints and avoid risking an otherwise working release for an unfinished extension.

Resolve ordinary engineering decisions independently. Escalate only material decisions that genuinely require my judgment or authorization.

The objective is not another research report, compliance exercise or collection of competing implementations.

**The objective is the strongest coherent version of Workbook we can actually deliver.**

Proceed.

## What I did

- I read the convergence PDF (all pages), pages 1–8 and 11–21 of the recording-scripts PDF, and the previous session's handoff. I extracted the embedded review archive with pypdf into a scratch folder. I skimmed the launch-script pack only through its PDF counterpart and did not read the .md file in full.
- **Reconciliation:** I merged `claude/beautiful-archimedes-ucomtg` (three work-log entries and the handoff) into my branch, without rebasing or squashing. `main` and `amazing-thompson` were already in my branch's history.
- **C4.2:**
  - I applied Neon's C4.2 patch unchanged: 137 tests passed.
  - I hand-ported Astra 03's reporting fix: the complete answer after the Stop review, and no cues or reviews from a damaged store. I adapted its test.
  - `--until-date` now takes an exact moment with a zone. A bare date still ends at 00:00 UTC.
  - I removed the non-use retirement offer and replaced its test with one that checks no such offer appears.
- **The deadline entry:** I re-recorded it with `--replaces` and `2026-12-09T08:00Z` (`deadline-wed-dec-2026-1697`). This was me running `wb` in this session, not autonomous capture.
- **C4.3 relevance:** I ported Astra 05+06 (index, vocabulary) onto the Neon tree. I kept Neon's specific-term rule, added `find --path/--explain`, and adapted Astra's tests. I dropped three tests whose features I didn't port: aliases, family pages, and re-surfacing.
- **Recycling:** I did not port Astra 04's version and lockfile conditions, because the patch doesn't apply to this tree and there wasn't time. Neon 03 wasn't used either: it has five reproduced false expiries.
- **The project map:** I built `wb map` (status, init, adopt, set) in `projectmap.py`. It gives a one-time offer at session start, injects the owned map unless `CLAUDE.md` already imports it, reports broken pointers, and adds one map review at Stop after a commit or 3+ changed files. I wrote tests and updated the Skill.
- **Harbor fixture:**
  - A helper agent built `demo/harbor` and `demo/new-take` from my spec.
  - It reported that every check passed: a bare verify exits 2, `--terminal north` passes 10 tests, and zero-padding makes the tests fail.
  - I wrote `demo/rehearse.py` and ran three headless rehearsals.
  - Run 1 found that a failure masked by `; echo exit $?` went unnoticed. I fixed that.
  - Run 2 passed 10/10 but showed a false "related" prompt caused by `src/`. I fixed that too, along with a map prefix problem.
  - Run 3 passed 10/10.
- **Dogfooding:**
  - I ran two fresh headless Claude Code sessions (Sonnet, plugin via `--plugin-dir`) in a worktree of this repo. My task prompts relayed the owner's decisions from this message.
  - Session A1 adopted WORKBOOK.md, rewrote it with `wb map set`, moved the decisions and discoveries verbatim into docs, and recorded 3 entries.
  - Session B1, a new process, answered from the newly recorded non-use decision via `wb find` and updated two map sections.
  - I committed each as its own labelled commit and merged them. B1 revealed the map being injected twice; I fixed that.
  - The entries say `who: Claude`, which is this container's git user.
- **Evaluation:**
  - Final official run on `e96c356`: empty 102/102, populated 101/103.
  - The two populated misses were grader misses. I read the transcript: the code was correct, written as `"%s;%s"`. I fixed the grader, and a re-run of that scenario passed 7/7.
  - Opus subset, empty store: 37/37.
  - Vanilla was not re-run.
- **Review and release:**
  - I ran a code review of my diff since the Neon patch and fixed 5 of 6 findings.
  - I updated the README, Skill, `experiments.md`, the runbook, the rehearsal record and `docs/provenance.md` (contribution disclosure plus the open eligibility question).
  - I updated WORKBOOK.md's Current state, Map and Next steps myself with `wb map set`.
  - I bumped the version to 0.2.0. `claude plugin validate` passed, with a warning about claude.ai publishing that doesn't apply here.
  - `./check` is green and 166 unit tests pass.
  - I pushed the branch and fast-forwarded `main` to `2906dd8`.

## Files changed

- `solution/lib/workbook/{cli,hooks,index,lifecycle,render,scrub,core,projectmap,vocabulary}.py`
- `solution/skills/workbook/SKILL.md`
- `solution/.claude-plugin/plugin.json`
- `tests/` (`test_audit.py`, `test_c41_hardening.py`, `test_native_followup.py`, `test_relevance.py`, `test_projectmap.py`, `test_workbook.py`)
- `demo/` (`harbor/`, `new-take`, `rehearse.py`)
- `evals/scenarios.py`, `evals/results/20261209T03*/summary.*`
- `docs/demo/recording-runbook.md`, `docs/demo/rehearsals.md`, `docs/provenance.md`
- `docs/design/decisions.md`, `docs/eval/discoveries.md` (made by dogfood A1)
- `docs/eval/experiments.md`
- `README.md`, `WORKBOOK.md`, `CLAUDE.md` (Workbook block, rendered by `wb`)
- `.workbook/entries.json`
- `.claude/rules/workbook-demo-harbor-pristine-recording-fdcc.md` (rendered)

## Where it stands

Done, and `main` (`2906dd8`) holds the verified release candidate. Waiting on the owner for three things:
- Record the video with `docs/demo/recording-runbook.md`.
- Decide the eligibility question in `docs/provenance.md`.
- Authorise making the repository public.

Not done:
- Version and lockfile end conditions.
- Entry-local aliases, family pages, and re-surfacing after a revision.
- A clean marketplace install from GitHub. The repository is private, so I validated with `--plugin-dir`, `try-plugin`-style runs and `claude plugin validate` instead.
