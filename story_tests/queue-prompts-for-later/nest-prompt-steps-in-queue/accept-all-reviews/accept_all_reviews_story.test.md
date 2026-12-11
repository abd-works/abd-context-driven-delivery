## Story: Accept All Reviews

### Behaviors

#### Scenario: The person accepts every review of one robot

*Given* Bolt's card ++Write the scenarios++ has reached ++[human review] Look at the story map++, Sparky's card ++Run the unit tier++ has reached ++[human review] Look at the report++, and Bolt's card ++Merge to main++ asks ++[decision required] Merge to main now?++
*When* the person presses Accept all on Bolt's line in the queue band
*Then* ++Look at the story map++ is done, answered ++Accepted++ with today's date, and ++Write the scenarios++ goes on to its next step, while Sparky's review and ++Merge to main now?++ still wait on the person

#### Scenario: The person accepts every review on the queue

*Given* Bolt's and Sparky's cards each wait on a review, and Bolt's card ++Merge to main++ asks ++[decision required] Merge to main now?++
*When* the person presses Accept all on the Outstanding decisions heading
*Then* both reviews are done, answered ++Accepted++, each robot goes on with its card, and only ++Merge to main now?++ still waits on the person
