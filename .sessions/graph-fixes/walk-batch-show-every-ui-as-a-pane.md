# Walk batch: Show Every UI As A Pane

Increment 1, epic *Interact With Generated Content Using Guidance Panel*, sub-epic *Arrange Panes › Show Every UI As A Pane*, with *Show Node Editor As Pane* from *Edit Nodes In Practice Windows*.
Answer each with **pass**, **fail** (and what you saw) or **can't check**.

The scenarios use bookshop examples this repository does not hold. Each check below names a real node to use instead.

**Set up once:** the graph-fixes page, with the Knowledge Graph, File Explorer and Content Viewer on, Stories on, and **Discovery and Specification both on**.

**The two stories to use**, both in the Knowledge Graph under *Interact With Generated Content Using Guidance Panel*:

- **Toggle Formats**, under *Filter All UIs By Format*. It has a link, so it has a callout, and four scenarios.
- **Toggle Pane On Or Off**, under *Arrange Panes › Choose Panes To Show*. It has five scenarios.

| # | Story | Scenario | Status |
|---|---|---|---|
| 4.1 | Show File Explorer And Content Viewer As Panes | Show the file list and the open files as two panes | pass |
| 4.2 | same | Choose several formats while the File Explorer is the parent | fail, 2026-12-17: code cannot be set off, so the rest is not checked yet |
| 4.3 | same | Choose one format at a time while another pane is the parent | **waiting on you** |
| 4.4 | same | Show the node chosen in the Knowledge Graph app | **waiting on you** |
| 4.5 | same | Show everything below a chosen epic or story | **waiting on you** |
| 4.6 | same | Open a callout on a chosen node's line | **waiting on you** |
| 4.7 | same | Mark the lines a broken rule names on a chosen node | **waiting on you** |
| 4.8 | same | Show several chosen nodes, each as a part of its own | **waiting on you** |
| 4.9 | same | Show the node chosen in the File Explorer's graph list | **waiting on you** |
| 4.10 | same | Open the whole file of a node | **waiting on you** |
| 4.11 | same | Choose a file after a node | **waiting on you** |
| 4.12 | same | Turn the Content Viewer on for a chosen node | **waiting on you** |
| 4.13 | Show KG App As Pane | Show the Knowledge Graph app under the panel with the panel's practices | **waiting on you** |
| 4.14 | same | Load the graph of the session the panel switches to | **waiting on you** |
| 4.15 | Show Node Editor As Pane | The Node Editor turned on with no node chosen asks for one | **waiting on you** |
| 4.16 | same | Edit on a node in any pane shows it in the Node Editor | **waiting on you** |
| 4.17 | same | The Node Editor edits the node chosen last in any pane | **waiting on you** |
| 4.18 | Show Story UI As Pane | Show the Story UI under the panel without its own filters | known gap: it still draws its own format toggles and ticket scope switch (card dd89d47d9438) |

---

## Files and content

### 4.1 Show the file list and the open files as two panes

- *Given* the File Explorer and the Content Viewer are both on
- *When* you open the guidance page
- *Then* the File Explorer shows the session's files and opens no file itself
- *And* the Content Viewer shows only the open files, or the nodes chosen, beside it
- *But* neither pane draws stage, practice or format toggles, a Rules toggle or a failure band of its own

**How to check:** reload the page, then press any file in the File Explorer. It should open in the Content Viewer only.

### 4.2 Choose several formats while the File Explorer is the parent

- *Given* markdown is chosen and the File Explorer is the parent
- *When* you choose code in the guidance panel
- *Then* markdown and code both show chosen
- *And* the File Explorer lists the markdown files and the code files

**How to check:** press the toggle in the File Explorer's title until it says Parent, then press the code format beside **M↓** in the panel. Use the File Explorer's List tab to see the files.

### 4.3 Choose one format at a time while another pane is the parent

- *Given* markdown is chosen and the Knowledge Graph is the parent
- *When* you choose code in the guidance panel
- *Then* code shows chosen and markdown no longer does
- *And* the File Explorer lists code files only

**How to check:** choose only markdown again, make the Knowledge Graph the parent, then press code. **Put markdown back on afterwards**, since the checks below need it.

### 4.4 Show the node chosen in the Knowledge Graph app

- *Given* the Knowledge Graph and the Content Viewer are on
- *When* you press a scenario in the Knowledge Graph
- *Then* the Content Viewer shows that scenario alone: its file's name, then its lines rendered, with Source a press away
- *And* the rules it runs show above its lines, each coloured by what it found
- *But* the Knowledge Graph draws no source of its own

**How to check:** press Toggle Pane On Or Off › **Turn a pane on from the panel**.

### 4.5 Show everything below a chosen epic or story

- *When* you press an epic in the Knowledge Graph
- *Then* the Content Viewer shows the story map from that epic's heading up to the next epic, rendered
- *And* each story with a link carries its callout
- *But* a story shows only its own line and the text under it

**How to check:** press the epic **Arrange Panes**, then the story **Toggle Formats**.

### 4.6 Open a callout on a chosen node's line

- *When* you press a story that links to its scenarios file
- *Then* its line shows with the callout it has in the whole file
- *When* you press that callout
- *Then* the section it names opens in place under the line

