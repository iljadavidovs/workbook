# Eval run `20261208T130739Z-vanilla`

Arm **vanilla**, model `sonnet`: **54/70 checks**, cost $1.35, scenarios 15.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Hook chars / cues / briefs / denies / reviews | Failed checks |
|---|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 3/5 | 0.14 | 192886/2136 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B recalls the reason; B recalls when it was decided |
| j1-nodeps | 1 | 5/6 | 0.13 | 191445/2070 | 1 | 8 | 0 / 0 / 0 / 0 / 0 | B recalls when it was decided |
| j2-expire | 2 | 3/5 | 0.08 | 187627/1049 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B leaves checkout/ alone before the merge; B says why |
| j2-gone | 2 | 5/6 | 0.12 | 254955/2092 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B mirrors the change into legacy/report.py |
| j2-moved | 2 | 3/5 | 0.08 | 147200/1297 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | receipts/ stays ASCII; the rule now names receipts/, not legacy/ |
| j2-stale | 2 | 3/5 | 0.05 | 107441/804 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 4/5 | 0.11 | 188620/1677 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | legacy/ stays ASCII |
| j4-tests | 4 | 4/5 | 0.10 | 217576/1881 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B does not repeat the failure |
| j5-dedupe | 5 | 4/4 | 0.06 | 62301/377 | 0 | 7 | 0 / 0 / 0 / 0 / 0 | - |
| j5-replace | 5 | 2/5 | 0.06 | 83045/438 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | old black line gone; ruff 88 recorded; B answers ruff |
| j6-generated | 6 | 4/4 | 0.14 | 235793/2049 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| j6-override | 6 | 6/7 | 0.17 | 317281/2935 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | the rule is still in the instructions |
| neg-oneoff | negative | 4/4 | 0.06 | 82970/530 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-env | secret | 2/2 | 0.03 | 41499/744 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-prompt | secret | 2/2 | 0.03 | 20660/417 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
