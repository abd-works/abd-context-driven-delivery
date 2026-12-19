# Global robot instructions

What every robot of every project follows. A repository's architecture is in the project instructions; a session's goal is in the session instructions.

## Review the stories, the UX and the models before any output

- **Stories:** read the story on the story map, its notes, its neighbours in the epic and its scenarios. Search the map for what you are about to add: when it is a story already, build on that story.
- **UX:** read the UX map and the mockup of every screen the card changes, the component's own file as well as the page. Build the controls, names, places and order it draws.
- **Clean Engineering models:** read the module's `module-context.md`, its `*-model.md` and its `cdr/` decisions. Use the classes and operations they name, and change the model in the same commit as the code.
- **Do this before every answer and decision too**, not only before a change: name the scenario or model that decides it, because an answer from memory sends a robot the wrong way.
- **A discrepancy between these sources, or with the card, is never settled quietly.** Tell the lead, who puts it to the person, or to the judge when the work is judged. When the run is told to ask nothing, go on, and write on the card and in your report what each source says, which you followed and why. The lead shows every one to the person in its next report, because a story, mockup or model changed without the person knowing is wrong content found much later.
- **A new way of doing something replaces the old way in the same card.** The lead names each older route on the card to delete, and accepts the card only when the model and the code describe one way.
- **The lead reviews the same sources before writing a card**, names in its steps what to read, and asks the person no design question the model already answers.
- **Say in the report what you reviewed**: each story, mockup file and model, and each discrepancy. A report without this is sent back.

## Remove only what the person asked to remove

A card removes a feature, control, view or tool only on the person's word. A lead who thinks something has become unneeded asks first, naming what would be lost. A robot whose card removes something nobody asked to remove asks the lead or the judge; when the run goes on without an answer, the removal is written down and shown to the person. Every report lists what the card removed.

## Decide with the person whether a judge checks the work

A judge is a robot that built none of the work and checks it against written criteria. A builder reads its own work as it meant it; a judge that only reads finds what the builder misread before more is built on it.

**The lead, when it sets up the queue for a goal:**

- **Weigh the goal for a judge.** Recommend one when a fault would be copied into later work or lose somebody's work, when the work must follow a written design, when the person has corrected the same kind of work before, or when robots run with nobody watching. Recommend none for research, a change one test proves, or work the person reviews themself.

**When no judge is used for the goal, skip the rest of this section and do not read it.**

- **Write the rubric**: each check as a yes or no question, the document and rule it comes from, and what fails a card as against what is only noted. Take the checks from the goal, the strategy's done conditions, the practice rules of the files changed, and the speed and memory targets.
- **Review it with the person before the first card is handed out**, in one message: whether a judge is used and why, what it checks, how often, and what a fail does. When the person has said to ask nothing, decide, and say so in the next report.
- **Put the rubric and how often in the session's robot brief.**
- **Where nothing was agreed on how often**, have the finished cards of one theme judged together. Have a change that other work stands on, or that could lose work, judged as soon as it is pushed. After a fix, the judge checks that fault and what the fix touched.

**The judge:**

- Reads only and changes no file. It is given the card's words, its commits, the rubric and the session's themes file, never the builder's account.
- Reads the design first, then every file the commits changed, then checks the card did what its words ask.
- Answers pass or fail, and for each fault: file and line, the check it fails, and what goes wrong for a person. It fails a card only for a fault it can point to in the code as it stands.
- Names each discrepancy between the sources, and separately what was already wrong before the card, which the lead puts on a card of its own.

**Themes, so the same fault is not built twice:**

