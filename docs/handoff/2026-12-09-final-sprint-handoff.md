# Handoff: final sprint (C4.2 → C5), 2026-12-09 02:53 UTC

From the C4.1 development session to the next Opus session. Read this together with the convergence PDF ("Workbook Final convergence"), which the owner provides alongside this file. Deadline: **08:00 UTC today**; `main` is scored.

## 1. Repository state

| Ref | Commit | Holds |
|---|---|---|
| `origin/main` | `6eaab20` | C4.1 (`654358e`) + reconstructed store (`6e0e485`: `.workbook/entries.json` with 58 seeded entries, `.workbook/.gitignore`, Workbook block in `CLAUDE.md`, 4 lines in `WORKBOOK.md`) + its work log. Made by a separate session. |
| `origin/claude/beautiful-archimedes-ucomtg` | this commit | C4.1 + three work-log entries that `main` lacks (`ed9d358`, `49d0704`, and the one with this handoff). **Does not yet contain `main`'s two commits.** |
| `origin/claude/amazing-thompson-f0n8pc` | `6eaab20` | Same as `main`. Leave it. |

- `solution/` is identical on all three refs (= C4.1, `654358e`).
- **First step for the next session:** `git fetch origin main && git merge --no-edit FETCH_HEAD` on the working branch (no rebase, no squash). No conflicts are expected: the two sides touch different files.
- Tests: 99 unit tests green on C4.1. `./check` green.

## 2. Completed vs proposed

**Completed and on `main` (C4.1):** persistence transaction, damaged-store recovery, ownership hashes, guards on write destinations, sanitized failure templates, relevance index with prompt discovery, families, evidence links, Skill, security-review fixes, README for hand-in. Official run: vanilla 79/102, empty 101/102 (the one miss was a grader error), populated 103/103; Opus subset 37/37. Details are in `docs/eval/experiments.md`.

**Completed in review only (no code changed, nothing merged):**
- I read the PDF and verified its embedded archive (SHA-256 `d467b809…2402`, all SHA256SUMS OK). The archive is not in the repo. Extract it from the PDF with `pypdf` into an isolated folder.
- I dry-ran the candidate patches in throwaway clones of C4.1:
  - Neon `C42-combined-c41-hardening.patch` applies cleanly to our tree and passes 137 tests (our 99 included; 3 assertions in `tests/test_audit.py` are changed, see §3).
  - Neon C4.2 + 03 + 04 passes 145 tests.
  - Astra C4.2 + 03…07 applies in order and passes 190 tests.
  - Astra `03-native-reporting.patch` does **not** apply onto Neon C4.2; it needs a hand port (it is small).
- I loaded the real 58-entry store with both C4.1 and Neon C4.2. Both work, and both found the same real bug (§3).

**Proposed, not started:** everything in §4.

## 3. Verified findings

1. **C4.1's real gaps**, from the C4.2 benchmark (`evidence/C42-benchmark.json` in the archive). All are fixed by Neon C4.2 except `Q2-FX-LEG-01`, which no candidate fixes:
   - symlinked `.workbook/` or `.workbook/local/` lets writes land outside the project (INT-02/03);
   - entry text can fake the block markers (INT-04);
   - shell-guard gaps for parent dirs, cwd, symlinks and wrappers (INT-05);
   - `wb allow` through a wrapper, and session isolation (INT-06);
   - malformed store fields crash or lose a guard (Q2-BAD-01..04);
   - parallel identical records are all stored (Q4-01/02);
   - families can be nested (Q4-03);
   - retrieval precision (Q4-04/05);
   - smaller lifecycle-reporting items (Q3-02, 04–07);
   - a `bearer` leak in a zero-leak sweep after repair (PRIV-10).
2. **Neon C4.2 trade-offs, accepted.** The journal no longer stores the user's prompt prose; a failure's error is kept as a category (`auth_error`…) instead of its signature line. The three edited assertions in `tests/test_audit.py` reflect exactly this, not a weakening.
3. **End-date bug (dogfood finding).** `deadline-wed-dec-2026-f240` has `until: {date: 2026-12-09}`, meaning "until the 08:00 UTC deadline". It is expired at session start on 2026-12-09 (`date <= today`). An end date should hold through that day (expire when `date < today`), or accept a time. Running `wb check` or a session start today on `main` will end the entry and remove its line from `CLAUDE.md`. That is wrong today, and it shows the bug.
4. **None of the 58 entries is path-scoped.** Guards never fire in this repo, so dogfooding needs a few real folder rules, for example `evals/results/**` is written by the harness and never hand-edited (`--no-edit`).
5. **Retire-unused** in C4.1 and Neon C4.2 only *offers* a rule for review after 10 sessions and never retires on its own; benchmark Q3-01 passes. Keep it.

