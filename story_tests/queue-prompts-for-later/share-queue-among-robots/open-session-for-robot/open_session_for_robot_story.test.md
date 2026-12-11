## Story: Open Session For Robot

### Behaviors

#### Scenario: The person opens a new session for a robot on a new branch with a worktree

*Given* Bolt's queue holds ++Add the pause button++, and Bolt works in the chat's own session ++main++
*When* the person opens the session window from Bolt's command bar, names the new branch ++bolt-pause-button++, asks for a worktree, and keeps the root and practice roots it offers
*Then* the session ++bolt-pause-button++ is open on that branch in its own worktree, Bolt works ++Add the pause button++ there, and Bolt's line names the session and its branch

#### Scenario: The person opens a session for a robot on an existing branch

*Given* the branch ++queue-fixes++ already exists
*When* the person opens the session window from Sparky's command bar and picks ++queue-fixes++ without a worktree
*Then* Sparky works its cards on ++queue-fixes++ in the main checkout, and Sparky's line names that branch

#### Scenario: The person picks the roots of the robot's practices

*Given* the person has the session window open for Bolt
*When* the person sets the root to ++tools/prompt_queue++ and the Stories root to ++story_tests/queue-prompts-for-later++
*Then* the session Bolt works in reads and writes Stories under ++story_tests/queue-prompts-for-later++, and its other practices under ++tools/prompt_queue++
