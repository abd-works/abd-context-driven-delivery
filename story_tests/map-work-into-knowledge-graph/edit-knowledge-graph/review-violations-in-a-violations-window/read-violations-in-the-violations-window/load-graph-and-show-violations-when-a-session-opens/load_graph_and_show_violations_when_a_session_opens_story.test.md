---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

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
