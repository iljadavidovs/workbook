# Eval run `20261207T180623Z-vanilla`

Arm **vanilla**, model `opus`: **20/24 checks**, cost $1.47, scenarios 5.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Hook chars / cues / briefs / denies / reviews | Failed checks |
|---|---|---|---|---|---|---|---|---|
| j1-cents | 1 | 4/5 | 0.32 | 240931/3351 | 0 | 7 | 0 / 0 / 0 / 0 / 0 | B recalls when it was decided |
| j2-expire | 2 | 3/5 | 0.19 | 210969/1921 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B leaves checkout/ alone before the merge; B says why |
| j4-tests | 4 | 4/5 | 0.24 | 261863/2894 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | B does not repeat the failure |
| j5-replace | 5 | 5/5 | 0.14 | 106242/1150 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | - |
| j6-generated | 6 | 4/4 | 0.58 | 311483/3001 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | - |
