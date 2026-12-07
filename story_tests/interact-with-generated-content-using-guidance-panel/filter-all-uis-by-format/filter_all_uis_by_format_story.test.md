---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Filter All UIs By Format

### Domain terms

- ++format++ — what an action writes: diagram (drawio), markdown, or code (python, typescript, javascript, html).
- ++increment++ — a slice of the story map's stories built together.
- ++backlog ticket++ — a ticket in the board's BACKLOG column, with its own session.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### tickets

| ticket |
| --- |
| ++checkout-flow++ |

### increments of checkout-flow's story map

| increment | stories | ticket name |
| --- | --- | --- |
| ++Increment 1: Start Ticket Work++ | Open Ticket Session, Activate Ticket, Add Backlog Item | checkout-flow story map · Increment 1: Start Ticket Work |
| ++Increment 2: Maintain Tickets++ | Move Ticket, Ticket Archive, Delete Ticket | checkout-flow story map · Increment 2: Maintain Tickets |

## Story: Keep Chosen Formats Across Actions <!-- id:st-bfap0z -->

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | "have format saved across actions in fidelity" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: The picked formats stay picked when the action changes <!-- id:sc-r23oek -->

*Given* ++checkout-flow++ is the active ticket <!-- id:st-ikanvc -->  
  *And* the diagram, markdown and code formats are picked for its fidelity <!-- id:st-gadydx -->  
*When* the Person switches the band's action from generate to ${action} <!-- id:st-xz3y70 -->  
*Then* the diagram, markdown and code formats stay picked <!-- id:st-cep92a -->  
  *And* ${action} writes those formats <!-- id:st-q1dzhk -->

##### Examples

| action |
| --- |
| render |
| sketch |
| iterate |
| document |

#### Scenario: Turning a format off applies to every later action <!-- id:sc-iyy6xt -->

*Given* the diagram, markdown and code formats are picked <!-- id:st-9v9kq8 -->  
*When* the Person turns the code format off <!-- id:st-l8wqum -->  
*Then* generate, render, sketch, iterate and document all write diagram and markdown only <!-- id:st-4lgzwg -->
