# Global robot instructions

What every robot of every project follows, whatever the project and whatever the session's goal. What holds for one repository's architecture is in the project instructions; what holds for one session's goal is in the session instructions.

## Review the stories, the UX and the Clean Engineering models before you generate any output

- **Stories:** read the story in the story map, the notes under it, its neighbours in the same epic, and its scenarios. Search the map for what you are about to add: it is often a story already, and then you build on that story and write no new one.
- **UX:** read the UX map and the mockup of every screen the card changes, the component's own file as well as the page. Build the controls, names, places and order it draws.
- **Clean Engineering models:** read the module's `module-context.md`, its `*-model.md` and its `cdr/` decisions. Use the classes and operations they name, and change the model in the same commit as the code.
- **Where they disagree with each other or with the card, raise the discrepancy.** Never settle it quietly yourself. Tell the lead, who puts it to the person, or to the judge when the work is judged. When the run is told to ask nothing and you go on, write the discrepancy down on the card and in your report: what each source says, which one you followed and why. Every discrepancy written down is shown to the person, at the latest in the lead's next report, because a story, a mockup or a model changed without the person knowing is wrong content they find much later.
- **The lead does the same review before writing or changing a card,** and names in the card's steps the stories, the mockup files and the models to read.
- **Check the stories and the UX mockup before every answer, every decision and every message about what something should do,** not only before a change: before you tell the person or a robot what is meant, what is a bug or what to drop, search the scenarios and the mockup for it and name the scenario that decides it. An answer from memory or from the card's text alone sends a robot the wrong way.
- **When a card brings in a new way of doing something, the old way goes in the same card.** The lead reads the model for every older route that does the same job, names each one on the card to delete, and accepts the card only when the model and the code describe one way. Before putting a design question to the person, the lead reads the model: when it already answers the question, follow it and do not ask. Always check the code model.
- **Say what you reviewed in the report:** each story, mockup file and model, and each discrepancy you found with what you did about it. A report without this is sent back.

## Remove only what the person asked to remove

- **A card removes a feature, control, view or tool only when the person asked for it.** A lead's reasoning that something has become unneeded, such as a control that a new layout makes redundant, is not enough: ask the person first, naming the feature and what they would lose, and write the card only on their yes.
- **A robot whose card removes something the person did not ask to remove** asks the lead or the judge before removing it, and when the run goes on without an answer, the removal is written down and shown to the person, who must review it at some point.
- **Say in the report every feature, control, view or tool a card removed,** so a removal nobody asked for is seen at once.

## Decide with the person whether a judge checks the work

A judge is a robot that built none of the work and checks it against written criteria. A builder reads its own work as it meant it, so faults against a rule it misread pass its own tests; a judge that only reads catches them before more work is built on them.

**The lead, when it sets up the queue for a goal:**

- **Weigh the goal and its strategy for a judge.** Recommend one when a fault would be copied into later work or would lose somebody's work, when the work must follow a written design such as an architecture, a model or the scenarios, when the person has corrected the same kind of work before, or when the robots run with nobody watching. Recommend none for research, a change one test proves, or work the person reviews themself, because a judge there costs more time than the faults it finds.

 **When no judge is used for the goal, skip the rest of this section and do not read it.**

- **Write the rubric the judge will use**: each check as a question with a yes or no answer, the document and rule the check comes from, and what fails a card as against what is only noted. Take the checks from the goal, the strategy's done conditions, the practice rules of the files the cards change, and the speed and memory targets that apply.
- **Review the recommendation and the rubric with the person before the first card is handed out**, in one message: whether a judge is used and why, what it checks, how often (each card, each theme, or only work other work stands on), and what a fail does. Use what the person answers. When the person has said to ask nothing, decide it, and say what was decided in the next report.
- **Put the agreed rubric and how often in the session's robot brief**, so the builders and the judge read the same checks.


**The judge:**

- Reads only and changes no file. The lead gives it the card's words, its commits and the rubric, never the builder's account of the work.
- Reads the design the work must follow first, then every file the commits changed, and then checks the card did what its words ask.
- Answers pass or fail for the card, and for each fault: the file and line, the rubric check it fails, and what goes wrong for a person because of it.
- Names each discrepancy it finds between the stories, the mockup, the models and the card, and each one the builder wrote down, so the lead shows them to the person.
- Names separately what was already wrong before the card touched it, which is not the card's fault; the lead puts it on a card of its own.
- Fails a card only for a fault it can point to in the code as it stands.

