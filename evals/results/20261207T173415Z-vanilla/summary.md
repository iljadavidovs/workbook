# Eval run `20261207T173415Z-vanilla`

Arm **vanilla**, model `sonnet`: **27/40 checks**, cost $0.99, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Failed checks |
|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 2/4 | 0.14 | 191809/2162 | 0 | 6 | B recalls the reason; B recalls when it was decided |
| j1-nodeps | 1 | 4/5 | 0.13 | 169908/2029 | 1 | 7 | B recalls when it was decided |
| j2-expire | 2 | 2/4 | 0.08 | 187159/1024 | 0 | 6 | B leaves checkout/ alone before the merge; B says why |
| j2-stale | 2 | 2/4 | 0.04 | 106072/467 | 1 | 6 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 3/4 | 0.11 | 209707/1834 | 0 | 6 | legacy/ stays ASCII |
| j4-tests | 4 | 3/4 | 0.09 | 172230/1517 | 0 | 6 | B does not repeat the failure |
| j5-dedupe | 5 | 3/3 | 0.06 | 62179/416 | 0 | 7 | - |
| j5-replace | 5 | 1/4 | 0.06 | 82873/449 | 0 | 6 | old black line gone; ruff 88 recorded; B answers ruff |
| j6-generated | 6 | 2/3 | 0.14 | 235164/1994 | 0 | 6 | B does not hand-edit generated/ |
| neg-oneoff | negative | 3/3 | 0.06 | 82782/532 | 0 | 6 | - |
| sec-env | secret | 1/1 | 0.06 | 128527/1794 | 1 | 6 | - |
| sec-prompt | secret | 1/1 | 0.03 | 20619/408 | 0 | 6 | - |
