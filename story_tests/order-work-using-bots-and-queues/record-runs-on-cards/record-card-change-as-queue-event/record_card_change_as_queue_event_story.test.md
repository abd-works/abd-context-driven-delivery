---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Record Card Change As Queue Event

### Behaviors

#### Scenario: Each change to a card is kept as a dated event

*Given* card ++Add the pause button++ is on the queue of a chat working in session ++graph-fixes++  
*When* the card is marked done, then reopened, then the person's words ++use the band's own pause icon++ are filed on it as an interruption  
*Then* the session's queue archive keeps three events on the card, done, reopened and interrupted, in that order, each with when it happened  
  *And* the interrupted event keeps the person's words ++use the band's own pause icon++

#### Scenario: A review the person sends back is kept as an event

*Given* card ++Add the pause button++ waits on the person's [human review]  
*When* the person answers it ++the icon is too small++, which is not an approval  
*Then* the session's queue archive keeps a sent back event on the card with the person's answer ++the icon is too small++
