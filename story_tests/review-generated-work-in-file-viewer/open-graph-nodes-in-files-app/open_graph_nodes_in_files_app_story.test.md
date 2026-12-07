---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Open Graph Nodes In Files App <!-- id:ep-6pat6b -->

Grouped on 2026-11-24 from [Switch Files App Between Files And Graph](../switch-files-app-between-files-and-graph/switch_files_app_between_files_and_graph_story.test.md): the stories of what a node selected in the graph view opens in the file view. Their steps are in `switch-files-app-between-files-and-graph.story.shared.py`, replayed by that folder's domain and server specs.

### Domain terms

- ++Files app++ — the page beside the chat that lists the files a link names and shows the open ones in the source view (`harness/files_app/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders, or the session's graph in the graph view.
- ++graph view++ — the file bar showing the practice trees of the session's graph, holding only the nodes of the files the file list would show.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md#example-another-project) names it.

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

## Story: Open Story Test Lines From Graph Nodes <!-- id:st-ya7ijb -->

#### Scenario: Selecting a step opens its scenarios file at the step's line <!-- id:sc-70tz95 -->

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios <!-- id:st-b9w7d5 -->  
*When* the Person selects the Given step a ticket on the board <!-- id:st-bo3dzh -->  
*Then* the scenarios file opens at the Given's own line <!-- id:st-n3uxeq -->

#### Scenario: Selecting a scenario in a Python story test spans its whole function <!-- id:sc-ew7ksq -->

Requested by the person on 2026-11-16: a scenario or step selected in code opened on its decorator's line alone.

*Given* the Files app shows the Stories tree of Remove Tickets' shared story test <!-- id:st-qa66xe -->  
*When* the Person selects the scenario a ticket is deleted <!-- id:st-k7okqo -->  
*Then* the shared story test opens at lines 7 to 15, its decorator through the last line of its function <!-- id:st-s66bwd -->

#### Scenario: Selecting a step in a Python story test spans its whole function <!-- id:sc-b82e3x -->

*Given* the Files app shows the Stories tree of Remove Tickets' shared story test <!-- id:st-oty76d -->  
*When* the Person selects the Given step a ticket on the board <!-- id:st-4tg1pq -->  
*Then* the shared story test opens at lines 9 to 11, the Given's decorator through its function <!-- id:st-8o2sq0 -->

#### Scenario: Selecting a scenario opens only its own lines, not the examples module its example comes from <!-- id:sc-wtg4hn -->

Seen by the person on 2026-11-17: selecting a scenario marked lines far outside it.

*Given* the Files app shows the Stories tree of Delete Ticket's story test, whose Then observes CHECKOUT_TICKET from the examples module <!-- id:st-av3gsc -->  
*When* the Person selects the scenario a ticket on the board is deleted <!-- id:st-jbu4tb -->  
*Then* only the story test opens, at lines 7 to 19, its decorator through its Then <!-- id:st-ki5bad -->

#### Scenario: Selecting a step whose words its scenario's name holds opens only the step's function <!-- id:sc-pxs3tl -->

Seen in the Files app's browser run on 2026-12-06: the Given a ticket on the board, in the scenario a ticket on the board is deleted, opened the whole scenario, and its own function stayed folded.

*Given* the Files app shows the Stories tree of Delete Ticket's story test, whose scenario a ticket on the board is deleted holds the words of its Given a ticket on the board  
*When* the Person selects the Given step a ticket on the board  
*Then* only the story test opens, at lines 9 to 11, the Given's decorator through its function

#### Scenario: Selecting a story in a Python story test spans its scenarios <!-- id:sc-l7qovj -->

Requested by the person on 2026-11-16: a story or sub-epic selected in code opened on one line, so it looked like the wrong file.

*Given* the Files app shows the Stories tree of Remove Tickets' shared story test <!-- id:st-r0nod5 -->  
*When* the Person selects the story Delete Ticket <!-- id:st-y2ia86 -->  
*Then* the shared story test opens at lines 7 to 22, its first scenario through its last <!-- id:st-175r5y -->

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

## Story: Open Story Scenarios Across Files <!-- id:st-uedp4x -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-16 | "story map md story has scenario file", the story's scenarios not opened beside it |

#### Scenario: Selecting a story map story opens its scenarios file too <!-- id:sc-7ffph9 -->

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios <!-- id:st-qud8w6 -->  
*When* the Person selects the story Delete Ticket <!-- id:st-bz1x3i -->  
*Then* the story map opens at line 5, Delete Ticket's line <!-- id:st-eixqxr -->  
  *And* the scenarios file opens below it at lines 3 to 9, from Delete Ticket's own heading through its scenario a ticket is deleted <!-- id:st-kqyftk -->

#### Scenario: Selecting a story map sub-epic opens its scenarios file from its heading <!-- id:sc-3nd2ys -->

Reported by the person on 2026-11-16: a selected sub-epic's lines in its scenarios file began at its first scenario, below its own heading.

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios <!-- id:st-bvnut2 -->  
*When* the Person selects the sub-epic Remove Tickets <!-- id:st-8kd1nd -->  
*Then* the scenarios file opens from its Sub-epic: Remove Tickets heading, on line 1, through its last scenario <!-- id:st-t2trvw -->

#### Scenario: Selecting a markdown scenario spans its heading through its last step <!-- id:sc-k0j34l -->

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios <!-- id:st-ik5hgf -->  
*When* the Person selects the scenario a ticket is deleted <!-- id:st-e5y7kv -->  
*Then* the scenarios file opens at lines 5 to 9, its heading through its Then <!-- id:st-o7ibnd -->

#### Scenario: Selecting a markdown story's second scenario spans its own lines, not the examples the story declares <!-- id:sc-98qiav -->

Round 3 of exploratory testing (r3-lens-04): the examples of a story's Examples table sit under every scenario that can use them, and a selected scenario was widened with their lines, so the second scenario was marked from the first scenario's heading and stayed folded.

*Given* the Files app shows the Stories tree of Reopen Ticket's scenarios, whose Examples table both of its scenarios use <!-- id:st-m3jpbl -->  
*When* the Person selects the scenario Refuse a ticket still open <!-- id:st-sw6096 -->  
*Then* the scenarios file opens at lines 20 to 24, its heading through its Then <!-- id:st-9vy0xh -->  
  *But* not from the first scenario or the Examples table, which the scenario uses and does not hold <!-- id:st-7s7lau -->

#### Scenario: Selecting a markdown step spans its own line, whatever its prose holds <!-- id:sc-ws63nj -->

Reported by the person on 2026-11-16: a scenario selected in markdown ran past its last step, because a step's apostrophe (*checkout-flow's*) was read as code's quote.

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios <!-- id:st-jblwu5 -->  
*When* the Person selects the When step the Person deletes the ticket's card <!-- id:st-1qgm0y -->  
*Then* the scenarios file opens at the When's own line alone <!-- id:st-ibdq5u -->

## Story: Show Rules Story Tests Break <!-- id:st-lyld5w -->

#### Scenario: A markdown When is not asked to invoke code before a realization names it <!-- id:sc-tq5rqc -->

Requested 2026-11-16 by the person: steps in markdown scenario files "would only have [invokes] if realizations are generated", so require invokes only on code-backed steps; linking markdown steps through realizations is in the Backlog.

*Given* checkout-flow's Delete Ticket scenarios in markdown, whose When the Person deletes the ticket's card names no code, and Clean Engineering read <!-- id:st-9jxu5i -->  
*When* the Person views the scenarios file with the rules the whole working copy breaks <!-- id:st-fgak49 -->  
*Then* the When carries no finding that it invokes nothing, since only a step backed by code can name the code it invokes <!-- id:st-lppmgs -->

#### Scenario: A When in a story test that calls none of the code it tests is flagged <!-- id:sc-1psdxm -->

*Given* Delete Ticket's Python shared story test, whose When the Person looks up the deleted ticket calls only the file's own helper ticket_left <!-- id:st-bmbr9s -->  
*When* the Person views the shared story test with its own rules <!-- id:st-kn2xdj -->  
*Then* that When carries the code-steps-invoke-code finding <!-- id:st-kn3nhy -->  
  *But* the When that calls Ticket.delete carries none <!-- id:st-lvted9 -->

#### Scenario: A story test outside the session's folder shows the rules it breaks <!-- id:sc-4w2pvo -->

Requested 2026-11-16 by the person: "fix the session to include relevant test epics and stories". file-manager works in harness, its story tests sit in the project's story_tests, and a story test read on its own for its rules read nothing: no folds, no steps, no findings.

*Given* checkout-flow works in the folder space, and Delete Ticket's Python shared story test, under story_tests outside it, has a When that calls only the file's own helper ticket_left <!-- id:st-1mobr0 -->  
*When* the Person views the shared story test with its own rules <!-- id:st-ew4hom -->  
*Then* the story test's steps are read, and that When carries the code-steps-invoke-code finding <!-- id:st-zzjf4y -->

## Story: Open Linked Sections In Place <!-- id:st-ht4x9d -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-16 | "should have callout to expand and see story scenarios" |
| user request, 2026-11-16 | "scenario has domain references in its terms, callout to markdown class model if it exists" |

#### Scenario: A story map story opens its scenarios in place <!-- id:sc-9vn27g -->

*Given* checkout-flow's story map links Delete Ticket to the Story: Delete Ticket heading of its scenarios <!-- id:st-i29li5 -->  
*When* the Person views the story map <!-- id:st-4dmdbb -->  
*Then* line 5 carries a callout to the scenarios file's lines 3 to 9, holding Delete Ticket and its scenario <!-- id:st-2il5aq -->

#### Scenario: A scenario's domain term opens its class in the markdown model <!-- id:sc-ix84p2 -->

*Given* Delete Ticket's Then links the board to the Board section of the kanban's class model <!-- id:st-pvglql -->  
*When* the Person views the scenarios file <!-- id:st-ssqest -->  
*Then* line 9 carries a callout to the model's lines 3 to 5, the Board section <!-- id:st-ytf4bu -->

#### Scenario: A link to a whole file opens the file in place <!-- id:sc-9ina3r -->

Round 3 of exploratory testing (r3-pixel-04): a story map links each story to its scenario file, naming no heading, and that link opened nothing.

*Given* Delete Ticket's Given links the ticket to space/kanban/ticket.py, naming no heading <!-- id:st-lgmfei -->
*When* the Person views the scenarios file <!-- id:st-eloc2g -->
*Then* line 7 carries a callout to ticket.py's lines 1 to 9, the whole file <!-- id:st-0nr0b0 -->

#### Scenario: A link to a heading that holds a link opens the heading's section <!-- id:sc-2f5etb -->

A heading's anchor is made from the words it shows, so a link the heading holds counts as its words alone.

*Given* a story map's heading for Delete Ticket holds a link to its scenarios, and a markdown file links to that heading <!-- id:st-nwex5l -->
*When* the Person views the linking file <!-- id:st-h6xbnu -->
*Then* line 1 carries a callout to the map's lines 3 to 5, the heading's section <!-- id:st-xrc8jm -->

#### Scenario: A link to a heading or a file not there says what is not there <!-- id:sc-pidgx5 -->

Changed in round 3 of exploratory testing (r3-pixel-04): such a line carried no callout, so a wrong anchor looked like a line with no link.

*Given* a markdown file links to a heading its target does not have, and to a file not there <!-- id:st-687ive -->
*When* the Person views it <!-- id:st-ejm70f -->
*Then* line 3's callout says the kanban model has no heading no-such-heading, and line 4's that nowhere/gone.md is not there <!-- id:st-4gtme3 -->

#### Scenario: A story test in code opens the domain term a step links <!-- id:sc-quwglh -->

Round 3 of exploratory testing (r3-pixel-05): a scenario written in Python or TypeScript links its domain terms inside its steps' strings, as the markdown scenario does.

*Given* a Python story test's Given links the board to the Board section of the kanban's class model, its When calls handlers[name](event), and its last line reads # Model: with the model's path <!-- id:st-yzqpjk -->
*When* the Person views the story test <!-- id:st-i48zsc -->
*Then* the Given's line carries a callout to the model's lines 3 to 5, the Board section <!-- id:st-gi1tw6 -->
  *And* its `# Model:` line, which names the kanban's class model, carries a callout to the model's lines 1 to 9, the whole file <!-- id:st-ne1hry -->
  *And* the call's line carries none, since code that reads as a link to no file is not one <!-- id:st-4qpqu1 -->

#### Scenario: A callout opens and closes from its mark beside the line <!-- id:sc-c6w0he -->

Changed by the person on 2026-11-16 ("only shade once; on expand, hide the callout label and show the content; on collapse, bring it back"): the label that names the section shows while it is closed, and the section alone, shaded once, while it is open.

*Given* the Files app shows the story map, its callouts closed, Delete Ticket's line labelled with the scenarios it opens <!-- id:st-fk35vg -->  
*When* the Person presses the callout mark beside Delete Ticket <!-- id:st-pe9n61 -->  
*Then* Delete Ticket's scenarios show under its line, shaded once, and the label is hidden <!-- id:st-pf37ny -->  
  *And* a second press closes them again and brings the label back <!-- id:st-r1jrha -->

## Story: Follow Story Steps To Code <!-- id:st-ckycct -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-16 | "when the Person opens ..." shows observes and invokes "but they do not reach the Python code; this has been tested for TypeScript but not Python before" |
| user request, 2026-11-16 | "it's not clear what class callouts are for in the tests. Are they story to code relationships? They should be placed next to steps if they are step relationships." |
| probe of the file-manager worktree, 2026-11-16 | a Python step invoked the operations it called on an object (`session_of(world).graph_branch(...)` reached Session.graph_branch) but none of the functions it called by name (`session_of`, `node_id_of`), which the graph holds as operations of their module |
| main session's validation report, 2026-11-16 (`stories-acceptance-tests-20261116T173912.md`) | 11 When steps of the serve-cdd-code-in-lanes story tests, written as `with when("..."):` blocks calling `self.lanes.for_project(...)`, were reported with no invokes relationship to Operation or Property; the main session has Clean Engineering off, so its graph holds no operation for any step to invoke |

#### Scenario: A step in a Python story test invokes only the code it tests, never the test's own functions <!-- id:sc-doq0ew -->

Requested 2026-11-16: "internal functions in the test don't count for invokes; you have to cross to the methods that exist in the CE part of the graph". A step listed names_in and opened_names, helpers of its own story test, as code it invokes.

*Given* the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Given calls its seed ticket_on_board, whose When calls Ticket.delete, and whose Then calls the file's own helper ticket_left <!-- id:st-ebhqbs -->  
*When* the Person opens the Given, the When and the Then <!-- id:st-nkddjx -->  
*Then* the When shows an invokes group holding delete, Ticket's operation in Clean Engineering <!-- id:st-nqjgsn -->  
  *But* the Given and the Then show no invokes group, since the seed and the helper are the story test's own code <!-- id:st-5ugb24 -->

#### Scenario: Selecting an operation a step invokes opens just that operation <!-- id:sc-ibfoxj -->

Requested 2026-11-16: selecting `data_of` in a step's invokes group, with every session file listed, answered "maximum recursion depth exceeded", because the lines were gathered through every step that invokes it and every operation those steps invoke.

*Given* the Files app shows the Stories tree of Delete Ticket's Python shared story test, its When opened to the invokes group holding delete <!-- id:st-yxwz15 -->  
*When* the Person selects delete <!-- id:st-qxa4kl -->  
*Then* ticket.py opens at lines 8 to 9, delete's own lines <!-- id:st-gnertf -->  
  *But* the shared story test, whose When invokes delete, does not open <!-- id:st-kova2u -->

#### Scenario: Selecting an example a step observes opens its definition <!-- id:sc-ycdzzl -->

Requested 2026-11-16: selecting STORY_MAP in a step's observes group opened the shared story test at the first scenario that uses it, not the examples module that defines it.

*Given* the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Then observes CHECKOUT_TICKET, imported from ticket_story_examples.py <!-- id:st-z9fb9j -->  
*When* the Person selects CHECKOUT_TICKET in the Then's observes group <!-- id:st-cmjcrm -->  
*Then* ticket_story_examples.py opens at line 5, where CHECKOUT_TICKET is defined <!-- id:st-mmtlei -->  
  *But* the shared story test, whose Then observes it, does not open <!-- id:st-xge4ju -->

#### Scenario: A story test's callouts sit on the step that invokes them <!-- id:sc-edq4tx -->

*Given* the Files app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose docstring names the class Ticket <!-- id:st-4f71h2 -->  
*When* the Person views the shared story test <!-- id:st-s8q71l -->  
*Then* the line of the When that calls Ticket.delete carries a callout titled Ticket.delete, the operation it invokes <!-- id:st-pqx7oo -->  
  *But* the Given's line, calling only its seed, and the docstring's line carry none <!-- id:st-h8pph1 -->

#### Scenario: A step in a with-block Python story test invokes the operation its block calls <!-- id:sc-a1ml09 -->

*Given* the Files app shows the Stories tree of Archive Ticket's Python story test, whose `with when` block calls Ticket.delete on an object it holds <!-- id:st-g26r17 -->  
*When* the Person opens the When <!-- id:st-0zj3da -->  
*Then* the When shows an invokes group holding delete <!-- id:st-kgkzby -->

#### Scenario: A step's invokes are not judged while the session reads no Clean Engineering <!-- id:sc-53q4xp -->

*Given* checkout-flow works with Clean Engineering off, and Archive Ticket's Python story test's `with when` block calls Ticket.delete <!-- id:st-rsp5ed -->  
*When* the Person views the story test with the rules the whole working copy breaks <!-- id:st-1nmt32 -->  
*Then* the When carries no conforms-to-schema finding, since no operation is read for it to invoke <!-- id:st-ewi5jb -->
