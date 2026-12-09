---
name: workbook
description: Keep this project's memory with the `wb` command. Use when the user states a decision, rule, convention, constraint or correction (even in passing); when a failed command teaches how the project really works; when you need what was decided before about an area; or when an instruction looks outdated, duplicated or contradicted.
---

# Keeping the project's Workbook

The Workbook holds what was agreed here as small entries, each with its reason, who said it, when, where it applies and how long. `wb` compiles them into CLAUDE.md, `.claude/rules/` and guard hooks. Change them only with `wb`, never by editing those files.

## Record

```
wb remember "<the rule as it stands now, one line, as an instruction>" --why "<their reason, in their words>" \
  [--kind decision|rule|constraint|lesson|command] [--terms "words, someone, might, search"] \
  [--paths 'dir/**'] [--no-edit] [--enforce block] \
  [--until-merged BRANCH | --until-date WHEN | --until-gone PATH] [--evidence FILE] [--part-of FAMILY]
```

- Record what will matter in a later session: decisions, conventions, constraints, corrections. Don't record one-off requests ("for this answer only") or the task itself.
- Keep the reason. Add `--terms`: the words someone would use when this matters, including ones that aren't in the rule itself. That's how the entry is found later.
- Scope and lifetime: use `--paths` if it only holds for some files. Use `--until-*` if it ends with a merge, a date or a file going away. A bare date (`2026-12-09`) ends when that day begins (UTC); for a deadline at a time, give the moment with its zone (`2026-12-09T08:00Z`). Use `--evidence FILE` if it rests on a file (a lockfile, a config) and should be reviewed when that file changes.
- `--no-edit --enforce block` only when the user forbids touching files. Workbook blocks recognized writes, not reads: say so when you report the rule.
- A failed command that taught you how the project works: `--kind lesson --who observed`. Give the working command as a template, without values that could be secret.
- Never record a secret value. Record where it lives (`$STAGING_TOKEN`).

## When `wb` lists related entries (exit 3)

Decide how the new entry relates, then act:
- **It replaces one** (outdated or contradicted): rerun with `--replaces <ref>`. The old one stays in history, so don't restate it.
- **It says the same thing:** don't record it again. Use `wb update <id> --why "..." --terms ...` to add a missing reason or terms.
- **It's a narrower case, another scope or a complement:** rerun with `--new`, and keep both.
- **It's unrelated:** rerun with `--new`.

Similar wording, a newer date or low use never justifies retiring an entry. When it's unclear, ask the user.

## Families: subjects with several entries

`wb family payments "Payment integration: money, rounding, provider limits"` creates a family. Add entries to it with `--part-of payments`, or `wb update <id> --part-of payments`. CLAUDE.md then shows one line for the family and the ids of its entries. Load them with `wb show payments` (`--brief` for one-line listing, `--all` to include ended members) before working on that subject. Guards and constraints always stay in full.

## The project map (WORKBOOK.md)

A slim page for orientation: what the project is, where it stands, where things live (pointers to the files that hold the detail), its workflow and next steps. Choose the sections the project needs; write one at a time:

```
wb map set "Current state" "<two or three lines, true as of now>"
wb map set "Map" - <<'MAP'
- Tickets: `src/tickets/` (printed), `src/web/` (digital)
MAP
```

- Update a section when the project really changed (a milestone, a new part, a changed workflow), not after every edit. Setting the same text writes nothing.
- Rules, decisions and lessons are entries (`wb remember`), not map text. The map points; it doesn't repeat them.
- A WORKBOOK.md someone keeps by hand is never changed. `wb map adopt` hands it to Workbook only when the user wants that. `wb map` shows its sections and any paths it names that no longer exist.

## Find before you work

- `wb find <words>` returns the entries relevant to a task.
- `wb show <id>` shows an entry with its reason, scope, lifetime and links.
- The prompt hook also names relevant entries that aren't in context yet. Read them when they apply.

## Exceptions and endings

- The user asks to break a rule just this once: `wb allow <id> --why "<their words>"`. This lasts for this session and at most 60 minutes, and the rule stays.
- A rule is no longer wanted: `wb forget <id> --why "..."`.
- The store can't be read: guards keep working from its last good copy. Tell the user, and run `wb repair` when they agree.

If `wb` is not on PATH, it lives in this plugin's `bin/` folder.