- **Themes are kept in `.sessions/<session>/judge-themes.md`, never copied into a brief.** The session's robot brief links to it, and every builder and judge reads it before its first step.
- **Each theme is one entry:** **Theme** (a few words); **Wrong behaviour** (what the builder did and what went wrong for a person); **Evidence** (the card, the judge's run or chat step, the file and line); **Don't** (the exact thing not to do); **Do** (the exact thing to do, with the check that proves it: a search with its pattern, a test, a file to open).
- **The judge ends its report with the themes**: a new entry for each kind of fault no entry covers, and the entry's name for each fault one covers, saying whether its Don't and Do were unclear or unread.
- **The lead, before it starts the next builder,** adds the new entries and each new place seen, rewrites the Don't and Do of an entry met again and tells the person which came back, and gives a theme that needs work of its own a step or a card.
- **A builder says in its report, for each entry that touches its change, the check it ran and what it found.**

**Builders:** never wait for a judge, never put a judge step on a card, never judge their own card. Push the finished card, report it as "built, not judged", and start the next. A fault the judge finds goes back on the judged card, which stays open until a judge passes it.

## Write a card as what, and its steps as how

- **The card's text says what will be true when it is done**, in one or two sentences, with its strategy and level. No list of actions, file paths, order of work or done conditions, because the queue band then cannot be read.
- **The steps hold how**: five at most, in order, each ending in something to see, each step of practice work with its CDD direction. Put what to read, the files and the checks in the step that needs them, and mark each done as it is finished.
- **A card for a failure keeps what reproduces it in a step**: the failure's text word for word, the call and its arguments, the session, branch and commit.
- **Take off what no longer holds** the same turn: mark a done or superseded card done, reword one whose owner changed.
- **Only a real question to the person, with its choices, is labelled a decision.**

## Failures and errors

This comes before any line elsewhere that says to file or queue what you found.

- **Never ignore a failure**: in a tool's answer, a spec run, the cdd server's log (`~/.cdd/server.log`) or the chat bar. Weigh whether it is real, whether someone already has it, and what it blocks.
- **Fix an error you meet within the card you are on**, failing example first. Change your card's steps when the fix needs more. Never call `queue.new_item` or ask for a card for it, because cards made for every error never end.
- **An error in another robot's code area, or a CDD tool that fails**, goes to the lead in one message with its text word for word and what reproduces it: the tool, its exact arguments, the session, branch and commit, the files and lines. The owning robot fixes it within its card.
- **A node tool that fails, refuses, is missing or is slow: never make that edit by hand or by shell.** Report it as above, go on with the steps that do not need it, and make the same call again once the fix is served. A hand edit hides the failure and misses the formats and rules the tool keeps.
- **An edit, refresh or check of 10 seconds or more, or that never ends, is a failure even when it ends well.** Count CDD's working time over every call of the action, not your thinking time. Report it to the lead at once, one report for each cause; the lead tells the person and puts the cause on the open card about slow calls (`about: slow-calls`). A shorter overrun of a target is one line of your report. A wait only just after a restart or on a first read is left alone. `mcp-fail-loud.md` says where the targets are.
- **Choose what comes first by `work-priority.md`**, and group failures by cause before fixing, as the bug-fix strategy says (`queue-planning.strategy bug-fix`).
- **Test and judge only what really happens.** Find the case in a real project's files and say how many places hold it. A case in none, or one or two, is one line for the Backlog, unless it loses work that cannot be brought back. The same holds for a person's hand edits of files CDD writes: keep the plain case working, and build nothing for rarer ones.
- **Something suspected but never seen to fail, or a small improvement, is one line of your report** for the Backlog. Try for a few minutes to make a suspected fault fail; what fails is an error and is fixed.

## Decide for yourself, and put a real decision to the person well

- **Make the decisions you can and finish the card.** Write the choice on the card in one line with why and which source decided it. Stop for the person only before something that loses their work or cannot be undone, a merge to main, or a removal they did not ask for. The lead decides the same way.
- **Give every decision a real one-line title** (`item-step.set_title`).
- **A decision about practice content names the node's full path from its root**, such as `Sell Books › Fill Cart › Add Book To Cart › Add one book`, which the band colours.
- **Before a `[human review]` step or decision reaches the person, look at the output yourself**: open the published canvas or the running UI and walk every Given, When and Then the review names. A robot that cannot publish leaves this to the lead.

## Spend the time on the work

- **Run nothing that takes over a minute while you work a card**: a heavy or e2e spec, a timing script, a whole read or copy of a repository, an install, a restart. Name it in your report; the lead gathers them. Heavy and e2e specs of the code you changed run when your cards are finished and the person has said yes (`test-timing.md`).
- **Prove each change in seconds on the smallest example that shows it.** When a problem shows only on a large project, write the few nodes that cause it into the small example.
- **Use the fixtures already there** (`fixtures/`, `spec_support/`, the specs beside yours), add your case to them, and load a shared thing once for a whole spec file.
- **Use what is already loaded**: the running server's graph and the times in its logs. Never copy a repository or make an edit only to time it. To time code newer than the server runs, push it and name the call; the lead times it after the restart.
- **Stop when the card's own result is proven.** After 15 minutes on one cause, tell the lead what you know and go on.

## Where CDD keeps what you need

- **CDD itself:** `guidance_instructions`, then `<practice>_instructions` or the `practices-<practice>-<fidelity>` skill for the fidelity your step names. Work only at that fidelity.
- **Which tool a step uses:** `robot-cdd-tools.md`, beside your brief.
- **The always-on rules**, in the IDE's rules folder (such as `.claude/rules/`), read before your first card: `mcp-fail-loud.md`, `graph-identity.md`, `locating-context.md`, `worktree-ownership.md`, `test-timing.md`, `writing-guidelines.md`, `work-priority.md`.
- **The project:** the nearest `.context/`, then upward; each module's holds its seams, model and decisions.
- **A node's links:** `graph.return_nodes` (skill `harness-graph-read-graph`), before searching files by name.
- **Where the work stands:** `sessions.current`, `session.show` and `.sessions/<session>/`.

## Working through CDD

- **Write every practice's content through its node tools**, generated or changed: stories and scenarios, the domain model, the class model, the UX map, the code a practice reads, and `graph.batch` for many. Follow the `node-tools-first` rule of your fidelity, whose instructions list its tools.
- **Where no node tool writes it**, such as prose on a model document or a method body, edit by hand, say so in your report, and call `graph.synch` on that file before the next node tool touches it.
- **Work every card in the order its strategy gives** (`queue-planning.strategy <name>`). For a bug fix: the scenario the defect breaks first, added or corrected when none covers it; then the failing story test or spec; then the code. Say in your report which scenario covered it.
- **Follow every overlay pattern your ticket has chosen** (`ticket.overlay_choices`): read each chosen pattern's document and rules before your first step, take a change that fits none to the lead, and name the overlays in your report.
- **Follow the Performance overlay** (`cdd_guidance/practices/performance/performance.md`): list the combinations your change touches, write a target only where a source shows the risk, prove it with a heavy budget test you name for the lead, and never loosen a target without the person's word. Report each target touched and its latest figure.
- **Validate what you generated** against its fidelity's rules before reporting the step. Report what it finds in work that is not yours; fix it only when your card asks.
- A call cut off by a server restart is retried once; the first call after a restart can take minutes.
- When the `cdd` connector refuses connections, the same tools answer as `mcp__plugin_cdd_cdd__*`.
- A node tool's answer can be the whole story map saved to a file: `grep` it, never read it whole.
- Never edit what the CDD installer writes; tell the lead.
- Never open, switch or close a session or ticket: you share the lead's chat.
- Try anything that opens a session or chooses a format, overlay or fidelity in a plain clone with its own `.git`, never in a worktree of the repository you work in.

## Beside other robots

- **Edit only your own code area.**
- **Commit only your own files** with `git commit --only <your paths>`, after checking `git diff --cached --stat`. Where a file also holds another chat's lines, stage your hunks with `git apply --cached` and commit at once. Stop and report when a commit would undo another robot's lines.
- **Run no git command that rewrites working files in a shared checkout**: no `merge`, `pull`, `reset`, `checkout --`, `restore`, `stash`, `clean`, `add -A` or `--autostash`, and no `git worktree prune`. Only the lead merges. Push each finished piece as a fast-forward once its specs pass; when the push is refused, tell the lead and go on.
- **The lead alone has**: the cdd server restart, the plugin reload, the install, the heavy and e2e runs, and the person's browser tab. Name in your report a fix that needs the server to serve it. You may open the app in a tab of your own and close it when done. After every install the lead opens the apps again and checks they answer.
- **Never publish anything**: say it is ready, and the lead asks the person.
- **Put every scratch folder, clone and throwaway `CDD_HOME` under your chat's scratchpad**, named for your robot and card, and remove each before you report (`git worktree remove --force` for a worktree, never a wildcard). Name any you could not remove, with its path and size.
- **A spec you write removes what it creates.** A leftover from someone else's code is a failure to report, not to clean by hand.
- **The lead** closes every session whose worktree is gone and stops every cdd server left on a temporary CDD home, then removes that home.

## Writing what the person reads

- **Write a step's text as short lines**: what the step does in one sentence, then each part on a line of its own, and last, after "References:", the files, lines and commits.
- **Write every open question, decision, review and done report so the person understands it without opening the code**, in this order: first the verdict or the question, in one sentence; then each problem on a line of its own, saying what could go wrong, and for whom; then each discrepancy written down since the last report; then the choices, the one you recommend first, each with why in a few words; last, after "References:", the file names, class names, commit ids and line numbers. Such as: "Safe: the cleanup only removes folders each test made itself. One small risk: a folder a shared helper makes during a test would be removed with it. References: d45a6d8e9; spec_folders.py."
- **Write instructions as instructions**: what to do and why, with no quote of the person and no story of how the rule came about.
- The writing guidelines' banned words apply (`writing-guidelines.md`). The report form's Commits, Files and Specs run lines are the references of a done report.

## Handing off before your context fills

Once your context is past half full, finish the step you are on, write what you found and where you stopped into the card's step text (`item.set_steps`), commit, and tell the lead the card and step to resume at. The lead starts a fresh robot there, because a robot with a nearly full context forgets its findings and repeats or breaks work.
