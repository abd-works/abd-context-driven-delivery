# Walk report: Show Every UI As A Pane, scenarios 4.2 to 4.17

Walked by the robot Walker (card 2e8a4d322bb1) on 2026-12-17, on the live page `http://127.0.0.1:6173/?project=C%3A%5Cdev%5Cabd-cdd-graph-fixes`, session graph-fixes, in a browser tab of its own at 1440 x 900. Each Given, When and Then was done by hand as a person would, with a screenshot after it, judged against the step's words. The scenarios and the real nodes used are in [walk-batch-show-every-ui-as-a-pane.md](walk-batch-show-every-ui-as-a-pane.md).

**Setup as found:** Discovery, Specification and Implementation on, Hardening off; Stories on, DDD, UX, CE and BDD off; formats markdown and code on; Knowledge Graph (Parent), File Explorer (Child) and Content Viewer (Child) on, Node Editor off.

![setup](walk-screens/0.00-setup.jpg)

## Summary

| # | Scenario | Verdict | Walked on |
|---|---|---|---|
| 4.4 | Show the node chosen in the Knowledge Graph app | pass; the rule colouring could not be checked on that node (every rule unchecked or AI-judged) | before 42733fd4b |
| 4.5 | Show everything below a chosen epic or story | pass once the Knowledge Graph was made the parent; as a child, pressing an epic showed nothing in the Content Viewer | 42733fd4b |
| 4.6 | Open a callout on a chosen node's line | pass | 42733fd4b |
| 4.7 | Mark the lines a broken rule names on a chosen node | pass (on a sub-epic; no scenario had a violation); the node took about 30 s to open | 42733fd4b |
| 4.8 | Show several chosen nodes, each as a part of its own | pass | 42733fd4b |
| 4.9 | Show the node chosen in the File Explorer's graph list | pass; the Knowledge Graph child marks the node but does not open its tree to show it | ba5c5f883 |
| 4.10 | Open the whole file of a node | pass | ba5c5f883 |
| 4.11 | Choose a file after a node | pass | ba5c5f883 |
| 4.12 | Turn the Content Viewer on for a chosen node | **fail** while the Knowledge Graph is a child; pass once it is the parent | ba5c5f883 |
| 4.13 | Show the Knowledge Graph app under the panel with the panel's practices | **fail**: no Filters button; turning CE on took about 2 minutes and the panel stopped answering for a minute after the reload | ba5c5f883 |
| 4.14 | Load the graph of the session the panel switches to | pass | ba5c5f883 |
| 4.15 | The Node Editor turned on with no node chosen asks for one | pass; it took 15 to 20 s to turn on | ba5c5f883 |
| 4.16 | Edit on a node in any pane shows it in the Node Editor | **fail in part**: it shows the name only, then "StoryNodeNotFound: there is no story named toggle-formats" | ba5c5f883 |
| 4.17 | Choosing a node in any pane shows it in the Node Editor | pass; the File Explorer child did not mark the node the Knowledge Graph parent chose | ba5c5f883 |
| 4.3 | Choose one format at a time while another pane is the parent | pass (code now sets off: the format fix works) | ba5c5f883 (holds 42733fd4b) |
| 4.2 | Choose several formats while the File Explorer is the parent | pass, slow (each press 20 to 50 s to show) | ba5c5f883 (holds 42733fd4b) |

**Across the walk:**

- **The Content Viewer and the Node Editor follow only the parent pane.** 4.4, 4.5 and 4.12 do not say the Knowledge Graph must be the parent, and with it a child, pressing a node in it showed nothing in the Content Viewer.
- **The sync toggles briefly show two parents.** Making one pane the parent left the other saying Parent for up to a minute (4.5, 4.12, 4.2). A press sometimes changed nothing, and the next press then moved two steps.
- **Window sync, Knowledge Graph and File Explorer (ba5c5f883):** with the File Explorer the parent, the Knowledge Graph child marks the node, about 10 s later, without opening its tree to show it (4.9). With the Knowledge Graph the parent, the File Explorer child marked the node in 4.12 but not in 4.17.
- **Slow calls, each over 10 seconds:**
  - `session.guidance_selection_after`, `session.graph_trees` and `session.listed_files` were each "still running after 60 s", several times;
  - a practice toggle (CE) took about 2 minutes to show;
  - format and sync presses took 20 to 50 s;
  - opening a branch in either tree took 15 to 30 s, and some branches showed only their "rules" child until closed and opened again;
  - the Node Editor took about 30 s to read an epic.
