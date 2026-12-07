---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Explore Content With Practice Explorer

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

## Story: Open Several Files From Graph Nodes <!-- id:st-fofrnf -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "except for you're now selecting file(s), eg more than one file opens" |

#### Scenario: Selecting a node opens its file <!-- id:sc-15dd0v -->

*Given* the Files app shows checkout-flow's graph <!-- id:st-pp76ur -->  
  *But* no file is open <!-- id:st-rvmaox -->  
*When* the Person selects Ticket.activate <!-- id:st-sunlty -->  
*Then* ticket.py opens in the source view at lines 460 to 465 <!-- id:st-lpkv6y -->

##### Example: another project

*Given* the Files app is opened on ++another project++ and shows checkout-flow's graph, whose class Ticket defines delete <!-- id:st-eaj6g9 -->  
*When* the Person selects Ticket.delete <!-- id:st-2hrsxb -->  
*Then* that project's ticket.py opens in the source view, not the CDD checkout's <!-- id:st-abpnb9 -->

#### Scenario: Selecting a node whose file has moved says so <!-- id:sc-5wo865 -->

Found on 2026-11-19 (exploratory testing, pixel-08): a node whose file was moved or deleted after the graph was read answered no lines, as a node read from no lines does, so the selection did nothing and the file of the node selected before stayed on show with no word that this node's source was gone. Acceptance test: `space/session/session_graph_spec.py`.

*Given* the graph view shows the class Ticket, read from *ticket.py*, and *ticket.py* was moved on disk since the graph was read <!-- id:st-ftwksw -->
*When* the Person selects Ticket <!-- id:st-int9hh -->
*Then* the Files app says Ticket did not open because nothing is at *ticket.py*, naming the file <!-- id:st-wqf3w9 -->
*And* the node selected before stays selected, with its own file on show <!-- id:st-9mxnvt -->

#### Scenario: Selecting a node whose file changed since the graph read it opens the node's lines as the file is now <!-- id:sc-1w1h95 -->

Round 3 of exploratory testing (r3-lens-07): a file a chat changed after the graph was read kept its nodes' old line numbers, so the lines of another member were marked in the new text and the selected one stayed folded. Acceptance test: `space/session/session_graph_spec.py`.

*Given* the graph view shows Ticket.close, read from lines 5 to 6 of *ticket.py*, and two lines were added at the top of *ticket.py* since the graph was read <!-- id:st-irs61p -->
*When* the Person selects Ticket.close <!-- id:st-ckxlch -->
*Then* *ticket.py* opens at lines 7 to 8, where Ticket.close is now <!-- id:st-apuagf -->

#### Scenario: Selecting nodes in two files opens both files <!-- id:sc-eg33vg -->

*Given* the Files app shows checkout-flow's graph, with Ticket.activate selected and ticket.py open <!-- id:st-hjx9bi -->  
*When* the Person also selects Board.reread <!-- id:st-isfca9 -->  
*Then* ticket.py and board.py are both open in the source view <!-- id:st-q0711l -->

#### Scenario: Collapse one open file, then every open file <!-- id:sc-cx2z1n -->

Requested by the person on 2026-11-16: each of several open files collapses and expands on its own, with Collapse all and Expand all. Only the page shows it: `harness/files_app/app/files/open-files.spec.ts`.

*Given* ticket.py and board.py are both open in the source view, with story-map.md below them <!-- id:st-51wxwd -->  
*When* the Person collapses board.py <!-- id:st-jh5utf -->  
*Then* board.py shows only its name, and ticket.py and story-map.md stay whole <!-- id:st-1vz7nb -->  
*When* the Person presses Collapse all <!-- id:st-z6y3h5 -->  
*Then* every open file shows only its name <!-- id:st-kenopy -->  
*When* the Person presses Expand all <!-- id:st-y0x3cu -->  
*Then* every open file shows whole again <!-- id:st-ximocj -->

#### Scenario: Selecting a folder's node opens every listed file below it <!-- id:sc-tompty -->

*Given* the Files app shows checkout-flow's graph <!-- id:st-j255h4 -->  
*When* the Person selects the Clean Engineering root, which no file's lines hold <!-- id:st-gpune9 -->  
*Then* ticket.py opens in the source view <!-- id:st-v8pmtl -->  
  *And* board.py opens below it at lines 104 to 397, the lines Board covers <!-- id:st-zinrh7 -->

#### Scenario: Selecting a package's node opens every listed file below it <!-- id:sc-yk23ue -->

Round 3 of exploratory testing (r3-lens-01): a package, a module or an aggregate is read from a folder, and the refusal for a file moved since the graph was read took the folder for a file that is gone, so every folder node failed to open. Acceptance test: `space/session/session_graph_spec.py`.

*Given* the Files app shows checkout-flow's graph, whose package kanban is the folder holding ticket.py and board.py <!-- id:st-mrp5gu -->  
*When* the Person selects the package kanban <!-- id:st-f1kqyb -->  
*Then* ticket.py and board.py both open, each at the lines of the class it holds <!-- id:st-2gobds -->  
  *But* a package whose folder was moved since the graph was read is refused, naming the folder <!-- id:st-i0htre -->
