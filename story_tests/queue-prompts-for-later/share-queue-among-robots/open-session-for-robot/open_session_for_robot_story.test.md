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

#### Scenario: The Person closes a robot's session when its work is done

*Given* Bolt has finished its cards in ++pause-button++, open in its own worktree
*When* the Person closes Bolt's session
*Then* the close dialog opens for ++pause-button++, offering a handoff, commit, push, merge, delete the branch and delete the worktree, none chosen
*When* the Person chooses commit, push, merge, delete the branch and delete the worktree, and confirms
*Then* ++pause-button++'s work is merged into main, its branch and worktree are gone, its session is closed, and Bolt has no session  
  *And* had the Person chosen none of them, the session alone would close, and ++pause-button++'s branch and worktree would stay as they were
