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

> Evidence: every scenario here is Intended. The Files app on release-2 marks the open file's broken rules with the Rules toggle on (Built 2026-11-15), and the Graph app does the rest in its own page (Observed, `.context/story-map.md` Review Violations In Graph App); the board and the chat bar count violations from the last validation report today.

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

## Story: Correct Violations

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "board and chat ... fix"; "/fix is a first class action; fix rule; file; default across all rules / files" |
| artifact comment, 2026-11-06 | "fix button belongs on rule not top" |
| Graph app, Copy Correct Prompt (Observed) | `source/violation-prompt.ts` |

#### Scenario: Fixing one violation sends it alone to the chat

*Given* the Files app shows checkout-flow's violating nodes, opened from the chat  
*When* the Person fixes Process Ticket Archive name  
*Then* the chat that opened the page receives the fix for Process Ticket Archive name, with its node, file, lines, rule, excerpt and message  
  *And* Handle Ticket Deletion name stays unfixed

#### Scenario: Fixing a rule sends every violation of it

*Given* story-name-captures-system-mechanic holds Process Ticket Archive name and Handle Ticket Deletion name  
*When* the Person fixes the rule story-name-captures-system-mechanic  
*Then* the chat receives one fix for both story-name-captures-system-mechanic candidates

#### Scenario: Fixing all sends every violation the Knowledge Graph app shows

*Given* the Knowledge Graph app shows only the Stories practice's 2 violations  
*When* the Person fixes all  
*Then* the chat receives one fix for Process Ticket Archive name and Handle Ticket Deletion name  
  *But* not for the Clean Engineering violation, which the Knowledge Graph app does not show

#### Scenario: Fixing a rule in the file view comments on each place it breaks

*Given* the Files app shows checkout-flow's story map with its rules, opened from checkout-chat, which has checked in  
*When* the Person fixes the rule story-name-captures-system-mechanic in the file view  
*Then* the checkout-chat queue holds one fill with a fix comment on Process Ticket Archive's line and one on Handle Ticket Deletion's line  
  *And* both comments show on the story map as sent

#### Scenario: Fixing one place in the file view sends it alone

*Given* the Files app shows checkout-flow's story map with its rules, opened from checkout-chat, which has checked in  
*When* the Person fixes story-name-captures-system-mechanic on Handle Ticket Deletion's line in the file view  
*Then* the checkout-chat queue holds one fill with the fix comment on Handle Ticket Deletion's line alone

#### Scenario: Fixing all in the file view sends every broken place

*Given* the Files app shows checkout-flow's story map with its rules, opened from checkout-chat, which has checked in  
*When* the Person fixes all in the file view  
*Then* the checkout-chat queue holds one fill with a fix comment on every place a rule breaks the story map

#### Scenario: A fixed violation leaves the Knowledge Graph app once its file is read again

*Given* the chat has worked on the fix for Process Ticket Archive name  
*When* the Files app reads story-map.md again  
*Then* Process Ticket Archive name leaves the Knowledge Graph app  
  *And* Handle Ticket Deletion name stays
