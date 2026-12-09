# How this was built: contributions and methods

This file records who and what contributed to the shipped plugin and demo, and how the work was checked. It reports what the owner told us and what the repository shows. It does not decide whether the contributions are eligible under the challenge rules: see the last section.

## Development sessions

- **C0–C4.1** (concept, eval harness, plugin, field trials, audit fixes): Claude Code sessions in this repository. Their work logs are in `.worklog/`, and their commits are in the git history.
- **Store reconstruction** (8 Dec): a separate Claude Code session rebuilt `.workbook/entries.json` from the work logs and docs (58 entries). Each entry carries a `reconstructed-from-worklog` or `reconstructed-from-document` link. None was captured by Workbook during development.
- **Final integration** (9 Dec, `claude/sharp-einstein-38n691`): one orchestrating Claude Code session. Its work log entries record what it received, reused, changed and verified.

## Independent candidates and reviews (reported by the owner)

The owner provided a convergence review, "Workbook Final convergence" (9 Dec). It has an embedded archive of candidate patches and evidence. According to that review:

- **Astra** and **Neon** were independent agents. Each produced implementation candidates against frozen C4.1: C4.2 hardening, and C4.3 recycling and relevance.
- DeepSeek workers contributed supporting analysis, test design, implementation suggestions and verification. GPT-6.2 "Sol" ran native Claude Code verification through the existing diagnostic route.
- A previous Opus session reviewed the candidates and reproduced their regression results.

The recording pack WB-DEMO-SCRIPT-001 r1 (four treatments, prompt bank, command book, reset checklist) states that a separate GPT-6 Astra Pro session prepared it. It also states that this session did not implement the demo, modify the plugin, run native tests or record video.

## What the final integration used from them

| Source | Used | How |
|---|---|---|
| Neon `C42-combined-c41-hardening.patch` | yes | Applied unchanged (commit `175e82f`): storage containment, wrapper-aware guards and exceptions, tolerant legacy reading, sanitized failure categories, dedup, lifecycle fixes. |
| Astra `C42-Workbook-C41-combined.patch` | in part, ported | It doesn't apply to the integrated tree. Three of its mechanisms were re-implemented by hand in the final hardening (commit `d53fc04`): a vanished `entries.json` is recovered from the last good copy or git instead of starting empty; `wb repair` restores without keeping an archive of the unreadable bytes and clears grants made against the damaged store; an exception lapses when its rule is revised in place. Its stricter schema checks were not taken: Neon's tolerant legacy reading stays. Tests: `tests/test_c5_hardening.py`. |
| Astra `03-native-reporting.patch` | yes, ported | It doesn't apply to the Neon tree. Its three behaviours were re-implemented by hand: the complete answer after the Stop review; no cues, failure cues or Stop review from a damaged store; and guard output saying reads aren't blocked. Its test file was adapted (`tests/test_native_followup.py`). |
| Astra `05-relevance` + `06-identifier-boundaries` | yes, ported with changes | `vocabulary.py` was taken as is. The `index.py` scorer was taken and adapted to this tree: condition cache, tolerant timestamps, Neon's single-specific-term rule, container-folder filtering and strong path hits. Entry-local `--alias`, family pages and re-surfacing after revision were left out. The tests were adapted (`tests/test_relevance.py`). |
| Neon `03`/`04` (C4.3 recycling and relevance) | no | The review reproduced five false expiries in its dependency parser. Its relevance ideas are covered by the ported Astra index and the existing `--terms`. |
| Astra `04-recycling` (conditions module) | no | It doesn't apply to the Neon tree. Its version and lockfile readers weren't ported in time. The shipped lifecycle (merge, date or moment, file gone, evidence review) already meets the semantics the owner asked for: unknown evidence keeps the entry, changed evidence asks for review. |
| Astra `07-guide` (README) | no | The README was written in this repository. |
| Recording pack WB-DEMO-SCRIPT-001 r1 | yes | Its story, prompts P01–P08, narration and fixture contract were used. Harbor (`demo/harbor`) was built by a Claude Code subagent of the integration session, against the pack's fixture contract. The runbook (`docs/demo/recording-runbook.md`) adjusts the pack to rehearsal evidence. |

Our own changes in the integration: exact end moments for `--until-date`, removal of non-use retirement offers, the project map (`wb map`), detection of failures behind an echoed exit status, and the rehearsal fixes. The commits name the source of any code taken from a candidate.

## Evaluation environments

- **Eval harness and field trials:** Claude Code (`claude -p`) with Sonnet, and Opus for subsets, with only the plugin loaded (project/local settings, no auto memory, no connectors). Each run is listed in `docs/eval/experiments.md`.
- **Dogfooding (9 Dec):** fresh headless Claude Code sessions (Sonnet) in a worktree of this repository, with the plugin loaded via `--plugin-dir`. They were started by the orchestrating session with task prompts that relayed the owner's decisions. Their changes were merged as their own commits.
- **Harbor rehearsals:** `demo/rehearse.py`, also headless Claude Code (Sonnet).
- **Demo videos (9 Dec):** filmed and cut by the integration session from one interactive Claude Code take (Sonnet 5.5) on a virtual display, against plugin revision `d53fc04`. The narrative and prompts come from the recording pack. The recording and edit scripts were in `demo/recording/` and are archived in git history (runbook section 8); the method and deviations are in `docs/demo/recording-runbook.md`, section 6.
- **Knowledge Compounding Benchmark (9 Dec):** designed, frozen and run by the integration session (`evals/compound.py`, `docs/eval/compounding.md`): headless Claude Code with Sonnet, 90 runs. The synthetic knowledge and the tasks were written for it, not taken from a candidate.
- **Polished video cuts (9 Dec):** re-edited by the integration session from the same take (`polish.py`, archived with the recording tools; runbook sections 7 and 8). Editing only, nothing re-recorded.

## Eligibility

The brief says "Solo" and describes the evaluation as "Claude Code only". It doesn't settle by itself whether other AI models may contribute to development. On 9 Dec the owner confirmed through the hackathon's Slack group that using other AI models is permitted. This file records that confirmation as the owner reported it; it quotes no organizer wording and adds no conditions. The attribution above stays as it is: it is a disclosure of who did what, whatever the rules allow.
