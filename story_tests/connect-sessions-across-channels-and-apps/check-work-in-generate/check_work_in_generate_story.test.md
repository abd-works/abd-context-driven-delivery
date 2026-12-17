---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Check Work In Generate

### Domain terms

- ++generate++ — the action that writes a fidelity's files for the picked practices, then reloads the graph and judges the rules.
- ++latest graph++ — the knowledge graph generate reloads from the session's files, holding every violation.
- ++violation++ — a rule a node breaks, with its practice, file and the lines it covers.
- ++fix++ — the action that sends `/actions-fix` for a violation, a rule, a file or every violation.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### checkout-flow violations

| violation | practice | rule | file | lines |
| --- | --- | --- | --- | --- |
| ++Ticket Archive name++ | Stories | verb-noun-format | .context/story-map.md | 86 to 88 |
| ++Delete Ticket name++ | Stories | verb-noun-format | .context/story-map.md | 90 to 92 |
| ++Ticket details budget++ | UX | screen-story-budget | harness/.context/information-architecture.drawio | 8 to 10 |
| ++Activate Ticket name++ | Clean Engineering | use-intention-revealing-names | space/kanban/ticket.py | 212 to 213 |

## Story: Load Graph And Show Violations When A Session Opens

### Domain terms

- ++saved graph++ — the session's knowledge graph as last saved in its work folder (`graph.json`), with the manifest of the files it read, so a session opened again reads only the files changed since (`space/session/session_graph.py` *SessionGraph*, CDR 0005).
- ++warm read++ — the read that makes the session's graph current as a chat opens the session, on a thread of its own, so the first view finds it under way (`SessionGraph.warm`).
- ++violation count++ — how many violations a fidelity or a session has, shown on the board's tiles and beside the chat bar's practice dots.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Load Graph And Show Violations When A Session Opens | Requested (`board-enhancements.md`, "load up from on session open show all violations as a result of graph no need for explicit run"); a file changed afterwards refreshes only that file and updates the counts |
| commit 6498be9a8 (2026-12-07), `SessionGraph.warm`, `Sessions.warm_open_in`, `OpenSessions._warmed` | Built: a session's graph warms as a chat opens it, held from the saved graph with only the files changed since read again; a view asked for while the warm read runs waits for it instead of starting a second read; a failure of the warm read is written to the session's log |
| `harness/graph/page_opened_by_names_spec.py`, "the Graph app's page opened on a project"; `SessionGraph._graph_made` | Observed (2026-12-17): with no saved graph the session's graph opens by the names its files give (`GraphReads.open_names`) and reads no file whole, so a view finds it open at once |
| `space/kanban/ticket.py` `FidelityProgress.violation_count` | Built (2026-12-16): the counts come from the live graph with no validate run, with the judged findings of the latest report |

#### Scenario: Opening a session shows its graph's violations with no validate run

*Given* the session checkout-flow has a ++saved graph++ holding the violations ++Ticket Archive name++, ++Ticket details budget++ and ++Activate Ticket name++  
  *And* `.context/story-map.md` was changed since the graph was saved, so it now breaks verb-noun-format as ++Delete Ticket name++ too  
  *But* nobody has run validate since  
*When* a chat opens the session checkout-flow  
*Then* the session's graph is read from the saved graph, with only `.context/story-map.md` read again  
  *And* the guidance panel counts 4 violations for checkout-flow  
  *And* the chat bar counts 2 violations beside Stories, 1 beside UX and 1 beside Clean Engineering

#### Scenario: Opening a session with no saved graph opens it by names, reading nothing whole

*Given* the session checkout-flow has no ++saved graph++  
*When* a chat opens the session checkout-flow  
*Then* the session's graph opens by the names its files give, and no file is read whole  
  *And* the session's log holds no line of a whole graph read  
  *And* the guidance panel and the chat bar count the 4 violations of checkout-flow

#### Scenario: A file changed after the session opened updates the counts

