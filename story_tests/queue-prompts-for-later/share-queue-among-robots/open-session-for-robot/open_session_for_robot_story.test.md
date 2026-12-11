## Story: Open Session For Robot

### Behaviors

#### Scenario: A robot with no session chosen does not start

*Given* session per robot is on, and Bolt has the card ++Add the pause button++ but no session chosen
*When* the person starts Bolt, whether Bolt is new or paused
*Then* Bolt does not start, and its line asks the person to choose its session with its +

#### Scenario: The person opens a robot's session list

*Given* the ticket ++queue-fixes++ is open on the board, and the Backlog holds the item ++Pause button++
*When* the person presses + on Bolt's line
*Then* the session list opens for Bolt, as the chat bar's + opens it: the open ticket ++queue-fixes++ to pick, a field for a new session's name with the folder button beside it, and the Backlog's ++Pause button++ to start

#### Scenario: The person creates a new session for a robot

*Given* the person has Bolt's session list open
*When* the person types the name ++pause-button++, chooses the folder ++tools/prompt_queue++ with the folder button, and creates it
*Then* the ticket ++pause-button++ opens in Discovery working on ++tools/prompt_queue++, in its own worktree on its own branch ++pause-button++, as a session created from the chat bar does  
  *And* it becomes Bolt's session, and Bolt's line names it and its branch

#### Scenario: The person starts a Backlog item as a robot's session

*Given* the person has Bolt's session list open
*When* the person starts the Backlog item ++Pause button++
*Then* its ticket opens in Discovery in its own worktree on its own branch, as a Backlog item started from the chat bar does, and becomes Bolt's session

#### Scenario: The person picks an open ticket as a robot's session

*Given* the person has Sparky's session list open
*When* the person picks the open ticket ++queue-fixes++
*Then* ++queue-fixes++ becomes Sparky's session, working in that ticket's worktree on its branch

#### Scenario: A robot with its session chosen starts and works in that session

*Given* Bolt's session is the ticket ++pause-button++, whose roots the person set up with session.set_up_roots
*When* the person starts Bolt
*Then* Bolt works ++Add the pause button++ in ++pause-button++'s worktree, on its branch, writing each practice under the roots set up for it