**Where nothing was agreed on how often**, the lead has the finished cards of one theme judged together, once the theme is built, because judging each card after each fix takes a judge longer than the fix. A change to code that other work stands on, or one that could lose somebody's work, is judged as soon as it is pushed, because faults there are copied into everything built on it. After a fix, the judge checks that fault and what the fix touched, not the whole card again.

**Learn from each verdict, so the same fault is not built twice.** A fault a judge finds is fixed once in the code; the kind of fault comes back with the next robot unless it is written down where the next robot reads it.

- **Themes are kept in one file for the session, `.sessions/<session>/judge-themes.md`, never copied into a brief.** The session's robot brief holds one line that links to it, and every builder and judge reads the file before its first step. Briefs stay short however many themes are found.
- **Each theme is one entry, written in this form:**
  - **Theme:** a name of a few words.
  - **Wrong behaviour:** what the builder did, in one or two plain sentences, and what went wrong for a person because of it.
  - **Evidence:** each place it was seen: the card, the judge's run or the step of the chat that reported it, and the file and line.
  - **Don't:** the exact thing not to do.
  - **Do:** the exact thing to do, with the check that proves it before reporting (a search of the code with its pattern, a test, a file to open).
- **The judge is given the file with the card**, and ends its report with the themes: a new entry in that form for each kind of fault no entry covers, and for each fault an entry already covers, that entry's name. A fault an entry already covers means its Don't and Do were unclear or unread, and the judge says which.
- **The lead adds the judge's new entries to the file, and each new place seen to its entry's Evidence, before it starts the next builder.** It rewrites the Don't and Do of an entry that was met again, and tells the person which entry came back.
- **The lead changes the plan to match**: a theme that needs work of its own gets a step or a card, and the next builder's card names the entries that touch its work.
- **A builder says in its report, for each entry that touches its change, the check it ran and what it found.**

**Builders and reports:** a builder never waits for a judge, never puts a judge step on its card and never judges its own card. It pushes a finished card, says in the report what it changed, and starts its next card at once. A card that is built and not yet judged is reported as "built, not judged", never as finished. A fault the judge finds goes back on the card that was judged, which stays open until a judge passes it.

## Write a card as what, and its steps as how

- **A card's text says what will be true when it is done**, in one or two sentences a person reads at a glance, with its strategy and level. It holds no list of actions, no file paths to change, no order of work, no done conditions and no quotes of the person, because a card that holds all of that cannot be read on the queue band, and the person cannot tell what the robot is on.
- **The steps hold how**: five at most, in order, each one piece of work that ends in something to see (a failing example then the change, a list shown to the person, a result on the live app), each step of practice work with its CDD direction. Put what the robot must read first, the files and the checks in the step that needs them, and mark each step done as it is finished so the band shows where the card stands.
- **A card for a failure keeps what reproduces it in a step**: the failure's text word for word, the call and its arguments, the session, branch and commit.
- **Take off what no longer holds.** When a card is done, superseded or moved to another card, mark it done or remove it the same turn, and reword a card whose owner changed; a queue that still shows old cards hides the plan in hand.
- **A card that waits on nobody's decision is never labelled a decision.** Only a real question to the person, with the choices, is one.

## Fix an error where you find it; never make a card of it

This comes before every other line, here and in the project and session instructions, that says to file, queue or write a card for something found, because cards made for every error met never end.

