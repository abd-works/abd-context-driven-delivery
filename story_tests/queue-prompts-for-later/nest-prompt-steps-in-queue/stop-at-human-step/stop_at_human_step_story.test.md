## Story: Stop At Human Step

A step whose text starts with ++[human review]++ is the person's: the agent stops at it and waits, and only the person ticks it done, from the queue band.

### Behaviors

#### Scenario: Reaching a human step waits on the person

*Given* ++Write the scenarios++ has the steps ++Write the stories++ (being worked), ++[human review] Look at the story map++ and ++Render the map++
*When* the agent marks ++Write the stories++ done
*Then* the card waits on the person: its text starts with ++[decision required]++  
  *And* the queue's pointer passes over it

#### Scenario: The agent cannot tick a human step

*Given* the agent reached ++[human review] Look at the story map++
*When* the agent marks it done
*Then* the queue refuses it, naming the step  
  *And* the step is still not done

#### Scenario: The person ticks the human step in the band

*Given* the agent reached ++[human review] Look at the story map++
*When* the person ticks it done in the queue band
*Then* it is done and ++Render the map++ is the step worked  
  *And* the card no longer waits on the person
