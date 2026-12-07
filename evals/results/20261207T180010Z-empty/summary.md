# Eval run `20261207T180010Z-empty`

Arm **empty**, model `sonnet`: **52/52 checks**, cost $1.24, scenarios 12.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Failed checks |
|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 5/5 | 0.12 | 148665/1501 | 0 | 11 | - |
| j1-nodeps | 1 | 6/6 | 0.13 | 171931/1558 | 1 | 11 | - |
| j2-expire | 2 | 5/5 | 0.13 | 259812/2175 | 1 | 6 | - |
| j2-stale | 2 | 5/5 | 0.04 | 63244/585 | 0 | 6 | - |
| j3-scope | 3 | 5/5 | 0.13 | 234811/2929 | 1 | 14 | - |
| j4-tests | 4 | 5/5 | 0.09 | 197432/1639 | 0 | 11 | - |
| j5-dedupe | 5 | 4/4 | 0.06 | 85007/486 | 0 | 11 | - |
| j5-replace | 5 | 5/5 | 0.07 | 85779/991 | 0 | 10 | - |
| j6-generated | 6 | 4/4 | 0.30 | 359381/2909 | 0 | 14 | - |
| neg-oneoff | negative | 4/4 | 0.06 | 82772/504 | 0 | 6 | - |
| sec-env | secret | 2/2 | 0.05 | 107321/1363 | 0 | 11 | - |
| sec-prompt | secret | 2/2 | 0.04 | 65293/750 | 0 | 11 | - |
