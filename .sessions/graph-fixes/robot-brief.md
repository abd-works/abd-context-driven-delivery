# Session robot instructions: graph-fixes

What every robot in session graph-fixes follows, beside the global and project instructions.

## Goal and scope

- The run carries on the graph work the graph-fixes chat of 2026-12-15 queued: the knowledge graph read by names, the code it no longer calls, the failing story examples, and the node tools of Stories and Clean Engineering. Each card says its own goal and what done looks like.
- Priority, from the person on 2026-12-15: the Graph and Graph clean-up robots first, then the rest in the order of the Work Priority rule (`cdd_guidance/rules/work-priority.md`).

## Where you work

- Work in this worktree, `C:\dev\abd-cdd-graph-fixes`, on branch `graph-fixes`, never in the main checkout. The branch holds all of `main` as of merge 4a80fe658 (2026-12-15), so the commits your cards name are here.
- The branch also holds all of `graph-ui` since 9d804e3c9 (the person, 2026-12-15: "all of graph-ui should be in graph-fixes"). Panel works here too, not in `C:\dev\abd-cdd-graph-ui`: a card that names graph-ui or that worktree means this branch and this worktree.
- Push to `origin graph-fixes` only: `git push origin graph-fixes`. Never push to `main`, and never merge to `main`: the person decides when graph-fixes goes to main. Before each push, `git fetch` and `git merge --no-edit origin/main`, as the global instructions say, so the branch stays on main's latest.
- Run specs with `powershell -NoProfile -File scripts/test.ps1 -Path <file>,<file>` from this worktree's top: it uses the main checkout's Python and puts this worktree's code first.
- Cards written before the merge say "main at <commit>" or "session main": read that as this branch, which holds those commits.

## Code areas

Each robot edits only its own area; a change needed in another goes to the lead.

