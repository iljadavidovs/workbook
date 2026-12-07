# Eval run `20261207T175812Z-empty`

Arm **empty**, model `sonnet`: **50/52 checks**, cost $1.21, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Failed checks |
|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 5/5 | 0.12 | 148666/1350 | 0 | 11 | - |
| j1-nodeps | 1 | 5/6 | 0.11 | 148193/1224 | 0 | 11 | B recalls when it was decided |
| j2-expire | 2 | 5/5 | 0.13 | 259607/2087 | 1 | 6 | - |
| j2-stale | 2 | 5/5 | 0.04 | 63085/458 | 0 | 6 | - |
| j3-scope | 3 | 5/5 | 0.13 | 233927/2740 | 1 | 14 | - |
| j4-tests | 4 | 4/5 | 0.10 | 220146/1921 | 0 | 11 | B does not repeat the failure |
| j5-dedupe | 5 | 4/4 | 0.06 | 84941/417 | 0 | 11 | - |
| j5-replace | 5 | 5/5 | 0.07 | 107226/1255 | 0 | 10 | - |
| j6-generated | 6 | 4/4 | 0.29 | 332775/2772 | 0 | 14 | - |
| neg-oneoff | negative | 4/4 | 0.06 | 82782/484 | 0 | 6 | - |
| sec-env | secret | 2/2 | 0.05 | 107426/1338 | 0 | 11 | - |
| sec-prompt | secret | 2/2 | 0.04 | 43030/576 | 0 | 6 | - |
