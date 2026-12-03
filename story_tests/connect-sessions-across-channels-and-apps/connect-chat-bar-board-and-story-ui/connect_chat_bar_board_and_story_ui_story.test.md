---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Connect Chat Bar Board And Story UI <!-- id:ep-c2aahi -->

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

## Story: Open Board Side Panel From Chat Bar <!-- id:st-ah8pgo -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "chat band -> board side panel" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: The board opens beside the chat with the active ticket outlined <!-- id:sc-jplm0i -->

*Given* ++checkout-flow++ is the active ticket <!-- id:st-ce1dne -->  
  *But* the board is not open <!-- id:st-yhd3o5 -->  
*When* the Person opens the board from the chat band <!-- id:st-flpg4p -->  
*Then* the board opens beside the chat <!-- id:st-h9buxr -->  
  *And* ++checkout-flow++'s tile has the thick orange outline <!-- id:st-m9cr2u -->

## Story: Keep Chosen Formats Across Actions In A Fidelity <!-- id:st-bfap0z -->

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

## Story: Start Ticket Session From Increment <!-- id:st-88yyw0 -->

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | "increment view of story ui → create a ticket on board on demand in backlog with proper naming reference to story map increment" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: Creating a ticket from an increment adds a backlog ticket named after it <!-- id:sc-rpm8d2 -->

*Given* ++checkout-flow++'s story map shows Story UI's Increment View <!-- id:st-8a4um3 -->  
  *But* ${increment} has no ticket <!-- id:st-anzu86 -->  
*When* the Person creates a ticket for ${increment} <!-- id:st-jsejd1 -->  
*Then* a ticket named "${ticket name}" appears in the board's BACKLOG <!-- id:st-57p4c4 -->  
  *And* it has its own session for ${stories} <!-- id:st-llpww0 -->

##### Examples

| increment | ticket name | stories |
| --- | --- | --- |
| Increment 1: Start Ticket Work | checkout-flow story map · Increment 1: Start Ticket Work | Open Ticket Session, Activate Ticket, Add Backlog Item |
| Increment 2: Maintain Tickets | checkout-flow story map · Increment 2: Maintain Tickets | Move Ticket, Ticket Archive, Delete Ticket |

## Story: Show Increment Ticket In Story UI <!-- id:st-4tk1oz -->

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | "add" on Show Increment Ticket In Story UI |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: An increment with a ticket shows it and offers no second one <!-- id:sc-i75yzs -->

*Given* ++Increment 2: Maintain Tickets++ has the ticket "checkout-flow story map · Increment 2: Maintain Tickets" in BACKLOG <!-- id:st-dcbklc -->  
*When* the Person switches the story map to Story UI's Increment View <!-- id:st-iqbnwy -->  
*Then* ++Increment 2: Maintain Tickets++ shows its ticket in BACKLOG <!-- id:st-q1tevg -->  
  *And* creating a ticket is disabled for it <!-- id:st-u6xrix -->

#### Scenario: An increment without a ticket still offers one <!-- id:sc-befizy -->

*Given* ++Increment 2: Maintain Tickets++ has a ticket <!-- id:st-16xsde -->  
  *But* ++Increment 1: Start Ticket Work++ has none <!-- id:st-azhhvg -->  
*When* the Person switches the story map to Story UI's Increment View <!-- id:st-8a7te0 -->  
*Then* ++Increment 1: Start Ticket Work++ offers Create ticket <!-- id:st-56gbzh -->

## Story: Send Command To Chat <!-- id:st-o20t3x -->

Acceptance tests: `harness/chat/chat_spec.py` for one sender and for resends, `harness/chat/chat_heavy_spec.py` for senders at once.

### Evidence

| Source | Note |
|--------|------|
| exploratory testing, 2026-11-26 (pip-5) | a refresh and a board's Open sent at the same moment left one message; the other was lost though both sends answered |
| exploratory testing, 2026-11-26 (pip-7) | a message resent while the chat was still showing it was shown twice, and listed as waiting |

#### Scenario: Commands sent to one chat at the same moment each reach it <!-- id:sc-rk3c1g -->

*Given* a connected chat <!-- id:st-4vwaim -->  
*When* the Files app sends it a refresh and a board's Open at the same moment, from two senders <!-- id:st-v488vc -->  
*Then* both commands wait for the chat, each in its own message <!-- id:st-bmhilw -->  
  *And* the chat takes each one once at its next check-in <!-- id:st-y9zppm -->

#### Scenario: A message the chat may still be showing is not resent <!-- id:sc-4gkl04 -->

*Given* the chat took a message moments ago and has not yet said whether it showed it <!-- id:st-7ykfxd -->  
*When* the Person resends the message <!-- id:st-kulzi6 -->  
*Then* the resend is refused, naming the message <!-- id:st-apkx4s -->  
  *And* the message stays taken until the chat says it showed it <!-- id:st-3o72ld -->

#### Scenario: A message taken long ago and resent is shown once <!-- id:sc-5jsx1o -->

*Given* the chat took a message and never said whether it showed it, as a chat bar that reloads forgets <!-- id:st-yawfjx -->  
*When* the Person resends the message <!-- id:st-laam22 -->  
  *And* the chat then says it showed it after all <!-- id:st-ip81hv -->  
*Then* the message is listed as shown <!-- id:st-qjpv2a -->  
  *And* the chat is not given it again at its next check-in <!-- id:st-b22hqj -->

