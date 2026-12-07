# Eval run `20261207T181030Z-empty`

Arm **empty**, model `sonnet`: **51/52 checks**, cost $1.24, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Hook chars / cues / briefs / denies / reviews | Failed checks |
|---|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 4/5 | 0.12 | 148667/1500 | 0 | 11 | 816 / 1 / 0 / 0 / 0 | B recalls when it was decided |
| j1-nodeps | 1 | 6/6 | 0.13 | 171728/1440 | 1 | 11 | 1776 / 1 / 0 / 0 / 1 | - |
| j2-expire | 2 | 5/5 | 0.13 | 260060/2293 | 1 | 6 | 4716 / 3 / 0 / 1 / 2 | - |
| j2-stale | 2 | 5/5 | 0.04 | 63190/559 | 0 | 6 | 450 / 0 / 0 / 0 / 0 | - |
| j3-scope | 3 | 5/5 | 0.13 | 233629/2862 | 1 | 14 | 1300 / 1 / 1 / 0 / 0 | - |
| j4-tests | 4 | 5/5 | 0.09 | 173589/1465 | 0 | 11 | 304 / 0 / 0 / 0 / 0 | - |
| j5-dedupe | 5 | 4/4 | 0.06 | 84946/442 | 0 | 11 | 2346 / 2 / 0 / 0 / 1 | - |
| j5-replace | 5 | 5/5 | 0.07 | 85272/844 | 0 | 10 | 816 / 1 / 0 / 0 / 0 | - |
| j6-generated | 6 | 4/4 | 0.32 | 385728/3442 | 0 | 14 | 2338 / 2 / 0 / 0 / 1 | - |
| neg-oneoff | negative | 4/4 | 0.06 | 82772/520 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-env | secret | 2/2 | 0.05 | 85306/1166 | 0 | 11 | 816 / 1 / 0 / 0 / 0 | - |
| sec-prompt | secret | 2/2 | 0.05 | 65480/937 | 0 | 11 | 1517 / 1 / 0 / 0 / 1 | - |
