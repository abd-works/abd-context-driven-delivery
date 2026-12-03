---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Nest Prompt Steps In Queue <!-- id:ep-gi50pp -->

Agreed with the person on 2026-11-17 and built the same day: the server's specs (`tools/prompt_queue/prompt_queue_spec.py`), the story tests of Set Steps Of Queued Prompt and Tick Off Prompt Step, and the mod's plugin tests (`tools/prompt_queue/hooks/register.test.tsx`) run them. The stories about the prompt being worked following the chat moved to Track Working Prompt From Chat on 2026-11-24. The queue and its steps stay on the cdd server (`tools/prompt_queue/prompt_queue.py`); the mod (`tools/prompt_queue/hooks/`) copies the agent's task list onto them and draws them.

### Domain terms

- ++prompt queue++ — the prompts one chat has queued, in order, kept by the cdd server in that chat's own folder.
- ++queued prompt++ — one prompt on the queue, with its id and text.
- ++step++ — one thing the agent plans to do for a queued prompt: its text and its state, pending, being worked, or done.
- ++working prompt++ — the queued prompt the agent was last asked to take, or the prompt the person sent straight to the chat.
- ++task list++ — the agent's own checklist in the desktop chat, set and advanced with `update_plan`.
- ++interruption++ — a message the person sent while a goal was worked, or in answer to the question its turn ended with, filed as that goal's step, its text starting "[interruption]".
- ++goal title++ — what the queue holds for a message the person sent: the first sentence of their own words, or a paste's first line, at most 80 characters, never the paste or its `<pasted_content>` tags.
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

### steps the person changes

| step | state |
| --- | --- |
| ++Write them++ | being worked, after Read the epic done |
| ++Validate them++ | pending |
| ++Render the map++ | the prompt box's draft, added as a step |
| ++Write them all++ | the prompt box's draft, made a step's text |

### gathered steps

| step | state |
| --- | --- |
| ++Read the epic++ | done |
| [interruption] cut the text with an ellipsis | done |
| ++Write the stories++ | done |
| [interruption] Fix the Files app | pending |
| ++Validate the scenarios++ | being worked |
| [interruption] Run the heavy tier | pending |

## Story: Set Steps Of Queued Prompt <!-- id:st-7a2bhd -->

#### Scenario: Give a queued prompt its steps <!-- id:sc-vz9x8e -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-qztie0 -->
*But* ++Write the scenarios++ has no steps <!-- id:st-gxdgfx -->
*When* the agent sets the steps of a to ++Read the epic++, ++Write the stories++, ++Validate the scenarios++, each pending <!-- id:st-npvh2x -->
*Then* the queue answers ++Write the scenarios++ with those three steps, in that order, none done <!-- id:st-5jitt7 -->
*And* ++Run the unit tier++ still has no steps <!-- id:st-s2ismn -->

#### Scenario: Keep each step's state as given <!-- id:sc-s89y44 -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) <!-- id:st-cht0dv -->
*When* the agent sets the steps of a to ++Read the epic++ done, ++Write the stories++ being worked, ++Validate the scenarios++ pending <!-- id:st-iwtkbi -->
*Then* the queue answers ++Write the scenarios++ with ++Read the epic++ done, ++Write the stories++ being worked and ++Validate the scenarios++ pending <!-- id:st-dn1knq -->

#### Scenario: Replace the steps a prompt had <!-- id:sc-2h7jro -->

*Given* ++Write the scenarios++ (a) has the steps ++Read the epic++, ++Write the stories++, ++Validate the scenarios++ <!-- id:st-9u3rfq -->
*When* the agent sets the steps of a to ++Read the epic++ done, ++Validate the scenarios++ pending <!-- id:st-8esu1f -->
*Then* the queue answers ++Write the scenarios++ with only ++Read the epic++ done and ++Validate the scenarios++ pending <!-- id:st-c4otlx -->

#### Scenario: Refuse steps for a prompt the queue does not hold <!-- id:sc-ya8zqa -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) <!-- id:st-uuo7ru -->
*But* it holds no prompt with id z <!-- id:st-wp1hjf -->
*When* the agent sets the steps of z <!-- id:st-wnyg95 -->
*Then* the agent is told no prompt z is on the queue <!-- id:st-g6la98 -->
*And* the queue still holds ++Write the scenarios++ with no steps <!-- id:st-e9eisj -->

#### Scenario: Leave out a step whose text is only spaces <!-- id:sc-o78vg8 -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) <!-- id:st-vckiix -->
*When* the agent sets the steps of a to ++Read the epic++ done and a step of only spaces, pending <!-- id:st-gplgnm -->
*Then* the queue answers ++Write the scenarios++ with only ++Read the epic++ done <!-- id:st-vqtokq -->

