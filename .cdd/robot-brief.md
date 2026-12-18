# Project robot instructions

What every robot working in this repository (abd-context-driven-delivery, the CDD framework itself) follows. Each line points at where the rule is written; read it there, since that file is what `validate` and the reviewers check against.

## The architecture is mandatory

**The layers, in order** (the person, 2026-12-18: "show the layers in the instriucitns pelase soimple a--> b_> c"). Each layer talks only to the one beside it; a change goes in the layer that owns it.

A call from a page to the domain, and the answer back the same way:

```
page (draws only) --> generated view --> generated client (browser) --> generated route (server) --> generated adapter (server) --> MCP tool --> Python domain class --> knowledge graph
```

A practice node on a page, each view built on the one after it:

```
the page's own drawing --> the node's generated view --> the practice's generated base view --> the base node view (reads the node, sends each edit, says Saving and Saved) --> generated client and its edits --> graph.batch --> the node's Python class --> change log --> every format's file
```

A practice file into the graph, and back out:

```
file (markdown, drawio, whiteboard, code) --> practice formats --> practice model --> graph reading --> knowledge graph --> views, renders, validate
```

- Rules, decisions and state live in the Python domain class and the graph, never to the left of the MCP tool.
- Everything named "generated" is written by the installer from the Python; change the Python or the installer's template, then install, never the generated copy.
- A page skips no layer: no tool called by name, no file parsed, no path built, no state kept that Python holds.

- **Every fix in this repository follows CDD and must use the CDD architecture** (the person, 2026-12-16). No exception for a small fix, a test or a review follow-up: work it through CDD in its strategy's order (the story and scenario first, then the failing story test, then the code, with node tools for model and context changes), and build every piece of code and every test on the CDD architecture below, whose overlay is chosen on this repository's tickets.
- **The whole architecture:** `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` (Components and Edges, One way to load, save, and render, Reaching the domain from outside Python, Shared rules) and its drawing `cdd_architecture.drawio`. See it as nodes with the `cdd_architecture` graph overlay. A change that does not fit it goes to the lead as a design question. It is chosen as an overlay on this repository's tickets (`ticket.overlay_choices`), so its rules (`.claude/rules/patterns/cdd-architecture.md`) bind every piece of code and every test you write: name the components your change touches before you write it.
- **Read the architecture before every card, not once a session** (the person, 2026-12-18: "clealry cdd archiecutre is getting massivly ignored ... strict isntriucotmns to read before every item"). Before the first step of each card, open `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` and read at least Components, Edges, Reaching the domain from outside Python, Generated views, Node edits are drawn at once, Modelling an application's views, State stays behind the tool, and the Shared rules; nothing injects it for you, so a card started without reading it is built from memory of the old code. Start your report with one line naming the sections you read and the components your change touches; a report without that line is sent back.
- **Every page draws nodes through the generated views** (the person, 2026-12-18: "MUST USE THE VIEWS WE SPEND EONS GETTING THIS working IT MSUT BE USED"). The Knowledge Graph, the File Explorer, the Content Viewer, the Story UI and the guidance panel show, read, refresh, open, fold and edit a node only through the generated base node view, the practice's generated views over it, and the shared sending of edits (`harness/installation/templates/typescript/harness/graph/node-view.tsx`, `drawn-edits.ts`). A page keeps its drawing and nothing else: no reading, refreshing, loading words, open state, path building or decision of its own, since two pages that each do these disagree after every edit and restart. When the code you touch does one of these itself, move it to the generated view in the same card when it is in your code area, and name it in your report as an exception to the architecture when it is not.
- **A Claude Code mod** (the queue band, the chat bar, the Files app): `cdd_guidance/patterns/cdd_claude_mod/cdd_claude_mod.md`.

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
