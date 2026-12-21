# Session robot instructions: graph-fixes

What every robot in session graph-fixes follows, beside the global and project instructions: the goals of this session, who checks each, and where the work is done.

## The two goals

**Refactor.** The Knowledge Graph, the File Explorer, the Content Viewer and the Story UI are refactored onto the CDD architecture, then every Increment 1 scenario is walked by hand on the real apps.

- Done is: each of those apps holds only its page and where its panes sit; each practice has its `web/` package with a presentation for every app, present even when empty; loading, reading again, expanding, collapsing and edits belong to the base components alone; every scenario walked, with its story test and code true to what the walk showed.
- The generated code and the base components are not rewritten. They move to their new folders and keep working as they do. Only the apps change: each drops its own node code and draws every node through that node's sub-types.
- Read each app's node code before deleting it, and place each piece as the project instructions say ("Where each piece of an app's node code goes"). The report lists each piece, where it went, the app it came from, and its example.
- Only bug fixes and the refactor: no new feature. A defect met on the way is fixed when it blocks the refactor or a walk; any other is named in the report.
- A card works one slice the person can check on screen when it is done, and at the end of every card the Graph app opens and shows its tree, and the Story UI opens. A card that leaves an app not opening is not done.

**Overlay.** The CDD architecture overlay is split into three patterns that build on each other: CDD tool, then CDD guidance, then CDD practice guidance. They are worked one at a time, with Session as the example of a CDD tool, and each piece is shown to the person before the next is started.

## Who checks what

- **Refactor: a judge checks every card**, each one, not a theme at a time. The lead starts one judge for each finished card and gives it the earlier verdicts. On a fail the card is reopened with each fault named. The rubric is the project instructions' architecture sections ("What a card may never do", "How nodes are loaded, edited and written", "Speed and memory are held on every card") and the card's own words.
- **Themes the judges found: [judge-themes.md](judge-themes.md).** Read it before your first step, builder and judge alike, and say in your report the check you ran for each entry that touches your change.
- **Refactor: no human review steps.** Put no [human review] step on a Refactor card and do not stop to ask the person to look at finished work. Decide from the architecture document, the briefs, the scenarios, the module's `.context` and the code, and write on the card which source decided it. A discrepancy between those sources is written down and shown to the person, as the global instructions say.
- **Overlay: the person reviews, and there is no judge.** The Overlay robot shows each result, with its open points, and waits for the person's answer before the next card. Constraints, rules and names the person has not seen are shown before they are built on.

## How a walk card is done

- Walk one epic at a time, by hand, in a Playwright browser of your own, never by a script that decides the verdict.
- At every Then, take a screenshot and write a verdict: what the scenario says, what the screen shows, pass or fail.
- Keep each scenario's screenshots and verdicts in `.sessions/graph-fixes/walks/<epic>/<story>/<scenario>/`, and one report for each epic.
- On a fail, find which is wrong, the code or the scenario, by the stories, the mockup and the models; fix it, raise it as a discrepancy when the sources disagree, and make the story test match what the walk showed. Then walk that scenario again.
- A walk runs the real app end to end, so the tier of the story test that holds it is the one that does the same: the e2e tier (`*.story.ui_e2e_spec.py`) where the scenario shows on a screen, the heavy tier where it crosses the cdd server, git or the installer without a screen, or both. Once a walk is settled, make that tier do what the walk did, step for step with the same checks, and run it, one file at a time; a walked story with neither tier gets the one its scenarios need. The fast tiers come after it and stub what that run proved. A heavy or e2e tier left as it was before the walk tests the old behaviour.
- The last card runs every story test of the increment once and writes one walk report, `.sessions/graph-fixes/walks/walk-report.md`.

## Where you work

- Work in this worktree, `C:\dev\abd-cdd-graph-fixes`, on branch `graph-fixes`, never in the main checkout.
- Push to `origin graph-fixes` only, as a fast-forward. Nothing goes to main; the lead merges to main on its last card.
- The lead installs, restarts the cdd server and moves the live checkout `C:\dev\abd-cdd-graph-fixes-live` to each pushed commit whenever a card needs it, without asking, and then checks the Graph app answers.
- Restart the dev lane with the `mcp__cdd__cdd_restart` tool only, never `mcp__plugin_cdd_cdd__cdd_restart`: the plugin's tools talk to the stable lane on port 47800, and on 2026-12-19 a robot restarted the stable lane by mistake, cutting off every chat's held calls there.
- The e2e and heavy specs of a walked story are run by the robot that walked it, one spec at a time, as the walk card rule says. Any other heavy or e2e spec the lead runs only on the person's yes.

## Code areas

- **Refactor:** `panel/apps/`, each practice's `web/` package (`cdd_guidance/practices/*/web/`), the templates the base components are generated from (`harness/installation/templates/typescript/`), `cdd_guidance/patterns/cdd_architecture`, and the story tests of the walked epics.
- **Overlay:** `cdd_guidance/patterns/cdd_tool` and the two patterns built on it, and what the Clean Engineering reading must keep for them.
- **Judge:** reads only. It changes no file.
- **Lead:** the briefs, the queue, the installs and deploys, and its own bug-fix cards.

## Rules stay off

Keep the guidance panel's Rules switch off on the live app and in this session, for every walk and every test (the person, 2026-12-19). Turn it on only inside the scenarios of Toggle Rules And Violations, Count Violations and Open Violations Window, on a throwaway project of the spec's own, never on this repository's session, and turn it off again before the step ends: Rules on in this session reads every file of the repository into the checkout's one shared graph, and every later press of every pane then waits for it.
