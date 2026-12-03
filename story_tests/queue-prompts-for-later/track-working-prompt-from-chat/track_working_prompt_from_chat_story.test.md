---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Track Working Prompt From Chat <!-- id:ep-siep3d -->

Grouped on 2026-11-24 from Nest Prompt Steps In Queue, which had grown to eleven stories: the prompt being worked follows the chat, taking the agent's task list, while a message the person sends goes to the chat as sent and puts nothing on the queue: the agent decides whether it is work, and files it under its goal or queues it as a card titled cleanly. Rewritten on 2026-11-24 (commit b3d0c6d56): the scenarios in which the mod itself queued a sent prompt, filed a message as an interruption, titled a goal from the message, or told the agent to split a goal beside a message are gone with that behaviour. The queue and its steps stay on the cdd server (`tools/prompt_queue/prompt_queue.py`); the mod (`tools/prompt_queue/hooks/`) copies the agent's task list onto them, files the person's messages, and draws them; the mod's plugin tests (`tools/prompt_queue/hooks/register.test.tsx`) and the server's specs (`tools/prompt_queue/prompt_queue_spec.py`) run them.

### Domain terms

- ++prompt queue++ — the prompts one chat has queued, in order, kept by the cdd server in that chat's own folder.
- ++queued prompt++ — one prompt on the queue, with its id and text.
- ++step++ — one thing the agent plans to do for a queued prompt: its text and its state, pending, being worked, or done.
- ++working prompt++ — the queued prompt the agent was last asked to take, or the prompt the person sent straight to the chat.
- ++task list++ — the agent's own checklist in the desktop chat, set and advanced with `update_plan`.
- ++interruption++ — a message the person sent while a goal was worked, or in answer to the question its turn ended with, filed as that goal's step, its text starting "[interruption]".
- ++goal title++ — what the agent titles a card it queues for a message the person sent: a short statement of the goal in plain words, with the typing mistakes and any venting left out.
- ++talk++ — a message that asks for no work: only marks such as ???, an answer or acknowledgement such as yes or ok, or a short question such as where is the flush button.
- ++board viewer's state++ — what the Claude app puts before a message sent while a board viewer is open: an `<artifact-view-context>` holding the viewer's live state, not typed by the person.
- ++step pointer++ — the mark at the left of a card's first step not done.

> In steps: ++example++ names an example in a table below.

## Examples

### queued prompts

| queued prompt | id | how it reached the queue |
| --- | --- | --- |
| ++Write the scenarios++ | a | queued by the person |
| ++Run the unit tier++ | b | queued by the person |
| ++Fix the Files app++ | sent | sent straight to the chat |

### steps of Write the scenarios

| step | state |
| --- | --- |
| ++Read the epic++ | done |
| ++Write the stories++ | being worked |
| ++Validate the scenarios++ | pending |

### messages the person sends while a goal is worked

| message | text |
| --- | --- |
| ++cut the text++ | cut the text with an ellipsis |
| ++also run the heavy tier++ | also run the heavy tier |
| ++background notice++ | <task-notification> <task-id>b1</task-id> <status>completed</status> </task-notification> |
| ++pasted notes++ | <pasted_content id="7250"> ## Notes from the backlog From `board-enhancements` the board needs a filter. </pasted_content> |
| ++where is flush++ | where is the flush button |
| ++viewer question++ | ++board viewer's state++, then ? |
| ++viewer work++ | ++board viewer's state++, then repin to dev lane |

### gathered steps

| step | state |
| --- | --- |
| ++Read the epic++ | done |
| [interruption] cut the text with an ellipsis | done |
| ++Write the stories++ | done |
| [interruption] Fix the Files app | pending |
| ++Validate the scenarios++ | being worked |
| [interruption] Run the heavy tier | pending |

### robots

| robot | cards |
| --- | --- |
| ++Sparky++ | ++Write the scenarios++ (a) |
| ++Bolt++ | ++Run the unit tier++ (b) |

## Story: Copy Task List Onto Working Prompt <!-- id:st-pz8rgj -->

