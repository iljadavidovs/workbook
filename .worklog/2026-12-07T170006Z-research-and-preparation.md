# Research, repo preparation and initial Project Workbook

## Their words

We are participating in the Proxify Hackathon!

Starter kit: (https://github.com/proxify-hackathons/never-say-it-twice-starter)

Clone it and build in my own public repository (iljadavidovs/workbook).

## Environment preparation

For starters, let's research the repository and official competition requirements.

Investigate which existing Skills, plugins, tools and native Claude Code capabilities could help us leverage the development process to the maximum.

I'm particularly interested in architecture, implementation, evaluation engineering, iterative experimentation and code review.

Recommend an effective combination of capabilities, considering quality, token economy, compatibility and competition eligibility. Prefer powerful, complementary capabilities over unnecessary dependencies.

## Product vision

We are going to implement the following idea:

- Every new session starts with a Workbook. It is either empty if the project is fresh or populated with relevant knowledge, Skills and Recipes based on the user's request.
- The Workbook is initially a draft. The selected Recipes and Skills can define and extend its structure — essentially forming a dynamic template. It is finalized after the assignment is completed, either automatically or manually, depending on user configuration and token economy.
- A Recipe represents a reusable capability or method extracted from patterns observed across tasks and projects. A Skill can contain related Recipes, while remaining compatible with ordinary native Skills.
- Workbooks can have different scopes: session (task-specific knowledge and experience), project (current project knowledge, decisions and constraints), and global (transferable knowledge).
- After finalizing a Workbook, we can extract new Recipes or improve existing ones when new patterns, failures or edge cases are discovered.
- Knowledge should have an appropriate scope and lifetime. Temporary project constraints should not become permanent global instructions.

The overarching vision is compounding engineering intelligence: each execution should have the potential to make subsequent executions more effective, reliable and efficient.

This is my initial vision, not a rigid architecture. Challenge my assumptions and identify opportunities for simplification, generalization and improvement.

## Project Workbook

From the beginning, I want us to maintain a Project Workbook as the central entry point for project knowledge, decisions, tasks and progress. Keep it compact, referencing separate artifacts whenever additional detail is needed.

It should serve as the central entry point for understanding the project, including its vision, current state, architectural decisions, active constraints, progress, discoveries, unresolved questions and next steps.

Keep it compact and relevant. When information becomes too extensive, preserve it in separate artifacts referenced by the Workbook. We should be able to reconstruct the necessary working context in a fresh session without loading the entire project history.

As our plugin becomes functional, we should gradually transition from manual Workbook management to using the plugin itself.

## Development methodology

I want us to follow an experimental, recursive development process:

1. Establish a working baseline.
2. Construct an effective evaluation set for the exact capability we want to improve (https://github.com/proxify-hackathons/never-say-it-twice-starter#the-six-jobs).
3. Compare three configurations: Vanilla Prompt, Empty Workbook and Populated Workbook.
4. Iterate on the implementation through experiments, measuring actual results and resource consumption.
5. Verify each major improvement before proceeding.
6. Retain successful approaches and learn from unsuccessful ones.

Once we have a functioning version of the plugin, I want to start using it during its own development, so that our experience with the product informs its subsequent evolution.

We should define the overall development trajectory and major checkpoints together, while allowing you to adapt the execution strategy based on discoveries and experimental results.

I want us to build a powerful, elegant and reliable product. Think ambitiously, challenge conventional limitations, and look for reusable abstractions that maximize capabilities without introducing unnecessary complexity.

## First milestone

For now, focus on:

- Repository and environment preparation.
- Researching and recommending useful Skills, plugins and tools.
- Configuring the development environment after we agree on the approach.
- Establishing our initial Project Workbook.
- Preparing the implementation trajectory, evaluation strategy and major checkpoints.

Preserve the original work-log instructions in CLAUDE.md and follow all competition requirements.

Present your findings and recommendations before proceeding with substantial implementation.

## What I did

- I cloned the starter kit to a scratch folder, read every file in it, and merged it into this repo with its git history kept (no squash).
- I checked the local toolchain: Claude Code CLI 2.1.337, Node 22, Python 3.13. I confirmed that headless `claude -p` runs work here and report token and cost figures, and I read the help for `claude plugin eval`, `validate` and `details`.
- Helper agents read the official hooks, memory, plugins and skills docs for me and gave me summaries. One helper could not reach the Proxify guide site, so I read those five pages myself through the Exa connector.
- I found that the repo is currently private and that the deadline is Wed 9 Dec 09:00 CET.
- I wrote the Project Workbook, a capabilities research note, a concept proposal (Workbook as a knowledge compiler), and an evaluation strategy. I copied the original challenge README to `docs/challenge/brief.md` and added a pointer to the Workbook in CLAUDE.md, outside the work-log block.
- I did not configure plugins or settings, and I wrote no plugin code: that waits for their agreement.

## Files changed

- CLAUDE.md (pointer lines added above the work-log block; the block is unchanged)
- WORKBOOK.md
- docs/challenge/brief.md
- docs/research/capabilities.md
- docs/design/concept.md
- docs/eval/strategy.md
- starter kit files from the merge: README.md, CLAUDE.md, check, try-plugin, .claude/settings.json, .claude-plugin/marketplace.json, solution/.claude-plugin/plugin.json, .worklog/README.md

## Where it stands

Waiting for them: findings and recommendations are presented. Environment configuration and implementation wait for agreement on the concept, toolchain, and four open questions (plugin name, merging to main, eval budget, when to make the repo public).
