# Session robot instructions: graph-fixes

What every robot in session graph-fixes follows, beside the global and project instructions.

## Goal and scope

From the person on 2026-12-18: this run is the refactor of the Knowledge Graph, the File Explorer, the Content Viewer and the Story UI onto the CDD architecture, and nothing else. Every other robot is off the queue, the hardening robots included, because the refactor fixes or replaces the code their cards were about.

- Done is: each of those apps holds only its page and where its panes sit; each practice has its `web/` package with a presentation for every app; loading, reading again, expanding, collapsing and edits belong to the base components alone.
- A defect met on the way is fixed only when it blocks the refactor. Any other is named in the report and left, since the code it is in is being replaced.
- A card works one slice the person can check on screen when it is done.

## Where you work
- Work in this worktree, `C:\dev\abd-cdd-graph-fixes`, on branch `graph-fixes`, never in the main checkout. The branch holds all of `main` as of merge 4a80fe658 (2026-12-15), so the commits your cards name are here.
- Push to `origin graph-fixes` only: `git push origin graph-fixes`. Before each push, `git fetch` and `git merge --no-edit origin/main`, as the global instructions say, so the branch stays on main's latest.
- Run specs with `powershell -NoProfile -File scripts/test.ps1 -Path <file>,<file>` from this worktree's top: it uses the main checkout's Python and puts this worktree's code first.
- Cards written before the merge say "main at <commit>" or "session main": read that as this branch, which holds those commits.

## Code areas

- **Refactor:** the apps and what they draw with: `space/guidance_panel/app` (the Knowledge Graph, the File Explorer, the Content Viewer), the Story UI in `cdd_guidance/practices/stories/client`, each practice's new `web/` package, the new `panel/apps/`, and the templates the base components are generated from (`harness/installation/templates/typescript/`).
- **Judge:** reads only. It changes no file.

## The CDD architecture, on every card

From the person on 2026-12-18: the architecture reaches a robot through this brief, on every card of the queue, and a judge checks every card against it. It is not left to an overlay.

**Before the first step of every card**, open `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` and read its Overview and its Shared rules. Nothing in `cdd_guidance/patterns/cdd_architecture/_do_not_use/` is followed. Where the project instructions' section "The architecture is mandatory" says otherwise, such as apps in a practice's `client/` folder, this section wins.

The chain, top to bottom:

`model/schema.yaml` --> Python domain class --> MCP tool --> generated TypeScript --> base components --> practice presentation --> app

| Layer | Example for a story | Holds |
|---|---|---|
| 1. YAML node schema | `cdd_guidance/practices/stories/model/schema.yaml` | What the practice's part of the graph may hold, and the rules on each node type. By hand. |
| 2. Python domain class | the story's node class in `model/story_map.py` | Every rule, decision and piece of state. By hand. |
| 3. MCP tool | `story.rename` | The only way in. Published by the installer. |
| 4. Generated TypeScript | `story.ts`, `story-views.tsx` | No decisions. Never edited. |
| 5. Base components | `node-view.tsx`, `stories-node-view.tsx` | Everything a node does on screen: loading, reading again, expanding, collapsing, an edit drawn at once, its saving state. The same for every app. Sub-typed once by hand, in the practice's `web/`, when a practice needs logic the generator cannot produce. |
| 6. Practice presentation | `cdd_guidance/practices/stories/web/<app>/` | Only how that app draws the practice's nodes. No logic. Present even when empty. |
| 7. App | `panel/apps/<app>/` | Only the page and where its panes sit. |

What a card may never do:

- Load, read again, expand, collapse or keep the state of a node in an app or a presentation. That is layer 5.
- Put a rule or a decision in TypeScript. That is layer 2.
- Write the same logic in two presentations. Sub-type the base once.
- Import a generated file into an app. An app imports the practice's presentation.
- Edit a generated file, or call a tool by its name or a route by hand.
- Join nodes by name or by text. Join by file and path.

A card whose work does not fit the chain stops and goes to the lead as a design question, with the layer it would break and why.

**Every report names, for each file changed, its layer (1 to 7).** A file that fits no layer is named as that, which is the judge's first check.

## What the refactor changes, and what it only moves

Decided 2026-12-18.

- The generated code and the base components are not rewritten. They move to their new folders and keep working as they do.
- Only the apps are refactored: each drops its own node code and draws every node through a sub-type of that node's generated view, kept in the practice's `web/<app>/` folder.
- **Read each app's node code before deleting it, and decide where each piece goes**:
  1. **Logic every node needs, common to the apps:** it goes in the base. Where the generator can produce it, add it to the template the base is generated from, so every practice gets it.
  2. **Logic the generator cannot produce:** it goes in one hand-written sub-type of the generated base, in the practice's `web/` folder, and every presentation of that practice builds on that sub-type.
  3. **How one app draws a node:** it goes in that app's presentation, `web/<app>/`, a sub-type holding drawing and layout only.
  Nothing of a node is left in an app, and nothing is written in two places. A failing example comes first for anything added to the base or a sub-type. This wins over a card's words that say to leave a gap in the app.
- The report lists each piece, which of the three it was, where it went, the app it came from, and its example.

## A judge checks every card

From the person on 2026-12-18: every item in the queue is judged, each one, not a theme or an increment at a time. This replaces "judged together, once the theme is built" in the global instructions, for this session.

