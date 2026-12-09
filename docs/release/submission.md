# Release texts and publication checklist

## Hackathon submission description

**Workbook: project memory for Claude Code.** Tell Claude once, even in passing, and the next session knows. It also knows why, where the rule applies, and when it stops applying.

Workbook is a Claude Code plugin, written in the Python standard library, that makes no network or model calls. Its hooks notice durable statements and failures. The session Claude is already running then records them as small typed **Entries**, each with who, when, why, scope and an end condition. Workbook compiles the Entries into what Claude Code already loads:
- the `CLAUDE.md` block;
- path-scoped `.claude/rules`;
- guard hooks that stop a "don't touch" rule from being broken again.

Rules can end on their own: when a branch merges, a date passes or a file is removed. They follow folders when git shows a rename. They can also be replaced while the history is kept. Families keep a large store down to one line each.

Evidence, all on included capacity:
- **Functional benchmark.** 18 multi-session scenarios on the frozen revision `d53fc04`, all six jobs, Sonnet: 103/103 with a populated store and 102/102 learning from an empty one. On Opus, the six hardest scenarios scored 37/37. Vanilla Claude Code scored 79/102 on the earlier revision.
- **Knowledge Compounding Benchmark.** 90 runs. Every arm given the project's knowledge was correct on 15/15 unseen tasks, against 9/15 without it. Without the knowledge, Claude added VAT twice and edited a frozen file. On the same knowledge, Workbook matched a well-organised `CLAUDE.md` and cost about 14 % more per run, and we report that. Its value is in getting the knowledge there and keeping it right.

There are two videos from one real recorded take: "The next shift" (2:52) and "I told it once" (0:56).

## Product-launch description

**Workbook: never say it twice to Claude Code.**

Every team repeats itself to its coding assistant: "prices are gross", "don't touch checkout until the redesign merges", "run the tests with this flag". Workbook makes the first time the last time.
- **It remembers.** When you mention a decision or a rule, even in passing, Claude records it with your name, the date and your reason.
- **It applies rules only where they belong.** A rule for `legacy/` loads when Claude works in `legacy/`, and nowhere else.
- **It knows when rules end.** A rule can end when a branch merges, a date passes or a file is removed. If the convention changes, the new rule replaces the old one, and the history stays.
- **It learns from failures.** A command that failed for a project-specific reason becomes a lesson. The next session runs the right thing first.
- **It keeps instructions clean.** It refuses duplicates and contradictions, and asks how a new rule relates to an old one.
- **It holds the line.** A "don't touch" rule stops the edit before it happens, and lets you grant an exception for one session.

There is no service and no API key. Workbook makes no extra model calls, and the plugin never stores a secret. Everything lives in your repository as plain files Claude Code already reads.

## Publication checklist (owner)

- [ ] Watch the polished cuts (A 2:52, C 0:56) and the original cuts (A 2:50, C 1:09), and choose which pair to submit. The README links the polished pair.
- [ ] Upload the chosen videos wherever the hackathon asks. Their hosting has **not** been tested.
- [ ] Once the videos are hosted and backed up outside the repository, remove the MP4 files from the tree. Git history keeps every cut.
  - `git rm demo/video/*.mp4`
  - In `README.md` (Demo section), replace the two `demo/video/…mp4` links with the hosted links, and drop the sentence about the first cuts.
  - Keep `demo/video/take-events.jsonl`: it is the take's timeline, referenced by the runbook.
  - Do this only after the hosted copies play: until then, the repository holds the only copies.
- [ ] Make the repository public when you decide to. It stays private until then, and nothing in this session changed its visibility.
- [ ] After it is public, test the install on a clean machine. It has not been tested from GitHub yet:
  - `claude plugin marketplace add iljadavidovs/workbook`, then `claude plugin install workbook@workbook`;
  - start a session in any git project and run `wb list`.
- [ ] Check that main is the commit you want scored before the deadline (Wed 9 Dec 2026, 08:00 UTC).
- [ ] Paste the submission description above into the form. The product-launch text is for the README or a post.

Already done in this repository:
- [x] `./check` green.
- [x] Unit tests green.
- [x] Private-info scan of the tracked files and both final cuts.
- [x] Raw eval transcripts kept out of git.
- [x] Work log written.
