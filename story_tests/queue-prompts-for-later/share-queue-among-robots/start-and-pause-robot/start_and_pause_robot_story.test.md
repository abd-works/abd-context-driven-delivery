## Story: Start And Pause Robot

### Behaviors

#### Scenario: The person pauses a robot

*Given* Bolt is on step ++Write the scenarios++ of its card ++Add the pause button++, with ++Write the code++ still to come, and Sparky is working its own card
*When* the person presses pause on Bolt's line in the queue band
*Then* Bolt's line shows it paused, and when ++Write the scenarios++ is done Bolt is not handed ++Write the code++  
  *And* Sparky goes on with its card

#### Scenario: The person starts a paused robot

*Given* Bolt is paused at step ++Write the code++ of its card ++Add the pause button++
*When* the person presses start on Bolt's line
*Then* Bolt is handed ++Add the pause button++ at ++Write the code++, and its line shows it working

#### Scenario: A paused robot stays paused after a reload

*Given* the person has paused Bolt
*When* the chat restarts and its queue is read again
*Then* Bolt's line still shows it paused, and no sub-agent is started for Bolt's cards
