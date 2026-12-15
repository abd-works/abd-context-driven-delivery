## Story: Answer Queue Change With Success Only

### Behaviors

#### Scenario: A change to an item answers only that it worked

*Given* the chat's prompt queue holds ++Write the scenarios++, then ++Run the unit tier++
*When* the agent marks ++Write the scenarios++ done
*Then* the answer says only that it worked, without the queue  
  *And* the queue shows ++Write the scenarios++ done  

#### Scenario: Showing the whole queue answers every item

*Given* the chat's prompt queue holds ++Write the scenarios++, then ++Run the unit tier++
*When* the agent shows the whole queue
*Then* the answer holds both items, the bots' themes, whether the queue is on and the item to do next
