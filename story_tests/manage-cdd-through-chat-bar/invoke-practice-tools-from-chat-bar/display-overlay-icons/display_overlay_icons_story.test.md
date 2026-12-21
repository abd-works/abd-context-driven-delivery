---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Display Overlay Icons

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-11 | "adds a new icon to bar, pushing action and format", "icon is first and last letter of pattern" |
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-view.tsx` | `LineView` draws the fidelity dots, the format chips, then the action button |

#### Scenario: Show each overlay's icon between the + and the format chips

*Given* checkout-flow's session has chosen ++lern_domain_driven++ and ++cdd_architecture++  
*When* the chat bar draws checkout-flow's line  
*Then* after the fidelity dots it shows the +, then LN and CS  
  *And* the format chips and the action button follow them  
  *And* LN names lern_domain_driven on hover

#### Scenario: Show only the + with no overlay chosen

*Given* checkout-flow's session has chosen no overlays  
*When* the chat bar draws checkout-flow's line  
*Then* the + follows the fidelity dots with no overlay icon after it

Evidence still missing: the chat bar's TypeScript story tests were removed in commit 8c56ab052, so this story's drawing is checked by eye on the live chat bar; its icons and choices come from the Ticket, whose answers the Python acceptance tests check.