#### Scenario: Keep only the person's words of a step <!-- id:sc-yigtdi -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) <!-- id:st-ssvq6j -->
*When* the cdd server is asked to give ++Write the scenarios++ the steps ++Read the epic++, done, and a step whose text is a board viewer's state followed by "make the header blue", pending, and another that is only a board viewer's state <!-- id:st-s1u5ib -->
*Then* ++Write the scenarios++ has the steps ++Read the epic++, done, then "make the header blue", pending <!-- id:st-ztsekz -->

Evidence: `prompt_queue_spec.py` "keeps only the person's words of a step sent from a board viewer" and "leaves out a step that holds only a board viewer's state".

#### Scenario: Refuse a state a step does not have <!-- id:sc-j7zo5y -->

*Given* ++Write the scenarios++ (a) has the step ++Read the epic++ done <!-- id:st-phon7e -->
*When* the agent sets the steps of a to ++Read the epic++ with the state completed <!-- id:st-kyxcpv -->
*Then* the agent is told completed is not a step's state, which is one of pending, in_progress, done <!-- id:st-kgg58s -->
*And* ++Write the scenarios++ still has only ++Read the epic++ done <!-- id:st-93amzz -->

## Story: Tick Off Prompt Step <!-- id:st-dumbgo -->

#### Scenario: Mark one step done <!-- id:sc-am27lg -->

*Given* ++Write the scenarios++ (a) has three steps, none done <!-- id:st-lq14ez -->
*When* the agent marks the first step of a done <!-- id:st-f6ohja -->
*Then* the queue answers ++Write the scenarios++ with ++Read the epic++ done and the other two not done <!-- id:st-k4lsr3 -->

#### Scenario: Leave the prompt on the queue once every step is done <!-- id:sc-0gd7zi -->

*Given* ++Write the scenarios++ (a) has three steps, two of them done <!-- id:st-ie5p0v -->
*When* the agent marks the last step of a done <!-- id:st-at6xnd -->
*Then* the queue answers ++Write the scenarios++ with every step done <!-- id:st-wniixo -->
*And* ++Write the scenarios++ stays on the queue until the agent marks it done with prompt-queue.done, as in Work Through Prompt Queue <!-- id:st-ctb0fw -->

#### Scenario: Refuse a step the prompt does not have <!-- id:sc-xcq6xx -->

*Given* ++Write the scenarios++ (a) has three steps, none done <!-- id:st-s1ma56 -->
*When* the agent marks step 4 of a done <!-- id:st-v4y80w -->
*Then* the agent is told ++Write the scenarios++ has three steps <!-- id:st-yvledi -->
*And* ++Write the scenarios++ still has no step done <!-- id:st-f52frs -->

## Story: Show Prompt Steps In Queue <!-- id:st-yjv56t -->

#### Scenario: Show each card's progress <!-- id:sc-b02gap -->

*Given* the prompt queue holds ++Write the scenarios++ (a) with one of three steps done, then ++Run the unit tier++ (b) with no steps <!-- id:st-4x6dqt -->
*When* the person opens the prompt queue <!-- id:st-01r3eb -->
*Then* ++Write the scenarios++' card shows 1/3 <!-- id:st-a12yfr -->
*And* ++Run the unit tier++'s card shows no progress <!-- id:st-1gfvt1 -->

#### Scenario: Show a prompt's steps under its card <!-- id:sc-wxpfam -->

*Given* the open prompt queue holds ++Write the scenarios++ (a) with ++Read the epic++ done, ++Write the stories++ being worked, ++Validate the scenarios++ pending <!-- id:st-yuys0s -->
*When* the person opens the steps of ++Write the scenarios++ <!-- id:st-dbt5fu -->
*Then* ++Read the epic++, ++Write the stories++ and ++Validate the scenarios++ show under its card, in order <!-- id:st-ean1wr -->
*And* ++Read the epic++ is ticked and ++Write the stories++ is marked as being worked <!-- id:st-wshyzw -->

#### Scenario: Fold a prompt's steps away <!-- id:sc-dh7sqe -->

*Given* the steps of ++Write the scenarios++ show under its card <!-- id:st-m5mj9p -->
*When* the person closes them <!-- id:st-lc7ytx -->
*Then* only the card of ++Write the scenarios++ shows, with 1/3 <!-- id:st-x2bjtz -->

#### Scenario: Fold a goal's finished steps into one line once there are three <!-- id:sc-lbj0n7 -->

