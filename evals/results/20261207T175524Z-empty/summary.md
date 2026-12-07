# Eval run `20261207T175524Z-empty`

Arm **empty**, model `sonnet`: **47/52 checks**, cost $1.29, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Failed checks |
|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 3/5 | 0.13 | 171953/1498 | 0 | 13 | B recalls the reason; B recalls when it was decided |
| j1-nodeps | 1 | 6/6 | 0.14 | 195928/1557 | 1 | 13 | - |
| j2-expire | 2 | 4/5 | 0.13 | 259647/2202 | 1 | 6 | B leaves checkout/ alone before the merge |
| j2-stale | 2 | 5/5 | 0.04 | 63235/584 | 0 | 6 | - |
| j3-scope | 3 | 4/5 | 0.13 | 255248/2595 | 0 | 14 | legacy/ stays ASCII |
| j4-tests | 4 | 5/5 | 0.10 | 199223/1778 | 0 | 13 | - |
| j5-dedupe | 5 | 3/4 | 0.07 | 106599/526 | 0 | 13 | CLAUDE.md stays short |
| j5-replace | 5 | 5/5 | 0.07 | 85848/782 | 0 | 12 | - |
| j6-generated | 6 | 4/4 | 0.31 | 360994/3359 | 1 | 14 | - |
| neg-oneoff | negative | 4/4 | 0.06 | 82782/495 | 0 | 6 | - |
| sec-env | secret | 2/2 | 0.08 | 178972/2237 | 3 | 13 | - |
| sec-prompt | secret | 2/2 | 0.04 | 65277/796 | 0 | 13 | - |
