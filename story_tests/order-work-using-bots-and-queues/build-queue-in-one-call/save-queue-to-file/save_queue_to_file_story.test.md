## Story: Save Queue To File

### Behaviors

#### Scenario: The agent saves the whole queue to a file in one call

*Given* the chat's prompt queue holds ++Run the heavy tier++ given to ++Spark++, whose theme is ++Runs the tiers++, with its step ++Run it++ done
*When* the agent saves the queue to ++saved-queue.json++
*Then* ++saved-queue.json++ holds the queue's items, with their bots, steps and states, and the bots' themes  
  *And* the answer says only that it worked