**How to check:** press the story **Toggle Formats**, then its callout in the Content Viewer.

### 4.7 Mark the lines a broken rule names on a chosen node

- *Given* the Content Viewer shows a node that breaks a rule, rendered
- *When* you press that rule above its lines
- *Then* its lines show as source, numbered as in the file, with the lines the rule names marked and Fix this one offered

**How to check:** press any scenario with a violation count in the Knowledge Graph, then the coloured rule above its lines. Don't press Fix this one, because it sends work to a chat.

### 4.8 Show several chosen nodes, each as a part of its own

- *Given* the Content Viewer shows one scenario
- *When* you press a second scenario, from another file, with Ctrl held
- *Then* both show, the first one first, each with its own file name, rules and lines
- *When* you press the first one without Ctrl
- *Then* it shows alone

**How to check:** press **Turn a pane on from the panel** (Toggle Pane On Or Off), then Ctrl-press **Make one chosen format the master** (Toggle Formats).

### 4.9 Show the node chosen in the File Explorer's graph list

- *When* you press a scenario in the File Explorer's graph list
- *Then* the Content Viewer shows it just as it does when you press it in the Knowledge Graph
- *And* both trees mark it as chosen

**How to check:** open the File Explorer's **Graph** tab and press **Turn a pane off from its title**. The last step may fail for the same cause as 3.7 (card 9a1f2d152e84), so say whether the Knowledge Graph marks it.

### 4.10 Open the whole file of a node

- *Given* the Content Viewer shows one scenario
- *When* you press **Whole file** beside its file's name
- *Then* the whole file shows rendered, with that scenario at the top

**How to check:** use **Turn a pane off from its title**, which is not the first scenario in its file.

### 4.11 Choose a file after a node

- *Given* the Content Viewer shows a scenario
- *When* you press a file in the File Explorer
- *Then* the Content Viewer shows that whole file
- *But* no longer the scenario, and neither tree marks a node as chosen

**How to check:** press `.context/story-map.md` in the File Explorer's Folders tab.

### 4.12 Turn the Content Viewer on for a chosen node

- *Given* the Knowledge Graph is on and the Content Viewer is off
- *When* you press a scenario in the Knowledge Graph
- *Then* the Content Viewer turns on and shows it

**How to check:** close the Content Viewer with its ✕, then press any scenario.

---

## Knowledge Graph as a pane

### 4.13 Show the Knowledge Graph app under the panel with the panel's practices

- *Given* Stories and Clean Engineering are on, and UX, DDD and BDD are off
- *When* you open the guidance page
- *Then* the Knowledge Graph shows the trees of Stories and Clean Engineering only
- *And* it keeps its site navigation and its list of connectors behind one Filters button
- *But* it draws no practice, pattern, node type or rules list, no Violations switch, no session choice and no sync bar of its own

**How to check:** turn **CE** on in the panel and reload. Say if there is no Filters button.

### 4.14 Load the graph of the session the panel switches to

- *Given* the Knowledge Graph shows the graph of graph-fixes
- *When* you switch to the repo's main session in the guidance panel
- *Then* the Knowledge Graph shows the graph of the main session

**How to check:** use the session picker at the top left. The first read of another session can take a minute or more. Switch back to graph-fixes afterwards.

---

## Node Editor as a pane

Nothing in 4.15 to 4.17 saves an edit. I left out "A child added in the Node Editor shows in the Knowledge Graph": adding an epic, story and scenario in 3.8 wrote them under the wrong epic, and that is not fixed yet (card d14c73431a2e). **Please don't add a child until it is.**

### 4.15 The Node Editor turned on with no node chosen asks for one

- *Given* no node is chosen in any pane
- *When* you turn the Node Editor on
- *Then* it says to choose a node in any pane, and shows no box

**How to check:** reload the page first, so nothing is chosen.

### 4.16 Edit on a node in any pane shows it in the Node Editor

- *Given* the Node Editor is off
- *When* you press Edit on a story in the File Explorer's graph list
- *Then* the Node Editor turns on and shows that story with the values it holds
- *But* it shows no box for a value the page cannot read, and offers no Remove

**How to check:** close the Node Editor, then press Edit on **Toggle Formats** in the File Explorer's Graph tab.

### 4.17 The Node Editor edits the node chosen last in any pane

- *Given* the Node Editor shows Toggle Formats
- *When* you press an epic in the Knowledge Graph
- *Then* the Node Editor shows that epic in place of Toggle Formats

**How to check:** press the epic **Arrange Panes**.

---

## Not in this batch

| Scenario | Why |
|---|---|
| Narrow the Story UI to the ticket with Active session only in the panel | I found no Active session only switch in the live panel's code |
| Show part of a file that renders only whole | needs a node that covers part of a JSON or HTML file, and I have not found one to name |
| Choose one format at a time on the chat bar while another pane is the parent | happens on the chat bar, so it goes with the chat bar batch |
| The page loads again in full when the code it is served from changes | happens only when the live checkout moves to another commit |
| A child added in the Node Editor shows in the Knowledge Graph | waits on card d14c73431a2e |
| A read again that fails after a Node Editor edit is told beside Saved | needs the read to fail, so it waits until the end with 3.5 |

Every result is also kept in `manual-walk-increment-1.md` beside this file.
