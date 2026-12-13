# Project robot instructions

What every robot working in this repository (abd-context-driven-delivery, the CDD framework itself) follows. Each line points at where the rule is written; read it there, since that file is what `validate` and the reviewers check against.

## The architecture is mandatory

- **The whole architecture:** `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` (Components and Edges, One way to load, save, and render, Reaching the domain from outside Python, Shared rules) and its drawing `cdd_architecture.drawio`. See it as nodes with the `cdd_architecture` graph overlay. A change that does not fit it goes to the lead as a design question.
- **A Claude Code mod** (the queue band, the chat bar, the Files app): `cdd_guidance/patterns/cdd_claude_mod/cdd_claude_mod.md`.

## Read before a change

- `AGENTS.md`: layout, one-way imports, where context and tests live, test tiers.
- `.context/module-context.md`, then `<module>/.context/module-context.md`, its `*-model.md` and its `cdr/`: the module's seams, terms and decisions. Change the model and context in the same commit as the code they describe.
- `.context/principles.md`, `.context/story-map.md`, `.context/thin-slice.md`, `catalog/workflow.md`.

## Practices and rules to follow

- **Building a feature:** story map, then scenarios, then story tests, then code, each by its fidelity: `cdd_guidance/practices/stories/stories.md`, through the `stories_instructions` tool or the `practices-stories-*` skills.
- **Independent object-oriented tests:** BDD, `cdd_guidance/practices/bdd/bdd.md`, through the `bdd_instructions` tool or the `practices-bdd-*` skills: each class's own Mamba spec (`*_spec.py` beside it), describing a domain subject in its states, one outcome per `it`, apart from the story tests.
- **Code:** `.claude/rules/practices/clean-engineering/clean-engineering-code.md`.
- **Tests:** the TDD supplement, `cdd_guidance/practices/tdd/tdd.md`: the Flow A / Flow B order, the tiers and their speed budgets.
- **Always-on rules:** `.claude/rules/coding.md` (no legacy names, no fallback), `graph-identity.md`, `writing-guidelines.md`, `test-timing.md`, `worktree-ownership.md`.
- **CDD tools for each step:** `robot-cdd-tools.md` beside your brief.

## Gotchas not written elsewhere

- Mark every operation the band or another chat calls `@mcp` as well as `@agent_tool`: without it the server never serves the tool, and unit specs still pass.
- Run your change's spec files and story tests with `powershell -NoProfile -File scripts/test.ps1 -Path <file>,<file>` from the repository's top, never with Mamba, `story_test` or `CDD_HOME=$(mktemp -d)` by hand. It runs each file in its tier with UTF-8, a CDD home of its own and story tests through `story_test`, and puts every temporary folder the specs make in a run folder it removes at the end: specs run by hand left over 70,000 folders in %TEMP% and filled the disk. Under each batch it names what the specs left there; report those names to the lead.
- When your card ends, remove what you made outside the checkout: each scratch worktree with `git worktree remove --force <folder>`, each clone, and each copy of a graph or a project you made to time or reproduce something, in your scratchpad, %TEMP% or the drive's root. They take gigabytes each and nobody else knows they can go. One you still need for a later card stays, named in your report with its size.
- Test a mod with `claude.exe plugin test <folder>` and `plugin validate`; claude.exe is under the Claude app's `claude-code` folder, not on PATH.
- One node edit writes every format within one second: work on node edits carries a performance spec.
- The server serves this checkout from disk; restarts, plugin reloads and repins are the lead's.
- Leave `C:\dev\paradise-mobile\pml-web`, MERN and oss_portal alone.

## Decisions for the person

- Give every decision a real one-line title (`item-step.set_title`), never its first sentence cut short.
- When a decision is about practice content (a story, scenario, step, screen, class or any other node), name the node's full path from its root, such as `Sell Books › Fill Cart › Add Book To Cart › Add one book`. The band colours that path, so the person sees at a glance where to look.
- Before any `[human review]` step or decision reaches the person, look at the output yourself: open the published canvas version (or the running UI), walk every Given, When and Then the review names, and check each thing the review asks the person to look for. A review whose output was never looked at wastes the person's time on gaps anyone would have seen. A robot that cannot publish says so and leaves the review to the lead, who walks it before sending it on.

## The solution's own words

- Names in code are plain language, never the shortest thing that can be written.
- Describe behaviour, features and fixes only in the domain language the solution already uses: in card titles and text, step titles, commit messages, reports, scenarios, model documents and the names in code. Find the term in the module's `.context` (its module context and model documents) and the names the code already holds, and reuse it. Never invent a noun or verb for the domain, such as rules "owed" and "paid" where the graph has rules not yet run on its nodes: an invented word means nothing to the person who writes the code, and once it is in a name every later reader inherits it. When it is not clear which term fits, ask the lead, who asks the person.
