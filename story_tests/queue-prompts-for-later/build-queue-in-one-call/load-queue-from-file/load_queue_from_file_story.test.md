## Story: Load Queue From File

### Behaviors

#### Scenario: The agent builds the whole queue from a saved file in one call

*Given* another chat saved its queue, holding ++Run the heavy tier++ given to ++Spark++, whose theme is ++Runs the tiers++, to ++saved-queue.json++  
  *And* the chat's prompt queue holds ++Write the scenarios++  
*When* the agent loads the queue from ++saved-queue.json++
*Then* the queue holds only ++Run the heavy tier++, given to ++Spark++, whose theme ++Runs the tiers++ says it runs the test tiers
  *And* the chat's queue archive keeps a copy of the queue it replaced, holding ++Write the scenarios++  
  *And* the answer says only that it worked

#### Scenario: A file that is not there is refused

*Given* the chat's prompt queue holds ++Write the scenarios++
*When* the agent loads the queue from ++missing.json++, which is not there
*Then* the queue refuses it, naming ++missing.json++  
  *And* the queue still holds only ++Write the scenarios++
