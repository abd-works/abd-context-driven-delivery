# Project robot instructions

What every robot working in this repository (abd-context-driven-delivery, the CDD framework itself) follows. Each line points at where the rule is written; read it there, since that file is what `validate` and the reviewers check against.

## The architecture is mandatory

Read `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md`, its Overview and its Shared rules, before the first step of every card (the person, 2026-12-18: "clealry cdd archiecutre is getting massivly ignored ... strict isntriucotmns to read before every item"). Nothing injects it for you, so a card started without reading it is built from memory of the old code. Start your report with one line naming the sections you read and the layers your change touches. Nothing in `cdd_guidance/patterns/cdd_architecture/_do_not_use/` is followed.

**The chain, top to bottom** (the person, 2026-12-18: "show the layers in the instriucitns pelase soimple a--> b_> c"):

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

**Where each piece of an app's node code goes** when you meet it: logic every node needs goes in the base template; logic the generator cannot produce goes in one hand-written sub-type in the practice's `web/`; how one app draws a node goes in `web/<app>/`. Nothing of a node stays in an app, and nothing is written twice. A failing example comes first.

**What the judges of the refactor kept finding** (cards 05442bf164bf and b4ff53a63098, 2026-12-18). Check your own change against each before you report, because every one of these cost another robot and another judge:
- **Half of a move.** Logic moved to the base while its timer, its loop or its store change stayed in the app. Move the whole thing: after your change, grep the app for what you moved (`setTimeout`, `setInterval`, `focus`, `visibilitychange`, `.store.change`, `JSON.parse`, the route's name) and say in the report what each remaining hit is.
- **One mechanism written twice.** Before you write a loop that holds a call, reads in turn, backs off after a failure or pauses on a hidden page, look in `harness/installation/templates/typescript/cdd-browser-api.ts` (`HeldCall`, `ReadInTurn`, `ProgressFollowed`) and build on what is there. A second copy drifts: the copy kept asking on a hidden window when the first had stopped.
- **An app class that extends a base class.** An app composes a base class and holds it; it never sub-classes one. What every app needs goes into the base, given through its constructor.
- **A call still out when the page closes.** Stopping a read must also cancel the call already sent (`HeldCall.stop` fires its `AbortSignal`) and drop its answer, or a closed page changes its model and starts a read.
- **A join by how a name ends** (`endsWith('/' + file)`). Compare a file by its whole path from the project, with `===`.
- **A test that cannot fail.** "Nothing more happened" is checked with fake timers moved past every wait and an exact count of every kind of call, never by one turn of the event loop, by a region missing from an unmounted page, or by counting one route while another does the work. Loosening a test to make it pass is told to the lead with the reason.
- **Work a server keeps doing for nobody.** A call that waits for news reads nothing whole on a timer: compare a file's modification time and size first.
- **Documents left behind.** When your change makes a line of `.context/cdd-architecture-exceptions.md`, a model file or `cdd_architecture.md` untrue, correct that line in the same commit.
- **The card's steps.** The `cdd` connector may refuse connections; the same tools answer as `mcp__plugin_cdd_cdd__*`. Keep the card's steps current through those, and never report "could not reach the queue" without having tried them.

**The checks:** `cdd_guidance/patterns/cdd_architecture/apps_hold_only_their_page_spec.py`, and the architecture overlay's layer nodes (`archGeneratedFile`, `archBaseComponent`, `archPracticePresentation`, `archApp`) with their rules, which `validate` with the `cdd_architecture` overlay reports on a file in the wrong layer. The overlay is chosen on this repository's tickets (`ticket.overlay_choices`); hold its rules (`.claude/rules/patterns/cdd-architecture.md`) with those of the practice you work in. A change that fits no layer goes to the lead as a design question, naming the layer it would break and why. Every report names, for each file changed, its layer (1 to 7).

- **Every fix in this repository follows CDD and must use the CDD architecture** (the person, 2026-12-16). No exception for a small fix, a test or a review follow-up: work it through CDD in its strategy's order (the story and scenario first, then the failing story test, then the code, with node tools for model and context changes), and build every piece of code and every test on the chain above.
- **A Claude Code mod** (the queue band, the chat bar, the Files app): `cdd_guidance/patterns/cdd_claude_mod/cdd_claude_mod.md`.

## Writing a card of the prompt queue

The person, 2026-12-18: "item descripotion is the what not the how ... thats what steps are for".

- **A card's text says what will be true when it is done**, in one or two sentences a person reads at a glance, with its strategy and level. It holds no list of actions, no file paths to change, no order of work, no done conditions and no quotes of the person, because a card that holds all of that cannot be read on the queue band, and the person cannot tell what the robot is on.
- **The steps hold how**: five at most, in order, each one piece of work that ends in something to see (a failing example then the change, a list shown to the person, a result on the live app), each step of practice work with its CDD direction. Put what the robot must read first, the files and the checks in the step that needs them, and mark each step done as it is finished so the band shows where the card stands.
- **Take off what no longer holds.** When a card is done, superseded or moved to another card, mark it done or remove it the same turn, and reword a card whose owner changed; a queue that still shows old cards hides the plan in hand.
- **A card that waits on nobody's decision is never labelled a decision.** Only a real question to the person, with the choices, is one.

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
- **CDD tools for each step:** `robot-cdd-tools.md` beside your brief.

## Gotchas not written elsewhere

- Mark every operation the band or another chat calls `@mcp` as well as `@agent_tool`: without it the server never serves the tool, and unit specs still pass.
- Run your change's spec files and story tests with `powershell -NoProfile -File scripts/test.ps1 -Path <file>,<file>` from the repository's top, never with Mamba, `story_test` or `CDD_HOME=$(mktemp -d)` by hand. It runs each file in its tier with UTF-8, a CDD home of its own and story tests through `story_test`, and puts every temporary folder the specs make in a run folder it removes at the end: specs run by hand left over 70,000 folders in %TEMP% and filled the disk. Under each batch it names what the specs left there; report those names to the lead.
- When your card ends, remove what you made outside the checkout: each scratch worktree with `git worktree remove --force <folder>`, each clone, and each copy of a graph or a project you made to time or reproduce something, in your scratchpad, %TEMP% or the drive's root. They take gigabytes each and nobody else knows they can go. One you still need for a later card stays, named in your report with its size.
- Test a mod with `claude.exe plugin test <folder>` and `plugin validate`; claude.exe is under the Claude app's `claude-code` folder, not on PATH.
- A node edit, refresh or check is held to the speed target of its size, as `mcp-fail-loud.md` says: work on node edits carries a performance spec.
- The server serves this checkout from disk; restarts, plugin reloads and repins are the lead's.
- Heavy and e2e specs run last (the person, 2026-12-13): a robot names the ones its card touches in its report and runs none; the lead keeps the list and runs them all once at the end of the queue, not after each card, so their minutes and the machine they take do not hold the other robots back.
- Leave `C:\dev\paradise-mobile\pml-web`, MERN and oss_portal alone.
- The lead closes, without asking, every session whose worktree is gone, and stops every cdd server left from a spec or an earlier day (one on a temporary CDD home, not the live server), then removes its temporary home (the person, 2026-12-13: "Always"): each holds a whole graph and gigabytes nobody uses. A robot that finds one names it in its report.
- Never copy this repository to time or check something (the person, 2026-12-14: "why are you copying a whole repo, run it on this"). Prove a change on the small fixture its specs use, then commit and push it once the touched specs pass. For a figure on the real repository, use this checkout as it stands: the cdd server has its graph loaded, so time a refresh or a check by calling its tool, and take an edit's time from the real edits in `.sessions/<session>/session.log` and `~/.cdd/server.log`. Make no edit here only to time it, because it writes real files other robots work in. The server runs the code it was started with: to time code newer than that, push it, name the call to time in your report, and the lead times it after the restart. Copying and loading the whole repository takes minutes a run: on 2026-12-14 two robots spent about 70% of half an hour on such scripts while the person waited. When a small difference is left that is not what the card is about, name it in one line of your report and push what works. After 15 minutes looking for the cause of one problem, tell the lead what you know and go on with the rest.
- Try anything that opens a session or chooses a format, an overlay or a fidelity in a plain clone without a remote, with its own `.git`, never in a worktree of this repository: session main opened in a worktree reads and writes the main checkout's `.sessions/main/session.json`, so the trial changes the person's own choices. On 2026-12-15 a judge's script switched TypeScript on for main that way, and weeks of old changes were written into the story map.
- Hand edits to files CDD also writes are the exception, and not every case of them is covered (the person, 2026-12-15: "we should assume we limit hand edits to files and not cover every use case; hand edits can be fixed with AI as long as they are the exception"). Keep the plain case working: a person changes a file, saves it, and the next CDD edit keeps the change or says it cannot. Build nothing for rarer cases, such as a hand edit between two calls, beside a refused edit, or in unusual wording, and do not look for them when judging: name one you meet in one line of your report, with how to make it happen, and the lead adds it to the Backlog's `.sessions/_backlog/small-optimizations-for-later.md` to be triaged later. What the CDD tools wrote themselves must still never be lost or wrong, whatever the case.
- Run no git command that rewrites the working files in a shared checkout: no `git merge`, `git pull`, `git reset`, `git checkout --`, `git restore`, `git stash`, `git clean` or `--autostash`, whatever the global brief says about merging before a push. Only the lead merges, once every robot has committed. Commit each finished piece at once with `git commit --only <your paths>` and push it as a fast-forward; when the push is refused because the branch moved, tell the lead and go on with your card. On 2026-12-16 at 16:10 two merges of origin/main run by robots in this checkout put every tracked file back to its committed text, and the uncommitted work of six robots was lost, with nothing in the stash.
- Write model, module card and realization text with the node tools; where no node tool writes it, such as a paragraph of prose on a model document or a module card, or a realization block, edit the file by hand (the person, 2026-12-16: "of course they have to"). Say in your report which text you wrote by hand and why no tool covered it. A node tool that exists but fails is still never replaced by a hand edit: report its failure, as `mcp-fail-loud.md` says. After any hand edit of a file a node tool also writes (a method body, a story test step, prose), call `graph.synch` on that file before the next node tool touches it: the tool refuses to write over a file it has not read as it is now, and the chat bar shows the person a failure for each change left unwritten. On 2026-12-16 robots skipped this four times (changes 1603, 1633, 1642-1661, 1680).
- Work in this order (the person, 2026-12-14: "focus on big problems, then get everything working, then optimize"): first what loses, breaks or wrongly shows the person's content, a wait of 10 seconds or more, or a server that hangs or runs out of memory; then broken tools and failing specs. File no card for a small improvement, and delete one you meet (the person, 2026-12-15: "I don't care about small performance or memory improvements, even if they are above targets", then of every robot's queue, "don't keep items that are about small improvements"). Small means a speed or memory overrun that stops nobody's work, a tidy-up that changes no behaviour, or tests alone where no fault is known. Name it in one line of your card's report instead, because a queue full of small cards hides the ones that matter. The lead adds that line to the Backlog's one ticket for them, `.sessions/_backlog/small-optimizations-for-later.md`, which is started once the important work is done (the person, 2026-12-15).

## Decisions for the person

- Make the decisions yourself and finish the card (the person, 2026-12-16: "just finish these cards already, make the decisions without me, this is taking way too long"). Take the choice you would recommend, write it on the card in one line with why, and go on; stop for the person only before something that loses their work or cannot be undone, or a merge to main. The lead decides the same way and asks nothing it can decide itself.

- Give every decision a real one-line title (`item-step.set_title`), never its first sentence cut short.
- When a decision is about practice content (a story, scenario, step, screen, class or any other node), name the node's full path from its root, such as `Sell Books › Fill Cart › Add Book To Cart › Add one book`. The band colours that path, so the person sees at a glance where to look.
- Before any `[human review]` step or decision reaches the person, look at the output yourself: open the published canvas version (or the running UI), walk every Given, When and Then the review names, and check each thing the review asks the person to look for. A review whose output was never looked at wastes the person's time on gaps anyone would have seen. A robot that cannot publish says so and leaves the review to the lead, who walks it before sending it on.
- The cdd server and the Graph app now serve the clean worktree C:\dev\abd-cdd-graph-fixes-live, which the lead moves to each pushed commit (hot deploy). So reproduce a screen defect on the running Graph app before the fix, and once the lead says your push is served, check the fix there too. Write in your report what you saw on the live page before and after, step by step. A page test that fakes the hub or the server cannot show that the real pieces agree. The person, 2026-12-17: "hot deploying means we can front end test a little more".