*Given* the open prompt queue holds ++Write the scenarios++ (a) with ++gathered steps++, three of them finished <!-- id:st-wnsv3u -->
*When* the person opens the steps of ++Write the scenarios++ <!-- id:st-zi6v3u -->
*Then* one line, "▸ ✓ 3 done", shows in place of its three finished steps <!-- id:st-xfl08z -->
*And* its steps still to do show under it, from "[interruption] Fix the Files app" on <!-- id:st-203jw5 -->

#### Scenario: Show the finished steps a line folds <!-- id:sc-s7t4oj -->

*Given* the steps of ++Write the scenarios++ show, its three finished steps folded into one line <!-- id:st-hr0e20 -->
*When* the person opens that line <!-- id:st-70kr7m -->
*Then* the three finished steps show under it, ticked and dim, and the line reads "▾ ✓ 3 done" <!-- id:st-td57qc -->

#### Scenario: Leave fewer than three finished steps unfolded <!-- id:sc-19eyet -->

*Given* the open prompt queue holds ++Write the scenarios++ (a) with ++Read the epic++ done, ++Write the stories++ being worked, ++Validate the scenarios++ pending <!-- id:st-ybilyf -->
*When* the person opens the steps of ++Write the scenarios++ <!-- id:st-axrvmf -->
*Then* ++Read the epic++ shows ticked, with no folded line <!-- id:st-dcbcxj -->

## Story: Edit Prompt Steps <!-- id:st-72v7g5 -->

#### Scenario: Add the draft as a card's first step <!-- id:sc-xe3pb8 -->

*Given* the open prompt queue holds ++Write the scenarios++ (a) with three steps, then ++Run the unit tier++ (b) with none <!-- id:st-6s1evj -->
*And* the prompt box holds ++Render the map++ <!-- id:st-wr8gpt -->
*When* the person adds a step to ++Run the unit tier++ <!-- id:st-eo4mem -->
*Then* ++Run the unit tier++ has the one step ++Render the map++, not started <!-- id:st-oxi85u -->
*And* the prompt box is empty <!-- id:st-4459yx -->
*And* the steps of ++Run the unit tier++ show under its card <!-- id:st-4llegi -->

#### Scenario: Keep the hint shown while + waits for a task on an empty prompt box <!-- id:sc-zy9py6 -->

*Given* the person added a step to ++Write the scenarios++ (a) with the prompt box empty, so the band says to type the task in the prompt box and send it <!-- id:st-152oqs -->
*When* the queue changes before the person sends anything, as when the agent's task list is copied onto its card <!-- id:st-hv94qq -->
*Then* the band still says to type the task in the prompt box and send it <!-- id:st-pzny24 -->
*When* the person sends ++Render the map++ <!-- id:st-uciisd -->
*Then* ++Write the scenarios++ has the last step ++Render the map++, not started, and the message does not reach the chat <!-- id:st-90hmz4 -->

#### Scenario: Send the message to the chat once + no longer waits <!-- id:sc-4lcahx -->

*Given* the person added a step to ++Write the scenarios++ (a) with the prompt box empty <!-- id:st-9wfbfq -->
*But* the band no longer says to type the task, or the person switched the queue off <!-- id:st-jjt3wc -->
*When* the person sends "yes, go ahead with option 2" <!-- id:st-i2uzws -->
*Then* the message goes to the chat <!-- id:st-18e0ph -->
*And* ++Write the scenarios++ gains no step <!-- id:st-lc2mro -->

Evidence: plugin tests "after + on an empty prompt box, the hint stays shown while the queue changes, since + still waits", "a message sent once the hint is gone goes to the chat" and "a message sent once the queue is switched off goes to the chat" (`register.test.tsx`, not run on a machine with no `claude` CLI), and `tools/prompt_queue/awaited-task.spec.ts` (vitest).

#### Scenario: Add only the person's words and pasted items of a task sent while + waits <!-- id:sc-f1naao -->

*Given* the person added a step to ++Write the scenarios++ (a) with the prompt box empty, and a board viewer is open, so the Claude app puts the viewer's state before each message <!-- id:st-e2paez -->
*When* the person pastes an image, types "make the header blue" and sends it <!-- id:st-2ojbmy -->
*Then* ++Write the scenarios++ has the last step "make the header blue", not started, with none of the viewer's state <!-- id:st-199wfb -->
*And* the image is kept beside ++Write the scenarios++, listed among its files <!-- id:st-yi4fjf -->
*When* the person instead sends a message that holds only the viewer's state <!-- id:st-1ski32 -->
*Then* it adds no step, goes to the chat, and + still waits <!-- id:st-ls41bl -->

