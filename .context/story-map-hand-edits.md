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

### (S) Agent --> Hand Off Before Context Half Full

Card 3b0477b5c825. A chat that works past half its context window works worse and soon compacts, losing what it held. When the lead's turn ends with its context window past half full and the queue playing, the queue mod asks it, instead of the next card, to finish the card in hand, write the session handoff (which keeps the queue beside it), and tell the person to start a new chat on the session, which picks the queue up. When a robot's sub-agent ends a turn past half its window, the mod asks the lead to have that robot write a mini handoff of its card as a step on the card (what is done, found and decided, the step it stands at, its uncommitted files), end, and start a fresh robot on the card from that step.

#### Scenario: The lead passes half full while the queue plays

*Given* the queue plays and the lead's context window is 55% full
*When* the lead's turn ends
*Then* the lead is asked to finish the card in hand and write the session handoff, not to take the next card

#### Scenario: The lead under half full takes the next card

*Given* the queue plays and the lead's context window is 30% full
*When* the lead's turn ends
*Then* the lead is asked to take the next card

#### Scenario: A robot passes half full

*Given* Sparky's sub-agent was handed Write the scenarios (a) and has used 110,000 tokens of a 200,000 window
*When* Sparky's sub-agent ends a turn
*Then* the lead is asked to have Sparky write a mini handoff of card [a] on the card, end, and start a fresh robot on card [a] from it

### (S) Agent --> Keep Small Card For Lead

Card e4d6d77f7965 (decided yes by the person, 2026-12-08). In sub-agent mode a small card that would cost a robot more to start than to do, such as a one-line fix, can stay with the lead: the lead gives it to the bot lead (`item.assign`), the hand-out never hands it to a robot or counts it as on no bot, and each hand-out names it again as the lead's own (`Queue.hand_out`'s lead) until it is done, so the lead working robots never loses its own card.

#### Scenario: Hand the lead its own card beside the robots' cards

*Given* sub-agent mode is on, Sparky holding Write the scenarios (a) and the lead holding Fix a typo in the brief (l)
*When* the queue hands out
*Then* the lead is asked to hand Sparky card [a], then to take card [l] itself

#### Scenario: The lead's card comes back until it is done

*Given* the lead holds Fix a typo in the brief (l), not done after its turn
*When* the queue hands out again
*Then* the lead is asked to take card [l] again

### (S) Robot --> Keep Step Text Current

Card d4a7347e24d7. A robot's sub-agent ends with a chat restart, a plugin reload or a half-full handoff, and whatever it held only in its own context goes with it. So a robot keeps each step of its card current as it works: when it finds or decides something, it writes it into that step's text with `item.set_steps`, and when it finishes a step it commits that step's files and ticks it with `item-step.done`. A new robot started on the card after a reload reads the card's steps first and goes on from the first step not done, with what the gone robot found and decided already in front of it.

#### Scenario: A robot records what it found on its step

*Given* Sparky works Write the scenarios (a), at step 2 Find where the queue keeps the hand-out
*When* Sparky finds the hand-out is chosen in Queue.hand_out
*Then* step 2 of card [a] reads Find where the queue keeps the hand-out: found in Queue.hand_out

#### Scenario: A robot commits each finished step

*Given* Sparky works Write the scenarios (a), at step 2, with its changed files uncommitted
*When* Sparky finishes step 2
*Then* Sparky commits step 2's files and ticks step 2 done

#### Scenario: A new robot after a reload starts from the step text

*Given* Sparky's sub-agent ended with a reload, card [a] at step 3 and step 2 reading found in Queue.hand_out
*When* the lead starts a new robot on card [a]
*Then* the lead tells the new robot to read card [a]'s steps first and go on from step 3

## Under (E) Build Prompt Queue

### (S) Person --> See Waiting Decisions In One Place

Card 6758af70d351. Decisions waiting on the person are spread across the queue: a card marked [decision required] sits wherever it stands, and a [human review] step shows only when its card's steps are open. The open queue band lists every decision waiting in one place above the cards, each with its card's number and its question: each [human review] step not done on an open card, and each open card asking a decision that has no such step, its question being its text after the mark. A human step's line has the same ✓ as the step under its card, so the person ticks the review from the list. The cdd server decides what is waiting (`Queue.waiting_decisions`), so the agent's tools and the band agree.

