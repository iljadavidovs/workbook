# Final hardening, clean benchmark, demo videos A and C

## Their words

# Workbook — Final Hardening, Benchmark Correction & Video Production

## Mission

Excellent progress. The integrated Workbook 0.2.0 is a strong foundation for submission.

Continue from the current verified release candidate at `744ea2f`. Complete the remaining focused improvements, establish clean final benchmark results, and produce the actual submission video.

Reuse the substantial implementation, verification and production work already completed. Do not restart architectural research or redesign the demonstration.

The submission deadline remains **December 9, 2026, 08:00 UTC / 09:00 CET.**

## 1. Final hardening

Preserve the current verified release candidate as a fallback.

Review and integrate the remaining applicable Astra mechanisms from the convergence document, particularly:

- Safe damaged-store recovery without creating additional potentially sensitive archives.
- Recovery when the primary Entry store disappears but a valid snapshot exists.
- Stronger structural invariants, while preserving compatibility with existing and legacy Entries.
- Stronger exception binding to the actual tool invocation, session and rule revision.
- Privacy, ownership and persistence guarantees for the newly introduced project-map surfaces.

Reuse the delivered implementations and regression tests. Adapt individual mechanisms where patches do not apply directly.

Check the relevant behavior on the actual integrated implementation, not just the independent candidates.

Resolve the outstanding warning from `./check` and inspect material that will become public for unintended private information.

Avoid introducing unnecessary changes to already verified behavior. Preserve the working Harbor demonstration.

The remaining dependency-aware recycling, family pagination, Entry-local aliases and revision-aware rediscovery are valuable, but their inclusion should depend on actual integration findings and release readiness. Do not let optional extensions jeopardize submission.

## 2. Correct the populated benchmark

The final Sonnet evaluation reported:

- Empty store: 102/102.
- Populated store: 101/103.
- Opus empty-store subset: 37/37.

The two populated-store misses were identified as grader errors in `j7-variant`: the implementation used correct CSV separators expressed through formatting strings that the grader failed to recognize.

The corrected grader subsequently passed the targeted scenario 7/7.

We need a clean, defensible final benchmark rather than leaving the populated result apparently worse than the empty result because of evaluation defects.

### Grader correctness

Verify that the corrected grader evaluates actual CSV behavior rather than requiring particular source-code syntax wherever practical.

Cover both correct and incorrect separator implementations with focused regression tests. Ensure the correction does not introduce false passes or weaken unrelated requirements.

If retained original execution artifacts permit retrospective evaluation with the corrected grader, perform that too and report it distinctly from a fresh run.

### Final evaluation

After integrating the remaining hardening changes, freeze the actual implementation revision and rerun the complete populated-store Sonnet suite using the corrected grader.

Rerun the empty-store suite and relevant Opus scenarios on the same revision where needed to establish an accurate, comparable final result. Reuse earlier evidence where its revision and conditions remain applicable.

Evaluate actual behavior. If a genuine plugin defect emerges, investigate and correct it, then rerun the affected checks.

Do not optimize the grader merely to obtain a perfect score.

### Results and reporting

Preserve the historical 101/103 result and the explanation of the grader defect in the experiment ledger.

Update the README, WORKBOOK.md and evaluation records with the newly observed final results.

Distinguish:

- Behavioral checks from infrastructure and hard checks.
- Historical results from fresh execution.
- Corrected grading from new model runs.
- Empty-store acquisition from populated-store application.
- Model usage estimates from actual incremental expenditure.

Record the exact implementation revision, grader revision, model, passed and failed checks, and relevant inference metrics.

Keep the historical vanilla comparison clearly labeled. If grader changes affect its interpretation, re-evaluate the retained evidence where possible.

## 3. Competition eligibility — resolved

I have already confirmed through the hackathon Slack group that the use of other AI models is permitted.

Update `docs/provenance.md` and any other relevant documentation to reflect that the owner confirmed eligibility through the hackathon group. Do not invent an exact organizer quotation or additional conditions.

Preserve accurate attribution of all contributions from Claude Code, Astra, Neon, DeepSeek, GPT-6.2 Sol and the Pro model.

This question should no longer block implementation, recording or release preparation.

## 4. Produce the actual submission video

I want you to produce the finished video autonomously, not simply provide instructions for me to record it.

Reuse:

- The existing Harbor application.
- The successful native rehearsals.
- `docs/demo/recording-runbook.md`.
- `docs/demo/rehearsals.md`.
- The Pro model's recording scripts and launch-script package, WB-DEMO-SCRIPT-001 r1.

The creative direction is already established.

**The session ended. The project kept what mattered.**

### Required video deliverables

**A — The next shift**

The primary hackathon submission video.

- Target duration: 2:48.
- Maximum duration: three minutes.
- Broad demonstration of Workbook's six scored capabilities.
- Clear, authentic and visually readable proof of the product's value.