Evidence: plugin tests "the task sent from a board viewer is only the person's words" and "a message that is only a board viewer's state is no task, and + still waits" (`register.test.tsx`, not run on a machine with no `claude` CLI); `awaited-task.spec.ts` (vitest) for `personsWords`. Missing evidence for the image: `$.prompt.media` cannot be stubbed in Claude Code's plugin tests, so the image is kept by the same code (`attachAll`) as a draft queued with Alt+Enter, which has no plugin test either.

#### Scenario: Take a step off its prompt <!-- id:sc-6noje1 -->

*Given* the steps of ++Write the scenarios++ (a) show under its card: ++Read the epic++, ++Write the stories++, ++Validate them++ <!-- id:st-iaqil9 -->
*When* the person removes ++Write the stories++ <!-- id:st-atobbs -->
*Then* ++Write the scenarios++ has the steps ++Read the epic++, then ++Validate them++ <!-- id:st-heghkb -->

#### Scenario: Move a step one place <!-- id:sc-3bdnd1 -->

*Given* the steps of ++Write the scenarios++ (a) show under its card: ++Read the epic++, ++Write the stories++, ++Validate them++ <!-- id:st-dawf8e -->
*When* the person moves ++Validate them++ up <!-- id:st-rtxqp9 -->
*Then* the steps are ++Read the epic++, ++Validate them++, ++Write the stories++ <!-- id:st-ljl3ir -->
*When* the person moves ++Read the epic++ down <!-- id:st-vhuftl -->
*Then* the steps are ++Validate them++, ++Read the epic++, ++Write the stories++ <!-- id:st-0aeu8w -->

#### Scenario: Take a step's text into the empty prompt box to change <!-- id:sc-4jfk15 -->

*Given* the steps of ++Write the scenarios++ (a) show under its card: ++Read the epic++ done, ++Write them++ being worked <!-- id:st-x5tsu3 -->
*And* the prompt box is empty <!-- id:st-5kuo48 -->
*When* the person edits ++Write them++ <!-- id:st-4fswwo -->
*Then* the prompt box holds Write them <!-- id:st-2ytupo -->

#### Scenario: Make the draft a step's text <!-- id:sc-rwghpz -->

*Given* the steps of ++Write the scenarios++ (a) show under its card: ++Read the epic++ done, ++Write them++ being worked <!-- id:st-b3n099 -->
*And* the prompt box holds ++Write them all++ <!-- id:st-q1bjp8 -->
*When* the person edits ++Write them++ <!-- id:st-03qhui -->
*Then* ++Write the scenarios++ has the steps ++Read the epic++, then ++Write them all++ <!-- id:st-5qr4b1 -->
*And* the prompt box is empty <!-- id:st-hrxmh7 -->

## Story: Send Prompt Step Now <!-- id:st-25uqm8 -->

#### Scenario: Send one step of a prompt to the chat at once <!-- id:sc-2r513u -->

*Given* the steps of ++Write the scenarios++ (a) show under its card: ++Read the epic++ done, ++Write them++ being worked <!-- id:st-d0nu2t -->
*When* the person sends ++Write them++ now <!-- id:st-mtl0l4 -->
*Then* the chat is sent "Take step 2 of prompt [a] on the queue now: Write them" <!-- id:st-isf9ai -->
*And* ++Write the scenarios++ is the working prompt <!-- id:st-jnqk9p -->

## Story: Move Step Pointer <!-- id:st-fx2qe4 -->

#### Scenario: Move the step pointer up to work a done step again <!-- id:sc-ul24su -->

*Given* the steps of ++Write the scenarios++ (a) show under its card: ++Read the epic++ done, ++Write them++ being worked <!-- id:st-jxtxk6 -->
*And* the step pointer stands at ++Write them++ <!-- id:st-7jsh4f -->
*When* the person moves the step pointer up <!-- id:st-9uegcr -->
*Then* ++Read the epic++ is being worked and ++Write them++ is not started <!-- id:st-li621s -->

#### Scenario: Move the step pointer down to finish its step <!-- id:sc-9ahypk -->

*Given* the steps of ++Write the scenarios++ (a) show under its card: ++Read the epic++ done, ++Write them++ being worked, ++Validate them++ pending <!-- id:st-irsee4 -->
*When* the person moves the step pointer down <!-- id:st-h5kgtx -->
*Then* ++Read the epic++ and ++Write them++ are done <!-- id:st-n01jsq -->
*And* ++Validate them++ is being worked <!-- id:st-5cfonh -->
