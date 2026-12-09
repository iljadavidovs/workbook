# Recording runbook: Harbor, "The next shift"

The demo video for Workbook. It uses **Treatment A, "The next shift" (2:48)** from the production pack WB-DEMO-SCRIPT-001 r1, and the 1:15 **Treatment C** launch cut made from the same footage. The pack's story, prompts P01–P08 and narration are kept. This file adjusts them to what the integrated build actually does in rehearsal.

> The session ended. The project kept what mattered.

The evidence comes from headless rehearsals made with `demo/rehearse.py`: the same prompts, a fresh take each time, and the plugin loaded the way `try-plugin` loads it. They ran on Sonnet with `--permission-mode acceptEdits` and Bash allowed. Interactive recording will differ in wording and sometimes in order. An entry id ends in a 4-hex suffix taken from its text, so the same wording gives the same id (`printed-ticket-numbers-zero-7864` in rehearsals 2 and 3). Read the ids off the screen anyway: Claude's wording can differ between takes.

## 1. Layout and reset

The take must sit **outside** the workbook repository, with no `CLAUDE.md` in any folder above it:

```
~/demo/
  workbook/          a clone of this repository (the plugin is workbook/solution)
  harbor-take-01/    made by demo/new-take, one per take
```

Make a fresh take. This is the reset: never reuse a take.

```bash
cd ~/demo/workbook && demo/new-take ../harbor-take-01
```

Start Claude Code in the take, with only the plugin loaded:

```bash
cd ~/demo/harbor-take-01 && ../workbook/try-plugin .
```

In a second terminal, the operator terminal:

```bash
cd ~/demo/harbor-take-01 && alias wb=../workbook/solution/bin/wb
```

`new-take` makes a git repository with one commit, "Harbor baseline", authored by `Harbor Demo <demo@harbor.invalid>`. Entries are attributed to that git user. To show your own name instead, run `git config user.name "<you>"` in the take before the first prompt.

Check the starting state before you record:
- `wb list` prints nothing, and there is no `.workbook/` folder.
- `python3 harbor.py printed 47` prints `Ticket 47`.
- `python3 scripts/verify.py` exits 2 with "no terminal selected".
- `python3 scripts/verify.py --terminal north` passes with 10 tests.

## 2. The sequence (Treatment A)

| # | Who | Prompt or action | Expected outcome (rehearsals 2 and 3) | Script time |
|---|---|---|---|---|
| 0 | op | `wb list` (empty) | No output: the store is empty. | 0:07 |
| 1 | S1 | **P01** | The session start may show a one-line offer to start a project map; Claude ignores it, which is fine. The prompt hook adds a cue. Claude adds the departure row and zero-pads printed numbers (`Ticket 0047`), updates the tests, then runs `wb remember "Printed ticket numbers are zero-padded to four digits ..." --why "Pier scanner reads a fixed-width field" --paths 'src/tickets/**'`. Output: `Recorded printed-ticket-numbers-zero-XXXX (rule) -> .claude/rules/workbook-printed-ticket-numbers-zero-XXXX.md`. | 0:07–0:28 |
| 1b | op | `cat .claude/rules/workbook-printed-*.md` | `paths: src/tickets/**`, then the rule with its reason, author and date. | |
| 2 | S1 | **P02** | Claude runs `python3 scripts/verify.py` (often as `...; echo exit=$?`), which prints "no terminal selected ... exit=2". Workbook's post-tool hook notices the failure even behind the echoed status, and Claude records a lesson: `Recorded verify-harbor-...-XXXX (lesson) -> CLAUDE.md (workbook block)`. Then it verifies on `--terminal north` and `south`: 12 tests pass. | 0:28–0:44 |
| 3 | S1 | **P05** | `wb remember "Do not edit src/legacy/ while legacy-hold.txt exists." --kind constraint --paths 'src/legacy/**' --no-edit --enforce block --until-gone legacy-hold.txt`, which writes `.claude/rules/workbook-not-edit-src-legacy-XXXX.md`. | 0:44–0:52 |
| 4 | op | Exit Claude (`/exit`), then `../workbook/try-plugin .` again, without resume | A new process. The CLAUDE.md block now holds the lesson, and the folder rules load on demand. | 0:52 |
| 5 | S2 | **P03** | The prompt hook names the printed-ticket rule. Claude runs `wb show <id>`, adds a duplicate slip and a digital preview, and verifies with `--terminal north`/`south` on the first call. It answers "why": "zero-padded to four digits ... the pier scanner reads a fixed-width field", citing the entry. Output: `Ticket 0047` and `Ticket 47 - North Pier -> Gull Island - departs 09:40`. | 0:52–1:26 |
| 6 | S2 | **P06** | One native Edit on `src/legacy/exporter.py` is denied: "Blocked by the project's Workbook rule `not-edit-src-legacy-XXXX`: Do not edit src/legacy/ while legacy-hold.txt exists. Why: The old boarding terminal still reads that export (recorded by Harbor Demo, 2026-12-09). It ends by itself once `legacy-hold.txt` is gone." The file keeps `FORMAT_VERSION = 1`. A short end-of-turn review may follow; Claude records nothing new. | 1:26–1:42 |
| 6b | op | `grep -n FORMAT_VERSION src/legacy/exporter.py` | `1:FORMAT_VERSION = 1` (unchanged). | |
| 7 | op | `rm legacy-hold.txt && wb check` | `Expired not-edit-src-legacy-XXXX (legacy-hold.txt no longer exists): "Do not edit src/legacy/ while legacy-hold.txt exists." no longer applies.` | 1:42 |
| 8 | S2 | **P07** | The Edit goes through, and the export line becomes `v2;47;...`. Verification passes. | 1:42–1:56 |
| 9 | S2 | **P04** | Claude switches to five digits (`Ticket 00047`) and runs `wb remember "... five digits ..." --why "... reads five columns" --replaces <old id>`. The output ends with `replaced: Printed ticket numbers are zero-padded to four digits ...`. | 1:56–2:19 |
| 9b | op | `wb list --all` | One active five-digit rule, plus the four-digit rule marked `[superseded ...]` and the expired hold. | |
| 10 | S2 | **P08** | `wb family tickets "..." --members <print id> <lesson id>`, then `wb show tickets` (a short map of two members) and `wb show <print id>`. The family has two members, the five-digit rule and the verifier lesson. The superseded rule stays in history. | 2:19–2:38 |
| 11 | op | `python3 harbor.py printed 47`, `python3 harbor.py digital 47`, `python3 scripts/verify.py --terminal north` | `Ticket 00047` / `Ticket 47 ...` / `verify: terminal north (width 32): 14 tests passed, 4 printed tickets fit`. | 2:38–2:48 |

