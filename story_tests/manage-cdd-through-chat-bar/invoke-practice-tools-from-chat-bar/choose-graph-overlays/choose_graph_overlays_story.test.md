---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Choose Graph Overlays

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-11 | "right after practices we need + overlay button where we can add one or more graph overlays ... can select more than one" |
| `harness/graph/graph.py` | `Graph.overlays` applies the patterns named; validate checks the rules they add |

#### Scenario: Choose a pattern as the session's overlay

*Given* checkout-flow's session has chosen no overlays  
*When* the Person chooses ++lern_domain_driven++ as an overlay of checkout-flow  
*Then* checkout-flow's overlay choices show ++lern_domain_driven++ chosen  
  *And* checkout-flow's session.json keeps lern_domain_driven among its overlays  
  *And* the chat bar goes on to Display Overlay Icons

#### Scenario: Choose a second pattern beside the first

*Given* checkout-flow's session has chosen ++lern_domain_driven++  
*When* the Person also chooses ++cdd_architecture++  
*Then* checkout-flow's overlay choices show lern_domain_driven and cdd_architecture chosen

#### Scenario: Take a chosen pattern out

*Given* checkout-flow's session has chosen ++lern_domain_driven++ and ++cdd_architecture++  
*When* the Person takes lern_domain_driven out of checkout-flow's overlays  
*Then* checkout-flow's overlay choices show only cdd_architecture chosen

#### Scenario: Apply the chosen overlays to the session's graph

*Given* checkout-flow's session has its graph open with no overlays  
*When* the Person chooses ++lern_domain_driven++ as an overlay of checkout-flow  
*Then* checkout-flow's graph applies lern_domain_driven

#### Scenario: Refuse a name that is no pattern

*Given* checkout-flow's session has chosen no overlays  
*When* the Person chooses astrology as an overlay of checkout-flow  
*Then* the choice is refused, naming astrology as no pattern  
  *But* checkout-flow's overlays are not changed

Intended: the request names no refusal; a name that is no pattern would otherwise be kept as an overlay that applies nothing.
