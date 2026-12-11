## Story: Start And Pause Robot

### Behaviors

#### Scenario: The person pauses a robot

*Given* Bolt is on step ++Write the scenarios++ of its card ++Add the pause button++, with ++Write the code++ still to come, and Sparky is working its own card
*When* the person pauses Bolt on its line in the queue band
*Then* Bolt's line shows it paused, and Bolt is told to stop once ++Write the scenarios++ is done, its card ++Add the pause button++ left at ++Write the code++  
  *And* the queue hands Bolt no card, while Sparky goes on with its card

#### Scenario: The person starts a paused robot

*Given* Bolt is paused at step ++Write the code++ of its card ++Add the pause button++
*When* the person starts Bolt on its line
*Then* Bolt is handed ++Add the pause button++ at ++Write the code++, and its line shows it working

#### Scenario: A paused robot stays paused after a reload

*Given* the person has paused Bolt
*When* the chat restarts and its queue is read again
*Then* Bolt's line still shows it paused, no sub-agent is started for Bolt's cards, and nobody is asked to check on Bolt