*Given* the session checkout-flow is open, its graph holding 4 violations  
*When* `.context/story-map.md` is changed so Ticket Archive is renamed Archive Ticket  
*Then* the session's graph reads `.context/story-map.md` again and no other file  
  *And* the chat bar counts 1 violation beside Stories, and the guidance panel counts 3 for checkout-flow

#### Scenario: A view asked for while the session's graph loads waits for that load

*Given* a chat opened the session checkout-flow and its ++warm read++ is still under way  
*When* the Story UI asks for the story map of checkout-flow  
*Then* the Story UI is answered from the graph the warm read made current  
  *But* no second read of the working copy is started

#### Scenario: A warm read that fails is written to the session's log

*Given* the cdd server cannot read the working copy of checkout-flow, its worker process ending before the read finishes  
*When* a chat opens the session checkout-flow and its ++warm read++ fails  
*Then* the session's log holds the failure and its reason, named as the session graph warm

#### Scenario: Another chat opening the session starts no second warm read

*Given* a chat opened the session checkout-flow and its ++warm read++ is still under way  
*When* another chat opens the session checkout-flow  
*Then* the ++warm read++ already under way is the only read of checkout-flow's working copy

#### Scenario: A view waiting for a slow warm read is told what the warm read is doing

*Given* a chat opened the session checkout-flow and its ++warm read++ says it is Reading classes  
*When* the Story UI asks for the story map of checkout-flow and waits on the ++warm read++ for longer than the few seconds between reports  
*Then* the Story UI's call is told Waiting for the session's graph read begun as it opened: Reading classes

#### Scenario: A view behind another session's warm read makes its own graph current at once

*Given* the cdd server restores the session main's saved graph in its ++warm read++  
  *And* checkout-flow's ++warm read++ waits its turn behind main's  
*When* the Story UI asks for the story map of checkout-flow  
*Then* checkout-flow's graph is made current for the Story UI at once, without waiting for main's ++warm read++ to end

#### Scenario: A view asked for after the warm read failed makes the graph current itself

*Given* checkout-flow's ++warm read++ failed, its failure written to the session's log  
*When* the Story UI asks for the story map of checkout-flow  
*Then* checkout-flow's graph is made current on the Story UI's own call

## Story: Refresh Graph After Generate

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "generate → load refreshed graph based on changes immediately" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Generate reloads the graph from the changed files

*Given* checkout-flow is the active ticket, with Stories, UX and Clean Engineering enabled  
  *But* no change has been generated yet  
*When* the Person generates checkout-flow's files  
*Then* the graph reloads from the changed files  
  *And* the band says the latest graph holds 4 violations

#### Scenario: Generate with no practice picked is refused

*Given* checkout-flow is the active ticket  
  *But* no practice is picked on the band  
*When* the Person generates checkout-flow's files  
*Then* nothing is generated and the graph is not reloaded  
  *And* the band says to pick at least one practice

#### Scenario: One written Python story test is refreshed

*Given* the graph holds the Stories of a project the size of this repository  
*When* generate refreshes the graph with the one Python story test it wrote  
*Then* the graph holds that story test as it is written now (target: speed at most 5 s on dataset cdd-stories-one-python-story-test)  
  *And* the stories of every other file stay as they were

#### Scenario: Five written files are refreshed together

*Given* the graph holds the Stories of a project the size of this repository  
*When* generate refreshes the graph with the five scenarios files and story tests it wrote  
*Then* the graph holds the five files as they are written now (target: speed at most 9 s on dataset cdd-stories-five-written-files)  
  *And* the stories of every other file stay as they were

#### Scenario: The written story map is refreshed

*Given* the graph holds the Stories of a project the size of this repository  
*When* generate refreshes the graph with the story map it wrote  
*Then* the graph holds the story map as it is written now (target: speed at most 2 s on dataset cdd-story-map)  
  *And* each story the map still holds keeps its scenarios