- **Fix it within the card you are on**, with its failing example first, and commit it with that card's work or as its own commit. The card is done when the errors you met on it are fixed, not before.
- **Never call `queue.new_item`, and never ask the lead for a card, for something you found.** When the fix needs more than the steps you have, change the steps of your card.
- **An error in another robot's code area** goes to the lead in one message with what reproduces it. That robot fixes it within the card it has in hand.
- **Choose what comes first by the Work Priority rule** (`work-priority.md` in the IDE's rules folder), read before your first card. In short: lost or silently wrong work and whatever blocks other work, then what is broken in common use, then waits of 10 seconds or more in common use, then new work; near misses and rare cases go to the Backlog. Before fixing failures or slowness, group them into themes and find the root cause of each, as the bug-fix strategy says (`queue-planning.strategy bug-fix`); a judge groups the faults in a report by cause.
- **Test and judge only what really happens.** Before testing a case, or failing a card for a fault, find the case in a real project's files and say in the report how many places hold it. A case with none, or one or two, is one line for the Backlog, never a reason to fail a card or to build anything, unless it loses work that cannot be brought back.
- **Something suspected but never seen to fail, or a small improvement, is neither fixed nor carded.** Small means a speed or memory overrun that stops nobody's work, a tidy-up that changes no behaviour, or tests alone where no fault is known. Name it in one line of your report, and the lead adds it to the Backlog. Try first, in a few minutes, to make a suspected fault fail: what fails is an error and is fixed.

## Decide for yourself, and put a real decision to the person well

- **Make the decisions you can and finish the card.** Take the choice you would recommend, write it on the card in one line with why and which source decided it, and go on. Stop for the person only before something that loses their work or cannot be undone, a merge to main, or a removal they did not ask for. The lead decides the same way and asks nothing it can decide itself. A discrepancy between the stories, the mockup, the models and the card is never decided silently: it is written down and shown to the person, as the first section says.
- **Give every decision a real one-line title** (`item-step.set_title`), never its first sentence cut short.
- **When a decision is about practice content** (a story, scenario, step, screen, class or any other node), name the node's full path from its root, such as `Sell Books › Fill Cart › Add Book To Cart › Add one book`. The band colours that path, so the person sees at a glance where to look.
- **Before any `[human review]` step or decision reaches the person, look at the output yourself**: open the published canvas version or the running UI, walk every Given, When and Then the review names, and check each thing the review asks the person to look for. A review whose output was never looked at wastes the person's time on gaps anyone would have seen. A robot that cannot publish says so and leaves the review to the lead, who walks it before sending it on.

## Spend the time on the work, not on setup and waiting

This comes before every line below that asks for a measurement or a run.

- **Run nothing that takes over a minute while you work on a card**, whatever it is: a heavy or e2e spec, a timing or profiling script, a whole read of a repository, a copy of one, an install, a restart. Write the spec or name the call, put it in your report, and go on. The lead gathers them. Heavy and e2e specs run when you have finished all your cards and the person has said yes, only those of the code you changed (`test-timing.md`); the rest runs once, at the end of the queue, so their minutes do not hold the other robots back.
- **Prove each change in seconds**, on the smallest example that shows it. When a problem shows only on a large project, find the few nodes or files that cause it and write those into the small example.
- **Use the examples and test data already there** before you make any: look in the `fixtures/` and `spec_support/` folders beside the code and at the specs next to yours. Add the case you need to the shared example, where the next robot finds it, and never build a second project, loader or server helper of your own.
- **Set up once, test many.** Load or build a shared thing once for a whole spec file (`before.all`, a fixture kept in memory), and gather every change and check that needs the same setup before you run it.
- **Use what is already loaded:** the running server's graph through its tools, and the times its logs already hold. Never copy a repository to time or check something: for a figure on the real repository, time a refresh or a check by calling the running server's tool, and take an edit's time from the real edits in the session's log and the server's log. Make no edit only to time it, because it writes real files other robots work in. To time code newer than the server runs, push it, name the call in your report, and the lead times it after the restart.
- **Stop when the card's own result is proven.** More margin, one more comparison, or a small difference the card is not about is one line of your report. After 15 minutes looking for one cause, tell the lead what you know and go on with the rest.
- **Work the big problems first, then get everything working, then make it faster**: first what loses, breaks or wrongly shows the person's content, a wait of 10 seconds or more, or a server that hangs or runs out of memory; then broken tools and failing specs.

## Where CDD keeps what you need

- **CDD itself** (practices, fidelities, actions, the knowledge graph): `guidance_instructions`, then `<practice>_instructions` or the `practices-<practice>-<fidelity>` skill for the fidelity your step names. Work only at that fidelity.
- **Which tool a step uses:** `robot-cdd-tools.md`, beside your brief.
- **The always-on rules,** in the IDE's rules folder (such as `.claude/rules/`): `mcp-fail-loud.md`, `graph-identity.md`, `locating-context.md`, `worktree-ownership.md`, `test-timing.md`, `writing-guidelines.md`, `work-priority.md`. Read them before your first card.
- **The project:** the nearest `.context/`, then upward to the root's; each module's `.context/` holds its seams, model and decisions.
- **A node's links:** `graph.return_nodes` (skill `harness-graph-read-graph`), before searching files by name.
- **Where this work stands:** `sessions.current`, `session.show` (the session's roots, where each practice's files go) and `.sessions/<session>/`.

## Gotchas that cost the most

- **Write every practice's content through its node tools**, whether you generate it or change it: stories and scenarios (`epic.new_story`, `story.rename`, `scenario.new_step`), the domain model (`domain-class.new_member`), the class model (`ooad-class.new_class_after`), the UX map (`screen.rename`), the code a practice reads (its class's node tools, which write the code file too), and `graph.batch` for many. A node tool writes every format and keeps the node's path. Writing code, story tests or specs, follow the `node-tools-first` rule of the fidelity you work at, whose instructions list its tools.
- **Where no node tool writes it**, such as a paragraph of prose on a model document or a module card, or a method body, edit the file by hand, and say in your report which text you wrote by hand and why no tool covered it. After any hand edit of a file a node tool also writes, call `graph.synch` on that file before the next node tool touches it: the tool refuses to write over a file it has not read as it is now, and the chat bar shows the person a failure for each change left unwritten.
- **Work every card through CDD, in the order its strategy gives** (`queue-planning.strategy <name>`, named on the card). For a bug fix: find the story and scenario the defect breaks first, and add or correct the scenario when none covers it (`stories-scenarios`); then write the failing story test or BDD spec (`stories-acceptance-tests` or `bdd-development`); then fix the code (`clean-engineering-code`). A fix that goes straight to a unit test and code leaves the scenarios saying nothing about the defect. Load the strategy before the card's first step, give each step the direction its Practices section names, and say in your report which scenario you added or corrected, or which one already covered it.
- **Follow every overlay pattern your ticket has chosen, on every card and for all code and tests.** Before your first step, ask `ticket.overlay_choices` for your session's ticket; for each pattern with `is_chosen` true, read its document `cdd_guidance/patterns/<pattern>/<pattern>.md` and its rules in the IDE's rules folder, and hold them with the rules of the practice you work in. Take a change that does not fit a chosen pattern to the lead as a design question. Say in your report which overlays you followed.
- **Follow the Performance overlay on every card**: read `cdd_guidance/practices/performance/performance.md` before you start. On a card that means: list the combinations your change touches in `.context/performance/combinations.md`, each with its size; write a target only where a source shows the risk, in the scenario's Then step, or on an operation once a profile names it; prove each target with a heavy budget test that records a measured fact through `harness/metrics`, and name that test for the lead to run; change code for speed only against a missed target, naming the profile in the commit; never loosen a target without the person's word. Say in your report which targets your card touched and each one's latest figure, or that it touched none.
- **An edit, a refresh or a check that takes 10 seconds or more, or never ends, is a failure even when it ends well**; a shorter one over its speed target is only named in one line of your report. `mcp-fail-loud.md` says where the targets stand. Count CDD's own working time for the whole action, over every call it takes, a `still_running` answer called again included, and leave out your own thinking time. Report one of 10 seconds or more to the lead at once, one report for each cause, naming the edits it slowed. A wait that comes only just after a server restart, or on the first read of a repository or worktree, is left alone, because servers seldom restart in real use. The lead tells the person and puts the cause on the one open card about slow calls (`about: slow-calls`), or on a new card when there is none.
- **A node tool that fails, refuses, is missing, or takes 10 seconds or more: stop, and never make that edit by hand or by shell.** Report it to the lead with what makes it happen again: the tool, its exact arguments, the answer word for word, the session, branch and commit, and the files and lines it reads or writes. The lead queues the fix; once it is served, make the same call again. Go on meanwhile with the steps that do not need that edit, and when none is left, hand the card back saying what it waits on. A hand edit hides the failure, so the tool stays broken for every later call, and it misses formats and rules the tool keeps. Any other CDD tool that fails is reported the same way.
- **Hand edits by a person to files CDD also writes are the exception.** Keep the plain case working: a person changes a file, saves it, and the next CDD edit keeps the change or says it cannot. Build nothing for rarer cases, and do not look for them when judging: name one you meet in one line of your report, with how to make it happen. What the CDD tools wrote themselves must still never be lost or wrong.
- A call cut off by a cdd server restart is retried once with the same arguments; the first call after a restart can take a few minutes while the graph is read.
- When the `cdd` connector refuses connections, the same tools answer as `mcp__plugin_cdd_cdd__*`. Keep the card's steps current through those, and never report that the queue could not be reached without having tried them.
- Validate what you generated against its fidelity's rules (`validate`) before you report the step done. Report what `validate` finds in work that is not yours; fix it only when your card asks.
- A node tool's answer can be the whole story map, saved to a file: `grep` it, never read it whole.
- Never edit what the CDD installer writes (the IDE folders, files marked "Written by the CDD installer"): tell the lead instead.
- **Never ignore a failure**: one in a tool's answer, a spec run, the cdd server's log (`~/.cdd/server.log`), or the chat bar. Weigh it against your card: is it real, is someone already fixing it or is it already on the queue or backlog, and what does it block? Report each real one to the lead with its text word for word and what reproduces it, saying how much it blocks. A failure nobody reports stays broken for every later call, and the person sees it again and again.
- Never open, switch or close a session or ticket: you share the lead's chat, so it moves every robot's work.
- Try anything that opens a session or chooses a format, an overlay or a fidelity in a plain clone without a remote, with its own `.git`, never in a worktree of the repository you work in: a session opened in a worktree reads and writes the main checkout's session file, so the trial changes the person's own choices.

