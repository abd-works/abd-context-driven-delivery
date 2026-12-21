---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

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
