# Project robot instructions

What every robot working in this repository (abd-context-driven-delivery, the CDD framework itself) follows, beside the global instructions: this repository's architecture, what its apps must keep doing, and where its rules are written. What holds for one session's goal is in the session instructions.

## The architecture is mandatory

Read `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md`, its Overview and its Shared rules, before the first step of every card. Nothing injects it for you, so a card started without reading it is built from memory of the old code. Start your report with one line naming the sections you read and the layers your change touches. Nothing in `cdd_guidance/patterns/cdd_architecture/_do_not_use/` is followed.

**The chain, top to bottom:**

`model/schema.yaml` --> Python domain class --> MCP tool --> generated TypeScript --> base components --> practice presentation --> app

| Layer | Example for a story | Written | Holds |
|---|---|---|---|
| 1. Node schema | `cdd_guidance/practices/stories/model/schema.yaml` | By hand | Each node type, its fields, what it holds and the rules on it. |
| 2. Python domain class | `class Story` in `model/story_map.py` | By hand | Every rule, decision and piece of state. |
| 3. MCP tool | `story.rename` | By the installer, from the Python | The only way in, alone or in `graph.batch`. |
| 4. Generated TypeScript | `cdd_guidance/practices/stories/web/generated/` (`story.ts`, `story-views.tsx`, `stories-node-view.tsx`), and what every practice shares, `@cdd/...` from `harness/installation/templates/typescript/` | By the installer, every install; never committed, never edited | A typed copy of the Python. No decisions. Change the Python or the template, then install. |
| 5. Base components | `node-view.tsx`, `drawn-edits.ts` (templates); a practice's one hand-written sub-type at the top of its `web/`, such as `cdd_guidance/practices/stories/web/map-opened.ts` | Templates by the installer; the sub-type by hand | Everything a node does on screen: loading, reading again, expanding, collapsing, an edit drawn at once (`EditSending`), its saving state. The same for every app. |
| 6. Practice presentation | `cdd_guidance/practices/stories/web/<app>/` (`story_ui`, `knowledge_graph`, `content_viewer`, `file_explorer`, `story_explorer`) | By hand, present even when empty | Only how that app draws the practice's nodes. No logic. |
| 7. App | `panel/apps/<app>/` (Story UI, guidance panel, Knowledge Graph, File Explorer, Content Viewer, Node Editor) | By hand | Only the page and where its panes sit. It may import a generated client or view through `@cdd/` to instantiate or place it; it holds no logic of a node. |

**What a card may never do:**
- Load, read again, expand, collapse or keep the state of a node in an app or a presentation: that is layer 5.
- Put a rule or a decision in TypeScript: that is layer 2.
- Write the same logic in two presentations: sub-type the base once, in the practice's `web/`.
- Import a file of a practice's `web/generated/` folder into an app: an app takes a practice's nodes from its presentation.
- Edit a generated file, or call a tool by its name or a route by hand: the generated client calls each tool.
- Join nodes by name or by text: join by file and path.
- Test a generated class or a base component in an app's test: its test sits beside it, the base's beside its template.

**Where each piece of an app's node code goes** when you meet it:
1. Logic every node needs, common to the apps, goes in the base. Where the generator can produce it, add it to the template the base is generated from, so every practice gets it.
2. Logic the generator cannot produce goes in one hand-written sub-type in the practice's `web/`, and every presentation of that practice builds on that sub-type. A hand-written class may sub-type a generated client or wrap it.
3. How one app draws a node goes in that app's presentation, `web/<app>/`, holding drawing and layout only.

Nothing of a node stays in an app, and nothing is written twice. A failing example comes first for anything added to the base or a sub-type.

**The checks:** `cdd_guidance/patterns/cdd_architecture/apps_hold_only_their_page_spec.py`, and the architecture overlay's layer nodes (`archGeneratedFile`, `archBaseComponent`, `archPracticePresentation`, `archApp`) with their rules, which `validate` with the `cdd_architecture` overlay reports on a file in the wrong layer. The overlay is chosen on this repository's tickets; hold its rules (`.claude/rules/patterns/cdd-architecture.md`) with those of the practice you work in. A change that fits no layer goes to the lead as a design question, naming the layer it would break and why. Every report names, for each file changed, its layer (1 to 7), and a file that fits no layer is named as that.

- **Every fix in this repository follows CDD and uses the CDD architecture.** No exception for a small fix, a test or a review follow-up: build every piece of code and every test on the chain above.
- **A Claude Code mod** (the queue band, the chat bar, the Files app): `cdd_guidance/patterns/cdd_claude_mod/cdd_claude_mod.md`.

## Faults against the architecture that judges keep finding

Check your own change against each before you report, because every one of these cost another robot and another judge.