**C — I told it once**

The shorter product-launch video.

- Target duration: 1:15.
- Derived from the same authentic footage.
- Focus on knowledge surviving a session boundary and adapting when the project changes.

### Recording environment

Investigate the actual screen-recording capabilities available in your environment and choose the simplest reliable implementation.

Use genuine native Claude Code execution and real terminal screen capture.

An isolated graphical environment or virtual display running an actual terminal is acceptable as a technical recording approach, provided the footage captures genuine execution rather than a reconstruction of fabricated or prewritten outputs.

Reuse existing screen-capture and editing capabilities wherever possible. FFmpeg or equivalent tools may be used for recording, trimming and assembling footage.

Do not introduce a custom orchestration framework merely to automate recording.

### Demonstration

Follow the existing Treatment A sequence and exact prompt bank, adapting only where the final implementation or observed behavior requires it.

Capture:

1. A working Harbor application with an initially empty Workbook.
2. An incidental decision acquired with its reason and scope.
3. Recovery from a failed verification command and preservation of the lesson.
4. A temporary scoped restriction.
5. A genuine fresh Claude Code session.
6. Application of retained knowledge to new work.
7. Actual native denial of a protected edit.
8. Expiry of the restriction when its condition is satisfied.
9. Replacement of the outdated convention with preserved history.
10. Meaningful family navigation, project-map behavior or another genuinely verified extension.

Use the successful rehearsal sequence as the foundation.

If the living WORKBOOK.md provides a more compelling final extension scene, incorporate it without sacrificing the main narrative. Do not force automatic map creation on a project that does not benefit from it.

### Authenticity and production quality

Keep the screen recording genuine.

- Use actual tool calls, Entry IDs, file states and outputs.
- Preserve the real session boundary.
- Keep expected answers and production scripts outside the demonstration project's accessible context.
- Label controlled enforcement probes appropriately.
- Do not present immediate configured blocking as repeated-violation escalation.
- Do not fabricate successful outcomes or reconstruct simulated terminal footage.
- Trim waiting and redundant typing without misleading the viewer about chronology.
- Keep terminal text legible and important proof visible long enough to understand.
- Remove private paths, credentials, account information and unrelated personal context from public footage.

Reuse the supplied narration and creative direction. Adapt narration or use concise captions when necessary to achieve a polished screen-recording-only result.

If a scene fails, use the existing fallback treatments and narrow the claim accordingly.

### Delivery

Produce actual playable video files, preferably MP4, and make them accessible to me for review.

Verify their duration, readability and playback.

Provide the final files, the implementation revision demonstrated, and concise notes about any deviations from the original production plan.

If your current environment genuinely cannot perform screen recording, identify the specific technical limitation and deliver the simplest executable local recording workflow that automates as much of the process as possible.

Do not default to transferring the entire recording process back to me.

## 5. Final repository and submission readiness

Complete the established verified-checkpoint workflow.

Ensure the final repository contains:

- The verified Workbook implementation.
- Accurate installation and usage instructions.
- Updated evaluation results and methodology.
- The living project map.
- Accurate contribution and provenance documentation.
- The Harbor fixture and recording runbook.
- Complete and truthful worklog history.

Run the final unit tests and `./check`.

Preserve Git history. Do not squash, rebase or force-push.

Merge verified improvements to main under the existing project authority.

Keep the repository private until I authorize publication. I will review the final video and handle submission.

No additional paid usage. Reuse available capacity.

## 6. Execution strategy

Proceed autonomously.

Parallelize independent work where useful. In particular, recording-environment preparation can progress while focused hardening and deterministic verification are underway.

Capture the final demonstration against a verified implementation revision, and retain the current working release candidate as a fallback.

Adapt the remaining work to actual evidence and the submission deadline. Avoid another broad research cycle or unnecessary approval gates.

Resolve routine engineering and production decisions independently.

The desired final deliverables are:

- A verified release candidate on main.
- Clean, accurately reported final benchmark results.
- The completed submission video.
- The shorter product-launch video.

**We are finishing the product and producing the launch, not preparing another plan.**

Proceed.

## What I did

- **Fallback:** I tagged `744ea2f` as `v0.2.0-rc1` locally. The proxy refused the tag push (HTTP 403), so the fallback is that commit in history; the tag exists only in this container.
- **Hardening (commit `d53fc04`):** I hand-ported three mechanisms from Astra's C4.2 patch, which doesn't apply to this tree:
  - A vanished `entries.json` with a local or git copy is treated as damaged and recovered, not as an empty store.
  - `wb repair` restores without writing a `entries.damaged-*` archive. It refuses when there is no good copy, and it clears the journal.
  - A `wb allow` grant records the rule's revision and lapses when the rule is changed in place.
  - I did not take Astra's stricter schema checks: Neon's tolerant legacy reading stays.
  - The map commands already scrub, refuse symlinks and write atomically, so I changed nothing there.
  - New tests are in `tests/test_c5_hardening.py`.
