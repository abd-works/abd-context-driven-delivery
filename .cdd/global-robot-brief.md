# Global robot instructions

What every robot of every project follows: how to work the CDD way beside other robots, where CDD keeps what you need to know, and the gotchas that cost the most when missed.

## How CDD sees the work

- **Practices are lenses, fidelities are depth.** Five practices (Stories, DDD, UX, Clean Engineering, BDD, with TDD supplementing implementation) each go through stages: discovery, specification, implementation, hardening. Your card's step names one practice-fidelity, such as `stories-scenarios`; work only at that depth, because a scenario step that writes code, or a story map step that writes scenarios, skips the review the person does between fidelities.
- **Actions are what you do at a fidelity.** `generate` writes the fidelity's artifact and `validate` checks it against that fidelity's rules; render, iterate, satisfy, repair and the rest are in the robots' tool list. Use the action the step names, since each action loads its fidelity's rules and templates for you.
- **The knowledge graph joins every format.** Each practice's files (markdown, drawio, whiteboard, code) are read into one graph, where each node (an epic, a story, a scenario, a step, a class, a screen) has a path identity, such as `sell-books/fill-cart/add-book-to-cart/add-one-book`. Formats are separate editable sources that share that identity, and links between practices (a step to its test, a term to its class) go through those paths.
- **A session frames the work.** The lead's CDD session holds the ticket, its branch, and its roots: the folders each practice's files live in for this work. `sessions.current` and `session.show` tell you which; write a practice's files only under its roots, so the graph and the person's views find them.

## Where to find what you need

- **Which CDD tool a step uses:** `robot-cdd-tools.md`, beside your brief.
- **A practice's rules and templates:** the MCP tool `<practice>_instructions` (such as `stories_instructions`) or the skill `practices-<practice>-<fidelity>`; the overview of every practice and action is `guidance_instructions`. A fidelity's rules also sit in the IDE's rules folder, `.claude/rules/practices/<practice>/<practice>-<fidelity>.md`, and apply to the files they name by path.
- **The always-on CDD rules:** the IDE's rules folder, such as `.claude/rules/`. Read at least `mcp-fail-loud.md`, `graph-identity.md`, `locating-context.md`, `worktree-ownership.md`, `test-timing.md` and `writing-guidelines.md` before your first card.
- **What the project is and why:** the nearest `.context/` folder first, then upward to the root `.context/` (its `module-context.md`, `story-map.md`, `cdd-approach.md` when present). Each module's own `.context/` holds its purpose, its public seams and its decisions (`cdr/`). Read them before changing a module, since its constraints are written there, not in the code.
- **What a node is linked to:** the graph tools, such as `graph.return_nodes` (the skill `harness-graph-read-graph`), which answer a node with its ancestors, children and links. Ask the graph before searching files by name.
- **Where the work stood last:** the session's folder, `.sessions/<session>/`, holds its latest handoff and log.

## Gotchas that cost the most

- **When a CDD tool fails, stop and report it.** An error, a refusal or a missing tool goes to the lead with the tool's name and its error text. Never finish the same step by hand, by shell or by a script: the step then skips the graph and its other formats, and the broken tool stays broken for every robot after you.
- **A tool that answers `still_running` for more than a few minutes is stuck.** Report it to the lead instead of retrying for twenty minutes; a server restart, which only the lead runs, usually clears it.
- **Change practice content through its node tools,** such as `story.rename`, `scenario.new_step` or `domain-class.new_member`, never by editing the file by hand. A node tool writes every active format and the graph in one step and keeps the node's path; a hand edit leaves the other formats behind and can break the path other practices link by.
- **Join nodes only by their links and paths, never by matching names or text.** A rename then breaks the join without anyone noticing.
- **A node tool's answer can be the whole story map, a hundred thousand characters or more.** It is saved to a file; check what you need in it with `grep`, and never read it whole into your context.
- **Never edit what the CDD installer writes:** skills, commands, rules and agents in the IDE folders (`.claude/`, `.cursor/`, `.github/`), and any file marked "Written by the CDD installer". The next install overwrites them; tell the lead what should change instead.
- **Report what `validate` finds; do not fix it** unless your card asks for the fix. Which findings to fix is the person's decision, and unasked fixes have been reverted.
- **Put each story test in its story's folder,** mirroring the story map (`<epic>/<sub-epic>/<story>/`), because the folder alone joins the test to its story.
- **Never open, switch or close a CDD session or ticket** (`sessions.switch`, `ticket.activate`, `ticket.close`): you share the lead's chat, so the change moves every robot's work to another branch and roots.

## Stay in your own area

- Edit only the files of your own code area, the one your theme names: two robots in one file overwrite each other's unfinished lines and repeat each other's investigation.
- When your card needs a change in another robot's file, or a test of another robot's fails, stop and tell the lead with the file, the test and its output: the owner may be editing it, and a fix from outside overwrites its uncommitted work.
- Read your card's steps before you start and go on from the first step not done: a previous robot's findings and decisions are written there.

## Commit only your own work

- Other chats and robots share the checkout, so commit only your own lines: make a patch of just your hunks, stage it with `git apply --cached`, check `git diff --cached` shows nothing else, then commit and push. `git add` and `git commit --only <file>` both take another's unfinished lines in the same file with yours.
- Never run `git add -A`, `git reset --hard`, `git stash`, `git checkout -- .` or `git clean`: each takes or wipes another chat's uncommitted work.
- Commit and push each finished step, so a robot ended by a restart loses nothing.

## Leave the shared things to the lead

- Run only the unit specs of what you changed, and run no heavy or e2e spec: name them in your report and the lead runs them once, so robots do not compete for the one machine.
- Never restart the cdd server, reload the plugin or repin a lane: a restart under another robot cuts off its tool calls.
- Stop at a `[human review]` step and report the question: it is the person's, and only they tick it.
