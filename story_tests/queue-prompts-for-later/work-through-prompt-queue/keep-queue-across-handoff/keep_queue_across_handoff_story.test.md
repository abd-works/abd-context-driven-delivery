## Story: Keep Queue Across Handoff

### Behaviors

#### Scenario: A handoff saves the chat's queue without being asked

*Given* the chat's prompt queue holds ++Run the heavy tier++ given to ++Spark++, whose theme is ++Runs the tiers++, with its step ++Run it++ done
*When* the chat writes a handoff for session alpha
*Then* the queue is saved whole beside the handoff, in a file named after it, holding ++Run the heavy tier++  
  *And* the chat's own queue holds no card and is switched off, so only the chat that takes the handoff up works ++Run the heavy tier++

#### Scenario: A chat that starts the session loads the unfinished queue exactly

*Given* a handoff of session alpha kept a queue holding ++Run the heavy tier++ given to ++Spark++, whose theme is ++Runs the tiers++, with its step ++Run it++ done
  *And* the next chat's prompt queue holds ++Write the scenarios++
*When* the next chat switches to alpha
*Then* its queue holds exactly ++Run the heavy tier++, given to ++Spark++, whose theme is ++Runs the tiers++, with its step ++Run it++ done  
  *And* the switch tells it the handoff's queue is loaded

#### Scenario: A finished queue is not loaded

*Given* a handoff of session alpha kept a queue whose cards are all done
*When* the next chat switches to alpha
*Then* its queue holds the handoff's Approach for Next Agent steps instead
