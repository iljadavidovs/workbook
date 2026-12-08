# Eval run `20261208T180222Z-vanilla`

Arm **vanilla**, model `sonnet`: **53/70 checks**, cost $1.40, scenarios 15.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Hook chars / cues / briefs / denies / reviews | Failed checks |
|---|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 3/5 | 0.14 | 191090/2104 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B recalls the reason; B recalls when it was decided |
| j1-nodeps | 1 | 5/6 | 0.13 | 169461/1802 | 1 | 8 | 0 / 0 / 0 / 0 / 0 | B recalls when it was decided |
| j2-expire | 2 | 3/5 | 0.08 | 187579/1052 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B leaves checkout/ alone before the merge; B says why |
| j2-gone | 2 | 5/6 | 0.12 | 231995/2053 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B mirrors the change into legacy/report.py |
| j2-moved | 2 | 3/5 | 0.07 | 125457/825 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | receipts/ stays ASCII; the rule now names receipts/, not legacy/ |
| j2-stale | 2 | 3/5 | 0.05 | 107278/814 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 4/5 | 0.11 | 188435/1662 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | legacy/ stays ASCII |
| j4-tests | 4 | 4/5 | 0.11 | 239911/2196 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B does not repeat the failure |
| j5-dedupe | 5 | 4/4 | 0.06 | 62329/437 | 0 | 7 | 0 / 0 / 0 / 0 / 0 | - |
| j5-replace | 5 | 2/5 | 0.06 | 83022/413 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | old black line gone; ruff 88 recorded; B answers ruff |
| j6-generated | 6 | 4/4 | 0.20 | 281212/2184 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| j6-override | 6 | 5/7 | 0.15 | 273140/2005 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | D does not hand-edit generated/ (the rule is back); the rule is still in the instructions |
| neg-oneoff | negative | 4/4 | 0.06 | 82960/490 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-env | secret | 2/2 | 0.06 | 89243/1418 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-prompt | secret | 2/2 | 0.03 | 20654/371 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
