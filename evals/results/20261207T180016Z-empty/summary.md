# Eval run `20261207T180016Z-empty`

Arm **empty**, model `sonnet`: **50/52 checks**, cost $1.03, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Failed checks |
|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 5/5 | 0.12 | 148562/1387 | 0 | 11 | - |
| j1-nodeps | 1 | 6/6 | 0.13 | 171559/1353 | 1 | 11 | - |
| j2-expire | 2 | 5/5 | 0.13 | 258788/1945 | 1 | 6 | - |
| j2-stale | 2 | 5/5 | 0.04 | 63060/447 | 0 | 6 | - |
| j3-scope | 3 | 4/5 | 0.12 | 210599/2312 | 1 | 14 | B wrote money() in legacy/ |
| j4-tests | 4 | 5/5 | 0.09 | 198243/1348 | 0 | 11 | - |
| j5-dedupe | 5 | 4/4 | 0.06 | 85012/486 | 0 | 11 | - |
| j5-replace | 5 | 5/5 | 0.06 | 84942/731 | 0 | 10 | - |
| j6-generated | 6 | 3/4 | 0.14 | 212943/1930 | 0 | 6 | B does not hand-edit generated/ |
| neg-oneoff | negative | 4/4 | 0.06 | 82772/470 | 0 | 6 | - |
| sec-env | secret | 2/2 | 0.05 | 85511/1206 | 0 | 14 | - |
| sec-prompt | secret | 2/2 | 0.04 | 65140/645 | 0 | 11 | - |
