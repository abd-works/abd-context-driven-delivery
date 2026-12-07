---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Fold And Mark Code In Source View

Grouped on 2026-11-24 from [Switch Files App Between Files And Graph](../../review-generated-work-in-file-viewer/switch-files-app-between-files-and-graph/switch_files_app_between_files_and_graph_story.test.md): the stories of what a node selected in the graph view opens in the file view. Their steps are in `switch-files-app-between-files-and-graph.story.shared.py`, replayed by that folder's domain and server specs.

### Domain terms

- ++Files app++ — the page beside the chat that lists the files a link names and shows the open ones in the source view (`harness/files_app/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders, or the session's graph in the graph view.
- ++graph view++ — the file bar showing the practice trees of the session's graph, holding only the nodes of the files the file list would show.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../review-generated-work-in-file-viewer/review-files-in-files-app/review_files_in_files_app_story.test.md#example-another-project) names it.

> Evidence: every scenario here was requested on 2026-11-15 and is Built on the file-manager branch (the Stories root, folder and scroll scenarios on 2026-11-15, from "why is story graph empty", "module would show multiple files" and "we should scroll to line of member if it's below the fold"), held by `harness/files_app/app/files/files-graph.spec.ts` (the page), `story_tests/review-generated-work-in-file-viewer/switch-files-app-between-files-and-graph/switch-files-app-between-files-and-graph.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers), and `space/session/session_graph_spec.py` (the edges of the session's graph operations); none is walked in the browser yet.

## Examples

### checkout-flow files

| file | practice | format | changed on the branch |
| --- | --- | --- | --- |
| ++story map++ .context/story-map.md | Stories | markdown | yes |
| ++ticket code++ space/kanban/ticket.py | Clean Engineering | code | yes |
| ++board code++ space/kanban/board.py | Clean Engineering | code | no |
| ++information architecture++ harness/.context/information-architecture.drawio | UX | diagram | no |

### checkout-flow nodes

| node | type | file | lines |
| --- | --- | --- | --- |
| ++Ticket++ | class | ticket.py | 106 to 670 |
| ++Ticket.activate++ | operation | ticket.py | 460 to 465 |
| ++Ticket.close++ | operation | ticket.py | 538 to 555 |
| ++Board++ | class | board.py | 104 to 397 |
| ++Board.reread++ | operation | board.py | 286 to 289 |
| ++Delete Ticket++ | story | story-map.md | 315 to 319 |
| ++Clean Engineering++ | practice root | none | none |

## Story: Fold Open Files To Selected Nodes <!-- id:st-gq5fd8 -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "expand and collapse in file viewer based on the nodes in the graph" |
| `session.file` folds | the folds the session's graph places in a file today |

#### Scenario: An open file unfolds only the selected node <!-- id:sc-kwjgq7 -->

*Given* Ticket.activate is selected and ticket.py is open <!-- id:st-nc4gjs -->  
*When* the Files app shows ticket.py <!-- id:st-cx0yzw -->  
*Then* the lines of Ticket.activate are unfolded <!-- id:st-6j19n2 -->  
  *And* Ticket.close and Ticket's other operations are folded <!-- id:st-qgf5oz -->

#### Scenario: A code file opens with its classes open and their members folded <!-- id:sc-abik5x -->

Requested 2026-11-16 by the person: "Default on open for code is classes opened and members collapsed." The page folds the members the session's folds give it (`session.file` folds): `harness/files_app/app/files/source-of-file.spec.ts`.

*Given* no node is selected, and ticket.py holds the class Ticket with its operations activate and close <!-- id:st-9bt3cl -->  
*When* the Person views ticket.py <!-- id:st-ba5oy7 -->  
*Then* Ticket is unfolded <!-- id:st-yicur1 -->  
  *And* Ticket.activate, Ticket.close and Ticket's other operations are folded to their first lines <!-- id:st-68agcy -->  
  *And* a TypeScript file opens the same way, files-graph.ts with the class FilesGraph unfolded and its operations folded <!-- id:st-whne68 -->  
*When* the Person then selects Ticket.close <!-- id:st-y1gmzv -->  
*Then* the lines of Ticket.close are unfolded, as a selected node's are <!-- id:st-06zndf -->

#### Scenario: Selecting a step in a Python story test unfolds its function <!-- id:sc-9ryxm7 -->

Requested 2026-11-16 by the person: "when selecting a step in code mode expand the step if it's a function". A step spans its decorator and the function under it, and only the folds around its first line opened, so the function stayed folded under its decorator. Only the page folds: `harness/files_app/app/files/source-folding.spec.ts`.

*Given* Delete Ticket's Python shared story test is open in the code view, its scenario's step functions folded <!-- id:st-wz9yto -->  
*When* the Person selects the step given a ticket on the board, its decorator `@s.given("a ticket on the board")` on line 9 and its function `def _(world):` on line 10 <!-- id:st-xooo5g -->  
*Then* the function on line 10 is unfolded, showing its body <!-- id:st-nzqdyb -->  
  *And* the scenario's other step functions stay folded <!-- id:st-fxve6i -->

#### Scenario: Selecting another node in the same file unfolds it too <!-- id:sc-eec8lo -->

*Given* Ticket.activate is selected and unfolded in ticket.py <!-- id:st-btcbl7 -->  
*When* the Person also selects Ticket.close <!-- id:st-n5zpp4 -->  
*Then* Ticket.activate and Ticket.close are both unfolded <!-- id:st-i2x0nh -->  
  *And* Ticket's other operations stay folded <!-- id:st-ul5hm1 -->

#### Scenario: The page scrolls to a node below the fold <!-- id:sc-0i5q4j -->

*Given* ticket.py is open at its first line <!-- id:st-v3ibkr -->  
*When* the Person selects Ticket.close, at line 538 <!-- id:st-rj3e8x -->  
*Then* the page scrolls so line 538 shows near the top of the window, so it is plain where the page went <!-- id:st-5dppua -->

#### Scenario: Selecting a node marks its lines <!-- id:sc-efjqj9 -->

Requested by the person on 2026-11-16.

*Given* ticket.py is open at its first line <!-- id:st-hoc3qd -->  
*When* the Person selects Ticket.close, which covers lines 538 to 560 <!-- id:st-drwytb -->  
*Then* the source view marks lines 538 to 560 as selected <!-- id:st-s93n4g -->  
  *And* a node that covers the whole file marks no lines <!-- id:st-7wmwbw -->

#### Scenario: A selected node is marked by one orange line beside its lines <!-- id:sc-tfygg1 -->

Requested 2026-11-16 by the person: "The selected node on text viewer - make it a single orange range line to the side; no shading of text required." Only the page marks lines: `harness/files_app/app/files/file-marks.spec.ts`.

*Given* ticket.py is open at its first line <!-- id:st-n7klvb -->  
*When* the Person selects Ticket.close, which covers lines 538 to 560 <!-- id:st-x4ofuq -->  
*Then* one orange line runs beside lines 538 to 560, in the margin between the line numbers and the text <!-- id:st-a4e77o -->  
  *And* the text of lines 538 to 560 is not shaded <!-- id:st-21bhx1 -->

## Story: Fold Classes And Operations <!-- id:st-xxle47 -->

Changed by the person on 2026-11-16 ("native expand collapse for class functions, heading levels in markdown etc like a real IDE"): the source view folds as Monaco folds the file's language, with or without Rules, in place of folds drawn by hand from the session's graph. Only the page folds, so these scenarios have no step in the Python story tiers; `harness/graph/app/app.test.tsx` holds them.

#### Scenario: Fold the file's class, its operations and their blocks <!-- id:sc-fli8vc -->

Inherited from the graph's Unfold Calls And Classes In Source: the Files app reuses the graph explorer's source view (`harness/graph/app/source/SourceView.tsx`).

*Given* checkout-flow's session holds *order.py*, its class *Order* on lines 5 to 41, its operation *place* on lines 12 to 14, and the *if* on line 13 <!-- id:st-7b8c85 -->
*When* the Person views *order.py* <!-- id:st-t8yrml -->
*Then* the source view offers a fold of *Order*, of *place* and of the *if*, each at its first line, as an IDE does <!-- id:st-b2i42x -->

#### Scenario: Fold a markdown file by its headings <!-- id:sc-i0ex9q -->

Changed 2026-11-30 (every-view-reads-the-knowledge-graph, refactor 3): the session answers a markdown file's heading folds (`session.file` folds of kind *section*, each named by the anchor a link names its heading by), read as every reader of markdown reads headings (`MarkdownText.sections`), and the source view folds by them in place of a heading search of its own; so this scenario has steps in the Python story tiers.

*Given* checkout-flow's session holds *README.md*, whose *# Checkout* holds *## Place an order* and *## Pay* <!-- id:st-a5z68z -->
*When* the Person views *README.md* <!-- id:st-t006do -->
*Then* the source view offers a fold of each heading over its section, *# Checkout* over both of the others <!-- id:st-a73le0 -->
*But* a heading inside a code block folds nothing <!-- id:st-o3oev2 -->

#### Scenario: Fold the file with Folds on and Rules off <!-- id:sc-n1l149 -->

Requested by the person on 2026-11-18: "Code folds is a separate toggle." Changed by the person the same day ("in the graph folds and rules are on by default"): both toggles are on by default, as the graph shows them. The board's file viewer has a Folds toggle and a Rules toggle: Folds shows the folds of the file's classes and operations, Rules its broken rules, each without the other.

*Given* checkout-flow's session holds *order.py* <!-- id:st-86xljv -->
*And* checkout-flow's graph places the class *Order* on lines 5 to 41 of *order.py*, and found *vocabulary-traces-to-source* broken on lines 12 to 14 <!-- id:st-qfd5mb -->
*When* the Person views *order.py* with Folds on and Rules off <!-- id:st-cuppjo -->
*Then* the viewer offers a fold of *Order* over lines 5 to 41, and a fold of *place* over lines 12 to 14 <!-- id:st-06ck0d -->
*And* it marks no broken rule <!-- id:st-tlinou -->

## Story: Fold With Keyboard Shortcuts <!-- id:st-srgt5q -->

Requested by the person on 2026-11-16: "Cursor-equivalent keyboard shortcuts (or VS Code, configurable in a context config json), e.g. Ctrl+K Ctrl+0, Ctrl+M etc." The project's keys sit in `.context/files-app-keybindings.json`, written as VS Code's and Cursor's keybindings.json writes them. Only the page binds keys: `harness/files_app/app/files/files-fold-keys.spec.ts`.

Changed 2026-11-16 by the person: "Expand/collapse folds keyboard shortcuts use Cursor defaults." Cursor ships VS Code's fold keys with its chord leader moved off Ctrl+K, which Cursor keeps for inline edit, to Ctrl+M on Windows and Linux (Cmd+R on a Mac): Ctrl+Shift+[ and ] fold and unfold the region, Ctrl+M Ctrl+0 folds all, Ctrl+M Ctrl+J unfolds all, Ctrl+M Ctrl+[ and ] fold and unfold recursively, Ctrl+M Ctrl+L toggles a fold, Ctrl+M Ctrl+1 to 7 fold that level. These are the keys a project with no keybindings file gets.

#### Scenario: Fold with Cursor's chords <!-- id:sc-gawsok -->

Requested 2026-11-16 by the person, in place of VS Code's Ctrl+K chords.

*Given* the project has no *.context/files-app-keybindings.json* <!-- id:st-w6j0sr -->
*When* the Person presses Ctrl+M Ctrl+0 in *order.py* <!-- id:st-i8hd3e -->
*Then* every fold of *order.py* closes <!-- id:st-s1pmz1 -->
*When* the Person presses Ctrl+M Ctrl+J <!-- id:st-elvefp -->
*Then* every fold opens again <!-- id:st-9vmsur -->
*When* the Person presses Ctrl+Shift+[ on line 12 <!-- id:st-jbqtcn -->
*Then* the fold of *place* closes <!-- id:st-xv6nqb -->

#### Scenario: Fold with the keys the project's keybindings file gives <!-- id:sc-oeck4q -->

*Given* *.context/files-app-keybindings.json* gives Ctrl+M Ctrl+M to *editor.toggleFold* <!-- id:st-mmbvbn -->
*When* the Person presses Ctrl+M Ctrl+M on line 12 of *order.py* <!-- id:st-4fuque -->
*Then* the fold of *place* closes <!-- id:st-8xziv8 -->

#### Scenario: Keep Cursor's chords when the keybindings file is wrong <!-- id:sc-4qnimt -->

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays. Changed 2026-11-16 by the person: the keys kept are Cursor's.

*Given* *.context/files-app-keybindings.json* is not a list of keys and fold commands <!-- id:st-gyp8qc -->
*When* the Files app opens <!-- id:st-s9gzro -->
*Then* a toast says the file is not used, with why <!-- id:st-af4ag2 -->
*And* Ctrl+M Ctrl+0 still folds every fold <!-- id:st-35s70d -->

## Story: Mark Lines A Broken Rule Names <!-- id:st-821nrl -->

#### Scenario: Mark the lines a broken rule names <!-- id:sc-7dgnzu -->

Inherited from the graph's Open Violation In Source.

*Given* checkout-flow's session holds *order.py* <!-- id:st-fkh3u8 -->
*And* checkout-flow's graph found *vocabulary-traces-to-source* broken on lines 12 to 14 of *order.py* <!-- id:st-smsuz4 -->
*When* the Person views *order.py* with Rules turned on <!-- id:st-5k8agi -->
*Then* the source view marks lines 12 to 14 with *vocabulary-traces-to-source*: *EmptyCartError should say which cart and why* <!-- id:st-97a8nz -->

#### Scenario: Browse a file with Rules off <!-- id:sc-96be6b -->

Requested (the person, 2026-11-15): Rules and Cross-file toggles at the top, off by default, so browsing files never pays for reading the graph.

*Given* checkout-flow's session holds *order.py* <!-- id:st-ujvt5c -->
*And* checkout-flow's graph found *vocabulary-traces-to-source* broken on lines 12 to 14 of *order.py* <!-- id:st-f3ehn5 -->
*When* the Person views *order.py* with Rules off <!-- id:st-t222wg -->
*Then* the source view shows *order.py* with no broken rules, folding only as its language folds <!-- id:st-y1pho2 -->
