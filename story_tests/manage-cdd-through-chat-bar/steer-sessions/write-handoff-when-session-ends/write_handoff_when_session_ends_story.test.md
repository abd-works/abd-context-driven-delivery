---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Write Handoff When Session Ends

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/suggest-the-next-step.md` | "Automatic handoff" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: A handoff is written when the Person closes the session

*Given* checkout-flow is the active ticket  
  *And* work has been done in its session  
*When* the Person closes the session  
*Then* the chat panel says a handoff was written into checkout-flow's session folder  
  *And* it offers Open handoff

#### Scenario: Opening the written handoff shows it in the Inspector

*Given* the chat panel offers the ++handoff written++ card  
*When* the Person opens the handoff  
*Then* the handoff opens in the Inspector  
  *And* the card leaves the chat panel