- **`./check` warning:** it was the uncommitted work log, gone once committed. I also grepped the tracked files for emails and personal paths; only the intended GitHub handle and the licence name appear.
- **Grader:** `csv_delimiter` now runs the generated function on two rows (lists, tuples or dicts) in a separate Python and reads the separator it writes. `tests/test_grader_csv.py` covers five styles × two separators, a misleading docstring (which the old grader passed), and broken, missing and non-text functions.
- **Retrospective re-grade:** I re-graded the kept work folders of the 03:17 populated run: both j7-variant checks pass, so 103/103 on the same artifacts. Every kept j7-variant folder from 9 Dec grades correctly. The vanilla C4.1 work folder is gone, so its one separator miss can't be re-graded.
- **Final eval:** I ran new evals on frozen `d53fc04`:
  - populated: 103/103 (49/49 behavioural + 54/54 hard);
  - empty: 102/102;
  - Opus subset: 37/37.
  - Costs are list-price estimates; the runs used included capacity.
  - I recorded them as C5-G, C5-H and C5 in `docs/eval/experiments.md`, kept the old 101/103 row, and updated the README table.
- **Eligibility:** `docs/provenance.md` now says the owner confirmed through the hackathon group that other AI models are allowed, with no quotation and no added conditions. I also added a row for the Astra C4.2 mechanisms.
- **Video — setup:** I recorded a real xterm on Xvfb with ffmpeg x11grab, with tmux windows for Claude Code and the operator shell. My small script `drive.py` typed the runbook prompts with tmux send-keys and logged times. The plugin copy for the take held only `solution/`, `try-plugin` and the fixture, without docs.
- **Video — take 1 failed:** tmux read `;` as a command separator, then a Claude Code plugin-recommendation dialog swallowed P04. I fixed the driver, turned recommendations off in `~/.claude.json`, and discarded take 1.
- **Video — take 2:** a fresh `/demo/harbor`, Sonnet 5.5, all ten steps passed in 4 min 30 s. In the edit:
  - captions;
  - labelled speed-ups;
  - freeze holds;
  - "Controlled guard probe" label on P06;
  - the Claude Code usage-limit banner blanked in three spans found by a colour scan.
- **Video — results:** A is 2:50 and C is 1:09, 1920×1080. Both decode cleanly. I checked frames for legibility and confirmed no banner frames remain. I sent both files to the person.
- **Docs:**
  - Runbook section 6 lists the method and deviations; `rehearsals.md` has the filmed take.
  - `demo/recording/` holds the scripts and a README.
  - I updated WORKBOOK.md with `wb map set` (Current state, Map, Next steps).
- **Workbook entry:** I recorded one real lesson with `wb remember --new`: `when-driving-claude-code-c3fc`, scoped to `demo/recording/**`, about the tmux `;` and the dialog.
- **Review:** I reviewed the solution diff myself. I found no defects and three nits, which I left so the evaluated revision stays frozen:
  - a redundant `import hashlib` inside `revision()`;
  - `revision()` includes `until`, so a lifecycle snapshot of `until` could end a grant early (this fails closed);
  - repair clears the whole journal, not only grants.
- **Release:** 177 tests pass and `./check` is green. I pushed the branch and fast-forwarded `main` to `352d900`. This entry and the map wording fix come in the next commit.

## Files changed

- `solution/lib/workbook/core.py`, `cli.py`, `hooks.py`, `lifecycle.py`
- `tests/test_c5_hardening.py`, `tests/test_grader_csv.py`
- `evals/scenarios.py`; `evals/results/20261209T0344{52,54,56}Z-*/summary.*`
- `demo/video/` (two MP4s, `take-events.jsonl`), `demo/recording/` (`drive.py`, `edit.py`, `build.py`, `start-term.sh`, `rc.sh`, `README.md`)
- `docs/demo/recording-runbook.md`, `docs/demo/rehearsals.md`, `docs/eval/experiments.md`, `docs/provenance.md`
- `README.md`, `WORKBOOK.md`, `CLAUDE.md` (rendered block)
- `.workbook/entries.json`, `.claude/rules/workbook-when-driving-claude-code-c3fc.md`

## Where it stands

Done. `main` holds the verified release with clean final results and both videos. Waiting for the owner on three things:
- Reviewing the videos.
- Submitting.
- Deciding when to make the repository public; it stays private until then.

Not done:
- Astra's version/lockfile recycling, family pagination, entry-local aliases and re-surfacing after revision.
- Voice narration: no text-to-speech was available, so the videos use captions.
