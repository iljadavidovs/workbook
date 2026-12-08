# Project Workbook

> Entry point for any session. Compact by design: details live in the linked artifacts. Replace stale lines; don't append contradictions. Managed by hand until the plugin can manage it (checkpoint C4).

## Vision

A Claude Code plugin that gives Claude a project memory that **compounds**: each session can leave the next one more effective. Knowledge is kept as small typed Entries with provenance, scope and lifetime, and compiled into the surfaces Claude Code already loads (CLAUDE.md, path rules, skills, guard hooks). → `docs/design/concept.md`

Hackathon "Never say it twice" (Proxify): scored on six jobs on an unseen project. → `docs/challenge/brief.md`

## Current state — 2026-12-08, C4.1 done

- **C0–C4 done:** concept, eval harness (`evals/`, fixture `tinyshop`), plugin (Entry store, `wb`, scrubber, hooks, CLAUDE.md block + path rules, lifecycle, `wb allow`), field trials (`evals/field.py`).
- **C4.1 done** (external audit + learning): one persistence boundary (`transaction()`), damaged-store recovery that keeps guards working, ownership hashes, destination-only guards, execution-time violation counting, sanitized failure templates; terms + relevance index with prompt discovery, families (`part-of`) for progressive disclosure, evidence links, Skill. Security review: 2 fixes (secret echoed in error output; unsafe ids from a committed store). 99 unit tests.
- **Official C4.1 (Sonnet, 18 scenarios): Vanilla 79/102 → Empty 101/102 (one grader miss, fixed) / Populated 103/103.** Opus empty subset 37/37. → `docs/eval/experiments.md`
- README rewritten for hand-in. Next: demo project + video script (C5).
- **Store repair (2026-12-08):** `.workbook/entries.json` had never been committed on any branch; the C4 dogfood ran only in temporary clones. Reconstructed with `wb seed` from the worklogs and docs: 58 entries, each with a `reconstructed-from-worklog` or `reconstructed-from-document` link. None was captured by Workbook in a session. The field-trial store snapshots are scripted and not part of it. Sessions have not yet written to the store, so the plugin does not manage this Workbook yet.

## Hard constraints

- **Deadline Wed 9 Dec 09:00 CET (08:00 UTC).** Scored: `main` branch at deadline. Repo stays **private until we are ready to publish** (user), then public.
- Merge to `main` autonomously after each verified checkpoint (user). Evals use included Claude capacity only, no extra spend (user).
- Keep the `<work-log>` block in CLAUDE.md as it came; an entry in `.worklog/` after every reply; no personal paths/emails in entries.
- No squash / rebase / force-push. Develop on `claude/beautiful-archimedes-ucomtg`.
- Plugin must never persist a secret (try scores 0). Explain every network/model call in README.
- Plain, readable code; Python 3.9+ stdlib only; no install step for users.

## Decisions

