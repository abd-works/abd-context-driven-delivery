---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

### Domain terms

- ++live graph++ — the session's knowledge graph as it stands now, read again for a file when that file changes (`SessionGraph.alone`), holding every violation found in the files read.
- ++violation++ — a rule a node breaks, with its practice, file and the lines it covers.
- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++fix++ — the action the chat runs for a violation, a rule, or every violation shown, with the node, file and lines, rule, excerpt and message.
- ++fidelity dot++ — a coloured square on the chat bar for a fidelity of the stages shown; a red number on it is its violation count.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> Evidence: every scenario here is Intended. The Files app on release-2 marks the open file's broken rules with the Rules toggle on (Built 2026-11-15), and the Graph app does the rest in its own page (Observed, `.context/story-map.md` Review Violations In Graph App); since 2026-12-16 the board and the chat bar count violations from the live graph too (Built).

## Examples

### checkout-flow violations

| violation | practice | rule | file | lines |
| --- | --- | --- | --- | --- |
| ++Process Ticket Archive name++ | Stories | story-name-captures-system-mechanic | .context/story-map.md | 311 to 313 |
| ++Handle Ticket Deletion name++ | Stories | story-name-captures-system-mechanic | .context/story-map.md | 315 to 317 |
| ++Activate Ticket name++ | Clean Engineering | use-intention-revealing-names | space/kanban/ticket.py | 460 to 460 |

*Move Ticket size*, a right-size-story-nodes example, and *Ticket details budget*, a screen-story-budget example drawn in the information architecture's diagram, whose reader records no stories per screen, left the examples on 2026-11-17 (decided by the person): the switch is shown with the three above. *Handle Ticket Deletion name* and *Process Ticket Archive name* are the verb-noun-format examples since 2026-11-16 (decided by the person): the real check passes *Delete Ticket*, a verb and a noun, and also an opening word it does not list, such as *Ticket*, so the examples open with a generic verb (handle, process), which the graph lists for the judgment. Since 2026-11-22 verb-noun-format passes a generic verb and the judged rule story-name-captures-system-mechanic lists the story as a candidate, so these two are its examples: the Knowledge Graph app shows each as a candidate, not as an error.

### checkout-flow violation counts

| fidelity | count |
| --- | --- |
| Stories story map | 2 |
| Clean Engineering code | 1 |

## Story: Count Violations

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "default is to have a graph and just read the violations"; "board and chat generate" |

#### Scenario: Each fidelity dot counts its violations from the live graph

*Given* checkout-flow's live graph holds 3 violations  
*When* the chat bar reads checkout-flow's session  
*Then* the Stories story map dot shows 2 and the Clean Engineering code dot 1

#### Scenario: A file read again updates the dots without a validate

*Given* the Stories story map dot shows 2  
  *But* no validate has run since  
*When* the Files app reads story-map.md again, after Remove Tickets gained a second story, so it no longer holds a single child  
*Then* the Stories story map dot shows 1

#### Scenario: A session not generated yet shows no counts

*Given* billing-report is the active ticket  
  *But* no change has been generated for billing-report  
*When* the chat bar reads billing-report's session  
*Then* billing-report's dots show no counts

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "default is to have a graph and just read the violations"; "board and chat generate" |
| backlog, `.sessions/_backlog/fully-integrated-app-flow.md` | "better graph integration - load up front on session open, show all violations as a result of graph, no need for explicit run" |

#### Scenario Outline: Each tile counts its fidelity's violations from the live graph

*Given* checkout-flow's live graph holds 3 violations  
*When* the board shows checkout-flow's ${fidelity} tile  
*Then* the tile shows ${count} violations

##### Examples

| fidelity | count |
| --- | --- |
| Stories story map | 2 |
| Clean Engineering code | 1 |

#### Scenario: The guidance panel counts each fidelity's violations from the live graph

*Given* checkout-flow's ++live graph++ holds 2 ++violation++s of the Stories story map's rules and 1 of the Clean Engineering code's, an unnamed number in Ticket.activate, and no validate has run on it  
*When* the Person opens checkout-flow in the guidance panel  
*Then* the Stories story map's rules show a count of 2 and the Clean Engineering code's a count of 1, the same counts as the chat bar's dots

#### Scenario: The Knowledge Graph counts each practice's violations as the guidance panel does

*Given* checkout-flow's ++live graph++ holds 2 ++violation++s of the Stories story map's rules and 1 of the Clean Engineering code's, and the Person chose the Discovery stage alone  
*When* the Person opens checkout-flow's practice trees in the ++Knowledge Graph app++  
*Then* the Stories practice counts 2 violations and Clean Engineering none, the same counts as the session gives each practice, since the code's rules belong to Implementation, a stage not chosen  
  *And* the Story Map entry under Stories counts the same 2 as the epics it groups

#### Scenario: The Knowledge Graph counts again when the Person chooses another stage

*Given* checkout-flow's ++live graph++ holds 2 ++violation++s of the Stories story map's rules and 1 of the Clean Engineering code's, every file shows, and the ++Knowledge Graph app++ counts 2 on Stories and none on Clean Engineering while the Person has the Discovery stage alone chosen  
*When* the Person chooses the Implementation stage beside Discovery in the guidance panel  
*Then* the Knowledge Graph app reads its practice trees again for the node types Implementation adds, every branch it holds read in place, and reads the counts of its entries again, though every file still shows, and Clean Engineering counts 1, the same count as the session gives the practice  
  *And* the practices count the 3 violations between them, each on the one practice whose node holds it, as the session's counts of the practices add up to

#### Scenario: A violation of a rule two chosen fidelities carry counts once on its practice

*Given* checkout-flow's ++live graph++ holds 1 ++violation++ of refuse-unreadable-input, a rule the Clean Engineering model's rules and the code's both carry, in Ticket.settings_of, which answers an empty dict for settings it cannot parse, and the Person chose the Specification and Implementation stages  
*When* the Person opens checkout-flow's practice trees in the ++Knowledge Graph app++  
*Then* the Clean Engineering model's rules and the code's each count it, since it breaks a rule of each  
  *And* the Clean Engineering practice counts it once, the same count as the session gives the practice

#### Scenario: Rules turned on or off reads only the counts of the Knowledge Graph

*Given* the Person has a branch of checkout-flow's Clean Engineering tree open in the ++Knowledge Graph app++, with Rules off  
*When* the Person turns Rules on in the guidance panel, or a check of the rules ends and changes the counts  
*Then* the Knowledge Graph app reads each entry's count of violations again and draws it, and reads none of its practice trees again  
  *And* every branch the Person had open stays open where it was

#### Scenario: The counts a check of the rules found show at once after a restart

*Given* the Person turned Rules on for checkout-flow, and the check of every file it began has ended and found 1 violation of the Clean Engineering code's rules in Ticket.activate  
*When* the cdd server starts again without being told to save, and checkout-flow's live graph is opened again  
*Then* the session counts the violation in Ticket.activate at once, from the saved graph, with no file read and no rule run again

#### Scenario: With Rules on at a restart only the files changed since the save are checked

*Given* Rules is on for checkout-flow, a check of every file ended and was saved, and the board code changed since, now adding a number it does not name in Board.reread  
*When* the cdd server starts again and opens checkout-flow's session  
*Then* a check begins in the background with no one turning Rules on again, and reads the board code alone  
  *And* once it ends, the session counts the violation in Board.reread beside the one in Ticket.activate, and the guidance panel's version moves so each page reads the counts again
