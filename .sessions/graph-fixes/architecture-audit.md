# Architecture audit of graph-fixes (card 412b68f95be9)

Checked against your chain: YAML schema, Python domain, MCP tools, generated TypeScript, node base view, practice base view, app view.

## Where each finding stands now (2026-12-16)

| Finding | State | Card, robot |
|---|---|---|
| Node Editor could change only the name | **Fixed**: it now shows and saves every value | 8acdaf08f351, Generator |
| Moves skipped the shared batch edit, so a moved node kept its old path | **Fixed** | dd2a52877138, Panel |
| Every tree read again after each edit | **Fixed** | dd2a52877138, Panel |
| UX, BDD, DDD, Clean Engineering and Background get no generated client | Being worked | 735739ca686f, Generator |
| No generated node base view or practice base view; hand lists; edits sent by tool name | Queued | d06381eea1c5, Generator |
| Edit-saving code sits in the panel, not on the base | Queued | 2c07e4fa0690, Panel |
| Files read outside the session's folders; folder chooser with no tool | Being worked | 7dad85186164, Panel |
| Panel decisions in TypeScript; page state | Queued | c4f072ef9c9d, Panel |
| Story UI: subclassed client, second model, 2,465-line page, its own saving | Queued | f52f37f95694, Slices |
| Board and chat bar: subclassed clients, calls by string, decisions in TypeScript | Being worked | 997752a83274, Board |
| Board drop written in two or three steps | Queued | adee78d3af14, Board |

## The audit as reported

The audit of your chain (YAML schema, Python domain, MCP, generated TypeScript, node base view, practice base view, app view) is done. Four reviewers read the code and found 64 violations, about 55 once duplicates are merged. Only the first two links hold: every practice's nodes sit on the shared Python base node and have MCP tools. Everything from the generated TypeScript onward is broken or skipped. I haven't checked each finding myself; they are the reviewers' reads of the code, with file and line.

**1. Python domain to generated TypeScript**
- **Four practices get no generated client:** UX, BDD, DDD and Clean Engineering don't have their nodes marked for TypeScript generation, so no clients are generated and the Knowledge Graph offers no edit on their nodes. Background in Stories has the same gap.
- **Python facts copied by hand:** which children a node can have, where it can move, which fields can be edited, and its tool names are not generated. They are typed again by hand in `stories-node-views.tsx`, so the page has two lists of what can be added, and they can disagree.
- **Edits sent by tool name:** the shared batch edit takes untyped edits, so `node-edits.ts` builds tool names as strings such as "story.rename". A renamed tool breaks when someone uses it, not when the code compiles.
- **Only the name can be edited:** the node's values never reach the typed client. The page fakes a typed node with a cast and hides descriptions, actors and steps behind the note "cannot be shown or changed here yet". The tool that answers each node's editable fields, `graph.editable_facts`, already exists, and nothing calls it.
- **Generated files in the wrong place:** they go into `.claude/language-adapters` instead of each practice's `client/` folder.
- **New nodes drawn from hand-built data:** a node being added is drawn from 14 fields built by hand in the page.

**2. Node base view: does not exist**
- **Base fields and edits repeated:** no `NodeViewGenerated` or `NodeClientGenerated` exists, so every generated view repeats the base fields and the base edits.
- **Shared node behaviour hand-written in one app:** add, name input, rename, remove, drag and Saving/Saved live in the Knowledge Graph app, with `NodeClient` written by hand.
- **Edit-saving code in the panel:** DrawnEdits, EditSending and SavingView sit in the panel's folder, and the Stories app reaches into it through the `@graph-shared` alias.
- **Two senders:** the tree and the Node Editor each keep their own Saving state.
- **Moves skip the shared batch edit:** their answer is never applied, so the node keeps its old path and the next edit on it can fail.
- **Whole trees read again after every edit**, which the architecture forbids.

**3. Practice base view: does not exist**
- **Nothing generates one:** the Stories one is written by hand, and it imports from the panel app, the wrong way round. Every other practice's node shows "no editor yet".

**4. App view: the Story UI**
- **Hand-written client:** `StoryMapClient` subclasses the generated client and keeps page state in it.
- **One big hand-written page:** the views are one 2,465-line file not started from the generated views.
- **A second domain model:** the page has its own classes for epics, stories, scenarios and the rest.
- **Page settings in the page:** view mode, show scenarios, widths, folds and theme live only in the page or browser storage.
- **Copies of node values:** fields being edited are held in local copies.
- **Its own saving and API:** a second edit-saving path, and its own API with its own retry rules.
- **Layout:** the app lives in `app/`, not `client/story_editor/`.