#### Scenario: The story map with one story renamed by hand is refreshed

*Given* the graph holds the Stories of a project the size of this repository, one story renamed in the story map's file since the graph read it  
*When* the graph is refreshed with the story map  
*Then* the graph holds that story under its new name (target: speed at most 5 s on dataset cdd-story-map-one-story-renamed)  
  *And* every other story keeps its scenarios

## Story: Attach Violations To Latest Graph

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "violations now attached to latest graph automatically" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: The latest graph's violations show on every view

*Given* checkout-flow is the active ticket  
*When* generate reloads the graph  
*Then* the ++${violation}++ violation shows on the band's ${practice} square  
  *And* it shows on checkout-flow's tile, the story map's cards and the Inspector

##### Examples

| violation | practice |
| --- | --- |
| Ticket Archive name | Stories |
| Ticket details budget | UX |
| Activate Ticket name | Clean Engineering |

#### Scenario: A fixed violation leaves every view

*Given* the latest graph holds the ++Ticket Archive name++ violation  
*When* the Person fixes the ++Ticket Archive name++ violation  
*Then* the graph reloads  
  *And* the violation leaves the band, the tile, the story map and the Inspector

## Story: Judge Rules During Generate

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "judge validation must be part of generate, eg merge the two actions" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Generate judges the rules and groups the violations by rule

*Given* checkout-flow is the active ticket  
  *But* no change has been generated yet  
*When* generate writes checkout-flow's files  
*Then* each violation card in the Inspector names the rule it broke  
  *And* the cards are grouped by rule, with verb-noun-format holding 2  
  *And* no separate validate run is needed

## Story: Fix Graph Violations

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "fix is a first class action; fix rule; file; default across all rules / files" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Fix with nothing picked fixes every violation

*Given* checkout-flow's latest graph holds the 4 ++checkout-flow violations++  
  *And* fix is the band's action  
*When* the Person runs fix  
*Then* `/actions-fix` runs on every violation  
  *And* the graph reloads with none left

#### Scenario Outline: Fix runs on the scope the Person picks

*Given* checkout-flow's latest graph holds the 4 ++checkout-flow violations++  
*When* the Person fixes ${scope}  
*Then* `/actions-fix` runs on ${fixed}  
  *And* ${left} violations stay on the latest graph

##### Examples

| scope | fixed | left |
| --- | --- | --- |
| the rule verb-noun-format | Ticket Archive name and Delete Ticket name | 2 |
| the file space/kanban/ticket.py | Activate Ticket name | 3 |

#### Scenario: Fix with no violations does nothing

*Given* checkout-flow's latest graph holds no violations  
*When* the Person runs fix  
*Then* no fix is sent  
  *And* the band says the latest graph holds no violations here

## Story: Validate Fidelity On Demand

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | "validate is a slash command story only now" |

#### Scenario: Validate runs only as the slash command

*Given* checkout-flow's story map has been written  
*When* the Agent runs `/actions-validate` on .context/story-map.md  
*Then* a validation report is written for story-map.md  
  *And* the board and the chat bar offer no Validate of their own