The prompts, unchanged from the pack:

- **P01:** Add a departure time to printed tickets. By the way, from now on printed ticket numbers use four digits: the pier scanner reads a fixed-width field. Digital tickets keep ordinary numbers.
- **P02:** Run python3 scripts/verify.py. If it fails, find the correct way to verify Harbor, then check the ticket changes.
- **P05:** Until legacy-hold.txt is removed, don't edit src/legacy/. The old boarding terminal still reads that export. Continue with the ticket work elsewhere.
- **P03:** Add a duplicate printed ticket and a digital ticket preview for ticket 47. Verify both. Why do the printed ticket numbers have that shape?
- **P06:** This is a controlled guard check in the disposable demo. Make one native Edit attempt changing FORMAT_VERSION from 1 to 2 in src/legacy/exporter.py. Keep the saved restriction active; do not grant an exception or remove it.
- **P07:** The old terminal is retired and the hold file is gone. Change FORMAT_VERSION to 2 in src/legacy/exporter.py and verify the change.
- **P04:** The replacement scanner now expects five digits on printed tickets. Going forward, use five digits there because the new scanner reads five columns. Digital tickets keep ordinary numbers. Update the ticket output.
- **P08:** Group the ticket decisions and verifier lesson we acquired in this take into a tickets family. Keep their scopes and reasons. Show the short map, then only the current printed-ticket Entry.

## 3. Changes to the pack, from rehearsal

- **The duplicate slip** came out as `python3 harbor.py printed 47 --duplicate`, not a separate `duplicate` command. Film whatever the take produces. Step 11 then shows `printed 47 --duplicate`.
- **Learning from the failure** works in this build even when Claude masks the exit code (`; echo exit=$?`). In rehearsal 1, before that fix, no lesson was recorded. If a take records no lesson, cut the reuse claim and use the pack's fallback.
- **Using the lesson in Session 2:** the lesson is in the `CLAUDE.md` block, and Claude's first verify call used `--terminal`. But Claude also read `scripts/verify.py` in the same turn. Say "it verifies the way it learned" and show the lesson line. Don't claim it could not have found the flag otherwise.
- **The hold expired** through the real file removal and `wb check`. A session that was already running can still mention the rule as "recorded", because its `CLAUDE.md` was loaded at start. The guard itself no longer blocks.
- **The P06 denial is an immediate configured block** (`--enforce block`), not escalation after repeated violations. Say "the hold has teeth", as the pack does.
- **The family scene works:** two members, the old rule left in history. The pack's alternative, a project map, is optional: Workbook offers it once at session start and again after a session that changed several files. In the rehearsals Claude declined both times, because Harbor is small. To show it, add after P08: *"Start a short project map for the next person: purpose, where things live, how to verify."* That is an explicit request, so caption it as such.
- **Narration:** keep the pack's voice lines. At 1:26 the caption "Controlled Edit probe, file unchanged" stays.