Not yet known: whether a mod's tool-call hook sees the desktop app's `update_plan`. The first two scenarios hold when it does; the third is what happens when it does not.

#### Scenario: Copy the task list onto the working prompt <!-- id:sc-q5t5yf -->

*Given* the prompt queue plays and the agent was asked to take ++Write the scenarios++ (a) <!-- id:st-1n1ggj -->
*When* the agent sets its task list to ++Read the epic++ being worked, ++Write the stories++ pending, ++Validate the scenarios++ pending <!-- id:st-xjuxzt -->
*Then* the queue answers ++Write the scenarios++ with those three steps, ++Read the epic++ being worked <!-- id:st-fi28bn -->
*And* the queue box shows ++Write the scenarios++ with them, as in Show Prompt Steps In Queue <!-- id:st-zoie9v -->

#### Scenario: Follow the task list as the agent marks its steps done <!-- id:sc-2b9rvg -->

*Given* ++Write the scenarios++ (a) is the working prompt with ++Read the epic++ being worked and two steps pending <!-- id:st-4qq3av -->
*When* the agent advances its task list to ++Write the stories++ <!-- id:st-oigp9m -->
*Then* the queue answers ++Write the scenarios++ with ++Read the epic++ done and ++Write the stories++ being worked <!-- id:st-zfywn6 -->

#### Scenario: Tell the agent to keep the steps itself when its task list cannot be seen <!-- id:sc-avt9rw -->

*Given* the queue mod cannot see the agent's task list <!-- id:st-0s6qov -->
*And* the prompt queue plays and holds ++Write the scenarios++ (a) <!-- id:st-ptr1am -->
*When* the person sends ++Fix the Files app++ <!-- id:st-9lswy3 -->
*Then* the queue beside ++Fix the Files app++ tells the agent to set the steps of ++Write the scenarios++ when it takes it and to mark each one done as it goes <!-- id:st-3vqcxo -->

## Story: Queue Sent Prompt As Running <!-- id:st-bojti6 -->

#### Scenario: Leave a background task's notice off the queue <!-- id:sc-ndbvl6 -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-uygsmt -->
*When* the chat receives ++background notice++ <!-- id:st-x5ofy4 -->
*Then* the queue still holds only ++Write the scenarios++ and ++Run the unit tier++ <!-- id:st-5n3cnt -->

#### Scenario: Leave play's own request off the queue <!-- id:sc-au7j3q -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a) <!-- id:st-bttlaj -->
*When* play asks the agent to take the next prompt on the queue <!-- id:st-c2r0zu -->
*Then* the queue still holds only ++Write the scenarios++ <!-- id:st-s9le6o -->
*And* ++Write the scenarios++ is the working prompt <!-- id:st-v64oik -->

## Story: Add Interruption To Working Prompt <!-- id:st-co58tc -->

#### Scenario: Keep the interruption when the agent sets a new task list <!-- id:sc-au1tz2 -->

*Given* ++Write the scenarios++ (a) is the working prompt with the step "[interruption] cut the text with an ellipsis" <!-- id:st-rphord -->
*When* the agent sets its task list to ++Read the epic++ being worked, ++Write the stories++ pending <!-- id:st-2zl3fk -->
*Then* the steps of ++Write the scenarios++ still hold "[interruption] cut the text with an ellipsis" <!-- id:st-1i7p2b -->

#### Scenario: Show the robots' queues beside a message in sub-agent mode <!-- id:sc-7oppe5 -->

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a) and ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-e0rn0b -->
*And* ++Write the scenarios++ was the goal last worked <!-- id:st-8ov8jp -->
*When* the person sends ++also run the heavy tier++ <!-- id:st-b5iym3 -->
*Then* the agent reads each robot's queue beside it, such as "Bolt: [b] Run the unit tier" <!-- id:st-nj42m5 -->
*And* it is told it decides where the message goes: do it itself, make it a task of an item in a robot's queue, or give it to a robot with prompt-queue.assign <!-- id:st-ln3g9c -->

Evidence: plugin test "in sub-agent mode the note on a new message shows the robots' queues and lets the agent decide where it goes" (commit 140dba085).

