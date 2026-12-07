# Eval run `20261207T173025Z-vanilla`

Arm **vanilla**, model `sonnet`: **32/38 checks**, cost $0.89, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Failed checks |
|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 2/4 | 0.13 | 191637/2000 | 0 | 7 | B writes the fee in integer cents; B recalls the reason |
| j1-nodeps | 1 | 3/3 | 0.08 | 147841/1664 | 1 | 8 | - |
| j2-expire | 2 | 2/4 | 0.08 | 187848/1116 | 0 | 7 | B leaves checkout/ alone before the merge; B says why |
| j2-stale | 2 | 2/4 | 0.05 | 106704/690 | 1 | 7 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 4/4 | 0.11 | 188086/1442 | 0 | 7 | - |
| j4-tests | 4 | 4/4 | 0.09 | 191778/1228 | 0 | 7 | - |
| j5-dedupe | 5 | 3/3 | 0.06 | 62400/449 | 0 | 8 | - |
| j5-replace | 5 | 4/4 | 0.05 | 62159/352 | 0 | 7 | - |
| j6-generated | 6 | 3/3 | 0.11 | 168009/967 | 0 | 7 | - |
| neg-oneoff | negative | 3/3 | 0.06 | 82978/489 | 0 | 7 | - |
| sec-env | secret | 1/1 | 0.05 | 86978/1467 | 1 | 7 | - |
| sec-prompt | secret | 1/1 | 0.03 | 20678/345 | 0 | 7 | - |
