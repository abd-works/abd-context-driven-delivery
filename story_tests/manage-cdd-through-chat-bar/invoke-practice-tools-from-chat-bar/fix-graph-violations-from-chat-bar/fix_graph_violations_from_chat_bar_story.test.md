---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Fix Graph Violations From Chat Bar

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-06 | "board and chat ... fix" |

#### Scenario: Fix in the action picker fixes the selected fidelities' violations

*Given* checkout-flow's live graph holds 3 violations  
  *And* only the Stories story map dot is selected on the chat bar  
*When* the Person runs Fix from the action picker  
*Then* the chat receives the fix for Process Ticket Archive name and Handle Ticket Deletion name
