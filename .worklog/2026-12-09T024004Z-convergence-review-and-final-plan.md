# Convergence review and final sprint plan (no implementation)

## Their words

[pasted: "Workbook Final convergence" engineering brief, a PDF of about 11 pages with an embedded review archive] Thanks for clarifying. The 58 reconstructed Entries are now committed to main by a separate session, with their actual provenance preserved.

We should complete the missing dogfooding objective properly rather than merely reconstruct historical knowledge.

First, inspect and reconcile the current repository and branch state. Preserve the existing worklog, reconstructed Entries and all valuable committed changes.

Read the attached convergence document in full. Review the independent implementations, findings and proposed architectural decisions against your own implementation.

Prepare a concrete plan for the remaining sprint, including the lightweight WORKBOOK.md creation and maintenance mechanism, genuine dogfooding in a fresh Workbook-enabled development session, and final C5 preparation.

Exercise your own architectural judgment. Reuse existing work wherever it makes sense rather than rebuilding everything.

Review and plan first. No implementation or merges yet.

## What I did

- I read all 11 pages of the PDF. I extracted its embedded archive into an isolated scratch folder and verified it against the hash in the PDF and its own SHA256SUMS. I read it as data; I did not run the controller probe.
- I checked the branches. `main` is two commits ahead of my branch: the reconstructed store and a work-log entry. My branch has one work-log commit that `main` lacks. Neither side changes `solution/`, so the frozen C4.1 baseline the candidates target is our current code. `claude/amazing-thompson-f0n8pc` equals `main`.
- In throwaway clones in the scratchpad, I applied the candidate patches and ran their test suites:
  - Neon C4.2 applies cleanly to our tree and passes 137 tests.
  - Neon C4.2 + 03 + 04 passes 145 tests.
  - Astra's full stack passes 190 tests.
  - Astra's 03 reporting fix does not apply onto Neon C4.2; it needs a hand port.
- I read the C4.2 benchmark item by item against C4.1. The real C4.1 gaps are symlinked store folders, marker spoofing in Markdown, shell-guard gaps, allow-wrapper isolation, malformed stores, parallel duplicate records, family nesting, and retrieval precision. Neon C4.2 fixes all of these except one legacy fixture.
- I loaded the real 58-entry store with both code versions. This found a genuine bug: the deadline entry, recorded `--until-date 2026-12-09`, was ended at 00:00 on the deadline day, eight hours early.
- I wrote the plan in my reply. I changed no code and merged nothing.

## Files changed

- This entry only. The scratch clones and the extracted archive are outside the repository.

## Where it stands

Waiting for the owner to approve the plan, and to decide three things:

- whether code from the independent agents may be included under the brief's solo and Claude-Code-only rules;
- when they will record the video;
- whether they will drive the dogfooding session themselves or have me drive it headless.
