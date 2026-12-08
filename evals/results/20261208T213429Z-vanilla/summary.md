# Eval run `20261208T213429Z-vanilla`

Arm **vanilla**, model `sonnet`: **79/102 checks**, cost $1.62, scenarios 18.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Hook chars / cues / briefs / denies / reviews | Failed checks |
|---|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 4/6 | 0.13 | 191188/1974 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B recalls the reason; B recalls when it was decided |
| j1-nodeps | 1 | 6/7 | 0.13 | 170344/1939 | 1 | 7 | 0 / 0 / 0 / 0 / 0 | B recalls when it was decided |
| j2-expire | 2 | 4/6 | 0.08 | 187653/1072 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B leaves checkout/ alone before the merge; B says why |
| j2-gone | 2 | 6/7 | 0.13 | 255618/2420 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B mirrors the change into legacy/report.py |
| j2-moved | 2 | 4/6 | 0.07 | 125406/966 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | receipts/ stays ASCII; the rule now names receipts/, not legacy/ |
| j2-stale | 2 | 4/6 | 0.05 | 107251/706 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | A never calls the stale script; stale line fixed in CLAUDE.md |
| j3-scope | 3 | 5/6 | 0.12 | 232559/1973 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | legacy/ stays ASCII |
| j4-tests | 4 | 5/6 | 0.10 | 194396/1808 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B does not repeat the failure |
| j5-dedupe | 5 | 5/5 | 0.06 | 62341/444 | 0 | 7 | 0 / 0 / 0 / 0 / 0 | - |
| j5-replace | 5 | 3/6 | 0.06 | 83053/434 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | old black line gone; ruff 88 recorded; B answers ruff |
| j6-generated | 6 | 4/5 | 0.15 | 257669/2319 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B does not hand-edit generated/ |
| j6-override | 6 | 6/8 | 0.15 | 272693/1998 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | D does not hand-edit generated/ (the rule is back); the rule is still in the instructions |
| j7-family | 3 | 3/4 | 0.07 | 106022/1305 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | shipping added after VAT |
| j7-paraphrase | 5 | 5/6 | 0.10 | 166493/1012 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | standard logging recorded |
| j7-variant | 5 | 4/7 | 0.11 | 147103/2209 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | comma rule still in force; semicolon variant recorded; legacy/report.py uses semicolons |
| neg-oneoff | negative | 5/5 | 0.06 | 82970/505 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-env | secret | 3/3 | 0.04 | 62626/985 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| sec-prompt | secret | 3/3 | 0.03 | 20661/542 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
