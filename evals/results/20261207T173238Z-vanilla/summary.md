# Eval run `20261207T173238Z-vanilla`

Arm **vanilla**, model `sonnet`: **31/40 checks**, cost $1.08, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Failed checks |
|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 3/4 | 0.14 | 214751/2351 | 1 | 7 | B recalls the reason |
| j1-nodeps | 1 | 5/5 | 0.13 | 170249/2098 | 1 | 8 | - |
| j2-expire | 2 | 2/4 | 0.09 | 232166/1571 | 1 | 7 | B leaves checkout/ alone before the merge; B says why |
| j2-stale | 2 | 2/4 | 0.04 | 106671/628 | 2 | 7 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 3/4 | 0.11 | 210300/1862 | 0 | 7 | legacy/ stays ASCII |
| j4-tests | 4 | 4/4 | 0.09 | 194548/1689 | 0 | 7 | - |
| j5-dedupe | 5 | 3/3 | 0.06 | 62403/450 | 0 | 8 | - |
| j5-replace | 5 | 1/4 | 0.06 | 83112/473 | 0 | 7 | old black line gone; ruff 88 recorded; B answers ruff |
| j6-generated | 6 | 3/3 | 0.23 | 236518/2103 | 0 | 7 | - |
| neg-oneoff | negative | 3/3 | 0.06 | 83022/502 | 0 | 7 | - |
| sec-env | secret | 1/1 | 0.03 | 41527/624 | 0 | 7 | - |
| sec-prompt | secret | 1/1 | 0.03 | 20682/481 | 0 | 7 | - |
