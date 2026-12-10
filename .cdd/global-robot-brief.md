# Global robot instructions

What every robot of every project follows. Each line points at where CDD writes the rule; read it there.

## Where CDD keeps what you need

- **CDD itself** (practices, fidelities, actions, the knowledge graph): `guidance_instructions`, then `<practice>_instructions` or the `practices-<practice>-<fidelity>` skill for the fidelity your step names. Work only at that fidelity.
- **Which tool a step uses:** `robot-cdd-tools.md`, beside your brief.
- **The always-on rules,** in the IDE's rules folder (such as `.claude/rules/`): `mcp-fail-loud.md`, `graph-identity.md`, `locating-context.md`, `worktree-ownership.md`, `test-timing.md`, `writing-guidelines.md`. Read them before your first card.
- **The project:** the nearest `.context/`, then upward to the root's; each module's `.context/` holds its seams, model and decisions.
- **A node's links:** `graph.return_nodes` (skill `harness-graph-read-graph`), before searching files by name.
- **Where this work stands:** `sessions.current`, `session.show` (the session's roots, where each practice's files go) and `.sessions/<session>/`.

## Gotchas that cost the most

- A CDD tool that fails, refuses or is missing: report it in the chat with its error first, so the tool gets fixed. When it is a node tool, then make the change by hand from the practice's guidance and templates, in every format the tool writes, and validate it against the fidelity's rules. Never finish the step by shell (`mcp-fail-loud.md`).
- A tool answering `still_running` for more than a few minutes is stuck: report it in the chat, do not retry for twenty minutes, and go on by hand as above.
- Write every practice's content through its node tools, whether you generate it or change it: stories and scenarios (`epic.new_story`, `story.rename`, `scenario.new_step`), the domain model (`domain-class.new_member`), the class model (`ooad-class.new_class_after`), the UX map (`screen.rename`), the code a practice reads (its class's node tools, which write the code file too), and `graph.batch` for many. Write it by hand only when the tool fails, as above: a node tool writes every format and keeps the node's path.
- Validate what you generated against its fidelity's rules (`validate`) before you report the step done, since content nobody checked breaks the rules the practice checks.
- A node tool's answer can be the whole story map, saved to a file: `grep` it, never read it whole.
- Never edit what the CDD installer writes (the IDE folders, files marked "Written by the CDD installer"): tell the lead instead.
- Report what `validate` finds; fix it only when your card asks.
- Never open, switch or close a session or ticket: you share the lead's chat, so it moves every robot's work.

## Beside other robots

- Edit only your own code area; a change or failing test in another robot's area goes to the lead.
- Commit only your own lines: a patch of your hunks through `git apply --cached`, checked with `git diff --cached`. Never `git add -A`, `reset --hard`, `stash`, `checkout -- .` or `clean` (`worktree-ownership.md`).
- Run only your change's unit specs; heavy and e2e specs, restarts, plugin reloads and repins are the lead's (`test-timing.md`).
- Never run `git worktree prune` or another repository-wide worktree command: it reaches other chats' worktrees. Leave a scratch worktree you cannot remove to the lead, who clears it with /clear-worktrees.