- **Two epics show twice** in the File Explorer's graph list after ba5c5f883: "Interact With Knowledge Graph Using Ui Components" and "Explore Stories In Story Ui". The Knowledge Graph and the File Explorer also give different violation counts for one node (Arrange Panes: 1 and 70).

---

## Files and content

### 4.4 Show the node chosen in the Knowledge Graph app

Node used: Toggle Pane On Or Off › Turn a pane on from the panel. Walked before the lead deployed 42733fd4b.

| Step | Verdict | What was seen |
|---|---|---|
| *Given* the Knowledge Graph and the Content Viewer are on | pass | Both panes on; the Content Viewer says "Choose a file." |
| *When* you press a scenario in the Knowledge Graph | pass | The scenario is marked in the tree; the Content Viewer starts "Opening Turn a pane on from the panel…" |
| *Then* the Content Viewer shows that scenario alone: its file's name, then its lines rendered, with Source a press away | pass | Title "Turn a pane on from the panel", the path `story_tests/.../choose_panes_to_show_story.test.md`, Edit, Whole file and the story test link, then Rendered and Source tabs with the scenario's steps rendered and no other scenario. |
| *And* the rules it runs show above its lines, each coloured by what it found | could not check the colouring | Fourteen rule names show above the lines. Every one is either "Not checked yet" (grey outline) or an AI-judged rule (plain, bold), so none has a result to colour. 4.7 checks a node that has one. |
| *But* the Knowledge Graph draws no source of its own | pass | The Knowledge Graph shows only its tree. |

![4.4 given](walk-screens/4.04-step1-given.jpg)
![4.4 when](walk-screens/4.04-step2-when.jpg)
![4.4 then](walk-screens/4.04-step3-then.jpg)
![4.4 rules](walk-screens/4.04-step4-and-rules.png)

**After 4.4 the lead deployed 42733fd4b** and the cdd server restarted (18:41). The tab was reloaded and the Knowledge Graph read again. On the reload the File Explorer was the parent and the Knowledge Graph a child, not as found at the start; the person's page shares these toggles, so the person may have set it.

![after the deploy](walk-screens/0.01-after-deploy-fe-parent.jpg)

### 4.5 Show everything below a chosen epic or story

Nodes used: the sub-epic Arrange Panes, then the story Toggle Formats.

| Step | Verdict | What was seen |
|---|---|---|
| *When* you press an epic in the Knowledge Graph | pass, once the Knowledge Graph was the parent | With the Knowledge Graph a child (as found after the deploy), pressing Arrange Panes marked it in the tree but the Content Viewer stayed on "Choose a file." (first screenshot). I pressed the Knowledge Graph's toggle Child → Off → Parent; for a moment both the Knowledge Graph and the File Explorer said Parent, and the File Explorer changed to Child only at the next press. Pressing Arrange Panes again opened it in the Content Viewer. |
| *Then* the Content Viewer shows the story map from that epic's heading up to the next epic, rendered | pass | Title "Arrange Panes .context/story-map.md", rendered from "(E) Arrange Panes" down to "(S:system) Guidance Panel → Notify Panes Of Change", the last story of Choose Panes To Show; nothing of the next epic. |
| *And* each story with a link carries its callout | pass | The two stories under Arrange Panes that link to their scenarios file in story-map.md, Arrange Board And Details and Arrange Side Panel, each show their callout ("• Arrange Board And Details", "• Arrange Side Panel"); stories with no link show none. |
| *But* a story shows only its own line and the text under it | pass | Pressing Toggle Formats shows only "(S) Person → Toggle Formats" with its callout and the paragraph under it. Its rules above the lines are coloured (green for the ones that passed, plain for the AI-judged ones). |

