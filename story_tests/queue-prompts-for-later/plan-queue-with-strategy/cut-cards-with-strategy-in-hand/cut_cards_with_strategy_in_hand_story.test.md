---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Cut Cards With Strategy In Hand

### Behaviors

#### Scenario: A card naming a strategy the lead has not read since its last card brings the strategy's Cards and Rules

*Given* the lead's chat cut a card before, and has not read the strategy ++bug fix++ since  
*When* the lead queues a card whose text says Strategy: ++bug fix++  
*Then* the answer holds the Cards and the Rules of ++bug fix++, with the whole path of its file

#### Scenario: A strategy read since the last card is not given again

*Given* the lead's chat read the strategy ++bug fix++ with queue-planning.strategy after its last card was cut  
*When* the lead queues a card whose text says Strategy: ++bug fix++  
*Then* the answer names ++bug fix++ as the card's strategy and holds none of its parts

#### Scenario: A card naming no strategy is told to name one

*When* the lead queues a card whose text names no strategy, or one CDD does not keep  
*Then* the card is queued, and the answer tells the lead to name its strategy on a line Strategy: <name>, listing the strategies CDD keeps

#### Scenario: A second bug fix card for a robot that holds one asks for the causes first

*Given* the robot ++Graph++ holds an open card whose text says Strategy: ++bug fix++  
*When* the lead gives ++Graph++ another card whose text says Strategy: ++bug fix++  
*Then* the answer lists the open ++bug fix++ card ++Graph++ already holds  
  *And* it tells the lead to group the defects into themes and find the cause of each before cutting another card

#### Scenario: A robot is handed the strategy of its card and its other cards

*Given* the robot ++Graph++ holds two open cards, the first saying Strategy: ++bug fix++  
*When* the queue hands out ++Graph++'s first card  
*Then* the card handed names ++bug fix++ and the whole path of its file  
  *And* it names ++Graph++'s other open card, to read for a cause they share before the first