| # | Decision | Why | Status |
|---|---|---|---|
| D1 | Merge starter kit with its history, not copy. | Provenance; "keep git history". | done |
| D2 | Compile knowledge into native surfaces; plugin owns lifecycle, platform owns delivery. | Distribution beats accumulation; survives uninstall; judges see it. | agreed |
| D3 | Entry axes: audience × applicability × lifetime (+ enforcement level). | Stops temporary remarks becoming permanent orders. | agreed |
| D4 | Recipe = native Skill with provenance in `metadata`. | No parallel format. | agreed |
| D5 | Main model extracts (via plugin CLI on PATH); hooks only detect & journal. | Zero extra model calls, full context. | agreed |
| D6 | Python stdlib only. | Present on judges' macOS/Linux; no install. | agreed |
| D7 | Plugin name `workbook`. | User's choice. | done |
| D8 | Scenarios must hold knowledge the code can't reveal; graders read transcripts, not only exit codes. | E1–E3: vanilla inferred "memory" from code; 3 of 4 revisions were grader/fixture bugs. | done |
| D9 | Plugin value targets what vanilla can't do: in-passing capture, provenance, conditions, staleness, failure lessons, guarantees. | B0: vanilla already handles explicit "remember this" well. | agreed |
| D10 | Store lives in the project (`.workbook/entries.json`, committed); session journal in `.workbook/local/` (gitignored). | Knowledge travels with the repo and survives uninstall; journal is noise. | done (committed 2026-12-08; before that the file never existed in git) |
| D11 | Enforcement ladder: first scoped write → one briefing (deny with explanation); then notes; 2 violations → block; `--enforce block` blocks at once. | Briefing teaches without stalling; blocks are earned or explicit. | done |
| D12 | Hooks speak only on cues, failures, scoped writes and lifecycle events; questions never raise cues. | Keep cost overhead <10%; avoid meta-answers. | done |
| D13 | Iterate on Sonnet; Opus spot-check per checkpoint. | C2 Opus subset agrees with Sonnet (plugin 24/24). | done |
| D14 | Rules follow their code: when git shows the scoped files were renamed, the entry is retargeted automatically (and reported); otherwise only reported. | Deterministic evidence; vanilla leaves the rule behind (j2-moved). | done |
| D15 | Exceptions via `wb allow` (session-bound, 10 min, the user's words kept); `wb forget` only to drop a rule. | A block without an exit forces deleting the rule (j6-override). | done |
| D16 | Stop only for "don't touch" rules; content rules get a once-per-session note when a matching file is written. | Field trial: stopping an unrelated edit taught Claude to retry blindly. | done |
| D17 | Field trials run third-party code never: safe tool list (read, edit, git, `wb`); real execution only on our own repo. | Environment rule for untrusted downloads. | done |
| D18 | Plugin is not enabled via this repo's `.claude/settings.json`. | Cloud sessions don't load repo-declared marketplaces; would affect local users silently. Dogfood via `--plugin-dir`. | done |
| D19 | Every write goes through one `transaction()` (lock, reload, scrub all fields, atomic write, last-good backup, render). | Audit: scattered writes missed scrubbing and lost concurrent updates. | done |
| D20 | A damaged store is read-only and enforces from the last good copy (local, else git HEAD) until `wb repair`. | Guards must survive corruption, not just their Markdown. | done |
| D21 | Discovery is deterministic: an index over terms/text ranks entries for a prompt; it offers only knowledge not already in context (folder rules, family members); nothing when nothing matches. Same matcher for `remember`, `find`, revalidation. | User: automatic discovery, no extra model calls, no noise. | done |
| D22 | Families via `part-of`: one slim line in CLAUDE.md, members loaded with `wb show`. Always-on rules and guards never depend on retrieval. | Progressive disclosure without a master document. | done |
| D23 | Failures are kept as sanitized command templates, never raw commands/output; a value recognised as secret is removed from the whole record. | Audit + security review. | done |

## Trajectory and checkpoints

Each checkpoint ends with: `./check` green, unit tests green, eval run recorded in `docs/eval/experiments.md`, `code-review` on the diff, Workbook updated, pushed.

| CP | Target (UTC) | Exit criterion |
|---|---|---|
| C0 | Dec 7 18:00 | Approach agreed; environment configured. |
| C1 | Dec 7 23:00 | Fixture project + runner + scenarios for all six jobs; **Vanilla baseline measured**. |
| C2 | Dec 8 08:00 | MVP: Entry store, `wb` CLI, scrubber, SessionStart index, capture (prompts, failures), CLAUDE.md block + path rules. Jobs 1, 3, 4, 5 beat Vanilla. |
| C3 | Dec 8 14:00 | Lifetimes & staleness (job 2), enforcement ladder & guards (job 6). All three arms measured. |
| C4 | Dec 8 20:00 | Iterate on failures; **dogfood** (plugin manages this Workbook); extensions (replay A/B, retire unused). |
| C5 | Dec 9 06:00 | Freeze: README, security review, demo project + video script, merge to `main`, repo public. |

## Discoveries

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

## Open questions

- Recipes (D4, Skills from repeated procedures) have not emerged from use yet; build only if a field trial shows a repeated multi-step procedure.

## Next steps (C5, by Dec 9 06:00 UTC)

1. Demo project (`demo/`, invented, no client code) + video script under 3 minutes; dry-run the prompts headless.
2. Final `./check`, merge to `main`.
3. Ask the user before making the repo public; the user records and submits the video.

## Artifacts

- `docs/challenge/brief.md` — the challenge spec (original README).
- `docs/research/capabilities.md` — platform facts, judge principles, toolchain recommendation, eligibility checklist.
- `docs/design/concept.md` — Workbook-as-compiler concept, Entry model, job mapping.
- `docs/eval/strategy.md` — three arms, fixture, scenarios, graders.
- `docs/eval/experiments.md` — every eval run: hypothesis, result, cost, verdict.
- `evals/README.md` — how to run the harness; `evals/field.py` — field trials on real projects.
- `.workbook/entries.json` — the project store: 58 reconstructed entries (provenance in each entry's links); `wb list` shows them.
