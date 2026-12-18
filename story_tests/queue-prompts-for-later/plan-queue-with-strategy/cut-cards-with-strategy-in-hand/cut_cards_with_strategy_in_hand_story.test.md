---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Cut Cards With Strategy In Hand

### Behaviors

#### Scenario: A card naming a strategy the chat does not hold in hand brings the strategy's Cards and Rules

*Given* the lead's chat has neither read the strategy ++bug-fix++ nor been given its Cards and Rules since the chat started and since the strategy's file last changed  
*When* the lead queues a card whose text has a line Strategy: ++bug-fix++  
*Then* the answer holds the Cards and the Rules of ++bug-fix++, with the whole path of its file

#### Scenario: A strategy the chat holds in hand is named, not given again

*Given* the lead's chat read the strategy ++bug-fix++ with queue-planning.strategy, or was given its Cards and Rules with an earlier card, since the chat started  
*When* the lead queues another card whose text has a line Strategy: ++bug-fix++  
*Then* the answer names ++bug-fix++ and the whole path of its file, and holds none of its parts

#### Scenario: A card naming no strategy is told to name one

*When* the lead queues a card whose text names no strategy, or one CDD does not keep  
*Then* the card is queued, and the answer tells the lead to name its strategy on a line Strategy: <name>, listing the strategies CDD keeps

#### Scenario: A second bug-fix card for a robot that holds one asks for the causes first

*Given* the robot ++Graph++ holds an open card whose text has a line Strategy: ++bug-fix++  
*When* the lead gives ++Graph++ another card whose text has a line Strategy: ++bug-fix++  
*Then* the answer lists the open ++bug-fix++ card ++Graph++ already holds  
  *And* it tells the lead to group the defects into themes and find the cause of each before cutting another card

#### Scenario: A robot is handed the strategy of its card and its other cards

*Given* the robot ++Graph++ holds two open cards, the first with a line Strategy: ++bug-fix++  
*When* the queue hands out ++Graph++'s first card  
*Then* the card handed names ++bug-fix++ and the whole path of its file  
  *And* it names ++Graph++'s other open card, to read for a cause they share before the first

#### Scenario: A strategy whose file changed since the chat held it is given again

*Given* the lead's chat was given the Cards and Rules of ++bug-fix++ with an earlier card  
  *And* the file of ++bug-fix++ changed since  
*When* the lead queues another card whose text has a line Strategy: ++bug-fix++  
*Then* the answer holds the Cards and the Rules of ++bug-fix++ again

#### Scenario: A chat started again is given the strategy again

*Given* the lead's chat was given the Cards and Rules of ++bug-fix++ with an earlier card  
  *And* the chat started again since, after a restart, a plugin reload or an /mcp reconnect  
*When* the lead queues another card whose text has a line Strategy: ++bug-fix++  
*Then* the answer holds the Cards and the Rules of ++bug-fix++ again

#### Scenario: A strategy named inside a sentence is not the card's strategy

*When* the lead queues a card whose text says Strategy: ++bug-fix++ only inside a sentence, on no line of its own  
*Then* the answer tells the lead the card names no strategy

#### Scenario: A robot handed a card whose strategy is not found is told so

*Given* the robot ++Graph++ holds an open card with a line Strategy: ++bugfix++, a name no strategy file has  
*When* the queue hands out ++Graph++'s card  
*Then* the card handed says the strategy ++bugfix++ was not found and lists the strategies CDD keeps

#### Scenario: A robot's other cards leave out the cards waiting

*Given* the robot ++Graph++ holds a card to work, a card waiting on the person's decision and a card waiting on another chat's work  
*When* the queue hands out ++Graph++'s card to work  
*Then* the card handed names neither waiting card among ++Graph++'s other cards
