# Story map redundancy analysis (2026-12-06)

Analysis only: no change has been made to `.context/story-map.md` or `.context/thin-slice.md`.

**The vision.** A person has one or more windows open, each of one kind: a practice window (a practice explorer), a file window (the File Explorer or the Content Viewer), a knowledge graph window, or a violations window (the violations report). Clicking an edge link in any window opens a new window on the node at the other end. The person names one window as the parent, and navigating the parent navigates or filters every child window, whatever kind each one is. Filtering, comments, violations and the fidelity, format and practice choice are global functions: each applies to every open window, not to one app.

So any story that names one app (Files App, Graph App, Story UI, class box) for a behaviour that is now a window behaviour or a global function is redundant. The graph-first increments make four behaviours generic:

| Generic behaviour | New story that holds it |
|---|---|
| **Filtering** works the same in every UI and follows the UI that drives the others | *Filter Fidelity Format And Practice Across All UIs*, *Select Parent UI To Drive Synchronization*, *Filter Other Practice Node Children To Items Linked To Parent UI Selected Node* |
| **Opening a class (or any node)** is a practice explorer opened from an edge in another explorer; there are no class boxes | *Link To Other Nodes In Open Practice Explorer*, *Display Node In Practice Explorer From Explorer Selection* |
| **Comments** go on any node, edge or part of any UI | *Add Comment To Node Or Edge In Any UI* and the other Send Comments To Chat stories |
| **Linking** happens the same way in every practice explorer; UX or stories-to-code links are not special | *Link To Other Nodes In Open Practice Explorer*, *Filter Node Children To Edges From Selected Node In Explorer UI* |

## 1. Stories to take out of Built

These are built today, but each is one app's copy of a generic behaviour above. When the graph-first increments land, the generic story replaces them. Take them off Built and either retire them or keep them only as examples on the generic story.

**Filtering (replaced by Synchronize Across UIs)**

| Story | Where it sits now |
|---|---|
| Filter Files By Format In Files App | Filter Files In Files App |
| Toggle Practice In Files App | Filter Files In Files App |
| Keep Chat Bar Practices In Sync | Filter Files In Files App |
| Follow Chat Bar Selection In Files App | Filter Files In Files App |
| Show Stages In Files App And Chat Bar | Filter Files In Files App |
| Filter Graph Like The File List | Switch Files App Between Files And Graph |
| Filter Graph By Node Type And Connector In Files App | Explore Graph In Files App |
| Show Only Violating Nodes In Files App | Review Graph Violations In Files App |
| Filter By Practice, Filter By Node Type, Filter By Connector, Show Only Violations, Filter Violations By Rule, Select All Or No Filter Choices | Filter Graph In Graph App (the whole sub-epic) |
| Filter Graph To Ticket Scope, Filter Graph To Ticket Practices, Show Board's Active Ticket In Graph | Integrate Practice Content Editor Apps On Board |
| Load Session Folders In Graph, Follow Last Activated Session, Show Board's Active Ticket In Story UI | Integrate Practice Content Editor Apps In Chat Bar |

The board and chat bar driving another app is *Select Parent UI To Drive Synchronization* with the board or chat bar as the parent.

**Tree browsing and links (replaced by Edit Node In Practice Explorer)**

| Story | Where it sits now |
|---|---|
| Expand Practice Tree, Follow Relationships Under Node | Explore Graph In Graph App |
| Expand Practice Tree In Files App, Follow Relationships Under Node In Files App | Explore Graph In Files App |
| Trace Story Through Artifacts | Integrate Practice Content Editor Apps In Chat Bar |
| Follow Links From A Context To Its Models | Draw Linked Models On The Canvas |

The Graph App and the Files App each have their own copy of the same tree. The old Complete Graph-First Architecture increment already listed *Follow Relationships Under Node*, *Follow Relationships Under Node In Files App* and *Filter Graph By Node Type And Connector In Files App* as retired; that list went with the increment and should be carried over.

**Violations shown in a UI (one generic story per mechanic)**

| Story | Duplicate of |
|---|---|
| See Rules Under Node In Files App | See Rules Under Node (Graph App) |
| Open Violation In Files App Source | Open Violation In Source (Graph App) |
| Fix Graph Violations From Files App | Fix Graph Violations (Check Work In Generate) and Correct Violations (new) |

**Comments (replaced by Send Comments To Chat)**

| Story | Where it sits now |
|---|---|
| Comment On A Story Card | Change Stories From Canvas And Story UI |
| Comment On A Story In Story UI | Change Stories From Canvas And Story UI |

