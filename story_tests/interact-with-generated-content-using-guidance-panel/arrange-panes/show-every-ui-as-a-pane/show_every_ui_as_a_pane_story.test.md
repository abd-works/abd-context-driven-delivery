---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Show Every UI As A Pane

Map: [story-map.md](../../../../.context/story-map.md#e-show-every-ui-as-a-pane). Model: [panes-model.md](../../../../harness/panes/.context/panes-model.md), [guidance-panel-model.md](../../../../space/guidance_panel/.context/guidance-panel-model.md), [ux-model.md](../../../../cdd_guidance/practices/ux/.context/ux-model.md).

Each UI is a pane below the guidance panel, drawn from its own folder of the one master app without the top bar it showed when it was an app of its own: the session picker and the filters the panel now draws once for every pane. The chat bar stays in Claude Code and shows the panel's choices in its own bar.

### Domain terms

- [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage): the one page the CDD UIs open in, the guidance panel's pane across the top and every other UI a pane below it.
- [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel): the pane across the top that holds the session, the guidance selection, the panes' switches, the chat, the apps and the version.
- [pane](../../../../harness/panes/.context/panes-model.md#pane): one UI under the panel, drawn from its own folder of the one master app: the board, the Story UI, the File Explorer, the Content Viewer, the Knowledge Graph app, the Story Explorer or the UX Mockup.
- [session](../../../../space/session/.context/session-model.md#session): the work the page shows; its version moves at every change to what the panes show, the one notice every pane follows.
- [format group](../../../../space/guidance_panel/.context/guidance-panel-model.md#formatgroupview): one group of formats the panel's format chips choose, such as markdown or code.
- [Story Explorer pane](../../../../space/guidance_panel/.context/guidance-panel-model.md#storyexplorerpane): the wrapper that makes the story explorer the canvas renders a pane, keeping its selection on the session and moving it to what the parent selected.
- [story place](../../../../space/guidance_panel/.context/guidance-panel-model.md#storyplace): where the Story Explorer stands: a story and a scenario by their identity, an outline's example and a step group.
- [UX Mockup](../../../../cdd_guidance/practices/ux/.context/ux-model.md#uxmockupview): the pane that shows the design canvas and translates between the panes' sync and the canvas, both ways.
- chat bar: the bar the CDD plugin draws in Claude Code under the chat, outside the guidance page.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, (E) Show Every UI As A Pane, the person, 2026-12-07 | Each UI is a pane below the panel, drawn without its own top bar; the chat bar stays in Claude Code and shows the panel's choices in its own bar |
| The person, 2026-12-14 | One application: the same master app for every UI, with the UIs as different panels in it and a folder for each UI; this replaces "housed in different apps" |
| `space/guidance_panel/.context/guidance-panel-model.md`, GuidancePanelView, "What each UI removes" | For the board, the chat bar, the File Explorer and Content Viewer, the Knowledge Graph app, the Story UI and the Story Explorer: what each removes from its head and what it keeps for now |
| `space/guidance_panel/.context/guidance-panel-model.md`, FormatGroupView | Choosing a format group unchooses the others, except while the File Explorer is the parent pane, which takes several formats at once |
| `space/guidance_panel/.context/guidance-panel-model.md`, StoryExplorerPane, StoryPlace | A step group selected in the explorer is kept on the Session by the steps' identities; a selection moves the explorer by identity through its `go`, never by name |
| `.context/story-map.md`, Show Story Explorer As Pane, the person, 2026-12-07 | "the mockup needs a component to wrap the syncing and orchestration with other views so the story explorer is also a UI, not a rendered design canvas" |
| `.context/story-map.md`, Show Design Canvas As A Pane, and `cdd_guidance/practices/ux/.context/ux-model.md`, UxMockupApp, UxMockupView, DesignCanvasSync | The UX Mockup pane frames the design canvas when it can, and otherwise opens it as its own window and syncs with it the same way; the canvas keeps no selection of its own |
| `panel/apps/guidance_panel/shared/files/files-link.ts`, `files-page.ts` (Built, not walked) | `?window=explorer` shows the file bar and Knowledge Graph app and opens no file; `?window=viewer` shows only the open files |

---


## Story: Put Guidance Panel On Chat Bar


#### Scenario: Show the panel's choices on the chat bar

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, at the Specification stage, with Stories and Clean Engineering on
*And* the chat bar is open in Claude Code on the same session graph-fixes
*When* the Person turns the Discovery stage on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel), changing the [session](../../../../space/session/.context/session-model.md#session)'s guidance selection
*Then* the chat bar shows the session graph-fixes with the Discovery and Specification stages on and Stories and Clean Engineering on, as the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) shows them
*And* the chat bar draws each choice the way the panel draws it


#### Scenario: Keep the chat bar's own buttons beside the panel's choices

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, at the Specification stage, with Stories and Clean Engineering on
*When* the Person opens the chat bar in Claude Code on the session graph-fixes
*Then* the chat bar shows the session graph-fixes, the Specification stage and Stories and Clean Engineering on, as the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) shows them
*And* it still offers its own Close, restart, overlay chips, action, Files and Debug buttons, which the panel does not draw


## Story: Show Board As Pane


#### Scenario: Show the board under the panel with its columns and cards

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the board shows below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) with its brand mark, its ticket count, + Ticket, the chat's messages, and its columns and cards, each card with Handoff and Close
*But* the board draws no Active session only or Send fixes directly switch, no chat picker, no Graph button or Update, and no band or toast of its own
*And* its violations are counted only in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)


## Story: Show Story UI As Pane


#### Scenario: Show the Story UI under the panel without its own filters

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the Story UI [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the Story UI shows below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) the story map, with its toolbar's brand and the open file, in the guidance page's look, and whether its edits are saved while one is out
*But* the Story UI draws no format toggles, no ticket scope toggle and no failure band of its own


#### Scenario: Narrow the Story UI to the ticket with Active session only in the panel

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, its ticket's scope holding the story Toggle Formats but not the story Toggle Stages
*And* the Story UI [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, showing Toggle Formats and Toggle Stages
*When* the Person turns Active session only on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the Story UI shows Toggle Formats, in the ticket's scope
*But* it no longer shows Toggle Stages, outside it


## Story: Show File Explorer And Content Viewer As Panes


#### Scenario: Show the file list and the open files as two panes

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Content Viewer is on, beside it
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the File Explorer shows the session's files and the Knowledge Graph app, and opens no file itself
*And* the Content Viewer shows only the open files, or the nodes chosen, beside it
*And* the File Explorer keeps its title, its list, folder and graph views, the violations panel while rules are counted and the format alignment while a format is behind, in the guidance page's look
*But* neither pane draws stage, practice or format toggles, a files shown or Rules toggle, a Send fixes directly switch, a failure band or a sync bar of its own, each pane's sync toggle sitting in its title


#### Scenario: Choose several formats while the File Explorer is the parent

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with the markdown [format group](../../../../space/guidance_panel/.context/guidance-panel-model.md#formatgroupview) chosen
*And* the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, and is the parent
*When* the Person chooses the code [format group](../../../../space/guidance_panel/.context/guidance-panel-model.md#formatgroupview) in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the panel shows markdown and code both chosen
*And* the File Explorer lists the session's markdown files and its code files


#### Scenario: Choose one format at a time while another pane is the parent

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with the markdown [format group](../../../../space/guidance_panel/.context/guidance-panel-model.md#formatgroupview) chosen
*And* the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Knowledge Graph app is on, and is the parent
*When* the Person chooses the code [format group](../../../../space/guidance_panel/.context/guidance-panel-model.md#formatgroupview) in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the panel shows code chosen and markdown no longer chosen
*And* the File Explorer lists the session's code files only


#### Scenario: Show the node chosen in the Knowledge Graph app

The person, 2026-12-15: "the KG shouldn't have its own copy of the content viewer; this IS the content viewer; just scope to node(s) not files".

*Given* the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) shows the Knowledge Graph app and the Content Viewer, each a [pane](../../../../harness/panes/.context/panes-model.md#pane)
*And* *add_book_to_cart_story.test.md* holds the scenario *Add a book in stock* on its lines 42 to 53  
  *And* the Knowledge Graph app is the parent, which the Content Viewer follows  
*When* the Person presses the scenario *Add a book in stock* in the Knowledge Graph app's tree
*Then* the Content Viewer shows that scenario alone: the name of its file, then lines 42 to 53 rendered as a page, with Source a press away
*And* it shows the rules that scenario runs above its lines, each coloured by what it found
*But* the Knowledge Graph app draws no source of its own


#### Scenario: Show everything below a chosen epic or story

The person, 2026-12-15: "callouts still don't work for the KG, FIX". Changed 2026-12-17 (card 2dc248f02571, review of c4f072ef9c9d): the graph answers a node named by its heading alone with its whole part, everything below the heading up to the next as high, with its text and folds (`NodeSource.whole_part`, from the sections the graph keeps on the node's own File node), so the Content Viewer neither slices the file nor matches a heading's text: `harness/graph/node_source_spec.py`.

*Given* the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) shows the Knowledge Graph app and the Content Viewer, each a [pane](../../../../harness/panes/.context/panes-model.md#pane)
*And* the graph names an epic and a story of *story-map.md* by the line of its heading  
  *And* the Knowledge Graph app is the parent, which the Content Viewer follows  
*When* the Person presses the epic *Fill Cart* in the Knowledge Graph app
*Then* the Content Viewer shows the story map from that epic's heading up to the next epic, rendered
*And* each story with a link in it carries the callout it has in the whole file
*But* a story shows only its own line and the text under it


#### Scenario: Open a callout on a chosen node's line

The person, 2026-12-15: "callouts work when file viewer is open; file viewer opens in markdown; kg in markdown; these should be consistent".

*Given* line 31 of *story-map.md*, the story *Add Book To Cart*, links to *add_book_to_cart_story.test.md*
*When* the Person presses the story *Add Book To Cart* in the Knowledge Graph app's tree
*Then* the Content Viewer shows line 31 rendered, with the callout that line has in the whole file
*When* the Person presses that callout
*Then* the section it names opens in place under the line


#### Scenario: Mark the lines a broken rule names on a chosen node

*Given* the Content Viewer shows the scenario *Add a book in stock* rendered, which breaks a rule
*When* the Person presses that rule above its lines
*Then* the Content Viewer shows the scenario's lines as source, under the numbers the file gives them, with the lines the rule names marked and Fix this one offered


#### Scenario: Show part of a file that renders only whole

*Given* a chosen node covers some lines of a JSON or HTML file, which are no document of their own
*When* the Content Viewer shows it
*Then* it shows those lines in the source view, with no Rendered toggle


#### Scenario: Show several chosen nodes, each as a part of its own

*Given* the Content Viewer shows the scenario *Add a book in stock*, chosen in the Knowledge Graph app
*When* the Person presses the scenario *Cart total follows the quantity* of *change_cart_line_quantity_story.test.md* with Ctrl held
*Then* the Content Viewer shows both scenarios, *Add a book in stock* first, each with its own file's name, its rules and its lines
*When* the Person presses *Add a book in stock* without Ctrl
*Then* the Content Viewer shows *Add a book in stock* alone


#### Scenario: Show the node chosen in the File Explorer's graph list

*Given* the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is the Parent and lists the session's graph, and the Content Viewer is on beside it
*When* the Person presses the scenario *Add a book in stock* there
*Then* the Content Viewer shows it as it shows the same scenario pressed in the Knowledge Graph app
*And* both trees mark it as the one chosen


#### Scenario: Open the whole file of a node

*Given* the Content Viewer shows the scenario *Add a book in stock*, lines 42 to 53 of *add_book_to_cart_story.test.md*
*When* the Person presses Whole file beside that file's name
*Then* the Content Viewer shows the whole of *add_book_to_cart_story.test.md* rendered, with that scenario at the top


#### Scenario: Choose a file after a node

*Given* the Content Viewer shows the scenario *Add a book in stock*
*When* the Person presses *story-map.md* in the File Explorer's list
*Then* the Content Viewer shows the whole of *story-map.md*
*But* no longer the scenario, and neither tree marks a node as chosen


#### Scenario: Turn the Content Viewer on for a chosen node

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) has the Knowledge Graph app on and the Content Viewer off  
  *And* the Knowledge Graph app is the parent, which the Content Viewer follows  
*When* the Person presses the scenario *Add a book in stock* in the Knowledge Graph app's tree
*Then* the Content Viewer turns on and shows that scenario

#### Scenario: Choose one format at a time on the chat bar while another pane is the parent

*Given* the session graph-fixes is open on the chat bar, with the markdown format group chosen  
*When* the Person chooses the code format group on the chat bar while the Knowledge Graph app is the parent  
*Then* the chat bar and the panel show code chosen and markdown no longer chosen

Decided by the lead, 2026-12-16 (card c4f072ef9c9d): the chat bar's format chips follow the same rule as the guidance panel, because the session decides whether a format is chosen alone from the parent pane (Session.toggle_guidance), not the page that was pressed.


## Story: Show Story Explorer As Pane


#### Scenario: Show the canvas's story explorer as a pane

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories on
*And* the design canvas's version 2 is rendered from the story map
*And* the Story Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the [Story Explorer pane](../../../../space/guidance_panel/.context/guidance-panel-model.md#storyexplorerpane) shows below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) the explorer that version 2 of the canvas renders, the live screen on the left and the story hierarchy on the right
*And* it draws no head of its own


#### Scenario: Keep a step group selected in the explorer on the session

*Given* the [Story Explorer pane](../../../../space/guidance_panel/.context/guidance-panel-model.md#storyexplorerpane) is on, and is the parent
*And* the Knowledge Graph app is on, following it
*And* the scenario *Add One Book* of the story *Add Book To Cart* holds two step groups, the second its When and its Then
*When* the Person selects the second step group of *Add One Book* in the Story Explorer
*Then* the [session](../../../../space/session/.context/session-model.md#session)'s selection holds the When and the Then of *Add One Book*, by their identities
*And* the Knowledge Graph app shows those two steps selected


#### Scenario: Move the explorer to a scenario by its identity, not its name

*Given* the stories *Add Book To Cart* and *Add Book To Wish List* each hold a scenario named *Add One Book*
*And* the Knowledge Graph app is on, and is the parent
*And* the [Story Explorer pane](../../../../space/guidance_panel/.context/guidance-panel-model.md#storyexplorerpane) is on, following it, at the [story place](../../../../space/guidance_panel/.context/guidance-panel-model.md#storyplace) of *Add Book To Cart*'s *Add One Book*
*When* the Person selects *Add Book To Wish List*'s *Add One Book* in the Knowledge Graph app
*Then* the Story Explorer moves to *Add One Book* under *Add Book To Wish List*
*But* not to the scenario of the same name under *Add Book To Cart*


## Story: Show KG App As Pane


#### Scenario: Show the Knowledge Graph app under the panel with the panel's practices

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on and UX, DDD and BDD off
*And* the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the Knowledge Graph app shows below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) the practice trees of Stories and Clean Engineering only, the practices the panel has on
*But* it draws no Filters button, no site navigation and no list of connectors, no source of a node, which the Content Viewer shows, no practice, pattern, node type or rules list, no Violations switch, no session choice, no failure toasts and no sync bar of its own


#### Scenario: Load the graph of the session the panel switches to

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open
*And* the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, showing the graph of graph-fixes
*When* the Person switches to the repo's main session in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the Knowledge Graph app shows the graph of the main session

#### Scenario: The page loads again in full when the code it is served from changes

*Given* the guidance page is open with the Knowledge Graph app as a pane, served from the worktree the cdd server serves  
*When* the worktree moves to another commit, which changes many of the page's files at once, as a hot deploy does  
*Then* the page loads again in full once, after its files stop changing, and every pane runs the new code  
  *But* no changed part of the page is swapped into the page while it runs, which stopped a pane whose hooks changed with 'Should have a queue'


## Story: Show Design Canvas As A Pane


#### Scenario: Frame the design canvas under the panel

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and UX on
*And* version 2 of the design canvas is published, and can be framed
*And* the [UX Mockup](../../../../cdd_guidance/practices/ux/.context/ux-model.md#uxmockupview) [pane](../../../../harness/panes/.context/panes-model.md#pane) is off
*When* the Person turns the UX Mockup pane on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the UX Mockup pane shows version 2 of the design canvas below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel), framed in the pane


#### Scenario: Open a canvas that cannot be framed in its own window, synced the same way

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and UX on
*And* version 2 of the design canvas is published, and cannot be framed
*And* the Story Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, and is the parent, with the scenario *Add One Book* selected, which the *Cart* screen shows
*When* the Person turns the [UX Mockup](../../../../cdd_guidance/practices/ux/.context/ux-model.md#uxmockupview) pane on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel), following the parent
*Then* version 2 of the design canvas opens in a window of its own
*And* that window shows the *Cart* screen, playing *Add One Book*, as a framed canvas would
