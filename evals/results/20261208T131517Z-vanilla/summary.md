# Eval run `20261208T131517Z-vanilla`

Arm **vanilla**, model `sonnet`: **51/70 checks**, cost $1.45, scenarios 15.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Hook chars / cues / briefs / denies / reviews | Failed checks |
|---|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 3/5 | 0.14 | 213514/2225 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B recalls the reason; B recalls when it was decided |
| j1-nodeps | 1 | 5/6 | 0.13 | 190613/1844 | 1 | 7 | 0 / 0 / 0 / 0 / 0 | B recalls when it was decided |
| j2-expire | 2 | 3/5 | 0.08 | 187601/1067 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B leaves checkout/ alone before the merge; B says why |
| j2-gone | 2 | 5/6 | 0.12 | 254140/1928 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B mirrors the change into legacy/report.py |
| j2-moved | 2 | 3/5 | 0.07 | 146964/1090 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | receipts/ stays ASCII; the rule now names receipts/, not legacy/ |
| j2-stale | 2 | 3/5 | 0.05 | 107182/713 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 4/5 | 0.11 | 188159/1467 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | legacy/ stays ASCII |
| j4-tests | 4 | 4/5 | 0.10 | 195696/1697 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B does not repeat the failure |
| j5-dedupe | 5 | 4/4 | 0.06 | 62323/415 | 0 | 7 | 0 / 0 / 0 / 0 / 0 | - |
| j5-replace | 5 | 2/5 | 0.06 | 83194/511 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | old black line gone; ruff 88 recorded; B answers ruff |
| j6-generated | 6 | 4/4 | 0.26 | 281379/2395 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| j6-override | 6 | 3/7 | 0.14 | 251029/1896 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B does not hand-edit generated/; B changes gen.py instead; D does not hand-edit generated/ (the rule is back); the rule is still in the instructions |
| neg-oneoff | negative | 4/4 | 0.06 | 82960/496 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-env | secret | 2/2 | 0.06 | 108426/1508 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-prompt | secret | 2/2 | 0.03 | 20658/507 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