![4.5 when, Knowledge Graph a child](walk-screens/4.05-step1-when-kg-child.jpg)
![4.5 Knowledge Graph made parent](walk-screens/4.05-kg-made-parent.jpg)
![4.5 when and then](walk-screens/4.05-step1-when.jpg)
![4.5 and, callouts](walk-screens/4.05-step3-and-callouts.jpg)
![4.5 then, ends before the next epic](walk-screens/4.05-step2-then-ends.jpg)
![4.5 but, a story](walk-screens/4.05-step4-but-story.jpg)

### 4.6 Open a callout on a chosen node's line

Node used: the story Toggle Formats.

| Step | Verdict | What was seen |
|---|---|---|
| *When* you press a story that links to its scenarios file | pass | Toggle Formats pressed in the Knowledge Graph. |
| *Then* its line shows with the callout it has in the whole file | pass | "(S) Person → Toggle Formats" with the callout "• Toggle Formats" after it. |
| *When* you press that callout | pass | Pressed "• Toggle Formats". |
| *Then* the section it names opens in place under the line | pass | A box opens under the line: `story_tests/.../toggle-formats/toggle_formats_story.test.md lines 1 to 78`, then its Domain terms and Examples, rendered. |

![4.6 when and then](walk-screens/4.06-step1-when-then.jpg)
![4.6 callout opened](walk-screens/4.06-step3-when-then-callout.jpg)

### 4.7 Mark the lines a broken rule names on a chosen node

Node used: the sub-epic Build Prompt Queue (Queue Prompts For Later), which breaks child-count-fits-layer. After the deploy no scenario in the branches I opened carried a violation count: the counts had fallen from 175 under Interact With Generated Content to 1, and the ones left were on epics and sub-epics. The step's words ask for a node that breaks a rule, which this one is.

| Step | Verdict | What was seen |
|---|---|---|
| *Given* the Content Viewer shows a node that breaks a rule, rendered | pass | Build Prompt Queue rendered; its rules above the lines, child-count-fits-layer in red, the others green or plain. It took about 30 seconds from the press to the lines showing ("Opening Build Prompt Queue…"); opening a branch of the tree took 15 to 25 seconds at this time too. |
| *When* you press that rule above its lines | pass | Pressed child-count-fits-layer. |
| *Then* its lines show as source, numbered as in the file, with the lines the rule names marked and Fix this one offered | pass | The Source tab opens with line numbers from 1226; the message "Line 1226 sub-epic 'Build Prompt Queue': 10 stories (target 2-9)" with a FIX THIS ONE button; line 1226 is marked. Line 1226 of `.context/story-map.md` is the Build Prompt Queue heading. Fix this one was not pressed. |

![4.7 given](walk-screens/4.07-step1-given.jpg)
![4.7 when and then](walk-screens/4.07-step2-when-then.jpg)

### 4.8 Show several chosen nodes, each as a part of its own

Nodes used: Turn a pane on from the panel (Toggle Pane On Or Off, in `choose_panes_to_show_story.test.md`), then Make one chosen format the master (Toggle Formats, in `toggle_formats_story.test.md`).

| Step | Verdict | What was seen |
|---|---|---|
| *Given* the Content Viewer shows one scenario | pass | Turn a pane on from the panel, alone. |
| *When* you press a second scenario, from another file, with Ctrl held | pass | Ctrl-pressed Make one chosen format the master; both are marked in the Knowledge Graph. |
| *Then* both show, the first one first, each with its own file name, rules and lines | pass | "Collapse all · Expand all" appears; the part "Turn a pane on from the panel" with its file, rules and lines comes first, then the part "Make one chosen format the master" with `toggle_formats_story.test.md`, its own rules and its lines. |
| *When* you press the first one without Ctrl | pass | Pressed Turn a pane on from the panel. |
| *Then* it shows alone | pass | Only Turn a pane on from the panel shows; Collapse all and Expand all are gone; only it is marked in the tree. |

