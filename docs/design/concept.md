# Concept v0: Workbook as a knowledge compiler

Status: **proposal, awaiting agreement.** Supersedes nothing.

## The idea in one sentence

Keep every piece of learned project knowledge as one small, typed **Entry** with provenance, scope and lifetime, and **compile** the live entries into the surfaces Claude Code already loads natively (CLAUDE.md, path-scoped rules, skills, guard hooks) — so the plugin manages the *lifecycle* of knowledge, and the platform handles its *delivery*.

## Challenging the initial vision

| Initial assumption | Challenge | Proposal |
|---|---|---|
| Each session starts with a Workbook document that Claude fills in. | A document Claude must maintain costs tokens every turn and competes with the task. The transcript already *is* the session record. | **Session Workbook = a capture journal written by hooks** (zero tokens): prompts that look like decisions, failures and their fixes, corrections. "Finalize" = consolidate that journal into project Entries once (at `Stop`/`PreCompact`, or `/workbook:close`). Draft → final becomes candidate → accepted. |
| Scope = session / project / global. | Scope mixes three independent questions: *who keeps it*, *where it applies*, *how long it lives*. A temporary project constraint is "project audience, until-condition lifetime". | Three orthogonal axes on every Entry: **audience** (session · project · user-global), **applicability** (paths · task keywords · tools · always), **lifetime** (permanent · until condition · until date · while anchor exists). This is what stops temporary remarks becoming permanent orders. |
| Recipes are a new artifact type, grouped inside Skills. | A new format is a parallel system judges must learn and Claude must be taught. | **A Recipe is a native Skill** whose `metadata` carries provenance and evidence (times applied, failures it prevented). Compatible by construction. |
| Global (transferable) knowledge is a first-class scope. | Not scored (judges test one unseen project); it is exactly where one-off remarks wrongly become permanent. | Keep `audience: user-global` in the data model; ship **promotion only by explicit user action** after an Entry proves itself in ≥ 2 projects. Post-hackathon. |
| Finalization auto or manual by configuration. | Agreed. | `userConfig.finalize`: `auto` · `propose` (default; judges "accept every change your plugin proposes") · `manual`. |

## The Entry

```yaml
id: 2026-12-07-no-touch-checkout       # stable, human-readable
kind: decision | rule | constraint | lesson | command | recipe
text: Don't modify app/checkout/ until the redesign PR is merged.
why: Redesign branch rewrites it; edits here will conflict.
who: user · when: 2026-12-07T17:10Z · source: prompt   # provenance
applies: { paths: ["app/checkout/**"], tasks: [], tools: [Edit, Write] }
lifetime: { until: "git merged redesign", anchors: ["app/checkout/"] }
enforce: inform | remind | block       # the enforcement ladder
evidence: { violations: 0, hits: 3, last_hit: ... }
supersedes: [id-of-older-entry]
status: active | expired | stale | superseded
```

Canonical store: one Markdown file per Entry under `.workbook/entries/` (diffable, reviewable, team-shared via git). Session journal and counters: `${CLAUDE_PLUGIN_DATA}` (machine-local, never committed). **Everything passes a secret scrubber before it is written.**

## Projections (compile targets)

| Entry shape | Compiled to | Loaded by |
|---|---|---|
| Always relevant, short | Managed block in root `CLAUDE.md` (`<!-- workbook:begin/end -->`), one line + pointer | Native, every session |
| Path-scoped | `.claude/rules/workbook-<topic>.md` with `paths:` | Native, when a matching file is touched |
| Task/moment-scoped | Injected by `UserPromptSubmit` / `PreToolUse` `additionalContext` when triggers match | Plugin hook |
| `enforce: block` | Guard spec read by the plugin's `PreToolUse` hook → `deny` with the Entry's *why* | Plugin hook |
| Recipe | `.claude/skills/<name>/SKILL.md` | Native, on trigger |

Rendering is regenerated from Entries, never appended → no duplicates, no contradictions; a new Entry on the same subject **supersedes** the old one (job 5). Output that survives even if the plugin is uninstalled.

## The six jobs, mapped

| Job | Mechanism |
|---|---|
| 1 Remember what was agreed, and why | `UserPromptSubmit` flags decision-like prompts → Claude records via `wb remember` with who/when/why (main model extracts; no extra model call). Recalled through projections. |
| 2 Know when a rule stops applying | `SessionStart` evaluates lifetimes deterministically (git merged? file/symbol still exists? date passed?) → expire; scans CLAUDE.md/rules for references to paths/commands that no longer exist → mark stale, propose fix. |
| 3 Apply a rule only where it belongs | Path rules (native), task triggers and tool matchers (hooks). Nothing scoped goes into root CLAUDE.md. |
| 4 Learn from what went wrong | `PostToolUseFailure` journals the failing command; the next success of the same intent pairs with it → lesson/command Entry ("tests run with `make test`, not `npm test`"). |
| 5 Keep the instructions clean | Single upsert path with subject matching and `supersedes`; managed blocks regenerated; dedupe/contradiction check on the user's own lines proposed, never silent. |
| 6 Stop a rule being broken again | Violations counted (user re-corrects, or a guard pattern matches after the fact); at threshold the Entry climbs the ladder `inform → remind → block` and becomes a `PreToolUse` deny. |

Extensions that fall out of the design: **replay A/B** (our eval harness exposed as `wb verify <entry>`: keep an Entry only if it changes the outcome), **retire unused** (hit counts from `InstructionsLoaded`/injections), **back a rule with a check** (guard or test).

## Open design questions

1. Store in-repo (`.workbook/`, team-shared, visible to judges) vs fully machine-local. Proposal: in-repo for project Entries, local for session/journal.
2. Decision detection: heuristics only, or an optional Haiku `prompt` hook for recall? Measure precision on the eval set before adding a model call.
3. Plugin name: keep `never-say-it-twice` or rename to `workbook`.