**5. App view: Knowledge Graph and Node Editor**
- **Selection in the page:** what is selected, edited, pressed or open lives only in the page.
- **Page classes copying the domain:** ChosenNodes, ExplorerFilter and ExplorerTrees keep copies of the domain and patch them by hand.
- **Calls by address:** progress and reveal are called by typed web addresses instead of through a generated client.

**6. Panel functions with no YAML, not shaped on their tools' domain**
- **Violations report:** it has no Python object, and the page decides which rules and files count.
- **Rules in the page:** the format-choosing rule and the overlay-pattern toggling are decided in TypeScript.
- **Folder chooser:** an Express route starts a Python window, with no tool behind it.
- **Files read outside the file manager:** reveal, page files and draw.io links read the disk outside it, with no check against the session's folders.
- **Markdown parsed twice:** the file view parses markdown again in TypeScript and patches answers from old servers.
- **Add-to-area:** the page makes several calls and decides between them, where one tool should answer.
- **File list:** the page merges and filters the list of files itself.
- **File bar state in the page:** the file bar's state lives in the page, and its width, wrap and look in browser storage.
- **Window kinds copied:** they are copied from Python, and each window's id is made in the page.

**7. Board (Kanban)**
- **Subclassed clients:** four hand-written clients subclass generated ones.
- **Drag and drop:** one drop sends two or three tool calls, so a failure halfway leaves a half-moved ticket.
- **Decisions in the page:** "run next" and the card wording are decided in TypeScript.
- **"Loses work" rule twice:** it is written once for the board and once for the chat bar.
- **Board layout in the page:** it lives in the page and browser storage.
- **Its own API:** a hand-written API that differs from the panel's.

**8. Chat bar**
- **Calls by string:** about 30 calls pass tool names as strings, with untyped arguments.
- **Decisions in TypeScript:** covered stages, the chat name, which failures are new, and the install and git-root logic.

**9. Tests**
- **No real server:** the Knowledge Graph, panel, board and chat bar tests replace routes, fetch or MCP calls with stand-ins, and none runs against a real cdd server.

**The pattern itself contradicts its rule:** its "Generated views" section allows subclassing a generated client, which its own rule forbids.

## Checked against the CDD architecture pattern (2026-12-16, after the first list)

The first list was not checked against the pattern finding by finding. It has been now. Your own directions override the pattern where they differ:
- **A base node view and a practice base view must exist** (add, remove, edit a field, drawn at once, submit and read back, capture what the person enters for comments, chat and later functions). The pattern has no rule for them, so they are your requirement, not an audit finding. Generator's card holds them.
- **YAML is the knowledge graph, for practice nodes only.** Pane functions (files, violations report, selection, the folder chooser) are plain Python objects with tools and generated clients, with no YAML and no graph node. Panel's cards carry this.

| Finding | Against the pattern |
|---|---|
| Four practices have no generated client | Real |
| Child kinds and fields typed again by hand | Real (Python owns the domain) |
| Edits sent by tool name | Narrower: the shared batch takes tool names by design; only a page calling a node's own tool by name is wrong |
| Generated files outside each practice's client folder | The pattern says both; to be made one way |
| Shared node behaviour in the Knowledge Graph app | **Wrong as written.** Drag, the tree and the shared Saving/Saved belong to the app; only the hand-written NodeClient is real |
| Two senders | Not a violation: the pattern describes it |
| Story UI's client subclasses the generated one | Real, but the pattern contradicts itself on subclassing; settled as no subclassing |
| 2,465-line Story UI page, its own page classes, its own API | Not violations by themselves; a size and tidiness concern |
| Saved layout, widths, folds, theme in browser storage | Allowed: the pattern keeps a person's saved layout outside CDD |
| Text being typed held in the page | Not a violation |
| Patching the drawn trees after an edit | Not a violation: it is how edits are drawn at once |
| Progress read by its address | Not a violation; the reveal address is real |
| Violations report, format and overlay rules, add-to-area, window kinds decided in TypeScript | Real |
| Folder chooser and file reads outside the file manager | Real |
| Board subclassed clients, run-next and wording in TypeScript, "loses work" twice | Real |
| Board drop sending two or three calls | Real as one drop needing one call, not about drag |
| Board layout and its own API | Allowed |
| Chat bar's 30 calls by string | Not confirmed; to be checked again |
| Tests with no real server | Real only for tests of the generated adapter |

**The pattern contradicts itself** in four places: subclassing the generated client (allowed in three sections, forbidden by its rule), and where generated files go. Generator's card makes each one way.