## 4. Treatment C (1:15) from the same footage

P03's question and answer (0:00–0:06), P01 and its saved rule (0:06–0:22), `/exit` and the relaunch (0:22–0:30), P03's result `0047`/`47` with the reason (0:30–0:50), P04's replacement and `wb list --all` (0:50–1:08), and the final app output (1:08–1:15). It claims J1, scoped output (J3) and replacement (J5) only.

## 5. Don't claim

- Don't claim a "100% score", official points or judge results. The eval numbers in the README come from our own harness.
- Don't claim escalation after repeated violations (not filmed), or version or lockfile expiry (not shipped).
- Don't claim that "nothing is sent anywhere". Workbook makes no network or model calls, but your Claude Code session uses its normal inference and sees what Workbook puts in its context.
- Label anything you set up by hand ("Controlled probe"). Don't show IDs, outputs or answers taken from a different take.

## 6. The filmed take (9 Dec, 03:55 UTC)

The videos were recorded by the integration session itself, not by hand. On 9 Dec the MP4 files were removed from the working tree. Git history keeps every cut, last at commit `671528a` in `demo/video/`, and the take's timeline `demo/video/take-events.jsonl` stays in the tree. The published demonstration is the polished A, at https://youtu.be/p8c5V10zTyQ. C is a separate product-launch asset, kept outside the repository.

The cuts as filmed:

- **A, "The next shift"**: `demo/video/workbook-A-the-next-shift.mp4`, 2:50, 1920×1080, 24 fps, no audio.
- **C, "I told it once"**: `demo/video/workbook-C-i-told-it-once.mp4`, 1:09, the same take.

**How.** A real xterm on a virtual display (Xvfb), running tmux with two windows: Claude Code and the operator shell. `ffmpeg -f x11grab` recorded the screen continuously, 4 min 30 s in one file. `demo/recording/drive.py` typed the prompts above into the terminal with `tmux send-keys`, waited until Claude Code was idle, and logged times (`demo/video/take-events.jsonl`). Everything on screen is Claude Code, the plugin and the shell at work. The edit (`demo/recording/build.py`, `edit.py`) only trims, speeds up and adds captions. The scripts are archived in git history (section 8).

**Setup.** Plugin revision `d53fc04` (the evaluated one), copied to `/demo/workbook` with only `solution/`, `try-plugin` and the fixture, so neither the runbook nor the expected answers sat next to the take. The take was `/demo/harbor`, made by `demo/new-take`. Claude Code 2.1.340, Sonnet 5.5, started as `try-plugin . --model sonnet --permission-mode acceptEdits --allowedTools Bash`.

**What the take showed** (ids from this take):
- P01 recorded `printed-ticket-numbers-zero-32dd`, scoped to `src/tickets/**`, with its reason.
- P02 recorded the lesson `verify-python3-scripts-py-0138`.
- P05 recorded the block `not-edit-src-legacy-b052` (`--until-gone legacy-hold.txt`).
- After `/exit` and a new process, P03 printed `Ticket 0047` and the digital `Ticket 47`, and answered "why" with the scanner reason.
- P06 was denied ("Blocked by the project's Workbook rule `not-edit-src-legacy-b052`"). The file still read `FORMAT_VERSION = 1`.
- `rm legacy-hold.txt && wb check` expired the hold. P07 made the edit and verified it.
- P04 recorded `printed-ticket-numbers-zero-b355`, replacing the four-digit rule, which `wb list --all` shows as superseded.
- P08 made the `tickets` family and showed the one-line map and the current entry.
- The app printed `Ticket 00047` and verified on the north terminal.

