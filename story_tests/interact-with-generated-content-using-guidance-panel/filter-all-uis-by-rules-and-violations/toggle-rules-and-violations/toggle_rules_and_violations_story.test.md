---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

### Domain terms

- ++Files app++ — the guidance page's File Explorer and Content Viewer panes beside the chat, which list the session's files the guidance panel chooses and show the open ones in the source view (`space/guidance_panel/app/file-explorer/`, `space/guidance_panel/app/content-viewer/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders.
- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

> Evidence: every scenario here was requested on 2026-11-15 and is Built on the file-manager branch (the Stories root, folder and scroll scenarios on 2026-11-15, from "why is story graph empty", "module would show multiple files" and "we should scroll to line of member if it's below the fold"), held by `space/guidance_panel/app/shared/files/files-graph.spec.ts` (the page), `story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render-practice-graph-in-practice-explorer.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers), and `space/session/session_graph_spec.py` (the edges of the session's graph operations); none is walked in the browser yet.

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

## Story: Toggle Rules And Violations

### Evidence

| Source | Note |
|--------|------|
| the person, 2026-11-20 | "Which callouts show follows the file view's filters: the practices chosen and the graph's connectors." |
| the person, 2026-11-20, third wave | Which callouts a file shows is decided in Python, and the page draws what comes back. |
| the person, 2026-12-15, "you can kill this we dont need connectors any more" | the Knowledge Graph app's connectors no longer narrow anything; the guidance panel's stages, practices and formats decide |
| the person, 2026-12-15, over the story map's link from Toggle Stages to Display Stage Strip: "where the F are the callouts" | a link into a file outside the session's areas carries its callout like any other; only a stage, practice or format turned off leaves it out |
| `space/session/files/file_view_filter.py` `FileViewFilter`, `space/session/practices/file_listing.py` `FileListing.shows` | the session's guidance selection decides each callout |
| walk of the Files app on a copy of round 3's combined project, 2026-11-20 (`round-3-fix-shots/pixel-wave3/`) | Observed: with DDD turned off the scenario's callouts into the domain model leave the rendered view and the source view, and come back with DDD on. |

Every pane of the guidance page reads a file following the session's guidance selection (`session.file` `follows_selection`), and the session answers only the callouts it shows: a callout into a file of a stage, practice or format turned off is left out, whatever the session's areas hold. The page's part, asking for it and reading the open files and the nodes chosen again when the selection changes: `space/guidance_panel/app/shared/files/file-callouts.spec.ts`, `files-page.spec.ts`, `files-graph.spec.ts`; in a real browser: `toggle-rules-and-violations.story.ui_e2e_spec.py`.

#### Scenario: A practice turned off leaves out the callouts into its files

*Given* Delete Ticket's Given links the ticket to space/kanban/ticket.py and its Then links the board to the kanban's class model, both files of Clean Engineering
*When* the Person views the scenarios file with Clean Engineering turned off
*Then* the scenarios file carries no callout, in the rendered view and the source view alike
*When* the Person turns Clean Engineering on again
*Then* line 7 carries its callout into ticket.py and line 9 its callout into the class model

#### Scenario: A callout into a file no practice declares shows whatever is turned off

A note belongs to no practice, so no practice turned off can hide it.

*Given* a note, notes/reading.md, links to notes/plain.md, and no fidelity declares either
*When* the Person views notes/reading.md with Clean Engineering turned off
*Then* line 1 carries its callout into notes/plain.md

#### Scenario: A link to a heading not there, in a file left out, says nothing

*Given* a markdown file of no practice links to a heading the kanban's class model does not have
*When* the Person views it with Clean Engineering turned off, then on again
*Then* the line carries no callout
  *But* with the class model listed, the line's callout says the model has no heading no-such-heading

#### Scenario: A link to a file not there says so whatever is turned off

A file that is not there is in no list of files, so no filter hides the callout that says it is missing.

*Given* a markdown file links to nowhere/gone.md, a file not there
*When* the Person views it with Clean Engineering turned off
*Then* the line's callout says nowhere/gone.md is not there

#### Scenario: A read that sends no filter holds every callout

An agent, or a page that lists no session's files, reads a file without the file view's filters.

*Given* the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test
*When* an agent reads the shared story test, following no guidance selection
*Then* the When's line carries delete and the Then's line carries CHECKOUT_TICKET

#### Scenario: A callout into a file outside the session's areas shows while its practice is on

*Given* the story map links Delete Ticket to its scenarios file, and checkout-flow's areas hold only the kanban package  
*When* the Person views the story map with Stories on  
*Then* line 5 carries its callout into Delete Ticket's scenarios file, though the session's areas do not hold that file

#### Scenario: Turning a fidelity's rules off and on again takes its violations out of every pane and back

*Given* the guidance panel shows the rules of the Stories story map and of the Clean Engineering code on, and the Knowledge Graph app marks ++Delete Ticket++ with the rules it breaks  
*When* the Person turns the Stories story map's rules off in the guidance panel  
*Then* neither the Knowledge Graph app's tree nor the File Explorer's graph list shows a rule of the story map on ++Delete Ticket++, and the Content Viewer shows none on ++story map++  
*When* the Person turns the Stories story map's rules on again  
*Then* every pane shows the story map's rules on ++Delete Ticket++ again, and the rules of ++ticket code++ stayed shown throughout

#### Scenario: Turning one rule off leaves the other rules of its fidelity shown

*Given* the guidance panel shows the Stories story map's rules on, listing each of them with a switch of its own  
*When* the Person turns the rule story-name-captures-system-mechanic off  
*Then* no pane shows story-name-captures-system-mechanic on ++Delete Ticket++, while the story map's other rules still show  
*When* the Person turns story-name-captures-system-mechanic on again  
*Then* every pane shows it on ++Delete Ticket++ again

#### Scenario: Cross-file adds the rules that compare files, and a file opens with them at once

*Given* the guidance panel shows the Clean Engineering code's rules on and Cross-file off, so ++ticket code++ shows only the rules its own read finds  
*When* the Person turns Cross-file on in the guidance panel  
*Then* ++ticket code++ shows, beside its own broken rules, those only the rules that compare files find, such as operation-has-a-proving-test on ++Ticket.activate++  
*When* the Person opens ++board code++ with Cross-file on while the read of every file it begins is still under way  
*Then* ++board code++ shows its text and its broken rules in one read, under a second, without waiting for that read of every file, and says the read is under way

#### Scenario: Turn Rules off so no rule is read or counted

*Given* the guidance panel shows Rules on and each practice's count of violations  
*When* the Person turns Rules off in the guidance panel  
*Then* the session keeps Rules off, every practice's count shows 0, and no pane reads a file with its rules or shows a broken rule on a node  
*When* the Person turns Rules on again  
*Then* the counts and the broken rules show as before
