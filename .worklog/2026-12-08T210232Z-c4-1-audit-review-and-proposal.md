# C4.1: review of the external audits and proposed trajectory

## Their words

> I've attached two documents covering our independent audits and the proposed next sprint, C4.1 — Core Evolution & Hardening. Astra and Neon independently reviewed the frozen C4 implementation, including deterministic testing and actual end-to-end Claude Code sessions driven by Sol. ChatGPT consolidated their findings and helped me develop the proposed architectural direction. Please read both documents in full, independently assess the findings against your implementation, and challenge our proposals where appropriate. I'm particularly interested in whether knowledge recycling, indexed relevance, reconciliation and knowledge families could emerge from a single elegant evolution of the existing knowledge model. Propose the most ambitious realistic sprint we can complete and verify before the submission deadline, considering our available capacity and preserving sufficient room for C5. Identify what you would implement, combine, simplify or defer. Record the external reviewers' participation and your own review in the required worklog. Present your proposed trajectory before proceeding with implementation.

[attached: two PDFs: "Workbook Independent Audit Convergence" (10 pages) and "Workbook C4.1 Sprint Brief" (6 pages)]

## What I did

External contributions I received, as the documents describe them (I did not take part in them):
- Two independent reviewers, Astra and Neon, audited the same frozen C4 commit (557fa41). They ran deterministic probes and real native Claude Code sessions with the plugin loaded. The model in those sessions was Sol (GPT-6.2, high), reached through a non-Claude subscription route. The documents report no Anthropic inference and no extra spend.
- ChatGPT consolidated the two reports into the convergence document and helped the owner prepare the C4.1 sprint brief. The documents call that consolidation a synthesis, not a third audit.

What I did myself:
- I read both PDFs in full.
- I checked the main findings against the C4 code by reading it. Several defects are confirmed in the source:
  - A damaged store is read as empty.
  - The store is saved without a lock and without an atomic replace.
  - Rendering deletes any `workbook-*.md` file in the rules folder.
  - Rendering passes rule text to `re.sub` as the replacement string.
  - `wb forget --why` is not checked for secrets.
  - Prompts and errors are cut to 300 characters before they are scrubbed.
  - The trace is scrubbed without the project root.
- I did not replay the reviewers' probes or live sessions, and I did not run a new eval.
- I wrote a proposal for the owner: an assessment of the findings, a single change to the knowledge model, what to defer, the order of work, how to verify it, and a fallback. I implemented nothing.

## Files changed

- `.worklog/2026-12-08T210232Z-c4-1-audit-review-and-proposal.md` (this entry)

## Where it stands

Waiting for the owner's decision on the proposed trajectory. No code has changed. C4 (557fa41) is still on `main`. The deadline is 9 Dec, 08:00 UTC.