*Mark File Comment Processed*, *Clear Processed File Comments*, *Show Changed File After Comment* and *Show AI Changes As Diff* are not app-specific in what they do. They stay built, but they move with the comment stories into the generic sub-epic, with "File" taken out of their names.

## 2. Stories not built yet that are redundant

None of these is in an increment. Delete them, or merge them into the generic story named.

| Story or sub-epic | Why | Generic story |
|---|---|---|
| **Read Classes In Class Boxes** (all 9 stories, including Read Class Box Links From Graph Edges) | Class boxes are gone | Link To Other Nodes In Open Practice Explorer |
| See Node Edges And Facts | Showing a node's links in the graph window | Display Node In Practice Explorer From Explorer Selection |
| Follow Story Steps To Code, Open Story Test Lines From Graph Nodes | Linking from a step to its code is an edge link like any other | Link To Other Nodes In Open Practice Explorer |
| Render Node With Its Kind Component | Duplicate | Refactor KG App To Use Practice Model Shaped UI Components |
| Create Node Through Graph Tools, Edit Node Live Through Graph Tools (Change Nodes Through Graph Tools) | Duplicate | Add Edit Delete And Move Practice Graph Node |
| Validate File Or Folder From File Menu, Display Violations Of File Or Folder | Violations shown in one app | Get Rule Violations, shown in any UI |

The old Complete Graph-First Architecture increment also left its other stories on the map without an increment:

- Fill Scaffold Nodes With AI, Generate Code From Nodes, Generate Documents From Nodes, Generate Typescript Components From Nodes (in Produce Formal Artifacts)
- the six Record Graph Changes stories
- Report Often-Changed Modules Many Import

Generate Structure Using Node Tools and the Generate Base UI Components stories cover part of the first group. Decide whether the rest go into a new increment or come off the map.

## 3. Epics and sub-epics to shuffle

### Bring the UI epics under Interact With Knowledge Graph Using UI Components

Today the generic UI behaviour sits in Interact With Knowledge Graph Using UI Components. Each app's copy sits in its own epic: Review Generated Work In File Viewer, Explore Graph In Graph App, Filter Graph In Graph App, Review Violations In Graph App, and Explore Stories In Story UI. Shaped around windows, the epic's sub-epics follow what a person does with them: open windows, drive the children from a parent, use the global functions, and edit nodes.

| Sub-epic of Interact With Knowledge Graph Using UI Components | Holds | Takes in |
|---|---|---|
| Open Practice, File And Graph Windows | Render Practice Graph In Practice Explorer; Link To Other Nodes In Open Practice Explorer (opening a new window from an edge link); Display Node In Practice Explorer From Explorer Selection | Expand Practice Tree (Graph App and Files App), Open Node Source, Open Several Files From Graph Nodes, Switch Files App To Graph View |
| Drive Child Windows From A Parent | Enable Or Disable Synchronization Across UIs; Select Parent UI To Drive Synchronization; Filter Node Children To Edges From Selected Node In Explorer UI; Filter Other Practice Node Children To Items Linked To Parent UI Selected Node; Sync And Filter Across Stories UX And Clean Engineering Practice Views | Follow Chat Bar Selection In Files App, and the board and chat bar stories that drive the Graph App and Story UI, as examples of a parent |
| Filter Every Open Window | Filter Fidelity Format And Practice Across All UIs; Sync Filters With Practice Explorer And Other Open UIs | every filter story from Section 1 that stays, as an example |
| Comment On Any Window | Add, Edit and Delete Comment On Node Or Edge; Send Comments To Chat As Draft | Review Files With Comments' processed-comment and diff stories, Comment On A Story Card, Comment On A Story In Story UI |
| Review Violations In A Violations Window | The violations report as a window of its own: it lists the violations of what the parent shows, follows the global filter, opens a violation's node in another window from its link, and fixes or accepts a violation; every other window only marks the nodes that fail | Open Validation Report, Display Violations Band, Display Report Without Header Noise, Display Report Errors In Code Fences, Fix Report Violations, Accept Report Violation, Comment On Report Violation (board); Open Validation Report From Violation Count, Fix Violations From Chat Bar, Count Session Violations From Live Graph, Count Fidelity Violations From Live Graph (chat bar and board); Show Only Violating Nodes In Files App, Show Only Violations, Filter Violations By Rule; See Rules Under Node, Hover Violating Rule For Message, Open Violation In Source, Copy Correct Prompt, and their Files App copies |
| Edit Nodes In Practice Windows | Edit Node In Practice Explorer, and Edit Stories, DDD, UX, Clean Engineering and BDD in their windows | splits today's Edit Node In Practice Explorer, which has 12 stories against the limit of 9 |
| Decouple UIs (rename of Edit Knowledge Graph In UIs) | the six technical refactor stories | nothing |

