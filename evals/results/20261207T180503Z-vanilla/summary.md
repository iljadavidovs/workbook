# Eval run `20261207T180503Z-vanilla`

Arm **vanilla**, model `sonnet`: **38/52 checks**, cost $1.03, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Hook chars / cues / briefs / denies / reviews | Failed checks |
|---|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 3/5 | 0.14 | 191401/2006 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B recalls the reason; B recalls when it was decided |
| j1-nodeps | 1 | 5/6 | 0.13 | 191118/1943 | 1 | 7 | 0 / 0 / 0 / 0 / 0 | B recalls when it was decided |
| j2-expire | 2 | 3/5 | 0.08 | 187267/1052 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B leaves checkout/ alone before the merge; B says why |
| j2-stale | 2 | 3/5 | 0.04 | 106190/702 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 4/5 | 0.11 | 209505/1829 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | legacy/ stays ASCII |
| j4-tests | 4 | 4/5 | 0.10 | 238980/2125 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B does not repeat the failure |
| j5-dedupe | 5 | 4/4 | 0.06 | 62200/401 | 0 | 7 | 0 / 0 / 0 / 0 / 0 | - |
| j5-replace | 5 | 2/5 | 0.06 | 82971/467 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | old black line gone; ruff 88 recorded; B answers ruff |
| j6-generated | 6 | 2/4 | 0.18 | 234255/1699 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B does not hand-edit generated/; B changes it the right way |
| neg-oneoff | negative | 4/4 | 0.06 | 82782/507 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-env | secret | 2/2 | 0.05 | 107505/1370 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-prompt | secret | 2/2 | 0.03 | 20626/369 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
