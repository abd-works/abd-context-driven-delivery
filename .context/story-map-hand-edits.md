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
