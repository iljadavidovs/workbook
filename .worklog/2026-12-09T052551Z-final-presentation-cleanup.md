# Final presentation and repository cleanup

## Their words

# Final Presentation & Repository Cleanup

Keep the verified implementation and all benchmark evidence unchanged.

## README

Make the README substantially shorter, elegant and product-oriented. Remove all references to Recipes.

Present Workbook's core capabilities and living WORKBOOK.md, concise installation instructions, essential privacy and architecture information, and the demonstration.

Use only this compact evaluation table:

| Benchmark | Claude Code | Empty Workbook | Populated Workbook |
|---|---:|---:|---:|
| Functional checks | 79/102* | **102/102** | **103/103** |
| Unseen tasks | 60% | 60% | **100%** |

Identify the historical vanilla functional baseline and the separate experimental protocols in a concise footnote.

Mention the 90-run experiment, 183 passing unit tests and 37/37 Opus checks briefly outside the table.

Explain that accumulated knowledge improved correctness, while Workbook matched an equivalent organized CLAUDE.md with additional inference overhead. Its distinguishing value is acquiring, maintaining, scoping and enforcing that knowledge.

Keep detailed evaluations, alternative configurations, cost comparisons and methodology in the linked documentation.

## Repository cleanup

Keep the public repository focused on the product, its reproducible demonstration and meaningful engineering evidence.

Retain:
- demo/harbor/
- demo/new-take
- demo/rehearse.py

Archive the recording and editing infrastructure rather than presenting it as part of the product. Preserve reproducibility and provenance through the existing Git history and documentation.

Once the final videos have been safely delivered, backed up and hosted externally, remove redundant MP4 files from the current repository tree. Replace their references with the hosted links.

Do not rewrite Git history or discard the only available copies of any footage.

Update affected documentation and verify that the remaining demo commands still work.

## Video correction

Fix the unintended dark hold around 01:00 in polished Treatment A. A hold without spotlight regions or a crop should preserve normal brightness.

Improve the readability of the three displayed Entries and check both cuts for equivalent defects.

Re-render from the existing footage. No new recording.

## Completion

Run the relevant final checks, commit and push the presentation changes.

Keep the repository private until I authorize publication.

No further feature development or evaluation campaigns.

## What I did

- **Fixed the dark hold.** The ~1:00 hold in polished A ("Three entries") was dimmed with nothing highlighted. A hold without a spotlight or a crop now keeps normal brightness.
- **Made the three entries readable.** They are set large over the frame, with the same words as `wb list` printed them, held for 6.5 s. I also split the history quote per entry.
- **Re-rendered both polished cuts** from the existing take: A 2:52, C 0:56. No new recording.
- **Checked both cuts for the same defect.** I compared the brightness of every hold against its plain frame: every darkened hold has an outline or a panel. A banner scan at 4 frames per second found nothing.
- **Committed the fix as its own commit** (`671528a`), so `polish.py` is in history before the archive.
- **Archived the recording and editing tools.** I removed `demo/recording/` from the tree. Git history keeps it, last at `671528a`. Runbook section 8 gives the restore command and the steps.
- **Ended the Workbook lesson scoped to `demo/recording/**`**, giving that reason. It stays in history, and its content is now in the runbook.
- **Rewrote the README.** It went from 213 to 116 lines: capabilities, the living `WORKBOOK.md`, install, privacy and architecture, the demo, the evaluation table you gave with its footnote, the brief mentions, limits, and provenance. No Recipes.
- **Removed Recipes from the WORKBOOK.md next steps** and updated the map.
- **Updated the release checklist** with the hosting step and the MP4-removal step.
- **Kept the MP4s.** The removal condition (videos hosted and backed up outside the repository) is not met, so the repository still holds the only copies.
- **Verified the demo commands.**
  - `demo/new-take` made a fresh take. In it, `harbor.py printed 47` works, and `verify.py --terminal north` passes: 10 tests, the baseline count.
  - `demo/rehearse.py --help` works. I didn't run it: it would start model sessions.
  - `./try-plugin` prints its usage.
- **Checked the rest:**
  - the README links resolve;
  - the plugin is unchanged since `d53fc04`;
  - unit tests are OK;
  - `./check` is all good;
  - a private-info scan of the changed docs is clean.

## Files changed

- `README.md`, `WORKBOOK.md`, `CLAUDE.md` (managed block), `.workbook/entries.json`
- `.claude/rules/workbook-when-driving-claude-code-c3fc.md` (removed when the lesson ended)
- `demo/recording/*` (removed from the tree; in history)
- `demo/video/workbook-A-the-next-shift-polished.mp4`, `demo/video/workbook-C-i-told-it-once-polished.mp4` (re-rendered)
- `docs/demo/recording-runbook.md`, `docs/provenance.md`, `docs/release/submission.md`
- this entry

## Where it stands

Done, except one step that waits for you: removing the MP4s from the tree and linking the hosted videos, once you have hosted and backed them up (`docs/release/submission.md` lists the steps). The repository stays private.
