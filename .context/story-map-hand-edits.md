# Story map hand edits

Stories and scenarios written by hand while the story map tools hung (epic.new_story, 2026-12-09, after the cdd server swap). Each belongs on `.context/story-map.md` under the epic its heading names, and its scenarios in that sub-epic's scenarios file. Move each in with the story map tools once they work, then take it off this file.

## Under (E) Guide Robots Through Cards

### (S) Robot --> Start Robot From Brief File

Card d0815bbb7a21. Every robot reads its standing rules from one brief file, `tools/prompt_queue/hooks/queue/robot-brief.md`, which the hand-out names by its whole path, instead of the lead copying each rule into the robot's prompt. The brief holds how to plan and tick the card's steps, the [human review] rule, which tests to run, the restart rule, and the report format. Every report a robot sends gives its card id, its robot name, the commits it made, the files it changed, the specs it ran, the heavy and e2e specs still to run, and its open questions, in that order, so the lead reads every report the same way.

#### Scenario: Start a robot from the brief file

*Given* sub-agent mode is on and the queue plays, Sparky holding Write the scenarios (a)
*When* the hand-out asks this chat to start Sparky
*Then* the hand-out tells Sparky to read the robot brief at its whole path before it starts
*And* the hand-out carries none of the brief's rules itself

#### Scenario: Report a card in the brief's format

*Given* Sparky read the robot brief and finished Write the scenarios (a)
*When* Sparky reports to this chat
*Then* its report gives, in order: card [a], Sparky, its commits, its files, the specs it ran, the heavy and e2e specs still to run, and its open questions

## Under (E) Share Queue Among Robots

### (S) Cdd Server --> Record Robot Run

Card 788e8c2fe1e4. Each time a robot's sub-agent ends a turn, the queue mod reads from the engine the tokens that sub-agent has used and how long it has run, and the cdd server keeps one record of that run beside the queue (`robot-runs.jsonl` in the chat's folder, `bot.record_run`): the robot, the card it was handed, its tokens, its seconds, and its outcome, which the server decides from the card: done, waiting on the person, or stopped with the card not done. `queue.robot_runs` answers every robot's runs added up, its tokens, its seconds and how many runs ended each way, so the pool's cost and failures can be seen.

#### Scenario: Record a robot's run when its sub-agent ends a turn

*Given* sub-agent mode is on, Sparky's sub-agent was handed Write the scenarios (a)
*When* Sparky's sub-agent ends a turn having used 42,000 tokens over 300 seconds, with card [a] done
*Then* the queue keeps a run of Sparky on card [a]: 42,000 tokens, 300 seconds, done

#### Scenario: Record a run that stopped with its card not done

*Given* Bolt's sub-agent was handed Run the unit tier (b)
*When* Bolt's sub-agent ends a turn with card [b] not done
*Then* the queue keeps a run of Bolt on card [b] whose outcome is stopped with the card not done

#### Scenario: Add up each robot's runs

*Given* Sparky has two runs, of 42,000 and 8,000 tokens, one done and one stopped
*When* the lead asks for the robots' runs
*Then* Sparky's line gives 2 runs, 50,000 tokens, their seconds added up, 1 done and 1 stopped