#### Scenario: Refuse to file a message under a goal the queue does not hold <!-- id:sc-mhwl33 -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) <!-- id:st-mmjv1l -->
*But* it holds no prompt with id z <!-- id:st-cdsau6 -->
*When* the cdd server is asked to file ++cut the text++ under z <!-- id:st-3ogf8f -->
*Then* it is told no prompt z is on the queue <!-- id:st-4lii4p -->

#### Scenario: File nothing for a message of only spaces <!-- id:sc-0eqa41 -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), done, with no steps <!-- id:st-7rd3be -->
*When* a message of only spaces is filed under a <!-- id:st-h9mnmw -->
*Then* ++Write the scenarios++ still has no steps <!-- id:st-dewd3f -->
*And* ++Write the scenarios++ is still done <!-- id:st-hzu42q -->

## Story: Title Goal From Sent Message <!-- id:st-blxytm -->

Built 2026-11-24 (commits 3c5dbc74b, 140dba085, b3d0c6d56): a message goes to the chat as sent and creates no card; the agent puts work on the queue itself, titled cleanly, and the queue keeps only work. Evidence: `tools/prompt_queue/hooks/register.test.tsx` and `tools/prompt_queue/prompt_queue_spec.py`, named under each scenario.

#### Scenario: Put nothing on the queue for a message sent between turns <!-- id:sc-tlafl5 -->

*Given* the prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-f7m044 -->
*But* no turn runs <!-- id:st-661c07 -->
*When* the person sends ++Fix the Files app++, or ++pasted notes++ <!-- id:st-p1n9b6 -->
*Then* the queue still holds only ++Write the scenarios++ and ++Run the unit tier++ <!-- id:st-cds3g0 -->
*And* the agent reads the whole message in the chat <!-- id:st-ltt9sn -->

Evidence: plugin tests "a message sent between turns puts nothing on the queue" and "a pasted message puts nothing on the queue".

#### Scenario: Add no step to the working prompt for a message sent mid-work <!-- id:sc-d7k46c -->

*Given* a turn runs on ++Write the scenarios++ (a), the working prompt <!-- id:st-r1rdfi -->
*When* the person sends ++cut the text++ <!-- id:st-0tlw10 -->
*Then* ++Write the scenarios++ has no step from the message <!-- id:st-rw4pa2 -->

Evidence: plugin test "a message sent while a prompt is worked adds no step to it".

#### Scenario: Tell the agent the message is on no card and how to place it <!-- id:sc-43aj30 -->

*Given* a turn runs on ++Write the scenarios++ (a), the working prompt, and ++Run the unit tier++ (b) is still to do <!-- id:st-qmhtie -->
*When* the person sends ++cut the text++ <!-- id:st-9jl2z7 -->
*Then* the agent is told the message is on no card of the queue, with the goals still to do and the one being worked, [a] <!-- id:st-77wkdf -->
*And* it is told to answer talk only, to file work for a goal with prompt-queue.add_interruption, and to queue new work with prompt-queue.add, titled as a short statement of the goal with the typing mistakes and venting left out <!-- id:st-2c77ap -->
*And* it is told to call prompt-queue.show and check that what it placed stands once, where it meant it <!-- id:st-dofp99 -->

Evidence: plugin tests "the agent is told the message is on no card and to queue it only when it is work, titled cleanly", "the agent is told the goal being worked when a message is sent mid-work", "the agent is told how to file work under the goal being worked, by its id" and "the agent is told to check the queue after placing the message".

#### Scenario: Answer talk without queueing it <!-- id:sc-qlekpd -->

*Given* the prompt queue holds ++Write the scenarios++ (a), the working prompt <!-- id:st-qcrnzp -->
*When* the person sends ++where is flush++, "why is there no flush button?", "yes", "ok" or "???", mid-work or between turns <!-- id:st-1n9uxd -->
*Then* the queue holds no card and no step from the message <!-- id:st-x073fg -->

Evidence: plugin tests "a message that is only talk, such as …, sent mid-work is not filed on the queue" and "… sent between turns is not queued", one pair for each message.

#### Scenario: Read talk sent from a board viewer by the person's words alone <!-- id:sc-p9i5yn -->