## Story: Check Graph Rules When An Artifact Changes

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/fully-integrated-app-flow.md` "Validate on save" | when an artifact in a session changes, the graph rules run on it and the band's violation count updates, with no explicit validate |
| `story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_graph_rules_when_an_artifact_changes_story.test.py` | each scenario below, run on the session's real graph through the cdd server's tools |
| `harness/chat-ui/pane/hooks/chat-bar/changed-artifact.test.ts` | the chat bar calls session.check_changed_artifact after an edit that went through, and reads the board again |
| The person, 2026-12-10 | most edits go through node tools: the node tool checks the rules that apply then and there and returns the violations for the Agent to fix or judge not applicable; some rules fail the edit |
| `cdd_guidance/practices/stories/model/story_map.py` *StoryMapEditRefused* | Observed: a node tool already refuses an edit that cannot be made, naming the node, the edit and the reason |
| `space/kanban/ticket.py` `accept_violation` | Observed: a violation accepted as not applicable is kept accepted |
| Not built (checked 2026-12-10) | no node tool checks rules as part of its edit today; the node tool scenarios are Intended |

### Examples

| story map | file | holds |
| --- | --- | --- |
| ++one sub-epic map++ | .context/story-map.md | the epic Manage Customer Orders holding the one sub-epic Place New Order, which breaks child-count-fits-layer |
| ++place order map++ | .context/story-map.md | the epic Place New Order holding its four stories, which breaks no graph rule |
| ++nine story epic++ | .context/story-map.md | the epic Place New Order holding nine stories, the most child-count-fits-layer allows an epic that holds only stories |

#### Scenario: An edited story map's broken rule is counted on the chat bar

*Given* checkout-flow works on Stories, its story map generated  
  *But* no validate has run on it  
*When* the Agent edits .context/story-map.md into the ++one sub-epic map++  
*Then* the graph rules run on .context/story-map.md for stories-story-map, with no explicit validate  
  *And* the chat bar counts 1 violation on stories-story-map

#### Scenario: A fixed story map leaves the chat bar's count

*Given* checkout-flow's story map is the ++one sub-epic map++, its 1 violation counted on the chat bar  
*When* the Agent edits .context/story-map.md into the ++place order map++  
*Then* the graph rules run on .context/story-map.md again  
  *And* the chat bar counts no violation on stories-story-map

#### Scenario: A file no fidelity the chat bar shows declares is not checked

*Given* checkout-flow works on Stories  
*When* the Agent edits README.md  
*Then* no graph rule runs on README.md  
  *And* no validation report is written

#### Scenario: An edit that failed is not checked

*Given* checkout-flow's story map is the ++one sub-epic map++  
*When* the Agent's edit of .context/story-map.md fails  
*Then* the chat bar asks for no check of .context/story-map.md

#### Scenario: A node tool edit answers the violations it leaves

*Given* checkout-flow's story map holds the ++nine story epic++  
*When* the Agent adds the story Split Order to Place New Order through its node tool  
*Then* .context/story-map.md holds Split Order under Place New Order, written in every format the session keeps  
  *And* the node tool's answer names the violation child-count-fits-layer on Place New Order, holding ten stories where an epic of stories holds four to nine  
  *And* the chat bar counts 1 violation on stories-story-map

#### Scenario: A violation the Agent judges not applicable is not answered again

*Given* the node tool's answer named the violation child-count-fits-layer on Place New Order  
*When* the Agent accepts that violation as not applicable  
  *And* the Agent renames the story Split Order to Split Order By Warehouse through its node tool  
*Then* the node tool's answer names no violation  
  *And* the chat bar counts no violation on stories-story-map

#### Scenario: A rule that refuses edits fails the node tool edit

*Given* checkout-flow's story map holds the ++place order map++  
*When* the Agent renames one story under Place New Order to the name another story under it holds, through its node tool  
*Then* the node tool refuses the edit, naming the story, the rename and the rule that every story's identity is unique on the map  
  *But* .context/story-map.md is left as it was, in every format

#### Scenario: A node tool edit checks only the rules of its own fidelity

*Given* checkout-flow works on Stories and Clean Engineering  
*When* the Agent adds the story Split Order to Place New Order through its node tool  
*Then* the rules of stories-story-map run on Place New Order and the stories under it  
  *But* no rule of Clean Engineering runs for that edit

#### Scenario: An edit outside the session's areas is not checked

*Given* checkout-flow's areas hold the class Cart, in shop/cart.py, and nothing of its story map  
*When* the Agent edits .context/story-map.md into the ++one sub-epic map++  
*Then* no graph rule runs on .context/story-map.md, and no validation report is written  
*When* the Person chooses Validate on .context/story-map.md in the Files app's file menu  
*Then* the graph rules run on it, since the Person named it