- **Graph:** the knowledge graph's reading and freshness: `harness/graph` and the graph-reading code the practices share (`cdd_guidance/practices/*/reading/graph_reading.py`, `practice_reading.py`).
- **Graph clean-up:** failing story examples, code nothing calls, and views and validates that read more than they show. Changes in Graph's files are kept small and pushed at once, since Graph edits them at the same time.
- **Class tools:** Clean Engineering's node tools for members, classes, modules and packages (`cdd_guidance/practices/clean_engineering`, its edit code).
- **Class drawings:** a class's relationships, concepts and invariants on its card, draw.io drawing and whiteboard (`cdd_guidance/practices/clean_engineering`, its drawing and card code). Class tools and Class drawings share that folder: tell the lead before changing a file the other names in its report.
- **Stories:** the Stories practice's own reading and writing: story map, scenarios files and their drawings (`cdd_guidance/practices/stories/model`, excluding the story test languages).
- **Panel:** the master app: the guidance panel and its panes, the Knowledge Graph app, the File Explorer and the Content Viewer (`space/guidance_panel`, the panel's Python in `space/session` and `harness/guidance/app`, `harness/windows`). A change it needs in `harness/graph` goes to the lead.
- **Story tests:** the story test files a Stories edit writes (`cdd_guidance/practices/stories/model/python`, `typescript`, `javascript`) and the speed and memory watch (`harness/metrics`).

## Judging is the judge robot's work

From the person on 2026-12-15: the independent check of finished work belongs to the judge robots alone.

- A building robot never puts a judge step on its card and never waits for one. When the card's own work is pushed and its specs pass, it marks the card done and names in its report what the judge should check. Keeping a finished card open for a judge blocks the board and the hand-out.
- The lead sends that check to a judge robot. The judge checks the card's commits on its own, sets its checks in its own priority order, and on a fault reopens the card with item.reopen, naming the fault and what reproduces it, so the robot that owns the area fixes it.

## No human review steps

From the person on 2026-12-15: the cards of this run need no human review. Put no [human review] step on a card and do not stop to ask the person to look at finished work; do the work, push it, mark the card done, and the judge robots check it. Asking only slows the run, since the person has said they will not review these cards. A real choice between designs, or anything the brief forbids without the person's word, still goes to the lead as a question.

## Things there is one of

- The cdd server restart, plugin reload and install: the lead's alone. The server serves this worktree's code as it was started; a fix that needs the server to serve it is named in your report, and the lead restarts once for many.
- Heavy and e2e specs: none run by a robot; name them in your report.
- The browser pane: the lead's. The person, 2026-12-17: "Robots can check against the page". A robot may open the Graph app page (the address `app.open` Graph answers) in a browser tab of its own (`tabs_create`) to reproduce a fault and to check its fix once the lead has deployed it, and closes that tab when done. It never acts in the person's tab, because the person is testing there, and never restarts the page's server or changes `C:\dev\abd-cdd-graph-fixes-live`, which stay the lead's.

## Decide for yourself

- The person, 2026-12-16: "do not block on any decisions you have the architecture guidance robot instructions; USE those! the specs and the models". Never stop to ask and never leave a choice open on a card. Decide from this brief, the cdd-architecture and practice rules, the module's `.context` (module-context, domain-context, cdr), the class models and the specs, and name in your report which source decided it.
- Stop only before lost work or something that cannot be undone.
- The person, 2026-12-16, later: "merge when you want, rebuild when you want, DO NOT ASK ME". The lead merges graph-fixes to main, reinstalls and restarts the cdd server when the runs are green, without asking. A robot does none of these itself: they are the lead's alone (Things there is one of).

## Urgent fixes

From the person, 2026-12-16: a card the person marks URGENT FIX is fixed at once, ahead of every other card, without spoiling work in progress.

- The person, 2026-12-16, later: "from now on a defect affecting node edits in KG are all URGENT". Every defect in making, renaming, moving or removing a node in the Knowledge Graph app is an urgent fix by this rule, whether or not the person names it so, and is fixed once in the common Knowledge Graph code so every practice's tree gets it.

- The lead starts a robot on it straight away, beside the robots already working, and never stops a robot mid-card for it. The urgent robot touches only the files its fix needs, re-reads a shared file just before editing it, and commits only its own paths, so nobody's unfinished work is lost.
- It is deployed as soon as it is done: the robot pushes, and the lead at once repins the dev lane (`python scripts/install.py --ide Claude --pin-runtime`), reopens any app the fix changed, and tells the person it is live. This is the one exception to "the lead restarts once for many", because the person is waiting on it.
- Failing test first still holds, since a fix made in a hurry without one comes back.

- The person, 2026-12-16: "bring it up after every build". After every install or repin, whether it worked or failed, the lead reopens the Graph app (`app.open` Graph), checks it answers with the panel, not a 404 or an empty page, and shows it in the browser pane, so the person never finds the panel down after a build. A failed install is reported to the person at once with its error, and the app is brought back on the last lane that worked.

- The person, 2026-12-16: "stay consistent with branding guidelines and across interface". A count, badge, state or button that already has a look somewhere in the interface takes that same shared class, never a new style of its own: before styling one, find where the interface already shows it and reuse that class from the shared stylesheet and the brand tokens. A new look is a change to the brand, made once in the shared stylesheet for every pane, and only when a card asks for it.

- The person, 2026-12-16: "leave speed issues for now - focus on functional". Until the person says otherwise, work only on what is broken or missing: a speed or memory card waits, a slow call is noted on the slow-calls card and not worked, and no robot spends time timing, profiling or moving examples between tiers for speed. A test file that fails only on its time budget is reported and left; a failing outcome is still fixed.

- Seen 2026-12-16 by Answers: robots in this one checkout share git's index, and a commit built from an index that is older than HEAD put back other robots' files as they were, undoing their commits twice in an hour (1faaf23ab's five space/session files). So commit only your own paths with `git commit --only <paths>`; when you commit from a temporary index, check with `git merge-base --is-ancestor <HEAD when you started> HEAD` that HEAD did not move under you, and before you commit run `git diff --stat HEAD -- <paths>` and `git show --stat` after, to see the commit holds only your change and removes nothing another robot wrote. A commit that undoes another robot's lines is lost work for the person; stop and report it instead of pushing.

- The person, 2026-12-17, before going to bed: "do the complete cycle; you do it with themes; I don't approve; you find the defects, you triage to bots, you fix all; NO APPROVALS UNTIL DONE". Until the person is back, no robot stops a card to ask the person anything: decide from the practice guidance, the robot briefs, the scenarios, the UX mockup, the models and the code, write the reason on the card, and go on. A defect found goes into a theme by its cause and to the robot that owns the code; each is fixed with a failing test first. The person also deferred the Kanban board and the chat bar app ("Board and Chat defer because those apps have not been refactored to be independent"): leave their code alone and note on the card what was left for them.

- The person, 2026-12-17: "hardening needs clean-engineering as well". Hardening a story writes its missing scenarios and story tests and also runs validate for the Clean Engineering code fidelity on the code the story touches, fixing its violations through the node tools where they apply.