*Given* the prompt queue holds ++Write the scenarios++ (a), the working prompt <!-- id:st-nakiaq -->
*When* the person sends ++viewer question++ from an open board viewer <!-- id:st-lb94qn -->
*Then* the message is read as talk, from its "?" alone <!-- id:st-tl7fxv -->
*And* the queue holds no card and no step from it, and none titled by the ++board viewer's state++ <!-- id:st-trceq2 -->

Evidence: the same two plugin tests, run with the board viewer's state before the "?" (commit 3c5dbc74b).

#### Scenario: Keep a board viewer's state out of a card's title and steps <!-- id:sc-p4mthu -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) <!-- id:st-v00wn2 -->
*When* the cdd server is asked to queue "[interruption] " followed by ++viewer work++ <!-- id:st-22ilxn -->
*And* it is asked to file the ++board viewer's state++ followed by "why do the first 2 epics have no sub epics" under a <!-- id:st-1r01i2 -->
*Then* the queue's last card reads "[interruption] repin to dev lane" <!-- id:st-fsnatj -->
*And* ++Write the scenarios++ has the step "[interruption] why do the first 2 epics have no sub epics", not started <!-- id:st-jhof55 -->

Evidence: `prompt_queue_spec.py` "queues only the person's words of a card sent from a board viewer" and "files only the person's words of a message sent from a board viewer, leaving out the viewer's state" (commit b123d6925).

#### Scenario: File nothing for a message that holds only a board viewer's state <!-- id:sc-47q2h1 -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), with no steps <!-- id:st-elninz -->
*When* the cdd server is asked to file the ++board viewer's state++ alone under a <!-- id:st-c8f7eh -->
*Then* ++Write the scenarios++ still has no steps <!-- id:st-12mqzc -->

Evidence: `prompt_queue_spec.py` "files nothing under a goal for a message that holds only a board viewer's state" (commit b123d6925).

## Story: Split Goal Of Interruptions <!-- id:st-40kwa2 -->

#### Scenario: Put each interruption still to do on a card of its own <!-- id:sc-6cbu36 -->

*Given* the prompt queue holds ++Write the scenarios++ (a) with ++gathered steps++, then ++Run the unit tier++ (b) <!-- id:st-bx0dd3 -->
*When* the person splits ++Write the scenarios++ <!-- id:st-44p4mj -->
*Then* the queue holds ++Write the scenarios++, "[interruption] Fix the Files app", "[interruption] Run the heavy tier", then ++Run the unit tier++ <!-- id:st-u49q1l -->
*And* ++Write the scenarios++ keeps ++Read the epic++, "[interruption] cut the text with an ellipsis", ++Write the stories++ and ++Validate the scenarios++ <!-- id:st-hax9kt -->

#### Scenario: Keep the split cards in the goal's robot's queue <!-- id:sc-bszzli -->

*Given* sub-agent mode is on and ++Bolt++ holds ++Write the scenarios++ (a) with ++gathered steps++ <!-- id:st-yhsyxv -->
*When* the agent splits ++Write the scenarios++ with prompt-queue.split <!-- id:st-i5v8rp -->
*Then* "[interruption] Fix the Files app" and "[interruption] Run the heavy tier" are each given to ++Bolt++ <!-- id:st-7we0w6 -->

#### Scenario: Offer no split for a goal with no interruption still to do <!-- id:sc-35y0up -->

*Given* the open prompt queue holds ++Run the unit tier++ (b) with no steps <!-- id:st-y6kmuq -->
*When* the person points at its card <!-- id:st-pml5zh -->
*Then* its card shows no split among its buttons <!-- id:st-t17jno -->
*And* the cdd server, asked to split it, changes nothing <!-- id:st-pntiy8 -->

#### Scenario: Refuse to split a goal the queue does not hold <!-- id:sc-p6wpqh -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) <!-- id:st-umdysp -->
*But* it holds no prompt with id z <!-- id:st-141x3c -->
*When* the agent splits z <!-- id:st-r02cr0 -->
*Then* it is told no prompt z is on the queue <!-- id:st-gdic1b -->