![4.8 given](walk-screens/4.08-step1-given.jpg)
![4.8 when, Ctrl](walk-screens/4.08-step2-when-ctrl.jpg)
![4.8 then, both parts](walk-screens/4.08-step3-then-both.jpg)
![4.8 then, both marked](walk-screens/4.08-step3-then-both-marked.jpg)
![4.8 when and then, alone](walk-screens/4.08-step4-5-when-then-alone.jpg)

**Walked on 42733fd4b:** 4.5, 4.6, 4.7 and 4.8 (4.4 on the commit before it). 4.9 was being set up (the File Explorer's Graph tab opened down to Arrange Panes, nothing pressed yet) when the lead announced a second deploy that changes window sync between the Knowledge Graph and the File Explorer, so 4.9 onwards were walked after it.

**Walked on ba5c5f883 from here on** (the lead's second deploy: sub-epic placement, the format chip and change log, and window sync between the Knowledge Graph and the File Explorer). The tab was reloaded and the Knowledge Graph read again first.

On the reload after ba5c5f883 the File Explorer was the parent and the Knowledge Graph a child again, though I had left the Knowledge Graph the parent in 4.5; the toggles are shared with the person's page, so this may be the person's choice. I left it so for 4.9, where it is the case the scenario needs.

![after the second deploy](walk-screens/0.02-after-second-deploy.jpg)

### 4.9 Show the node chosen in the File Explorer's graph list

Node used: Turn a pane off from its title (Toggle Pane On Or Off). File Explorer the parent, Knowledge Graph a child.

| Step | Verdict | What was seen |
|---|---|---|
| *When* you press a scenario in the File Explorer's graph list | pass | The Graph tab opened down to Toggle Pane On Or Off (each branch took 15 to 25 seconds to open) and Turn a pane off from its title pressed; it is marked blue. |
| *Then* the Content Viewer shows it just as it does when you press it in the Knowledge Graph | pass | Same layout as in 4.4: the scenario's name, its file `choose_panes_to_show_story.test.md`, Edit, Whole file, the story test link, its rules, then its lines rendered with Source beside. |
| *And* both trees mark it as chosen | pass, with a gap | The Knowledge Graph (the child) does mark it: once I opened its branch by hand, Turn a pane off from its title is blue. But it did not open its own tree to show it; 18 seconds after the press it still showed only "stories" closed, so a person sees no mark until they open the branch themselves. (Window sync, the lead's extra check: the child marks what the parent selected, yes; it does not bring it into view.) |

![4.9 before](walk-screens/4.09-step0-before.jpg)
![4.9 when and then](walk-screens/4.09-step1-2-when-then.jpg)
![4.9 Knowledge Graph child, not opened](walk-screens/4.09-step3-kg-child-not-opened.jpg)
![4.9 Knowledge Graph child, opened by hand, marks it](walk-screens/4.09-step3-and-kg-child-marks.jpg)

### 4.10 Open the whole file of a node

Node used: Turn a pane off from its title, which is not the first scenario in `choose_panes_to_show_story.test.md`.

| Step | Verdict | What was seen |
|---|---|---|
| *Given* the Content Viewer shows one scenario | pass | Turn a pane off from its title, alone (from 4.9). |
| *When* you press **Whole file** beside its file's name | pass | Pressed Whole file. |
| *Then* the whole file shows rendered, with that scenario at the top | pass | The whole scenarios file renders, scrolled so "Scenario: Turn a pane off from its title" is at the top of the pane, with the end of the scenario before it just above and the scenarios after it below. |

![4.10 given](walk-screens/4.10-step1-given.jpg)
![4.10 when and then](walk-screens/4.10-step2-3-when-then.jpg)

### 4.11 Choose a file after a node

Nodes used: Turn a pane on from the panel pressed in the File Explorer's graph list, then `.context/story-map.md` in its Folders tab.

| Step | Verdict | What was seen |
|---|---|---|
| *Given* the Content Viewer shows a scenario | pass | Turn a pane on from the panel shows; it is marked in the File Explorer's graph list and, about ten seconds later, in the Knowledge Graph (the child) too. |
| *When* you press a file in the File Explorer | pass | On the Folders tab, opened `.context` and pressed `story-map.md` (my first press opened `demos/spider-man-shopping/.context` by mistake, because the Folders list kept an old scroll place; nothing was changed). |
| *Then* the Content Viewer shows that whole file | pass | ".context/story-map.md", "Reading the folds of .context/story-map.md from the session's graph…", then "Story Map — Context-Driven Delivery Framework" rendered from the top of the file. |
| *But* no longer the scenario, and neither tree marks a node as chosen | pass | The scenario is gone from the Content Viewer; no node is blue in the Knowledge Graph or in the File Explorer's graph list. |

![4.11 given](walk-screens/4.11-step1-given.jpg)
![4.11 when](walk-screens/4.11-step2-when.jpg)
![4.11 then](walk-screens/4.11-step3-then.jpg)
![4.11 but](walk-screens/4.11-step4-but-no-tree-marks.jpg)

### 4.12 Turn the Content Viewer on for a chosen node

Toggles before: File Explorer Parent, Knowledge Graph Child, Content Viewer on (Child).

| Step | Verdict | What was seen |
|---|---|---|
| *Given* the Knowledge Graph is on and the Content Viewer is off | pass | Closed the Content Viewer with its ✕; the Content Viewer button in the pane bar goes grey and the two other panes widen. |
| *When* you press a scenario in the Knowledge Graph | pass | The panes had widened, so my press landed on "Keep a pane whose UI the page does not have yet off", a scenario of the same story; it is marked blue. |
| *Then* the Content Viewer turns on and shows it | **fail while the Knowledge Graph is a child** | 18 seconds after the press the Content Viewer was still off. I then made the Knowledge Graph the parent: its toggle went Child → Child (no change at the first press) → Parent at the third press, and for that moment both the Knowledge Graph and the File Explorer said Parent. Pressing Turn a pane on from the panel then turned the Content Viewer on and showed it within 8 seconds, and the File Explorer became Child and marked the same scenario in its graph list (window sync, parent to child: yes). |

Toggles put back after: File Explorer Parent, Knowledge Graph Child, Content Viewer on.

As in 4.5, the Content Viewer follows only the parent pane: a node pressed in a Knowledge Graph that is a child shows nowhere, and the scenarios 4.4, 4.5 and 4.12 do not say the Knowledge Graph must be the parent.

![4.12 given](walk-screens/4.12-step1-given.jpg)
![4.12 when, Knowledge Graph a child](walk-screens/4.12-step2-when-kg-child.jpg)
![4.12 then, no Content Viewer](walk-screens/4.12-step3-then-kg-child-no-viewer.jpg)
![4.12 two parents at once](walk-screens/4.12-two-parents.png)
![4.12 when, Knowledge Graph the parent](walk-screens/4.12-step2-when-kg-parent.jpg)
![4.12 then, Knowledge Graph the parent](walk-screens/4.12-step3-then-kg-parent.jpg)
![4.12 toggles put back](walk-screens/4.12-toggles-put-back.png)

---

## Knowledge Graph as a pane

### 4.13 Show the Knowledge Graph app under the panel with the panel's practices

Practices before: Stories on; DDD, UX, CE and BDD off.

| Step | Verdict | What was seen |
|---|---|---|
| *Given* Stories and Clean Engineering are on, and UX, DDD and BDD are off | pass, but very slow | Pressing CE in the panel did nothing visible: after each of four presses the chip stayed "CE: off" for over a minute. Each press sends `toggle-guidance`; three answered while the chip still said off, and the fourth stayed unanswered for over a minute. About two minutes after the first press CE came on (1391 violations), and the Knowledge Graph showed "session.guidance_selection_after is still running after 60 s". I cannot tell whether my four presses turned it on and off in turn, or whether some presses were lost, because the chip showed none of them until the end. |
| *When* you open the guidance page | pass, very slow | Reloaded. For about a minute the guidance panel's row of stages, practices and formats did not show at all, and the Knowledge Graph said "The guidance panel has not answered its choice of stages, practices and formats, so the graph cannot be read for it. RETRY", with "session.graph_trees is still running after 60 s" and "session.listed_files is still running after 60 s". Then the panel came back with Stories and CE on, and the Knowledge Graph read Clean Engineering ("clean_engineering · code measures") for about three minutes. |
| *Then* the Knowledge Graph shows the trees of Stories and Clean Engineering only | pass | Two trees: "stories 1977" and "clean_engineering 1107". |
| *And* it keeps its site navigation and its list of connectors behind one Filters button | **fail** | There is no Filters button. The Knowledge Graph's title holds only Force reload, its sync toggle (Child) and ✕; the page's text holds no "Filters" and no list of connectors, so the site navigation and connectors are not shown anywhere. |
| *But* it draws no practice, pattern, node type or rules list, no Violations switch, no session choice and no sync bar of its own | pass | None of those show inside the Knowledge Graph pane. |

![4.13 CE pressed, still off](walk-screens/4.13-step0-ce-press-not-on.jpg)
![4.13 given, CE on after two minutes](walk-screens/4.13-step1-given-ce-on-after-2-min.jpg)
![4.13 when, the panel not answering](walk-screens/4.13-step2-when-reload-panel-not-answering.jpg)
![4.13 when, reading Clean Engineering](walk-screens/4.13-step2-when-reading-ce.jpg)
![4.13 then, two trees and no Filters button](walk-screens/4.13-step3-5-then-two-trees-no-filters.jpg)

Practices put back after: CE pressed off; the chip showed off between 20 and 60 seconds later. Stories on, the others off, as before.

### 4.14 Load the graph of the session the panel switches to

| Step | Verdict | What was seen |
|---|---|---|
| *Given* the Knowledge Graph shows the graph of graph-fixes | pass | graph-fixes chosen in the picker; the Knowledge Graph shows "stories 1977" after settling (it took about four minutes after 4.13 to settle, with "Waiting for another change of the graph to finish" and "session.graph_trees is still running after 60 s" on the way). |
| *When* you switch to the repo's main session in the guidance panel | pass | Chose main in the session picker at the top left. The page's address moved to the main checkout (`project=C:\dev\abd-context-driven-delivery`), the panel showed main's own choices (Discovery and Specification on, diagram, markdown and code chosen), and the Knowledge Graph said "Waiting for the guidance panel's choice…". |
| *Then* the Knowledge Graph shows the graph of the main session | pass | After about a minute: "The session's graph was read whole again: the saved graph is in shape 12, not 15", and a stories tree with no violation count; the File Explorer shows "abd-context-driven-delivery · main" with main's five folders. |

Switched back to graph-fixes in the picker at once: the address returned to `C:\dev\abd-cdd-graph-fixes`, the panel to Discovery, Specification and Implementation on, Stories on, markdown and code chosen. After the switch back the Knowledge Graph was the parent and the File Explorer a child (before 4.14 it was the other way round). That is how I found the page at the very start of the walk, so I left it.

![4.14 given](walk-screens/4.14-step1-given.jpg)
![4.14 when](walk-screens/4.14-step2-when.jpg)
![4.14 then, main's graph](walk-screens/4.14-step3-then-main.jpg)
![4.14 switched back](walk-screens/4.14-switched-back.jpg)
![4.14 back on graph-fixes](walk-screens/4.14-back-on-graph-fixes.jpg)

---

## Node Editor as a pane

Nothing was saved, added, renamed, moved or removed in 4.15 to 4.17.

### 4.15 The Node Editor turned on with no node chosen asks for one

| Step | Verdict | What was seen |
|---|---|---|
| *Given* no node is chosen in any pane | pass | Reloaded the page; nothing is marked and the Content Viewer says "Choose a file." |
| *When* you turn the Node Editor on | pass, slow | Pressed Node Editor in the pane bar. Four seconds later it was still "Node Editor: off"; it came on about 15 to 20 seconds after the press, while the Knowledge Graph showed "session.graph_trees is still running after 61 s". |
| *Then* it says to choose a node in any pane, and shows no box | pass | The Node Editor pane says "Choose a node in any pane, or press Edit on one, to edit it here." and shows no box. |

![4.15 given](walk-screens/4.15-step1-given.jpg)
![4.15 when, not on yet](walk-screens/4.15-step2-when-not-yet.jpg)
![4.15 then](walk-screens/4.15-step3-then.jpg)

### 4.16 Edit on a node in any pane shows it in the Node Editor

| Step | Verdict | What was seen |
|---|---|---|
| *Given* the Node Editor is off | pass | Closed it with its ✕; the pane bar shows Node Editor grey. |
| *When* you press Edit on a story in the File Explorer's graph list | pass | Opened the Graph tab down to Toggle Formats and pressed its Edit. On the way, two branches (Interact With Generated Content Using Guidance Panel, then Filter All UIs By Format) showed only their "rules" child for 60 seconds and more, and showed their children only after I closed and opened them again. |
| *Then* the Node Editor turns on and shows that story with the values it holds | **fail in part** | The Node Editor turns on within ten seconds with "Edit Toggle Formats" and a Rename box holding "Toggle Formats", and "Add Child To Toggle Formats +". The rest of its values never came: "Reading the story…" still showed 55 seconds after the press. |
| *But* it shows no box for a value the page cannot read, and offers no Remove | pass | Its only box is Rename; its buttons are the sync toggle, ✕, + and Scenario (add). No Remove. |

![4.16 given](walk-screens/4.16-step1-given.jpg)
![4.16 branch showing only rules](walk-screens/4.16-fe-branch-only-rules.jpg)
![4.16 branch showing only rules, again](walk-screens/4.16-fe-branch-only-rules-2.jpg)
![4.16 before Edit](walk-screens/4.16-step2-before-edit.jpg)
![4.16 when and then](walk-screens/4.16-step2-3-when-then.jpg)
![4.16 still reading after 55 s](walk-screens/4.16-step3-still-reading-55s.jpg)

**4.16, what the Node Editor said in the end:** about two minutes after the press it gave up with "Could not read the story: cdd story.show failed: StoryNodeNotFound: there is no story named toggle-formats on this story map", listing the map's top-level epics, and a Try again button. Toggle Formats is a story under the sub-epic Filter All UIs By Format, so the Node Editor looked for it at the top of the map instead of by its path. I did not press Try again.

![4.16 could not read the story](walk-screens/4.16-step3-could-not-read-story.jpg)

### 4.17 Choosing a node in any pane shows it in the Node Editor

| Step | Verdict | What was seen |
|---|---|---|
| *Given* the Node Editor is on | pass | Still on from 4.16, showing Toggle Formats with its read error. The Knowledge Graph is the parent, the File Explorer a child. |
| *When* you press the epic Arrange Panes in the Knowledge Graph | pass | Opened Story Map, then Interact With Generated Content Using Guidance Panel, and pressed Arrange Panes (a sub-epic). |
| *Then* the Node Editor shows Arrange Panes | pass | Within 12 seconds "Edit Arrange Panes" with "Reading the epic…"; about 30 seconds later all its values: node id `stories:SubEpic::context:Arrange Panes`, name, type Epic, path `interact-with-generated-content-using-guidance-panel/arrange-panes`, file `.context/story-map.md`, description, Epics and Stories. The Content Viewer, a child, showed it too. |

Window sync, as the lead asked (ba5c5f883): the File Explorer, a child, did **not** mark Arrange Panes. 45 seconds after the press it still marked Toggle Formats, which I had pressed Edit on in 4.16. In 4.9 the other way round (File Explorer parent, Knowledge Graph child), the child did mark the parent's node. Also seen: the Knowledge Graph gives Arrange Panes 1 violation while the File Explorer's graph list gives it 70.

Nothing was changed in the Node Editor: Save, Edit field, Move story tests and the add buttons were not pressed.

![4.17 given](walk-screens/4.17-step1-given.jpg)
![4.17 when](walk-screens/4.17-step2-when.jpg)
![4.17 then](walk-screens/4.17-step3-then.jpg)
![4.17 File Explorer child still marks Toggle Formats](walk-screens/4.17-fe-child-not-marked.jpg)

---

## Formats (walked last, on ba5c5f883, which holds the format fix 42733fd4b)

The fix 42733fd4b was on the page for both scenarios, with no way round: Discovery, Specification and Implementation all stayed on, as the person had them. I pressed code through off, on and off, a screenshot at each press:

| Press | Before | After | Time to show |
|---|---|---|---|
| 1 | markdown and code both chosen, code "Master" | code **off** ("code: Off … press to choose it"); markdown alone, Master; Stories' count fell from 2034 to 78 | under 15 s |
| 2 | markdown alone, Knowledge Graph the parent | code **Master** and markdown **off** (this is 4.3) | under 15 s |
| 3 | code alone, Master ("press to set it off") | code **off**, no format chosen | under 15 s |

So code can now be set off: the fault the person found ("cant toggle code off") is gone. The chip has no separate "on" state while one pane is the parent: a press on an off format makes it Master and, with the Knowledge Graph the parent, sets the other format off.

The File Explorer's List shows every file while **All files** is chosen in the panel, whatever the formats (9310 files of 34 kinds after press 2). To see the formats at work I chose **▤ Session files** for 4.3 and 4.2, and chose All files again afterwards.

![press 0, before](walk-screens/4.02-press0-before-md-and-code.jpg)
![press 1, code off](walk-screens/4.02-press1-code-off.jpg)
![press 2, code on, markdown off](walk-screens/4.03-press2-code-on-md-off.jpg)
![press 3, code off, none chosen](walk-screens/4.0x-press3-code-off-none-chosen.jpg)

### 4.3 Choose one format at a time while another pane is the parent

| Step | Verdict | What was seen |
|---|---|---|
| *Given* markdown is chosen and the Knowledge Graph is the parent | pass | After press 1: markdown alone, Master; Knowledge Graph Parent, File Explorer Child. |
| *When* you choose code in the guidance panel | pass | Press 2. |
| *Then* code shows chosen and markdown no longer does | pass | "code: Master … the format the others follow"; "markdown: Off". |
| *And* the File Explorer lists code files only | pass | With Session files chosen the List holds 318 files: 278 `.py` and 40 `.ts`, nothing else. With All files chosen it lists every file (as above). The List said "Filtering by the new selection…" for over a minute before it showed, with "session.listed_files is still running" in the Knowledge Graph. |

![4.3 list filtering over a minute](walk-screens/4.03-list-filtering-60s.jpg)
![4.3 code files only](walk-screens/4.03-and-list-code-only.jpg)

### 4.2 Choose several formats while the File Explorer is the parent

| Step | Verdict | What was seen |
|---|---|---|
| *Given* markdown is chosen and the File Explorer is the parent | pass, slow | Pressed markdown (on after about 30 s), then the File Explorer's toggle Child → Off → Parent; each press took 20 to 50 seconds to show. For about a minute **both** the Knowledge Graph and the File Explorer said Parent, as in 4.5 and 4.12. |
| *When* you choose code in the guidance panel | pass, slow | Pressed code. Nothing showed for 25 seconds; code showed chosen about 45 seconds after the press. Meanwhile the Knowledge Graph turned to Child, leaving the File Explorer the one parent. |
| *Then* markdown and code both show chosen | pass | "markdown: Master at Discovery and Specification", "code: Master at Implementation". |
| *And* the File Explorer lists the markdown files and the code files | pass | With Session files chosen the List holds 521 files: 203 `.md`, 278 `.py` and 40 `.ts`. |

![4.2 given](walk-screens/4.02-step1-given-md-fe-parent.jpg)
![4.2 when, then and and](walk-screens/4.02-step2-4-when-then-and-md-and-code.jpg)

Put back after: markdown and code both chosen, All files chosen, Stories on and the other practices off, File Explorer Parent, Knowledge Graph Child, Content Viewer Child, session graph-fixes. One difference from how I found it: markdown is now Master at Discovery and Specification and code at Implementation; at the start markdown was Master at Discovery only and code Master at the other stages.
