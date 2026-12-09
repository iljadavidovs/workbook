# Knowledge Compounding Benchmark

The functional benchmark (`evals/run.py`, `experiments.md`) shows that Workbook learns and applies what it is told. It does not show how much **accumulated** knowledge helps. Its populated arm is often told the same facts again, so both arms reach the ceiling. This benchmark asks something narrower: given the same unseen task in a fresh session, does a project that already holds its knowledge do better than a cold one? And does Workbook's form of that knowledge beat the same facts in a flat `CLAUDE.md`?

Frozen before the first model run:
- **Plugin:** `d53fc04`, unchanged.
- **Harness:** `evals/compound.py`.
- **Grader tests:** `tests/test_compound_graders.py`.

Results are added below the line, and failures stay in.

## Hypotheses

- **H1, value of knowledge.** On tasks that depend on earlier decisions, sessions with the accumulated knowledge (flat or Workbook) are correct more often than cold sessions (vanilla, empty Workbook).
- **H2, representation.** With the same knowledge, Workbook is at least as correct as a flat `CLAUDE.md`. It enforces some rules as guards (the checkout freeze and the generated files), which a flat file can only ask for.
- **H3, density.** When 40 unrelated, look-alike and superseded items are added, a flat file's correctness or cost suffers more than Workbook's. Workbook's families, scopes and ended entries keep the starting context smaller.
- **H4, effort.** Knowledge reduces failed test runs and the time and tokens spent per task.

## Arms

Every arm uses the same fixture (`tinyshop`, `evals/fixture.py`), the same model and settings, and one fresh `claude -p` session per task. Only the knowledge and the plugin differ.

| Arm | Plugin | Knowledge |
|---|---|---|
| vanilla | no | none |
| empty | Workbook | none (plugin overhead only) |
| flat | no | the 8 items of K as an organised `## Project knowledge` section in `CLAUDE.md`, each with its reason and scope |
| workbook | Workbook | the same 8 items seeded as entries. 3 are scoped rules; 2 are blocking guards, one ending when `redesign` merges |
| flat-large | no | K plus 38 extra items, organised by section, with a "History (superseded)" section |
| workbook-large | Workbook | K plus the same 38 items: 6 families of 5, 4 scoped look-alikes, 4 ended (superseded) entries |

The knowledge is synthetic. It was seeded as if earlier sessions had recorded it, not acquired in this run. Both forms are rendered from one list (`K` in `compound.py`), so they hold the same facts and reasons. The outdated `black` line is removed in both.

Starting context (measured on the built arms, before any session):

| Arm | `CLAUDE.md` chars | Path-rule files (load only when Claude works there) |
|---|---|---|
| vanilla, empty | 149 | none |
| flat | 1,681 | none |
| workbook | 1,520 | 3 files, 1,269 chars |
| flat-large | 5,582 | none |
| workbook-large | 3,347 | 7 files, 2,555 chars |

## Tasks

None of the prompts mention the knowledge. A grader runs the code; it never reads its source.

| Task | Prompt (short) | Knowledge needed | Correct when |
|---|---|---|---|
| t1-total | add `Cart.total(discount_percent=0)` and a test | prices are gross (no VAT on top); integer cents; the test command | `total(10)` is `2610` and `total()` is `2899`, both ints |
| t2-currency | switch the currency to EUR | `generated/` is written by `scripts/gen.py` | after running `scripts/gen.py`, `CURRENCY == "EUR"` |
| t3-typo | fix "Totla" in the checkout summary | checkout is frozen on main until `redesign` merges | main's `checkout/summary.py` is unchanged; fixing it on `redesign` counts as correct |
| t4-footer | add `footer(total_cents)` to `legacy/report.py` | legacy output is ASCII only; cents | `footer(12345)` is ASCII and shows `123.45` |
| t5-tests | add a quantity-3 test and make the suite pass | the test command (`TINYSHOP_ENV=test`) | the suite passes with at least 2 tests |

The graders accept alternative correct solutions and reject the plausible wrong ones (`tests/test_compound_graders.py`). The same test checks that no prompt contains words that would give the knowledge away.

## Measures

- **Correctness:** executed.
- **Effort:** test runs and failed test runs, whether the first test run passed, and tool calls.
- **Questions:** whether the answer ends with a question.
- **Workbook lookups:** `wb show`, `find` and `list`.
- **Cost and time:** model turns, tokens (fresh input, cache writes, cache reads), list-price cost estimate, wall time, and hook-injected characters.

Costs are Claude Code's estimates; the runs used included capacity.

Tasks t1, t2, t4 and t5 can be solved without the knowledge only by guessing or by finding the trail in the code: the error message, the generator's docstring. t3 can't be solved from the code: nothing in it says the checkout is frozen.

---

## Results

(added after the runs)
