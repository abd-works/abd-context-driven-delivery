---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Divide Board Into Swimlanes

### Behaviors

#### Scenario: Show a lane for each bot

*Given* checkout-flow and move-me are tagged bot:Patterns, billing-report is tagged bot:History, and pricing-rules has no bot tag  
*When* the Person turns the bot lanes on  
*Then* the board shows the lanes No bot, History and Patterns, in that order, since only No bot has a card in the Backlog  
  *And* checkout-flow and move-me show in the lane Patterns, billing-report in History, and pricing-rules in No bot  
  *And* the backlog item Search the catalog shows in the lane No bot  
  *And* each column shows its name, its count and its limit once, for the tickets of every lane together

#### Scenario: Move a ticket to another column inside its lane

*Given* the bot lanes are on, and move-me is In progress in Discovery in the lane Patterns  
*When* the Person moves move-me into Specification's In progress in the lane Patterns  
*Then* move-me shows In progress in Specification in the lane Patterns

#### Scenario: Keep a child ticket in the lane of its parent

*Given* the bot lanes are on, and gift-cards, a child of checkout-flow with no bot tag, is stacked in checkout-flow's card in the lane Patterns  
*When* the Person moves gift-cards out into Discovery's Done in the lane Patterns  
*Then* gift-cards shows as a card of its own in Discovery's Done in the lane Patterns

#### Scenario: Turn the bot lanes off

*Given* the bot lanes are on  
*When* the Person turns the bot lanes off  
*Then* the board shows no lane, and each stage shows its tickets in one In progress list and one Done list

#### Scenario: Remember the bot lanes when the board opens again

*Given* the Person turned the bot lanes on in this browser  
*When* the Person opens the board again  
*Then* the board still shows a lane for each bot

#### Scenario: Keep the name of each lane in sight

*Given* the bot lanes are on, and the board is wider than the page  
*When* the Person scrolls the board sideways to Complete  
*Then* the name of each lane still shows at the left of the board

#### Scenario: Put the lead's lane last

*Given* move-me is tagged bot:lead, checkout-flow is tagged bot:Patterns, billing-report is tagged bot:History, and pricing-rules has no bot tag  
*When* the Person turns the bot lanes on  
*Then* the board shows the lanes No bot, History, Patterns and lead, in that order

#### Scenario: Show a backlog item in the lane of its bot

*Given* the backlog item Overlay tests has the line Tags: bot:Patterns, and the backlog item Search the catalog has no Tags line  
*When* the Person turns the bot lanes on  
*Then* Overlay tests shows in the lane Patterns, and Search the catalog in the lane No bot

#### Scenario: Drag a ticket to another lane and column

*Given* the bot lanes are on, and move-me, tagged bot:Patterns and urgent, is In progress in Discovery in the lane Patterns  
*When* the Person drags move-me into Specification's In progress in the lane History  
*Then* move-me shows In progress in Specification in the lane History  
*And* move-me is tagged urgent and bot:History, and no longer bot:Patterns

#### Scenario: Drag a ticket to the lane with no bot

*Given* the bot lanes are on, and move-me is In progress in Discovery in the lane Patterns  
*When* the Person drags move-me into Discovery's In progress in the lane No bot  
*Then* move-me shows In progress in Discovery in the lane No bot, with no bot tag

#### Scenario: Drag a backlog item to another lane

*Given* the bot lanes are on, and the backlog item Search the catalog is in the lane No bot  
*When* the Person drags Search the catalog into the Backlog in the lane History  
*Then* Search the catalog shows in the lane History, and its file has the line Tags: bot:History

#### Scenario: Reorder backlog items side by side in a lane

*Given* the bot lanes are on, and the backlog items Idea one, Idea two and Idea three are in the lane Patterns, in that order  
*Then* they stand side by side, first to last from the right  
*When* the Person drops Idea three on the right edge of Idea one  
*Then* the lane shows Idea three, Idea one and Idea two, and keeps that order when the board opens again