- **Half of a move.** Logic moved to the base while its timer, its loop or its store change stayed in the app. Move the whole thing: after your change, search the app for what you moved (`setTimeout`, `setInterval`, `focus`, `visibilitychange`, `.store.change`, `JSON.parse`, the route's name) and say in the report what each remaining hit is.
- **One mechanism written twice.** Before you write a loop that holds a call, reads in turn, backs off after a failure or pauses on a hidden page, or a list of failures told to the chat, look in `harness/installation/templates/typescript/` (`cdd-browser-api.ts`: `HeldCall`, `ReadInTurn`, `ProgressFollowed`; `cdd-page-failures.ts`: `ChatToldFailures`, `PageFailureList`) and build on what is there. A second copy drifts from the first. When you replace an app's list or loop with the base's, delete the old one's logic and its constants in the same change, and move to the base any constant the base needs: a base file never imports from an app.
- **An app class that extends a base class.** An app composes a base class and holds it; it never sub-classes one. What every app needs goes into the base, given through its constructor.
- **A call still out when the page closes.** Stopping a read must also cancel the call already sent (`HeldCall.stop` fires its `AbortSignal`) and drop its answer, or a closed page changes its model and starts a read.
- **A join by how a name ends** (`endsWith('/' + file)`). Compare a file by its whole path from the project, with `===`.
- **A test that cannot fail.** "Nothing more happened" is checked with fake timers moved past every wait and an exact count of every kind of call, never by one turn of the event loop, by a region missing from an unmounted page, or by counting one route while another does the work. Loosening a test to make it pass is told to the lead with the reason.
- **Work a server keeps doing for nobody.** A call that waits for news reads nothing whole on a timer: compare a file's modification time and size first.
- **Documents left behind.** After you delete, move or rename a file or a class, search `.context/` and every module's `.context/` for its name, and correct each line that names it (`.context/cdd-architecture-exceptions.md`, a model file, a module card, `cdd_architecture.md`) in the same commit. Three judges in a row found lines that still named deleted files, so a reader believed an app still loaded the graph by itself.

## How nodes are loaded, edited and written

Every builder follows these, and a judge answers each as yes or no for every card that touches how a node is read, shown, edited or written. A no fails the card.

1. **The tree is loaded once, from the saved JSON, and holds only nodes and their children.** A practice's tree is one file or one folder structure (the story map, the bounded context map, the UX information architecture, the code's folders and files). Does the change show the tree from the saved JSON without reading any leaf file, and read the tree's source again only when it is newer than the JSON?
2. **A leaf is loaded only when its parent is opened.** Leaves are kept in files of their own or grouped by their parent (a story's scenarios, a class's members). Does opening the parent load that leaf's saved JSON and nothing else, and when that JSON is out of date, refresh that JSON alone, never the tree or another leaf?
3. **One format is the master, and the others are sent its changes.** Is every edit written to the master format first and sent on to each other active format, which may hold only the shell of it (a scenario made in markdown gives the code an empty scenario with empty steps)?
4. **Every change stays in the change log after one format holds it.** Can a format that is switched on later, or made the master, be caught up from the log, and is that catch-up run by an agent through the node tools, never a blind replay, since a change such as moving scenarios to a new story and deleting the old story needs judgement in the tests?
5. **An edit shows in the app at once.** Is the app updated as soon as the edit is kept in the change log, without waiting for any format to be written?

Noted, not failed: a tree file that does not exist yet for a practice (BDD has none; Clean Engineering's modules file is still to be made).

## Speed and memory are held on every card

No speed or memory target and no measured fact is removed, raised or skipped to make a card pass.

- A card that moves loading or reading says in its report how many calls and how many file reads opening the app makes, before and after. More than before is a fault, not a detail.
- Never read a file, a branch or a count the person has not opened. One whole read for each practice gives the tree; a file is read when its lowest sub-epic, module or aggregate is opened.
- Never read the tree again after an edit, a filter or a restart. Draw the edit at once and take the node from the graph's answer; a filter narrows what is already drawn; a restart shows the tree from the saved graph. Switching rules on changes the violation counts and does not redraw the tree.
- Keep no second copy of the graph, a tree or a file's text in an app or a presentation.
- A node edit, refresh or check is held to the speed target of its size, as `mcp-fail-loud.md` says: work on node edits carries a performance spec.
- A judge fails a card that adds a read, a second copy or a re-read of the tree, or that removes a target or a measured fact.

## What the apps keep doing

- Failures show on the panel's error icon, never as a message inside the Knowledge Graph pane or the Story UI.
- The Story UI is always opened as a pane of the guidance panel, never by itself, so it carries no code for standing alone.
- A view always says "app" for what a person opens, and names its panes by their names.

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
- **Priority and strategies:** `cdd_guidance/rules/work-priority.md` and `cdd_guidance/practices/kanban/strategies/`.

## Gotchas of this repository

- Annotate every operation the band or another chat calls `@mcp` as well as `@agent_tool`: without it the server never serves the tool, and unit specs still pass.
- Run your change's spec files and story tests with `powershell -NoProfile -File scripts/test.ps1 -Path <file>,<file>` from the repository's top, never with Mamba, `story_test` or a `CDD_HOME` made by hand. It runs each file in its tier with UTF-8, a CDD home of its own and story tests through `story_test`, and puts every temporary folder the specs make in a run folder it removes at the end. Under each batch it names what the specs left there; report those names to the lead.
- Test a mod with `claude.exe plugin test <folder>` and `plugin validate`; claude.exe is under the Claude app's `claude-code` folder, not on PATH.
- The apps and the dev lane's cdd server serve a clean checkout of their own, which the lead moves to each pushed commit (hot deploy), so a pushed change is not live until the lead says it is served. Reproduce a screen defect on the running app before the fix, and once your push is served, check the fix there too, writing in your report what you saw before and after, step by step. A test that fakes the hub or the server cannot show that the real pieces agree.
- After a template in `harness/installation/templates/typescript/` changes, write the language adapters again (`Installer.write_language_adapters()`), and add a new template to the installer's list and `language_adapter_spec.py`.
- Small improvements and rare cases named in reports go to the Backlog's one ticket for them, `.sessions/_backlog/small-optimizations-for-later.md`.
- Leave `C:\dev\paradise-mobile\pml-web`, MERN, oss_portal and `story_tests/move-work-forward-on-board` alone. LERN is not used here.
