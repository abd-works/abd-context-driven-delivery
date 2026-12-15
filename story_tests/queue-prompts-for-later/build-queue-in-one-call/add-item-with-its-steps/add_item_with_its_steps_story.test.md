## Story: Add Item With Its Steps

### Behaviors

#### Scenario: The agent queues an item with its steps in one call

*Given* the chat's prompt queue holds ++Write the scenarios++, then ++Run the unit tier++
*When* the agent queues ++Run the heavy tier++ with its steps ++Run the specs++ and ++Fix what fails++
*Then* the queue holds ++Run the heavy tier++ last, with both its steps not started  
  *And* the answer says only that it worked, with the new item's id

#### Scenario: An item whose text is only spaces is refused

*Given* the chat's prompt queue holds ++Write the scenarios++, then ++Run the unit tier++
*When* the agent queues an item whose text is only spaces
*Then* the queue refuses it, saying the item has no text  
  *And* the queue still holds only ++Write the scenarios++ and ++Run the unit tier++
