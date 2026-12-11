## Story: Open Session For Robot

### Behaviors

#### Scenario: A robot with no session does not start

*Given* session per robot is on, and Bolt has the card ++Add the pause button++ but no session
*When* the Person starts Bolt, whether Bolt is new or paused
*Then* Bolt does not start, and its line asks the Person to give it a session with its +

#### Scenario: The Person opens a robot's session list

*Given* the ticket ++queue-fixes++ is open, and the Backlog holds the item ++Pause button++
*When* the Person presses + on Bolt's line
*Then* Bolt's session list opens as the chat bar's session list does: the open ticket ++queue-fixes++, the field that names a new session with the folder button beside it, and the BACKLOG section with ++Pause button++

#### Scenario: The Person gives a robot a new session

*Given* Bolt's session list is open, with the folder ++tools/prompt_queue++ chosen beside the new session's name
*When* the Person names the new session ++Pause button++
*Then* the ticket ++pause-button++ is in Discovery, its session working on ++tools/prompt_queue++  
  *And* the activation dialog opens for ++pause-button++, offering its branch and worktree chosen
*When* the Person confirms
*Then* ++pause-button++ is open on its own branch in its own worktree, as ticket.activate opens it, and is Bolt's session  
  *And* Bolt's line names ++pause-button++ and its branch

#### Scenario: The Person gives a robot a Backlog item

*Given* Bolt's session list is open, and no folder is chosen beside the new session's name
*When* the Person starts ++Pause button++ from the BACKLOG section
*Then* ++Pause button++ is started on the whole repository, as backlog-item.start answers, and its ticket ++pause-button++ is in Discovery  
  *And* ++pause-button++ opens on its own branch in its own worktree, and is Bolt's session

#### Scenario: The Person gives a robot an open ticket

*Given* Sparky's session list is open
*When* the Person picks the open ticket ++queue-fixes++
*Then* ++queue-fixes++ is Sparky's session, and Sparky works in ++queue-fixes++'s worktree on its branch

#### Scenario: A robot works in its session's worktree, under its roots

*Given* Bolt's session is ++pause-button++, whose Stories root the Person chose in the roots dialog as ++story_tests/queue-prompts-for-later++
*When* the Person starts Bolt
*Then* Bolt works ++Add the pause button++ in ++pause-button++'s worktree, on its branch  
  *And* Bolt writes its Stories under ++story_tests/queue-prompts-for-later++, and every other practice under its default root

#### Scenario: The Person chooses how robots close their sessions when switching session per robot on

*Given* sub-agent mode is on, and session per robot is off
*When* the Person switches session per robot on
*Then* a dialog opens offering what closing a robot's session does, as the close dialog offers it: a handoff, commit, push, merge, delete the branch and delete the worktree, with only delete the worktree chosen
*When* the Person also chooses a handoff, commit, push and merge, unchooses delete the worktree, and confirms
*Then* session per robot is on, and every robot keeps those close choices

#### Scenario: A robot closes its session with the close choices once its last card is done and reviewed

*Given* session per robot is on with the close choices a handoff, commit, push and merge  
  *And* Bolt's session is ++pause-button++, open in its own worktree
  *And* Bolt has done its last card in ++pause-button++, which waits on ++[human review] Look at the pause button++
*When* the Person accepts that review
*Then* Bolt closes ++pause-button++ as ticket.close does with those choices, asking nothing: a handoff written, its work committed, pushed and merged into main  
  *And* ++pause-button++'s branch and worktree stay, since deleting them was not chosen  
  *And* Bolt has no session

#### Scenario: A robot keeps its session while its work waits for review

*Given* session per robot is on, and Bolt has done its last card in ++pause-button++, which waits on ++[human review] Look at the pause button++
*When* the Person has not yet accepted that review
*Then* ++pause-button++ stays open as Bolt's session, its branch and worktree as they were