#### Scenario: No decision waiting

*Given* the queue holds Write the scenarios (a) and Run the unit tier (b), neither asking a decision nor holding a human step
*When* the person opens the queue
*Then* the band shows no list of waiting decisions

#### Scenario: Several decisions waiting

*Given* the queue holds [decision required] Merge to main now? (a), and Write the scenarios (b) whose step 2 is [human review] Look at the story map
*When* the person opens the queue
*Then* the band lists 2 decisions waiting: card 1 Merge to main now?, and card 2 step 2 Look at the story map

#### Scenario: A decision answered leaves the list

*Given* the band lists card 2 step 2 Look at the story map among the decisions waiting
*When* the person presses ✓ on that line
*Then* step 2 of card [b] is done and the list no longer shows it

## Under (E) Share Queue Among Robots (Gizmo)

### (S) Agent --> Keep Stopped Robot Off Restart Report

Card 70998d7cbaab. After a restart, a plugin reload or an /mcp reconnect the queue reports only the robots still meant to work. A robot the person stopped, its sub-agent's turn interrupted or the lead's TaskStop naming it, is not reported gone and keeps its cards, so the lead does not take back or restart work the person meant to hold. Only a sub-agent started for a card's robot, its prompt starting "Card [id]: " or its description starting with the robot's name, is that robot's: a helper the lead starts, such as the handoff writer, is never taken for a robot, so neither the restart check nor the stop check reports a helper as a robot whose card is not done.

#### Scenario: A working robot ended by a restart is reported

*Given* Sparky's sub-agent was working Write the scenarios (a)
*When* this chat starts again and the engine lists Sparky's sub-agent as killed
*Then* the lead is told Sparky is gone, with card [a] and its folder's uncommitted changes
*And* card [a] goes back to no robot

#### Scenario: A robot the person stopped is not reported after a restart

*Given* the person stopped Sparky's sub-agent while it worked Write the scenarios (a)
*When* this chat starts again and the engine lists Sparky's sub-agent as killed
*Then* the lead is told nothing about Sparky
*And* card [a] stays Sparky's

#### Scenario: A helper sub-agent is no robot

*Given* Sparky holds Write the scenarios (a)
*When* the lead starts a sub-agent "Write the session handoff" whose prompt mentions card [a]
*Then* the queue keeps no sub-agent for Sparky
*And* the helper's ending is never reported as Sparky's

### (S) Lead --> Put CDD Tool On Robot Steps

Card ae933c4525da. Before a robot works a card, the lead reads the card's plan and gives each step the CDD tool that does it: its practice, stage, fidelity, action and format, such as "Scenarios: generate stories-scenarios in markdown (validate runs with it)", unless the card or its plan already names a CDD tool, which the step keeps. The format follows the stage: a drawio diagram for discovery work a person will look at, markdown for other discovery work and for specification, code for implementation. The lead also names the pattern overlays that fit the system's architecture, such as cdd_claude_mod for the queue's band, so the robot loads them. The lead and the robots choose only from the robots' official CDD tool list, `tools/prompt_queue/hooks/queue/robot-cdd-tools.md`, which the person can read and check.

#### Scenario: A plan with no CDD tool gets one on each step

*Given* sub-agent mode is on and Sparky holds Add a robot rename (a), its steps Write the story, Write the scenarios, Write the code
*When* the lead examines card [a]'s plan
*Then* step 1 reads Write the story: generate stories-story-map in markdown
*And* step 2 reads Write the scenarios: generate stories-scenarios in markdown
*And* step 3 reads Write the code: generate clean-engineering-code in code

#### Scenario: A plan that names a CDD tool keeps it

*Given* Sparky holds Draw the modules (b), its step 1 Render clean-engineering-modules to whiteboard
*When* the lead examines card [b]'s plan
*Then* step 1 still reads Render clean-engineering-modules to whiteboard

#### Scenario: Discovery work a person will look at is a drawio diagram

*Given* Sparky holds Map the bounded contexts for the person (c), a discovery card
*When* the lead examines card [c]'s plan
*Then* its step names ddd-bounded-context in drawio

#### Scenario: The overlays that fit the architecture go on the card

*Given* Sparky holds Add a band button (d), which changes the prompt queue's band
*When* the lead examines card [d]'s plan
*Then* card [d]'s steps name the cdd_claude_mod overlay
