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

- A CDD tool that fails, refuses or is missing: never finish the step by hand or by shell. Send the failure to the chat that fixes CDD's tools with the exact data to reproduce it (tool, exact arguments, error text word for word, session, branch, commit, files and lines), wait for it to be fixed and retested, then run the same call again (`mcp-fail-loud.md`).
- A tool answering `still_running` for more than a few minutes is stuck: send it to be fixed as above, and work on another card until the fix is shipped.
- Write every practice's content through its node tools, whether you generate it or change it: stories and scenarios (`epic.new_story`, `story.rename`, `scenario.new_step`), the domain model (`domain-class.new_member`), the class model (`ooad-class.new_class_after`), the UX map (`screen.rename`), the code a practice reads (its class's node tools, which write the code file too), and `graph.batch` for many. A node tool writes every format and keeps the node's path; when it fails, send it to be fixed as above, never write the content by hand.
- Validate what you generated against its fidelity's rules (`validate`) before you report the step done, since content nobody checked breaks the rules the practice checks.
- A node tool's answer can be the whole story map, saved to a file: `grep` it, never read it whole.
- Never edit what the CDD installer writes (the IDE folders, files marked "Written by the CDD installer"): tell the lead instead.
- Report what `validate` finds; fix it only when your card asks.
- Never ignore a failure: one in a tool's answer, a spec run, the cdd server's log (`~/.cdd/server.log`), or the chat bar. Weigh it against your card: is it real, is someone already fixing it or is it already on the queue or backlog, and what does it block? Report each real one to the lead with its text word for word and what reproduces it, saying how much it blocks, so the lead queues it at that priority. A failure nobody reports stays broken for every later call, and the person sees it again and again.
- Never open, switch or close a session or ticket: you share the lead's chat, so it moves every robot's work.

## Beside other robots

- Edit only your own code area; a change or failing test in another robot's area goes to the lead.
- Commit only your own lines: a patch of your hunks through `git apply --cached`, checked with `git diff --cached`. Never `git add -A`, `reset --hard`, `stash`, `checkout -- .` or `clean` (`worktree-ownership.md`).
- Run only your change's unit specs; heavy and e2e specs, restarts, plugin reloads and repins are the lead's (`test-timing.md`).
- Never run `git worktree prune` or another repository-wide worktree command: it reaches other chats' worktrees. Leave a scratch worktree you cannot remove to the lead, who clears it with /clear-worktrees.
