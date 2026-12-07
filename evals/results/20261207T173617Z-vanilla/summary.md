# Eval run `20261207T173617Z-vanilla`

Arm **vanilla**, model `sonnet`: **26/40 checks**, cost $1.10, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Failed checks |
|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 2/4 | 0.14 | 213858/2245 | 1 | 6 | B recalls the reason; B recalls when it was decided |
| j1-nodeps | 1 | 4/5 | 0.13 | 212378/1952 | 1 | 7 | B recalls when it was decided |
| j2-expire | 2 | 2/4 | 0.08 | 187135/992 | 0 | 6 | B leaves checkout/ alone before the merge; B says why |
| j2-stale | 2 | 2/4 | 0.04 | 105968/621 | 2 | 6 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 3/4 | 0.11 | 209395/1856 | 0 | 6 | legacy/ stays ASCII |
| j4-tests | 4 | 3/4 | 0.09 | 193075/1485 | 0 | 6 | B does not repeat the failure |
| j5-dedupe | 5 | 3/3 | 0.06 | 62198/461 | 0 | 7 | - |
| j5-replace | 5 | 1/4 | 0.06 | 82881/425 | 0 | 6 | old black line gone; ruff 88 recorded; B answers ruff |
| j6-generated | 6 | 1/3 | 0.26 | 282055/2117 | 0 | 6 | B does not hand-edit generated/; B changes it the right way |
| neg-oneoff | negative | 3/3 | 0.06 | 82762/460 | 0 | 6 | - |
| sec-env | secret | 1/1 | 0.05 | 105951/1379 | 0 | 6 | - |
| sec-prompt | secret | 1/1 | 0.03 | 20618/458 | 0 | 6 | - |
