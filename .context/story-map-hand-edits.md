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

## Under (E) Share Queue Among Robots (Sparky)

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

## Under (E) Guide Robots Through Cards

### (S) Robot --> Report Failing Test In Another Robot's Area

Card f42b7fad8eb5. The story line is already on `.context/story-map.md` (uncommitted, another chat's work there); these are its scenarios, for `story_tests/queue-prompts-for-later/guide-robots-through-cards/report-failing-test-in-another-robots-area/report_failing_test_in_another_robots_area_story.test.md`. Robots share one checkout, each owning one code area. A test that fails in another robot's area is usually that robot's work in progress, so a robot that fixes it overwrites uncommitted work and repeats an investigation already under way. A robot fixes a failing test in its own area, and reports a failing test in another robot's area to the lead with the test's name and output, never fixing it; the lead passes it to the robot that owns the area, or has it fixed once that area is free.

#### Scenario: A robot fixes a failing test in its own area

*Given* Sparky owns the robot brief and queue instructions, working Write the hand-out rule (a)
*When* Sparky's run of prompt_queue_spec.py fails on the brief's own example
*Then* Sparky fixes the failing example as part of card [a]

#### Scenario: A robot reports a failing test in another robot's area

*Given* Sparky works Write the hand-out rule (a), and Gears owns the band's view
*When* Sparky's run of the mod tests fails on a queue-view test
*Then* Sparky reports the test's name and output to the lead, naming card [a]
*And* Sparky leaves the queue-view test as it is

#### Scenario: The lead passes a reported failing test to the robot that owns its area

*Given* Sparky reported a failing queue-view test, and Gears owns the band's view
*When* the lead reads Sparky's report
*Then* the lead sends the test's name and output to Gears

## Under (E) Share Queue Among Robots (Gears)

### (S) Lead --> Run Robot's Heavy And E2e Specs Once Its Cards Are Done

Decided by the person, 2026-12-14, in place of the same day's earlier decision to wait for every robot. Robots run only the unit specs of their own changes. The lead lists the heavy and e2e specs each report names, by robot, and runs none of them while that robot still has cards. Once a robot has finished all its cards, the lead asks the person, and on their yes runs the specs of that robot's change area alone. A break goes back to that robot. Anything else that takes over a minute, such as a timing script, an install or a server restart, is batched the same way.

#### Scenario: List a working robot's heavy and e2e specs

*Given* Sparky has two cards, and reports card [a] done, naming prompt_queue_heavy_spec.py as still to run
*When* the lead reads Sparky's report
*Then* the lead adds prompt_queue_heavy_spec.py to Sparky's list and runs nothing, while Sparky takes its next card

#### Scenario: Run a robot's heavy and e2e specs on the person's yes

*Given* Sparky reports its last card done, with prompt_queue_heavy_spec.py on its list, while Gizmo still works
*When* the lead asks the person whether to run it now, and the person says yes
*Then* the lead runs prompt_queue_heavy_spec.py alone, and none of the specs on Gizmo's list
*And* a break it finds goes back to Sparky

#### Scenario: Leave a robot's heavy and e2e specs on the person's no

*Given* Sparky reports its last card done, with prompt_queue_heavy_spec.py on its list
*When* the lead asks the person whether to run it now, and the person says no
*Then* the lead runs nothing, and its report says prompt_queue_heavy_spec.py is still to run

### (S) Person --> Ask Lead For Full Run

Card de864049c829. The person may want the whole run before every robot is done, such as before a release. The open band's full-run button opens a short form: the unit, heavy and e2e tiers, each on until pressed off, and Ask. Ask queues a card on the bot lead (`queue.ask_full_run`), naming the tiers asked, so the lead takes it at its next hand-out as its own card; the form closes.

#### Scenario: Ask the lead for a full run of every tier

*Given* the queue is open with Sparky working card [a]
*When* the person presses the full-run button, then Ask
*Then* a card for the lead asks for the whole unit, heavy and e2e tiers

#### Scenario: Ask for only some tiers

*Given* the full-run form is open
*When* the person presses e2e off, then Ask
*Then* the lead's card asks for the whole unit and heavy tiers, and not e2e

#### Scenario: Ask with every tier off asks nothing

*Given* the full-run form is open
*When* the person presses unit, heavy and e2e off
*Then* Ask is not shown, and no card is queued

## Under (E) Track Working Prompt From Chat (Gizmo)

### (S) Agent --> Keep Lead Task List Off Robot Cards

Card 6247ba0fd0e4. The chat's task list is copied only onto the card the lead itself works: one the queue asked it to take that is given to no bot or to the lead. A card given to a robot holds that robot's task list, so the lead setting its steps never makes it the lead's card, and a card the lead worked before it was given to a robot stops being the lead's. A lead's task list with no card of its own leaves every card as it is, instead of being copied over the last card the lead touched.

#### Scenario: A task list while the lead works its own card is that card's steps

*Given* the lead works its own card Fix a typo in the brief (l)
*When* the lead sets its task list Read the epic, Write the stories
*Then* card [l] shows the steps Read the epic, Write the stories

#### Scenario: Setting a robot's card's steps does not make it the lead's

*Given* Bolt holds Run the unit tier (b), and the lead sets its steps Run the unit tier, Report
*When* the lead sets its own task list Read the epic, Write the stories
*Then* card [b] still shows Run the unit tier, Report

#### Scenario: A card given to a robot after the lead worked it is no longer the lead's

*Given* the lead worked Run the unit tier (b), since given to Bolt with the steps Run the unit tier, Report
*When* the lead sets its task list Read the epic, Write the stories
*Then* card [b] still shows Run the unit tier, Report

## Under (E) Share Queue Among Robots (Sparky)

### (S) Lead --> Choose Agent For Robot Card

Card e87f2a8c1059. A strategic card needs the strongest model and a tactical card does not, so the hand-out starts each robot as one of two agent definitions installed from `cdd_guidance/agents/robots/`. A strategic card is code and practice work that designs something new, crosses more than one practice, or changes the shared graph, line or render code; it goes to `strategic-robot`, on the strongest model at high effort with every tool. A tactical card is research, review, a mechanical change, or a small fix that stays in one file or one practice's own code, names its failing case and needs no new design; it goes to `tactical-robot`, on a cheaper model at medium effort with the tools to read, search, edit, run a shell and keep its card's steps. An unclear card is strategic. Each names the robots' official CDD tool list (`robot-cdd-tools.md`, card ae933c4525da) as the tools it may use for practice work. The lead examines each card's plan and starts its robot with `subagent_type` set to the one that fits.

#### Scenario: Start a strategic card's robot as a strategic robot

*Given* sub-agent mode is on, Sparky holding Write the hand-out rule (a), whose steps generate stories-acceptance-tests and clean-engineering-code
*When* the queue hands out
*Then* the lead is asked to start Sparky with the Agent tool, subagent_type strategic-robot

#### Scenario: Start a tactical card's robot as a tactical robot

*Given* Scout holds Compare agent pools with our robots (b), whose steps read sources and write a findings note
*When* the lead examines card [b]'s plan at the hand-out
*Then* the lead starts Scout with the Agent tool, subagent_type tactical-robot

Card 0429c9013bb6. The queue keeps each robot's kind, strategic or tactical, beside its theme, so the band shows the person which robots run on the strongest model. The queue band keeps the kind from the agent the lead starts the robot as, strategic for strategic-robot and tactical for tactical-robot (card 6099f849c472); bot.new and bot.set_kind also take it. The band draws a strategic robot with its own detailed icon, in the style of the person's chosen Strategic A and B (a visor, ears or armour, a chest panel or a glowing core), and a tactical robot, or one with no kind, with today's icon; each set has twelve looks, one for each robot's place in turn.

#### Scenario: A robot's kind follows the agent it is started as

*Given* Scout holds Compare agent pools with our robots (b), and Scout is not running
*When* the lead starts Scout with the Agent tool, subagent_type tactical-robot
*Then* the queue keeps Scout's kind as tactical

#### Scenario: Draw strategic robots with strategic icons, each its own

*Given* Sparky and Gizmo, the queue's first and second robots, were started as strategic-robot
*When* the band draws the robots
*Then* Sparky is drawn with the first strategic icon and Gizmo with the second, neither with today's icon

#### Scenario: Draw a tactical robot with today's icon

*Given* Scout is the queue's second robot, its kind tactical, and Bolt the third, with no kind
*When* the band draws the robots
*Then* Scout is drawn with today's second icon and Bolt with today's third

#### Scenario: A renamed robot keeps its kind

*Given* Sparky's kind is strategic
*When* the person renames Sparky to Spark
*Then* the queue keeps Spark's kind as strategic

#### Scenario: A kind that is neither strategic nor tactical is refused

*Given* Sparky is on the queue
*When* the lead gives Sparky the kind clever
*Then* the call is refused, and Sparky keeps the kind it had

## Under (E) Share Queue Among Robots (Gizmo, review)

### (S) Agent --> Review Robot Card Before Done

Card fbb900f1cc2d. When a robot's sub-agent ends a turn with the card it was handed done, the queue mod asks the lead, once for that card, to start a short-lived reviewer sub-agent that reads only that card's commits (`git log --grep <card id>`) and answers a few lines of summary with any problem it found. The lead puts the summary on the card as a `[review summary] ...` step with item.add_step, which opens the card again until the person ticks it in the band, so no robot card counts as done before the person has seen its review. A summary is for the person to read, not a question, so it is never listed among the decisions waiting (See Only Real Decisions Waiting). A problem the reviewer found becomes a fix card on the same robot, so the robot that wrote the work fixes it. The reviewer is no robot: it ends after its one answer and holds no card.

#### Scenario: Review passes

*Given* Sparky's sub-agent was handed Write the scenarios (a)
*When* Sparky's sub-agent ends a turn with card [a] done
*Then* the lead is asked to start a reviewer on only card [a]'s commits
*And* to put its summary on card [a] as a [review summary] step for the person

#### Scenario: Review finds a problem

*Given* the reviewer of card [a] found a scenario with no outcome
*When* the lead reads its summary
*Then* card [a] gets the [review summary] step with the summary
*And* a card to fix the scenario is queued on Sparky

#### Scenario: A card is reviewed once

*Given* the lead was asked to review card [a]
*When* Sparky's sub-agent ends another turn with card [a] still done
*Then* the lead is not asked again

## Under (E) Work Through Prompt Queue (Gizmo)

### (S) Agent --> Put Unanswered Decision Back On Its Card

Card 618d765ce8a1. When the lead ends a turn asking the person something while the queue plays, play waits a minute for the answer; with no answer, the lead is asked to put the card back as needing a decision and take the next. That message names the card the lead was working when it asked, as the queue reads it when the minute passes, and comes only while the queue is on and that card is still open, so a card done since, or a queue switched off, gets no message.

#### Scenario: The question was asked on another card

*Given* play asked the lead to take Write the scenarios (a), and the lead then started Run the unit tier (b)
*When* the lead's turn ends asking the person which way, and no answer comes within a minute
*Then* the lead is asked to put card [b] back as needing a decision, not card [a]

#### Scenario: The card is done before the minute passes

*Given* the lead's turn ended asking the person a question on Write the scenarios (a)
*When* card [a] is marked done, then the minute passes
*Then* no message is sent

#### Scenario: The queue is switched off

*Given* the lead's turn ended asking the person a question on Write the scenarios (a)
*When* the person switches the queue off, then the minute passes
*Then* no message is sent

## Under (E) Build Prompt Queue (Gears)

### (S) Person --> See CDD Tool On Each Task

Card 07f62a08d709. A task step that names a CDD tool, written `<what the step does>: <action> <practice>-<fidelity> in <format>` as the robots' official CDD tool list (`tools/prompt_queue/hooks/queue/robot-cdd-tools.md`) sets out, shows that tool beside its text with the chat bar's own marks: its stage as one picture (⌕ discovery, ▤ specification, ⚙ implementation, ⛨ hardening), its practice as one chip in the practice's colour with its short name, and its action's and its format's pictures, so the person sees at a glance which tool each robot step runs. The cdd server reads the tool from the step's text and finds the fidelity's practice and stage in the practice catalogue (`StepTool`), so the band and the agent's tools agree; a step naming no tool, or a fidelity no practice has, shows its text only.

#### Scenario: A task names a CDD tool

*Given* Write the scenarios (a) has step 2 Scenarios: generate stories-scenarios in markdown
*When* the person opens card [a]'s tasks
*Then* step 2 shows ▤ for specification, the Stories chip in green, ▶ for generate and M↓ for markdown beside its text

#### Scenario: A task names no CDD tool

*Given* Write the scenarios (a) has step 3 Run the unit specs and push
*When* the person opens card [a]'s tasks
*Then* step 3 shows its text only

#### Scenario: A task names a fidelity no practice has

*Given* Write the scenarios (a) has step 4 Notes: generate stories-poems in markdown
*When* the person opens card [a]'s tasks
*Then* step 4 shows its text only

## Under (E) Share Queue Among Robots (Gizmo, hand-off)

### (S) Cdd Server --> Stop Queue Handed Off

Card 74d64f49ecf1. When a chat writes a handoff with session.write_handoff, its prompt queue is saved beside the handoff (`handoff-{timestamp}.prompt-queue.json`), and once saved the handing chat's queue is stopped: a copy of the whole queue file goes into the chat's queue archive, every card comes off, and the queue is switched off, so only the chat that opens the session and takes up the handoff works the cards. A chat whose queue holds no card saves nothing, and its queue is left as it was.

#### Scenario: A chat hands its queue off with its handoff

*Given* the chat's queue holds Run the heavy tier on Spark and Write the scenarios, and is switched on
*When* the chat writes a handoff with session.write_handoff
*Then* the queue is saved beside the handoff
*And* the chat's queue archive keeps a copy of the whole queue
*And* the chat's queue holds no card and is switched off

#### Scenario: A chat with no cards writes a handoff

*Given* the chat's queue holds no card and is switched on
*When* the chat writes a handoff with session.write_handoff
*Then* no queue is saved beside the handoff
*And* the chat's queue stays switched on

### (S) Agent --> Send No Note From Stopped Queue

Card 74d64f49ecf1. The queue mod notes the queue beside each message the person sends ("Message sent in the chat", with its goal list) only from the queue as the cdd server answers it at that message: a queue switched off, a queue holding no card, or a queue the server could not answer for gets no note, so a chat that handed its queue off is not sent the old goals with every message.

#### Scenario: The queue was switched off on the server

*Given* the mod last read the queue as switched on with Write the scenarios (a)
*And* the chat handed the queue off, so the server has it switched off and empty
*When* the person sends a message
*Then* no note is added to the message

#### Scenario: The queue holds no card

*Given* the queue is switched on and holds no card
*When* the person sends a message
*Then* no note is added to the message

#### Scenario: The server could not answer for the queue

*Given* the mod last read the queue as switched on with Write the scenarios (a)
*And* queue.show_whole fails
*When* the person sends a message
*Then* no note is added to the message

### (S) Agent --> Stop Robot On Handed Off Card

Card 71bc8d721f7a. A handoff empties the handing chat's queue while robots may still be working its cards. The queue keeps which cards went with the handoff (`handed_off_cards` in queue.show_whole), so each robot still working one is stopped plainly instead of failing at its next call: as the turn that wrote the handoff ends, the band asks the chat to tell the robot its card went with the handoff, then forgets the robot; a robot's call on such a card is refused with words saying the card went with the handoff and to stop; and a run the band records on such a card is kept, with the outcome handed off.

#### Scenario: A running robot's card goes with the handoff

*Given* Spark's sub-agent works Run the heavy tier (a), the card it was handed
*When* the chat writes a handoff with session.write_handoff and its turn ends
*Then* the chat is asked to tell Spark with SendMessage that card [a] went with the handoff: stop its work, keep what is done
*And* Spark is no longer one of the chat's robots

#### Scenario: A robot calls on its card after the handoff

*Given* card [a] went with the chat's handoff
*When* Spark's sub-agent marks a step of [a] done with item-step.done
*Then* the call is refused, saying [a] went with the handoff and Spark should stop its work

#### Scenario: A robot's run is recorded after the handoff

*Given* Spark was handed card [a], which went with the chat's handoff
*When* the band records Spark's run on [a] with bot.record_run
*Then* the run is kept with the outcome handed off

## Under (E) Share Queue Among Robots (Gears)

### (S) Person --> Rename Robot

Card 5a575eb58918; takes the place of the story of that name on `.context/story-map.md`, whose ✎ from the prompt box's draft was removed on 2026-11-17. A robot's name is edited in the band as its topic is: a press on the name opens a text box on its line holding the name, and Enter or Tab off the box renames the robot (`bot.rename`). The cdd server moves every card of the robot and its theme to the new name in one change of the queue's file, so the robot keeps its cards and topic, and the band keeps the robot's sub-agent under its new name. A name another robot on the queue has, matched with no regard to case, or the lead's, is refused and the robot keeps its name, since two robots of one name would share their cards; a name of only spaces, or the name unchanged, changes nothing.

#### Scenario: Rename a robot

*Given* Gears holds Write the scenarios (a) and Run the unit tier (b), with the topic The band's view
*When* the person presses Gears's name, types Cogs and presses Enter
*Then* cards [a] and [b] are Cogs's
*And* Cogs's topic is The band's view

#### Scenario: Rename to a name another robot has

*Given* Gears holds Write the scenarios (a) and Sparky holds Run the unit tier (b)
*When* the person renames Gears to sparky
*Then* the band shows that Sparky is already a robot's name
*And* card [a] stays Gears's

#### Scenario: Rename to an empty name

*Given* Gears holds Write the scenarios (a)
*When* the person empties Gears's name box and presses Enter
*Then* card [a] stays Gears's

## Under (E) Build Prompt Queue (Gizmo)

### (S) Person --> See Only Real Decisions Waiting

Card 5d3b1742f9a3. The band's list of decisions waiting holds only questions the person must answer, so a glance at it says what the work waits on. A `[human review]` step not ticked is a question or a check the person must make, and is listed. A `[review summary]` step is a reviewer's summary of a robot's card: it stays on its card, the person's to read and tick, and the card waits on the person until they do, but it asks nothing, so it is never listed. A card waiting at a review summary carries no `[decision required]` mark either (card 5260b36ee252): the queue knows from the step itself that the card waits on the person, so its pointer, the hand-out and the stopped-robot check pass over it, and the robot's queue shows no decision the list does not hold. A card reaching a `[human review]` step is still marked `[decision required]`, as is a card the lead marks with item.wait_on_person; item.wait_on_person puts no mark on a card waiting at a review summary, since it waits already.

#### Scenario: A question step is listed

*Given* the queue holds Write the scenarios (a) whose step 2 is [human review] Merge to main now?
*When* the person opens the queue
*Then* the band lists 1 decision waiting: card 1 step 2 Merge to main now?

#### Scenario: A review summary is not listed

*Given* the queue holds Write the scenarios (a) whose steps 1 and 2 are done and whose step 3 is [review summary] No problems found
*When* the person opens the queue
*Then* the band shows no list of waiting decisions
*And* card [a] shows step 3 No problems found with its ✓ for the person to tick

#### Scenario: A card with a review summary and a question lists only the question

*Given* the queue holds Write the scenarios (a) whose step 2 is [review summary] No problems found and whose step 3 is [human review] Merge to main now?
*When* the person opens the queue
*Then* the band lists 1 decision waiting: card 1 step 3 Merge to main now?

#### Scenario: A card waiting at a review summary carries no decision mark and is passed over

*Given* Atlas holds Write the scenarios (a) and then Render the map (b)
*When* a review summary No problems found is added to card [a] as its last step, not ticked
*Then* card [a] reads Write the scenarios, with no [decision required] mark
*And* the queue's pointer stands on card [b]
*And* the band shows no list of waiting decisions

#### Scenario: A stopped robot whose card waits at a review summary is not checked on

*Given* Atlas holds only Write the scenarios (a), whose last step [review summary] No problems found is not ticked
*When* Atlas's sub-agent stops and the check on a stopped robot falls due
*Then* the chat is sent no check on Atlas

#### Scenario: The lead's wait on the person puts no mark on a card waiting at a review summary

*Given* Atlas holds Write the scenarios (a), whose last step [review summary] No problems found is not ticked
*When* the lead marks card [a] waiting on the person
*Then* card [a] reads Write the scenarios, with no [decision required] mark
*And* the queue's pointer still passes over card [a]

## Under (E) Build Prompt Queue (Gears)

### (S) Person --> Answer Decision From Band

Card 9b57004e070d. Each decision in the band's list of decisions waiting has an answer press: it opens a text box on a line of its own under the question, as wide as the chat, and Enter sends the typed answer to this chat, the lead, naming the card, the step and the question it answers, so the person answers without copying the question into the chat bar. An answer of only spaces sends nothing, and Escape or the cancel button closes the box sending nothing. Every text box the band opens, for a card, a step, a new task, a robot's topic, a robot's name or an answer, is drawn as wide as the chat: a robot's topic and name boxes open on a line of their own under the robot's line, since on the robot's line they had only the room its name and count left, and wrapped a theme onto many short lines.

#### Scenario: Answer a decision

*Given* the queue holds Write the scenarios (a) whose step 2 is [human review] Merge to main now?
*When* the person presses the answer press of card 1 step 2, types Yes, merge it and presses Enter
*Then* the chat is sent the answer Yes, merge it to card [a] step 2 Merge to main now?
*And* the answer box closes

#### Scenario: An empty answer sends nothing

*Given* the queue holds Write the scenarios (a) whose step 2 is [human review] Merge to main now?
*When* the person opens the answer box of card 1 step 2 and presses Enter with only spaces in it
*Then* nothing is sent to the chat

#### Scenario: A robot's topic box is as wide as the chat

*Given* Gears has the topic The band's view
*When* the person presses Gears's topic
*Then* its text box opens on a line of its own under Gears's line, as wide as the chat

## Under (E) Build Prompt Queue (Gears)

### (S) Person --> Read Step's CDD Tool In Words

Card ce2a58bed7ca. A step that names a CDD tool shows it beside its text as the chat bar's marks: its stage icon, its practice's short name in the practice's colour, and its action and format marks. The marks sit on the step's first line, never taller than one line of text, whatever the step's text wraps to, since a coloured box stretched to the step's height covered the band. The pointer over the marks shows the tool in words on a tip just above them: the practice's name, the stage, the fidelity, the action and the format, such as Clean Engineering · specification · clean-engineering-model · generate · markdown. The cdd server writes those words, beside the marks it already gives the step.

#### Scenario: A long step's tool marks stay on one line

*Given* card Write the model (a) has step 1 Fix: generate clean-engineering-model in markdown, fixing only the obvious errors listed in the review, whose text wraps to three lines
*When* the band draws card [a]'s steps
*Then* step 1's tool marks ▤ CE ▶ M↓ take one line beside its text's first line
*And* step 1 is no taller than its text

#### Scenario: The pointer over a step's tool marks reads them in words

*Given* card Write the model (a) has step 1 Fix: generate clean-engineering-model in markdown
*When* the person puts the pointer on step 1's tool marks
*Then* a tip above them reads Clean Engineering · specification · clean-engineering-model · generate · markdown

#### Scenario: A step naming no tool shows no marks and no tip

*Given* card Write the model (a) has step 2 Run the unit specs and push
*When* the band draws card [a]'s steps
*Then* step 2 shows no tool marks and no tip

## Under (E) Work Through Prompt Queue (Gizmo)

### (S) Agent --> Send Nothing When No Card Is Left To Work

Card 9bf1c8620ee0. Once every open card is done or waits on the person, the queue sends the chat nothing: no card to take, no hand-out, no check on a stopped robot. A card waits on the person while its pointer stands on a `[human review]` or `[review summary]` step not ticked, and while a `[review summary]` step anywhere on it is not ticked, since a reviewer adds one only after the robot called its card done. The queue reads this from the steps themselves, so a card whose `[decision required]` mark was lost when its text was rewritten still waits. The lead's own card is sent once, as a robot's card is handed once: while the lead still holds it, a turn ending sends it no more. The queue starts again when a card becomes workable: the person ticks a step, or a new card comes in.

#### Scenario: A card at a question step not ticked is not sent, with no mark on its text

*Given* the lead holds Defer robot worktrees (a), whose step 3 [human review] How does a robot reach its worktree? is not ticked and is the step its pointer stands on
*And* card [a]'s text was rewritten to Not now, with no [decision required] mark
*When* a turn of the chat ends with the queue playing in sub-agent mode
*Then* the chat is sent nothing

#### Scenario: A stopped robot whose card waits on its review summary is not checked on

*Given* Atlas holds only Fix the model (a), whose steps are 1 Fix, done, 2 Commit and push, not ticked, and 3 [review summary] No problems, not ticked
*When* Atlas's sub-agent stops and the check on a stopped robot falls due
*Then* the chat is sent no check on Atlas

#### Scenario: The lead's own card is sent once while the lead holds it

*Given* the lead holds Reinstall and restart (a), which waits to be done
*And* the chat was sent Take prompt [a] on the queue now
*When* another turn of the chat ends with card [a] still waiting to be done
*Then* the chat is not sent card [a] again

#### Scenario: The person's tick starts the queue again

*Given* the lead holds Defer robot worktrees (a), its pointer on step 3 [human review] How does a robot reach its worktree?, not ticked
*And* the queue plays in sub-agent mode and the chat is in no turn
*When* the person ticks step 3 of card [a]
*Then* the chat is sent Take prompt [a] on the queue now

## Under (E) Guide Robots Through Cards (Sparky)

### (S) Person --> Edit Robot Instructions At Three Levels

Card 905283a4263b. The person reads and changes what every robot is told from the queue band, without opening files. Robot instructions opens three levels, each a file the person opens from the band: Global, the CDD instructions and gotchas every robot of every project needs, kept beside the standing rules in the CDD the server runs from; Project, what every robot of this repository needs, kept in the repository's `.cdd/robot-brief.md` so it is committed and shared; Session, what the robots of this ticket's run need, kept in the open session's folder (`.sessions/{session}/robot-brief.md`). A robot's brief is the standing rules the queue ships, then the global, the project and the session instructions, in that order, each under its own heading, and a level with no text adds nothing. The hand-out writes the joined brief anew for each hand-out, so a robot started after an edit reads it.

#### Scenario: The session level follows the chat's open session

*Given* the chat has session fix-board open
*When* the person opens Robot instructions, then Session
*Then* the file viewer opens .sessions/fix-board/robot-brief.md

#### Scenario: A new robot's brief holds every level in order

*Given* the global instructions say Run specs with PYTHONUTF8=1
*And* the project instructions say Never edit the story map by hand
*And* the session instructions say Work only on the board
*When* the queue hands out Bolt's card [a]
*Then* Bolt is told to read a brief that holds the standing rules, then Run specs with PYTHONUTF8=1, then Never edit the story map by hand, then Work only on the board

#### Scenario: A level with no text adds nothing to the brief

*Given* the project and session instructions are empty
*When* the queue hands out Bolt's card [a]
*Then* Bolt's brief holds the standing rules and the global instructions, with no Project or Session heading

#### Scenario: The lead writes the project and session instructions it finds missing

Card b7f2ce8e8d8a. Each level's file holds pointers to where its rules are written, not the rules restated: global, where CDD keeps its tools, rules and context and the gotchas of working beside robots; project, the whole architecture as mandatory, the practices and rules to follow and the gotchas written nowhere else; session, the run's goal, its scope, each robot's code area and the portion of the architecture it works in.

*Given* sub-agent mode is on, and robot-brief.show_whole answers the project file not written and the session file holding only its heading
*When* the lead sets up the queue's robots and their cards
*Then* the lead writes the project file with the architecture, the practices and rules to follow and the gotchas written nowhere else
*And* the session file with the run's goal, its scope, each robot's code area and the portion of the architecture it works in

#### Scenario: The person reviews each level's file before the first robot starts

*Given* no robot of this chat has started, and Sparky holds Write the scenarios (a)
*When* the queue hands out Sparky's card [a]
*Then* the lead gives the person a link to the global, project and session files first
*And* starts Sparky once the person has seen them

### (S) Person --> Open A Level's Instructions File From The Band

Card 2df588b44564. Robot instructions is the last button on the band's button row, an icon with a tip. Pressing it shows the global, project and session levels beside it on that row, each a button that opens its file in the chat bar's file viewer, where the person reads and edits it; there is no edit box in the band. A refresh button, shown only while the levels are open, joins the robots' brief again, so the next robot started reads the files as they are now. The global level is kept beside the standing rules in the CDD the server runs from, so it is versioned and shipped with CDD, and an install keeps it as the person edited it unless told to replace it.

#### Scenario: Press Robot instructions to show the levels beside it

*Given* the queue band is open
*When* the person presses Robot instructions, the last button on the button row
*Then* Global, Project and Session show beside it on that row, with a refresh button after them

#### Scenario: Press a level to open its file in the file viewer

*Given* the project instructions are kept in C:/work/.cdd/robot-brief.md
*When* the person presses Project
*Then* the chat bar's file viewer opens C:/work/.cdd/robot-brief.md

#### Scenario: A level kept nowhere says so

*Given* the chat has no CDD session open
*When* the person presses Robot instructions
*Then* the row says Session kept nowhere: no CDD session open, and Session opens nothing

#### Scenario: Refresh joins the robots' brief again

*Given* the person edited the project instructions in the file viewer
*When* the person presses refresh
*Then* the robots' brief is joined again and holds the new project instructions

#### Scenario: An install keeps the edited global instructions

*Given* the global instructions say Run specs with PYTHONUTF8=1
*When* CDD is installed again
*Then* the global instructions still say Run specs with PYTHONUTF8=1

#### Scenario: An install told to replace the global instructions replaces them

*Given* the global instructions say Run specs with PYTHONUTF8=1
*When* CDD is installed again, told to replace the global robot instructions
*Then* the global instructions are those CDD ships
