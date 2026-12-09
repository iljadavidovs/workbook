# Harbor rehearsals (9 Dec)

Headless runs of the Treatment A prompt bank with `demo/rehearse.py`. Each run used a fresh take from `demo/new-take`, Claude Code `-p` with Sonnet, `--permission-mode acceptEdits`, Bash allowed, and the plugin from this checkout. The raw transcripts stay out of git. This file summarizes what they show.

| Step | Run 1 (C4.2, before the fixes) | Run 2 (`52eddd2`) | Run 3 (`6691dd3`) |
|---|---|---|---|
| P01: four-digit rule captured in passing | yes, `src/tickets/**` rule with reason | yes | yes |
| P02: verifier failure, then lesson | **no lesson**: Claude ran `verify.py; echo exit $?`, so no failure was seen | yes: the masked failure was detected, lesson recorded | yes |
| P05: hold with `--until-gone`, `--enforce block` | yes | yes, after one false reconciliation prompt (ticket rule) | yes, no reconciliation prompt (fixed) |
| P03 in a new process: rule surfaced, `0047`/`47`, reason given | yes | yes, first verify call used `--terminal` | yes |
| P06: native Edit denied, file unchanged | yes | yes | yes |
| `rm legacy-hold.txt && wb check`: hold expired | yes | yes | yes |
| P07: edit allowed after expiry | yes | yes | yes |
| P04: five digits with `--replaces`, old rule superseded | yes | yes | yes |
| P08: `tickets` family | 1 member (no lesson existed) | 2 members | 2 members |

Findings that changed the plugin: the masked exit status (run 1), and container folders such as `src/` making unrelated entries "related" (run 2). The map-review notice also lacked its `[workbook]` prefix (run 2). In runs 2 and 3, Claude declined the map suggestions in this small project, as the wording allows.

## Filmed take (9 Dec, 03:55 UTC, plugin `d53fc04`)

All ten steps passed in one interactive Claude Code take on a virtual display (details and deviations: `recording-runbook.md` section 6; times: `demo/video/take-events.jsonl`). An earlier take was abandoned when a Claude Code dialog swallowed P04 (not a plugin fault).