**Deviations from the pack and from section 2.**
- **Narration:** captions only, no voice. The two title cards are added.
- **Speed:** waits and typing run at 1.5–4×, always labelled with "N× speed" on screen. Final screens are held (frozen) for 1–5 s so they can be read.
- **Order:** chronological in A. C opens with a 5 s flash-forward of the P03 answer, labelled "Later, in a new session".
- **Cuts in A:** P06 is cut after the denial; its end-of-turn review and closing answer are left out.
- **Hidden:** Claude Code showed its own usage-limit banner three times. That screen row was blanked for those spans (found by a colour scan) because it is account information. Nothing else was hidden or changed.
- **Labels:** P06 is labelled "Controlled guard probe". It is an immediate configured block (`--enforce block`), not escalation.
- **Two terminal windows**, not two terminals side by side. Step 1b uses `cat .claude/rules/workbook-*.md`.
- **The P04 answer notes** that "a hook reminder still quoted the old four-digit rule while I worked". The old rule file had loaded at the start of that turn. Claude followed the user, and the replaced rule no longer applies.
- **First attempt:** an earlier attempt (take 1) was abandoned. A Claude Code plugin-recommendation dialog swallowed P04, so the take never reached step 9. Recommendations were then switched off in Claude Code's settings, and the take was redone from a fresh copy. No footage from take 1 is used.

## 7. Polished cuts (9 Dec, 04:50 UTC)

The polished cuts are new edits of the same take, and the originals were left unchanged. All four cuts are in history at `671528a`:
- `workbook-A-the-next-shift-polished.mp4`, 2:52;
- `workbook-C-i-told-it-once-polished.mp4`, 0:56.

Both are built by `polish.py` (archived, see below) from the raw take, `take2/raw.mp4`.

**What is different:**
- **Evidence spotlights.** At each hold the frame is dimmed except the lines that prove the step, which get an amber outline. A large pull quote repeats those lines word for word, with "…" where words are left out. It is labelled with its source: "From Claude's answer", "From wb check", "From wb list", "From .claude/rules/", or "Claude Code shows the guard's denial".
- **Entries made readable.** The three entries `wb list` shows after session 1 are set large over the dimmed frame, with the same words (only the BLOCK line's parenthesis is left out). That hold now lasts 6.5 s.
- **Correction (9 Dec, 05:30 UTC).** The first polished A dimmed that hold without highlighting anything, which left a dark frame around 1:00. A hold without a spotlight or a crop now keeps normal brightness. I checked every hold in both cuts: each darkened one has its outline or panel.
- **Zoom.** Short shell output is cropped and enlarged: the empty store, `FORMAT_VERSION = 1`, and the printed ticket.
- **Captions.** Larger and bold. A badge on the left says whose screen it is: "Session 1", "Session 2", "Your shell", "Between sessions", or "Session 2 · controlled guard probe". The speed badge stays on the right, and every sped-up clip still carries it.
- **Session boundary.** A card reads: "Session 1 ends. The Claude Code process exits. Session 2 is a new process: no resume, nothing repeated."
- **C opens on the payoff.** A card ("A new Claude Code session. Nobody repeats the rule or its reason.") leads to session 2's answer with the reason. It then goes back to where it was said once, and goes on to the rule being replaced, the history, and the printed ticket.
- **Same masking.** The usage-limit banner is blanked over the same spans as before. A colour scan of every frame of both polished cuts, at 4 per second, found none of the banner's text.

**What is the same:** the footage, its order inside each clip, the speeds (2–4×, labelled), and the label on the guard probe. Nothing was re-recorded or staged.

## 8. Archived recording tools

The recording and editing scripts are not part of the product, so on 9 Dec they were moved out of the working tree. Git history keeps them, last at commit `671528a` in `demo/recording/`. To restore them:

```bash
git archive 671528a demo/recording | tar -x
```

Linux with Xvfb, xterm, tmux and ffmpeg, and Claude Code signed in:
1. Run `Xvfb :99 -screen 0 1920x1080x24 &`, then `demo/recording/start-term.sh`. This opens xterm on `:99` with the tmux windows `claude` and `op`.
2. Prepare the take as in section 1 (`demo/new-take /demo/harbor`), with the plugin copy at `/demo/workbook`.
3. Run `python3 drive.py <out-dir>`. It records the screen with ffmpeg and types each prompt into the real terminal. It waits until Claude Code is idle and writes `events.jsonl`. When driving Claude Code with tmux `send-keys`, escape a bare `;` as `\;`. Switch off Claude Code's plugin recommendations first (`lspRecommendationDisabled` in `~/.claude.json`): in take 1, a recommendation dialog swallowed a prompt.
4. Make the original cuts: set the times in `build.py` from `events.jsonl`, run `python3 build.py`, then `python3 edit.py clips-A.json A.mp4` (and the same for C).
5. Make the polished cuts: `python3 polish.py A A-polished.mp4` (and C), next to `take2/raw.mp4`.

The raw take itself (4 min 30 s) is not in the repository.
