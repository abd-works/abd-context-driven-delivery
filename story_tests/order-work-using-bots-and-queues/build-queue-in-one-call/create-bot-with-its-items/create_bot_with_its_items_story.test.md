## Story: Create Bot With Its Items

### Behaviors

#### Scenario: The agent creates a bot with its theme and its items in one call

*Given* the chat's prompt queue holds ++Write the scenarios++, then ++Run the unit tier++
*When* the agent creates the bot ++Spark++ with its theme ++Runs the tiers++ and its items ++Run the heavy tier++, with its steps ++Run it++ and ++Fix it++, and ++Run the e2e tier++
*Then* the queue holds ++Run the heavy tier++, then ++Run the e2e tier++, last, both given to ++Spark++  
  *And* ++Run the heavy tier++ holds its steps, not started
  *And* ++Spark++ has the theme ++Runs the tiers++  
  *And* the answer says only that it worked, with the new items' ids  

#### Scenario: Items for a bot already on the queue join its items under its first spelling

*Given* the chat's prompt queue holds ++Run the heavy tier++ given to ++Spark++, whose theme ++Runs the tiers++ says it runs the test tiers
*When* the agent creates the bot ++ spark++ with no theme and its item ++Run the e2e tier++
*Then* the queue holds ++Run the e2e tier++ last, given to ++Spark++  
  *And* ++Spark++ keeps the theme ++Runs the tiers++  

#### Scenario: A bot with no name is refused

*Given* the chat's prompt queue holds ++Write the scenarios++
*When* the agent creates a bot whose name is only spaces, with its item ++Run the e2e tier++
*Then* the queue refuses it, saying the bot has no name  
  *And* the queue still holds only ++Write the scenarios++