- A building robot never puts a judge step on its card and never waits for one. It pushes the card, marks it done, reports, and starts its next card.
- The lead starts one judge for each finished card, a robot that built none of it, and gives it the card's words and its commits, never the builder's own account of them.
- The judge reads `cdd_architecture.md` first, then every file the commits changed, and answers for each file: which layer it is in, and whether what it now holds belongs in that layer. It then checks the card did what its words ask.
- The judge's answer is pass or fail, with each fault as the file, the line, the rule's name from Shared rules, and what goes wrong for a person because of it.
- On a fail the judge reopens the card with item.reopen, naming each fault, and the card stays open until a judge passes it. A card that is done but not yet judged is reported as "built, not judged", never as finished.
- Work that was against the architecture before the card touched it is not the card's fault: the judge names it separately, and the lead puts it on the refactor card.

## Speed and memory are held on every card

Decided 2026-12-18. The refactor keeps every speed and memory target and every measured fact; none is removed, raised or skipped to make a card pass.

- Read `cdd_guidance/practices/performance/performance.md` before the first card, as the global instructions say, and hold its rules with the architecture's.
- A card that moves loading or reading into the base components says in its report how many calls and how many file reads opening the page makes, before and after. More than before is a fault, not a detail.
- Never read a file, a branch or a count the person has not opened. One whole read for each practice gives the tree; a file is read when its lowest sub-epic, module or aggregate is opened.
- Never read the tree again after an edit or a filter. Draw the edit at once and take the node from the graph's answer; a filter narrows what is already drawn.
- Keep no second copy of the graph, a tree or a file's text in a page or a presentation.
- A call of 10 seconds or more is a failure and goes on the slow-calls card with its tool, arguments and time.
- The judge fails a card that adds a read, a second copy or a re-read of the tree, or that removes a target or a measured fact.

## Overnight, 2026-12-18: no questions, and the apps work at the end of every card

Decided 2026-12-18, for the night.

- Install, restart the cdd server and reopen the apps whenever a card needs it, and say so in the report. This replaces "do not restart the cdd server" on any card.
- Ask the person nothing. Decide from the architecture document, this brief, the scenarios and the code, write the reason on the card, and go on.
- At the end of every card the Graph app opens and shows its tree, and the Story UI opens. A card that leaves an app not opening is not done.
- After the refactor's six cards, every scenario of the increment is walked by hand in Playwright, one epic at a time, with a screenshot and a verdict at every Then, then its story tests and code are made true to what the walk showed.

## No human review steps

From the person on 2026-12-15: the cards of this run need no human review. Put no [human review] step on a card and do not stop to ask the person to look at finished work; do the work, push it, mark the card done, and the judge robots check it. Asking only slows the run, since the person has said they will not review these cards. A real choice between designs, or anything the brief forbids without the person's word, still goes to the lead as a question.

## Things there is one of

- The cdd server restart, plugin reload and install: the lead's alone. The server serves this worktree's code as it was started; a fix that needs the server to serve it is named in your report, and the lead restarts once for many.
- Heavy and e2e specs: none run by a robot; name them in your report.
- The browser pane: the lead's. A robot may open the Graph app page (the address `app.open` Graph answers) in a browser tab of its own (`tabs_create`) to reproduce a fault and to check its fix once the lead has deployed it, and closes that tab when done. It never acts in the person's tab, because the person is testing there, and never restarts the page's server or changes `C:\dev\abd-cdd-graph-fixes-live`, which stay the lead's.

## Decide for yourself

- Never stop to ask and never leave a choice open on a card. Decide from this brief, the cdd-architecture and practice rules, the module's `.context` (module-context, domain-context, cdr), the class models and the specs, and name in your report which source decided it.
- Stop only before lost work or something that cannot be undone.
- The lead merges graph-fixes to main, reinstalls and restarts the cdd server when the runs are green, without asking. A robot does none of these itself: they are the lead's alone (Things there is one of).

## Sharing the checkout

Robots in this one checkout share git's index. Commit only your own paths with `git commit --only <paths>`, run `git diff --stat HEAD -- <paths>` before and `git show --stat` after, and stop and report when a commit would undo another robot's lines, because that is lost work for the person.

After every install the lead reopens the Graph app (`app.open` Graph) and checks it answers, so the person never finds the panel down after a build.

### Judge rubric: how nodes are loaded, edited and written

The person, 2026-12-18: "part of the edit / move/ read approach that is crtitical we are religous about please add to judge rubruc". Every builder follows these, and a judge answers each as yes or no for every card that touches how a node is read, shown, edited or written. A no fails the card.

1. **The tree is loaded once, from the saved JSON, and holds only nodes and their children.** A practice's tree is one file or one folder structure (the story map, the bounded context map, the UX information architecture, the code's folders and files). Does the change show the tree from the saved JSON without reading any leaf file, and read the tree's source again only when it is newer than the JSON?
2. **A leaf is loaded only when its parent is opened.** Leaves are kept in files of their own or grouped by their parent (a story's scenarios, a class's members). Does opening the parent load that leaf's saved JSON and nothing else, and when that JSON is out of date, refresh that JSON alone, never the tree or another leaf?
3. **One format is the master, and the others are sent its changes.** Is every edit written to the master format first and sent on to each other active format, which may hold only the shell of it (a scenario made in markdown gives the code an empty scenario with empty steps)?
4. **Every change stays in the change log after one format holds it.** Can a format that is switched on later, or made the master, be caught up from the log, and is that catch-up run by an agent through the node tools, never a blind replay, since a change such as moving scenarios to a new story and deleting the old story needs judgement in the tests?
5. **An edit shows on the page at once.** Is the page updated as soon as the edit is kept in the change log, without waiting for any format to be written, because the log guarantees the master format and then every other format gets it?

Noted, not failed: a tree file that does not exist yet for a practice (BDD has none; Clean Engineering's modules file is still to be made).
