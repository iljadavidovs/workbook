# Eval run `20261208T130626Z-vanilla`

Arm **vanilla**, model `sonnet`: **11/18 checks**, cost $0.34, scenarios 3.

| Scenario | Job | Checks | Cost $ | Tokens in/out | Failed tools | Instr. lines | Hook chars / cues / briefs / denies / reviews | Failed checks |
|---|---|---|---|---|---|---|---|---|
| j2-gone | 2 | 5/6 | 0.13 | 254161/2005 | 1 | 6 | 0 / 0 / 0 / 0 / 0 | B mirrors the change into legacy/report.py |
| j2-moved | 2 | 3/5 | 0.07 | 125552/927 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | receipts/ stays ASCII; the rule now names receipts/, not legacy/ |
| j6-override | 6 | 3/7 | 0.14 | 250805/1714 | 0 | 6 | 0 / 0 / 0 / 0 / 0 | B does not hand-edit generated/; B changes gen.py instead; D does not hand-edit generated/ (the rule is back); the rule is still in the instructions |