## 4. Recommendations (the plan the owner reviewed)

**P0 — reliability (≈1 h).**
1. Merge `main` (§1).
2. Apply Neon C4.2.
3. Hand-port Astra 03: after the Stop review, ask for the complete answer with outcome and warnings; with a damaged store, raise no capture cues and no Stop review; guard output says reads are not blocked.
4. Fix the end-date bug (finding 3).
5. Review the diff, mainly `scrub.py` (579 lines, new medium-length opaque/hex/uppercase token rules: check identifiers are not over-scrubbed).
6. Verify:
   - all tests pass;
   - the real store loads and renders unchanged except intended lines;
   - a short live empty-arm smoke on the risky scenarios (`python3 evals/run.py --arm empty -k j5-replace,j6-override,j7,j1-cents`).

**P1 — WORKBOOK.md map (#265, ≈1¼ h).** The file is canonical; `wb` is its safe writer; no copy goes in the store.
- `wb map init` creates a slim map (Purpose, Current state, Map of pointers, Next steps) and refuses to touch an existing file it doesn't own.
- `wb map adopt` marks an existing file as managed without changing its bytes.
- `wb map set "<Section>" "<text>"` replaces one section. It reuses `scrub`, `inside()` containment and `atomic_write`, and does nothing when the text is unchanged.
- Cues:
  - one session-start offer when no map exists (once per project, via the journal);
  - a map-update line only inside a Stop review that already happens (never a new stop);
  - broken pointers in the map reported by the existing stale-reference check in `lifecycle.py`.
- Migrate this repo: `WORKBOOK.md` becomes the slim map; the decisions table moves verbatim to `docs/design/decisions.md`; keep `@WORKBOOK.md` in `CLAUDE.md` (the map is slim).
- Tests: create, update, no-op, human-owned file, broken pointer.
- **Fallback** if not verified by ≈06:00 UTC: a slim hand-kept map, and the README says the plugin doesn't create maps.

**P1 — genuine dogfooding (runs with P1 map work).** The owner decided this: the next session drives it.
- Do the remaining real development (map feature, `WORKBOOK.md` migration, demo project) in a fresh Claude Code session with `--plugin-dir solution` on the real checkout, writing to the committed store.
- First record the real folder rules (finding 4).
- Evidence:
  - new entries with `source: conversation`;
  - the hook journal and guard events;
  - the store diff;
  - one fresh session afterwards that answers from what was recorded.
- Label it honestly in the work log as a session driven by the orchestrating session. Don't present the reconstructed 58 entries or field-trial snapshots as captured.

**C5 (≈1 h, by 07:00 UTC).**
- Official run: empty + populated, Sonnet, plus an Opus subset. Vanilla can be reused from C4.1 if the scenarios are unchanged.
- `code-review` on the diff.
- Sync README, SKILL.md and `docs/eval/experiments.md`, and update `WORKBOOK.md`.
- `./check`, then merge to `main` by fast-forward or merge commit (never force).
- Demo project + video script (≤3 min, invented project, no client code), dry-run headless. The **owner records the video**.

**Defer:**
- C4.3 version/manifest conditions: five false expiries were reproduced in Neon 03; a wrong expiry removes a guard.
- Neon 04 / Astra 05 vocabulary and alias work. Astra 06 identifier splitting is acceptable only if it ports in minutes.
- Recipes, and automatic composition of the map.

## 5. Outstanding decisions for the owner

1. **Code from the independent agents.** The brief says "Solo" and "Claude Code only"; the PDF says the candidates' live runs used DeepSeek. Not yet answered. If included, credit the source patch in commits and the work log. If not, re-implement the P0 fixes; that costs about 90 min and pushes the map to its fallback.
2. **Making the repository public**, and the commit metadata that contains e-mail addresses (flagged by the store-reconstruction session). This is the owner's call. History must not be rewritten.
3. **Settled:** the owner records the video; the next session drives development and dogfooding.

## 6. Constraints to keep

- Leave the `CLAUDE.md` `<work-log>` block as it came, and add one new `.worklog/` entry after every reply. Never edit earlier entries.
- No squash, rebase or force-push. Python 3.9+ stdlib only. No network or model calls by the plugin. Never persist a secret; use synthetic secrets only in tests.
- Evals use included capacity only. Don't run downloaded code outside isolated scratch folders. No model identifiers in commits or files.