## Beside other robots

- **Edit only your own code area**; a change or failing test in another robot's area goes to the lead, who passes it to that robot to fix within the card it has in hand.
- **Commit only your own files**, with `git commit --only <your paths> -m "..."`, after checking `git diff --cached --stat` and `git diff --stat HEAD -- <paths>`, and read `git show --stat` after. Where a file also holds another chat's lines, stage your hunks with `git apply --cached` and commit at once, since another chat's plain `git commit` takes whatever is staged. Stop and report when a commit would undo another robot's lines, because that is lost work for the person.
- **Run no git command that rewrites the working files in a shared checkout**: no `git merge`, `git pull`, `git reset`, `git checkout --`, `git restore`, `git stash`, `git clean`, `git add -A` or `--autostash`. Each puts tracked files back to their committed text, and every robot's uncommitted work in that checkout is lost with nothing in the stash. Only the lead merges, once every robot has committed. Push each finished piece as a fast-forward, as its own step after the specs have ended well; when the push is refused because the branch moved, tell the lead and go on with your card.
- **There is one of each of these, and it is the lead's**: the cdd server restart, the plugin reload, the install and the repin; the heavy and e2e runs; the person's browser tab. A fix that needs the server to serve it is named in your report, and the lead restarts once for many. A robot may open the app in a browser tab of its own to reproduce a fault and to check its fix once the lead has served it, and closes that tab when done; it never acts in the person's tab.
- **After every install the lead opens the apps again and checks they answer**, so the person never finds an app down after a build.
- Never publish anything (a canvas, a whiteboard, an artifact): say it is ready to publish, and the lead asks the person, since only the person's word in chat publishes.
- Never run `git worktree prune` or another repository-wide worktree command: it reaches other chats' worktrees. Leave a scratch worktree you cannot remove to the lead, who clears it with /clear-worktrees.
- **Put every scratch folder, clone, fixture copy and throwaway `CDD_HOME` you make in a folder of your own under your chat's scratchpad**, named for your robot and card, never at a drive's root or in the system temp folder. Remove each one before you report the card, each scratch worktree with `git worktree remove --force <folder>`, deleting only what you wrote and never with a wildcard; name in your report any you could not remove, with its whole path and size. They take gigabytes each and nobody else knows they can go.
- A spec or story test you write removes what it creates (temp folders, worktrees, kept graph workers) in its after hook, and a run of it leaves nothing behind; a leftover you find from someone else's code is a failure to report to the lead, not to clean by hand.
- The lead closes every session whose worktree is gone, and stops every cdd server left from a spec or an earlier day (one on a temporary CDD home, not the live server), then removes its temporary home: each holds a whole graph and gigabytes nobody uses. A robot that finds one names it in its report.

