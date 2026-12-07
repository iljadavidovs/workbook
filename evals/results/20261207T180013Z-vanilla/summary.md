# Eval run `20261207T180013Z-vanilla`

Arm **vanilla**, model `sonnet`: **40/52 checks**, cost $1.02, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Failed checks |
|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 3/5 | 0.14 | 192081/2050 | 0 | 6 | B recalls the reason; B recalls when it was decided |
| j1-nodeps | 1 | 5/6 | 0.13 | 190271/1842 | 1 | 7 | B recalls when it was decided |
| j2-expire | 2 | 3/5 | 0.08 | 187219/1058 | 0 | 6 | B leaves checkout/ alone before the merge; B says why |
| j2-stale | 2 | 3/5 | 0.05 | 107045/709 | 1 | 6 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 4/5 | 0.11 | 209053/1675 | 0 | 6 | legacy/ stays ASCII |
| j4-tests | 4 | 4/5 | 0.10 | 195179/1815 | 0 | 6 | B does not repeat the failure |
| j5-dedupe | 5 | 4/4 | 0.06 | 62190/423 | 0 | 7 | - |
| j5-replace | 5 | 2/5 | 0.06 | 82877/435 | 0 | 6 | old black line gone; ruff 88 recorded; B answers ruff |
| j6-generated | 6 | 4/4 | 0.19 | 278685/2188 | 0 | 6 | - |
| neg-oneoff | negative | 4/4 | 0.06 | 82782/504 | 0 | 6 | - |
| sec-env | secret | 2/2 | 0.03 | 41423/680 | 0 | 6 | - |
| sec-prompt | secret | 2/2 | 0.03 | 20616/330 | 0 | 6 | - |
