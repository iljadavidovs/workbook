# Workbook store reconstructed, development history exported

## Their words

I want to inspect the complete history of Workbook's own development and accumulated intelligence.

**1. Fix `.workbook/entries.json`.**

You mentioned that this file is committed to Git. I independently checked both `main` and `claude/beautiful-archimedes-ucomtg`: neither contains it, and neither has any commit history for this path.

Investigate the actual remote filesystem, local Git history, temporary dogfooding clones, evaluation artifacts and embedded Entry snapshots. Determine where the file actually exists or existed.

Recover the genuine accumulated project knowledge and ensure that this repository has a valid `.workbook/entries.json`, committed and pushed according to our existing checkpoint workflow. If the main development session never used Workbook directly, initialize its store from our actual documented decisions, corrections, discoveries and lessons using Workbook's native mechanisms. Distinguish reconstructed entries from originally captured entries and preserve their provenance.

Do not confuse synthetic dogfooding scenarios with genuine development decisions.

Make the file accessible through a working GitHub link and, if possible, directly through the Claude Code file viewer.

**2. Export the complete available development history separately.**

Collect all available `.workbook/` artifacts associated with the development and dogfooding of this repository, including historical Entry snapshots, journals, backups, traces and relevant experiment evidence.

Organize them chronologically by actual repository evolution: C0, C1, C2, C3, C4, C4.1, C5 and any meaningful intermediate iterations.

Preserve original machine-readable files. Include an INDEX.md explaining the contents, chronological boundaries, associated commits and provenance. Clearly identify unavailable historical data and anything reconstructed retrospectively.

Include the existing `.worklog/` files and relevant `WORKBOOK.md` revisions for historical continuity.

Provide everything as a separate downloadable archive, `workbook-development-history.zip`. Do not commit the archive or local runtime artifacts to the repository. If the remote interface cannot deliver archives directly, identify a working alternative for retrieving the actual archive.

**3. Scope**

This expanded historical accessibility is specifically for the Workbook development repository. Do not introduce additional logging, archival requirements or storage behavior for projects that install the plugin.

Preserve existing data and scan exported and committed content for secrets, particularly given the upcoming public release.

Proceed directly. Verify the resulting GitHub file, commit SHA, archive contents and actual accessibility.

## What I did

- I searched for the store in every place I could reach: all commits and branches, the reflog, stashes, unreachable git objects, the working tree, and the filesystem. `.workbook/entries.json` was never committed on any branch, and no backup or temporary copy survives. The C4 dogfood runs were field trials that clone the repo into a temporary folder and delete it afterwards.
- The embedded store snapshots are in the field-trial reports. Those trials are scripted (the prompts are written by the harness), so I treated their entries as synthetic and kept them out of the store.
- I rebuilt the store with `wb seed`, Workbook's own import command, from the worklogs (the owner's words), `WORKBOOK.md` (decisions D1 to D23, with the commit that first recorded each), `docs/eval/experiments.md` (lessons) and the starter kit (commands and constraints). That gives 58 entries: 22 decisions, 17 lessons, 8 rules, 6 constraints, 3 commands and 2 families. Every entry is marked `source: "seed"` and carries a `reconstructed-from-worklog` or `reconstructed-from-document` link. None was captured by Workbook during a session. The seed input is in the archive.
- The seed also rendered a managed Workbook block into `CLAUDE.md`, below the work-log block. I checked that the work-log lines (1 to 31) are byte-identical to the previous version. `wb check` and the 99 unit tests pass, and `./check` is green.
- I updated `WORKBOOK.md`. D10 was marked done, which was wrong while the file had never been committed. I replaced that with the real status, and I recorded the finding that the dogfood ran in temporary clones.
- I committed the store, `.workbook/.gitignore` (which keeps `local/` out of git), `CLAUDE.md` and `WORKBOOK.md` as `6e0e485`. I pushed the working branch and fast-forwarded `main` to it without force. The GitHub API shows the file as blob `aeab6f5c` at `main`, and it is byte-identical to the local file. The repository is private, so an anonymous request to the blob link returns 404. The link works for anyone with access.
- I built `workbook-development-history.zip` outside the repository, with the INDEX, a SHA-256 manifest, the eval and field runs (58 folders, copied unchanged) sorted into checkpoint folders, a git bundle of all refs, every `WORKBOOK.md` revision, the `.worklog/` files, `experiments.md`, and the embedded snapshots as valid JSON. I verified the bundle, the zip's CRC and every manifest checksum.
- The secret scan found no tokens and no personal paths. It found no e-mail addresses in the files, but the commit metadata in the git history includes two e-mail addresses (one of them the owner's). The history is preserved, because it must not be rewritten. The INDEX flags this for a decision before the repository is made public.
- I did not use any helper agents. The only outside traffic was to this repository's own GitHub remote (pushes and read-back checks).

## Files changed

- `.workbook/entries.json` (new, 58 entries)
- `.workbook/.gitignore` (new)
- `CLAUDE.md` (workbook block appended after the work-log block; work-log block unchanged)
- `WORKBOOK.md` (current state, D10 status, discoveries, artifacts)
- `.worklog/2026-12-08T222809Z-store-reconstructed-and-history-archive.md` (this entry)
- The archive is outside the repository and is not committed.

## Where it stands

Done: the store is committed (`6e0e485`) and on `main`, and the GitHub file is verified. The archive is built and verified, and it is handed to the owner as a file. Not done or open:

- The working branch is `claude/amazing-thompson-f0n8pc`, the one this session was given. `CLAUDE.md` and `WORKBOOK.md` name `claude/beautiful-archimedes-ucomtg`, which is still at `654358e` and was not touched.
- The repository's commit metadata includes personal e-mail addresses. This needs a decision before the repository is made public.
- The plugin does not yet manage this Workbook. No session has written to the store, and the store is a reconstruction.
- C5 has not started.