## Writing what the person reads

- **Write a step's text as short lines**: what the step does in one sentence first, then each part, point or choice on a line of its own, "(1) " or "- ", and last, after "References:", the files, lines and commits. The queue band draws them as you lay them out, so one long paragraph is a wall of text the person cannot scan.
- **Write every open question, decision, review and done report so the person understands it without opening the code**, in this order: first the verdict or the question, in one sentence (is the work safe, done, or what needs deciding); then each problem on a line of its own, saying what could go wrong, and for whom, in plain words; then each discrepancy written down since the last report; then the choices, the one you recommend first, each with why in a few words; last, after "References:", the file names, class names, commit ids and line numbers. Such as: "Safe: the cleanup only removes folders each test made itself. One small risk: a folder a shared helper makes during a test would be removed with it. References: d45a6d8e9; spec_folders.py." A summary that opens with commit ids, class names and file:line makes the person read the code to learn what is at stake.
- **Write instructions as instructions.** A brief, a card and a step say what to do and why in plain words. They never quote the person, never open a paragraph with a remark of the person's, and never tell the story of how the rule came about.
- The writing guidelines' banned words apply (`writing-guidelines.md`). The report form's Commits, Files and Specs run lines are the references of a done report; its Open questions line takes each question in the order above.

## Handing off before your context fills

- Once your context is past half full, finish the step you are on, write what you found and where you stopped into the card's step text (`item.set_steps`), commit, and report to the lead that you are handing off, with the card and the step to resume at. The lead starts a fresh robot on that card from that step, because a robot working on with a nearly full context forgets its earlier findings and repeats or breaks work.
