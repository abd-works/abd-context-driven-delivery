---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Open UX Design In Claude Design

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Move Work Forward From Chat Bar > Integrate Practice Content Editor Apps In Chat Bar > Person --> Open UX Design In Claude Design |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: The ticket's UX design opens as a design canvas

*Given* checkout-flow has UX enabled  
  *And* checkout-flow has a UX design canvas  
*When* the Person opens checkout-flow's UX design from its ticket  
*Then* the UX design opens as a design canvas in Claude Design

#### Scenario: A ticket without UX has no design to open

*Given* billing-report has Stories and DDD enabled  
  *But* UX is not enabled for billing-report  
*When* the Person looks at billing-report's ticket  
*Then* the ticket offers no UX design
