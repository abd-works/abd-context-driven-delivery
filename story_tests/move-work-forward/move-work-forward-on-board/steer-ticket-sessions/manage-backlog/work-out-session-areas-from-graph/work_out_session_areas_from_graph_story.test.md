---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Work Out Session Areas From Graph

> Requested 2026-12-14 ("whenever session starts it must set these values and confirm with the user! read the KG of the repo to determine before assuming"): a session's three areas hold the nodes its ticket changes, the nodes that use them and the nodes they use, in every practice it has on, read from the repository's graph and confirmed by the person. Built as `session.set_up_areas`, `session.work_out_areas`, `session.add_to_area` and `session.remove_from_area` (`space/session/session.py`, `space/session/session_filter.py`).

#### Scenario: Work the areas out from the ticket and its branch

*Given* refund-order's [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) names the sub-epic Refund Order  
  *And* refund-order's branch changed refund.py in the refund package  
  *And* the story Return Parcel uses the refund package, and the refund package uses the payment package  
  *And* the sub-epic Place Order has no link to Refund Order or to the refund package  
*When* the agent works out the [areas](../../../../../../space/session/.context/session-model.md#sessionfilter) of refund-order's session from the repository's knowledge graph  
*Then* the primary area of change holds Refund Order at manage-orders/refund-order and refund at orders/refund  
  *And* the areas impacted hold Return Parcel at ship-orders/return-parcel  
  *And* the areas depended on hold payment at orders/payment  
  *But* no area holds Place Order

#### Scenario: Ask the person to confirm the areas

*Given* refund-order's primary area of change holds Refund Order, which the ticket names, and the refund package, which the branch changed  
  *And* the Person has not confirmed refund-order's areas  
*When* the agent asks the Person to confirm refund-order's areas  
*Then* the Person sees the nodes of all three areas by practice, each by its name and its path  
  *And* Refund Order shows the name the ticket uses as its evidence, and the refund package shows refund.py  
  *But* the agent generates nothing before the Person answers

#### Scenario: Correct an area as the person says

*Given* the agent has shown the Person refund-order's areas, with Return Parcel and Email Refund Receipt as the areas impacted  
*When* the Person answers that refund-order leaves Return Parcel alone  
*Then* the agent takes Return Parcel out, and the areas impacted hold only Email Refund Receipt

#### Scenario: Add new work to the models already there

*Given* the Person has confirmed Refund Order, a sub-epic of the repository's story map, as refund-order's primary area of change  
*When* the agent adds the new story Refund Part Of Order for refund-order  
*Then* the repository's story map shows Refund Part Of Order under Refund Order  
  *But* no second story map is started for refund-order

#### Scenario: Add a node reached later to an area

*Given* refund-order's areas impacted hold Return Parcel  
*When* the agent's work reaches the story Email Refund Receipt, at notify-customers/email-refund-receipt, and it adds the story to the areas impacted  
*Then* the areas impacted hold Return Parcel and Email Refund Receipt  
  *And* the agent tells the Person it added Email Refund Receipt

#### Scenario: Refuse a name in place of a node's path

*Given* refund-order's areas impacted hold Return Parcel  
*When* the agent names Email Refund Receipt, not its path, as a node to add to the areas impacted  
*Then* the name is refused, saying no node of stories is at Email Refund Receipt and to put each node in an area by its path  
  *And* the areas impacted still hold only Return Parcel
