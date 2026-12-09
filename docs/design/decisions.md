# Decisions D1–D23

> Moved verbatim from the old hand-kept WORKBOOK.md (Decisions section). Newer rules live as Workbook entries (`wb find`).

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