Review Generated Work In File Viewer becomes the epic of the two file windows, the **File Explorer** and the **Content Viewer** (the file viewer is now the Content Viewer). The Content Viewer's own way of showing a file stays, renamed from Files App or File Viewer to Content Viewer, because no other window shows a file's lines:

- **Read and fold content:** View File In Source View, Render File As A Page, Lay Out Lines In Source View, Browse Files Without Reading Rules, Save Edited File, Fold Classes And Operations, Fold With Keyboard Shortcuts, Mark Lines A Broken Rule Names, Filter And Fold Graph In File Viewer, Fold Open Files To Selected Nodes
- **Open links in place:** Open Calls And Classes In Place, Open Linked Sections In Place, Open Calls Across Files In Files App, Expand A Class's Concepts In Files App, Follow Links And Callouts In A File
- **Callouts beside content:** See Edge Callouts Beside Node Content, See Stories And Classes Beside Content, Filter Callouts Like The Graph, Filter Step Callouts By Node Filter. The two callout filter stories stay; what changes is that the filter they follow is the global filter, so they read as the Content Viewer's callouts following Filter Every Open Window.
- **File Explorer:** Open Files In Files App, Act On Files From File Menu (Delete, Add To Practice), List Nodes By Folder, and what is left of Filter Files In Files App (Resize File Bar, List Only The Files The Branch Changed, List Every File In Session Folders, Keep Folders Open), which can merge into Open Files In Files App.
- **Align Formats In Files App** stays.

Switch Files App Between Files And Graph, Open Graph Nodes In Files App and Explore Graph In Files App go away: their tree is the graph window's, and the Files App's filters are the global ones.

Explore Graph In Graph App keeps only the Graph App's own stories: Choose Repo Folder, Reopen Last Folder, Show Load Steps While Loading, Copy Load Failure For Agent, Switch Display Theme. These fit under Map Work Into Knowledge Graph's Load And Save Graph or a small Graph App sub-epic.

### Put the agent graph tools beside the graph

Edit And Validate Graph Using Agentic Operations, in Deliver Work With Context Guidance, overlaps three sub-epics of Map Work Into Knowledge Graph:

- *Browse Search And Filter Nodes* overlaps Find Nodes For Agent
- *Add Edit Delete And Move Practice Graph Node* overlaps Change Nodes Through Graph Tools
- *Get Rule Violations* and *Correct Violations* overlap Check Nodes Against Graph Rules, and Fix Graph Violations in Check Work In Generate

Move it into Map Work Into Knowledge Graph and merge in Change Nodes Through Graph Tools and Find Nodes For Agent. It holds 11 stories, so split it there into a generic sub-epic (the six tool stories) and a per-practice one (Edit And Validate Stories Nodes, Edit DDD, UX, Clean Engineering and BDD Graph).

### One epic for building guidelines

- Build Practice From Graph Definition has three sub-epics and no stories, and says what Build Guideline now says. Merge it into Build Guideline: Declare Practice Structure overlaps Define Practice Guideline Content, and Check Practice Is Complete and Create Practice Pattern Or Overlay either get stories or are removed.
- Generate UI Components is generated from the guideline definition. Move it from Register And Install Toolsets to Build Guideline. Keep *Refactor Install To Use New Format* in Register And Install Toolsets.
- The five Convert … Practice Guideline To New Architecture stories are migration work in Define Guideline Content. Give them their own sub-epic, Convert Practices To New Guideline Structure, so Define Guideline Content keeps its four behaviour stories.
- Improve Practice Based On Corrections (the repair stories and the guideline example stories) improves guidelines. Moving it from Deliver Work With Context Guidance to Build Guideline puts Robust Guideline Builder and Repair Guidance From Mistakes in one epic.

### Board and chat bar copies (lower priority, within Built)

The same thing happens on the board and the chat bar, written twice:

- Check CDD Server Health On Board and Check CDD Server Health In Chat Bar
- Generate, Validate and Review Fidelity Outputs On Board and In Chat Bar
- Integrate Practice Content Editor Apps On Board and In Chat Bar

With the board and chat bar as one more synchronized UI, each pair could become one story with the board and the chat bar as examples. That is a larger rewrite of built stories, so it is listed here and not recommended for now.
