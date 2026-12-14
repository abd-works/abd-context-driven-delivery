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

- Write every practice's content through its node tools, whether you generate it or change it: stories and scenarios (`epic.new_story`, `story.rename`, `scenario.new_step`), the domain model (`domain-class.new_member`), the class model (`ooad-class.new_class_after`), the UX map (`screen.rename`), the code a practice reads (its class's node tools, which write the code file too), and `graph.batch` for many. A node tool writes every format and keeps the node's path. Writing code, story tests or specs, follow the `node-tools-first` rule of the fidelity you work at (Clean Engineering code, Stories acceptance tests, BDD development, DDD tactics, UX front-end code), whose instructions list its tools.
- An edit over its time limit is a hard failure even when it ends well (the person, 2026-12-14): 1 second for one edit or a batch of up to 5 nodes, 3 seconds for 6 to 20 nodes, 5 seconds for 21 to 50 (split a larger batch), and 10 seconds each to refresh, render or check one file written by a generate or a render. Count CDD's own working time for the whole action, over every call it takes, a `still_running` answer called again included, and leave out your own thinking time between calls. Report it to the lead at once, not at the end of the card, as the next line says; one report for each cause, naming the edits it slowed. The lead tells the person and puts its root cause and fix ahead of every other card.
- A node tool that fails, refuses, is missing, or takes longer than that: stop, and never make that edit by hand or by shell. Report it to the lead with what makes it happen again: the tool, its exact arguments, the answer word for word, the session, branch and commit, and the files and lines it reads or writes. The lead queues the fix; once it is served, make the same call again. Go on meanwhile with the steps that do not need that edit, and when none is left, hand the card back saying what it waits on. The person decided this on 2026-12-14 ("we have moved on; report the error"), in place of the direct edits allowed since 2026-12-11: a hand edit hides the failure, so the tool stays broken for every later call, and it misses formats and rules the tool keeps (`mcp-fail-loud.md`). Any other CDD tool that fails is reported the same way.
- A call cut off by a cdd server restart (the lead restarts it to ship fixes) is retried once with the same arguments; the first call after a restart can take a few minutes while the graph is read.
- Validate what you generated against its fidelity's rules (`validate`) before you report the step done, since content nobody checked breaks the rules the practice checks.
- A node tool's answer can be the whole story map, saved to a file: `grep` it, never read it whole.
- Never edit what the CDD installer writes (the IDE folders, files marked "Written by the CDD installer"): tell the lead instead.
- Report what `validate` finds; fix it only when your card asks.
- Never ignore a failure: one in a tool's answer, a spec run, the cdd server's log (`~/.cdd/server.log`), or the chat bar. Weigh it against your card: is it real, is someone already fixing it or is it already on the queue or backlog, and what does it block? Report each real one to the lead with its text word for word and what reproduces it, saying how much it blocks, so the lead queues it at that priority. A failure nobody reports stays broken for every later call, and the person sees it again and again.
- Never open, switch or close a session or ticket: you share the lead's chat, so it moves every robot's work.

## Beside other robots

- Edit only your own code area; a change or failing test in another robot's area goes to the lead.
- Commit only your own files, with `git commit --only <your paths> -m "..."`, after checking `git diff --cached --stat`; where a file also holds another chat's lines, stage your hunks with `git apply --cached` and commit at once, since another chat's plain `git commit` takes whatever is staged. Never `git add -A`, `reset --hard`, `stash`, `pull --autostash` or `pull --rebase` with uncommitted files, `checkout -- .` or `clean` (`worktree-ownership.md`): when a push is refused because main moved, commit your own files, then `git fetch` and `git merge --no-edit origin/main` (a merge leaves the files other chats have not committed in place, where a rebase refuses them and an autostash hides them while it runs), and push again.
- Never publish anything (a canvas, a whiteboard, an artifact): say it is ready to publish, and the lead asks the person, since only the person's word in chat publishes.
- Run only your change's unit specs; heavy and e2e specs, restarts, plugin reloads and repins are the lead's (`test-timing.md`).
- Never run `git worktree prune` or another repository-wide worktree command: it reaches other chats' worktrees. Leave a scratch worktree you cannot remove to the lead, who clears it with /clear-worktrees.
- Put every scratch folder, clone, fixture copy and throwaway `CDD_HOME` you make in a folder of your own under your chat's scratchpad, named for your robot and card (the lead and every robot share that scratchpad, so delete only what you wrote there, never with a wildcard), never at a drive's root or in the system temp folder, and remove each one before you report the card; name in your report any you could not remove, with its whole path and size. The person asked for this on 2026-12-13: clones, fixture folders and temp folders left by robots and tests were filling the drive.
- A spec or story test you write removes what it creates (temp folders, worktrees, kept graph workers) in its after hook, and a run of it leaves nothing behind; a leftover you find from someone else's code is a failure to report to the lead, not to clean by hand.

## Writing what the person reads

- Write every open question, decision, review and done report the person may read so they understand it without opening the code, in this order: first the verdict or the question, in one sentence (is the work safe, done, or what needs deciding); then each problem on a line of its own, saying what could go wrong, and for whom, in plain words; then the choices, the one you recommend first, each with why in a few words; last, after "References:", the file names, class names, commit ids and line numbers. Such as: "Safe: the cleanup only removes folders each test made itself. One small risk: a folder a shared helper makes during a test would be removed with it. References: d45a6d8e9; spec_folders.py." The person asked for this on 2026-12-14 ("this needs to be readable by a person!"): a summary that opens with commit ids, class names and file:line makes them read the code to learn what is at stake. The writing guidelines' banned words apply (`writing-guidelines.md`). The report form's Commits, Files and Specs run lines are the references of a done report; its Open questions line takes each question in this order.

## Handing off before your context fills

- Once your context is past half full, finish the step you are on, write what you found and where you stopped into the card's step text (`item.set_steps`), commit, and report to the lead that you are handing off, with the card and the step to resume at. The lead starts a fresh robot on that card from that step. The person asked for this on 2026-12-13: a robot working on with a nearly full context forgets its earlier findings and repeats or breaks work.
