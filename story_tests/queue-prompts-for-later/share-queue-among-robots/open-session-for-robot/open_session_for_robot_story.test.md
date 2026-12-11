## Story: Open Session For Robot

### Behaviors

#### Scenario: A robot with no session chosen does not start

*Given* session per robot is on, and Bolt has the card ++Add the pause button++ but no session chosen
*When* the person starts Bolt, whether Bolt is new or paused
*Then* Bolt does not start, and its line asks the person to choose its session

#### Scenario: The person opens a robot's sessions list

*Given* the session ++queue-fixes++ is open, and the backlog holds the item ++Pause button++
*When* the person clicks the sessions list on Bolt's line
*Then* the list shows the open session ++queue-fixes++ and the backlog item ++Pause button++

#### Scenario: The person picks a backlog item as a robot's session

*Given* the person has Bolt's sessions list open
*When* the person picks the backlog item ++Pause button++
*Then* the session's details show, so the person can choose its branch, whether it has its own worktree, its root and the roots of its practices

#### Scenario: A robot with its session chosen starts and works in that session

*Given* Bolt's session is ++Pause button++, on the branch ++pause-button++ in its own worktree
*When* the person starts Bolt
*Then* Bolt works ++Add the pause button++ in that session, writing in its worktree on ++pause-button++ under the roots chosen, and Bolt's line names the session and its branch
