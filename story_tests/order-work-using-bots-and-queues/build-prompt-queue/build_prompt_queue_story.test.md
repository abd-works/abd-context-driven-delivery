---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Build Prompt Queue

The person puts work on the chat's prompt queue and shapes it before it runs. The queue is kept by the cdd server (`tools/prompt_queue/prompt_queue.py`); the prompt-queue mod (`tools/prompt_queue/hooks/queue/prompt-queue.ts`, `queue-view.tsx`) draws what the server answers. Evidence: the mod's plugin tests (`tools/prompt_queue/hooks/register.test.tsx`), the server's specs (`tools/prompt_queue/prompt_queue_spec.py`, `prompt_queue_heavy_spec.py`) and the story test of Attach Images To Queued Prompt, unless a scenario says otherwise.

### Domain terms

- ++prompt queue++ — the prompts one chat has queued, in order, kept by the cdd server in that chat's own folder.
- ++queued prompt++ — one prompt on the queue, drawn as a card: its id, its text, and whether it is done.
- ++draft++ — the text in the chat's prompt box, not yet sent.
- ++goal++ — a queued prompt seen as the goal its tasks, the steps under it, work towards.
- ++queue archive++ — the folder that keeps a JSON copy of every prompt flush, remove or clear took off, and of the whole queue file each time the lead cleared it: the session's `queue-archive` folder, or beside the chat's queue file when the chat works in no session.
- ++attachment++ — an image or document pasted in a queued draft, kept as a file beside its prompt.
- ++failure line++ — CDD's one failure line above the chat bar, with its Fix and ✕, which shows the queue's latest failure.

> In steps: ++example++ names an example in a table below.

## Examples

### queued prompts

| queued prompt | id | done |
| --- | --- | --- |
| ++Write the scenarios++ | a | no |
| ++Run the unit tier++ | b | no |

### drafts

| draft | how the person queues it |
| --- | --- |
| ++Run the heavy tier++ | as it is, with Alt+Enter |
| ++also run the heavy tier++ | placed into the plan, with + or /queue |
| ++Write the scenarios again++ | as the changed text of a prompt being edited |

### where the model places a draft

| placed draft | place |
| --- | --- |
| ++Run the heavy tier too++ | a task of ++Run the unit tier++ (b) |
| ++Run the heavy tier card++ | a card of its own, Run the heavy tier |

### pasted list

| pasted list | lines |
| --- | --- |
| ++outstanding items++ | 2. Right-click Go to file on a fold-out. / 3. Files e2e not re-run since the connector fold-outs. / Session roots setup / 7. No story tests for the three Choose Session And Practice Roots scenarios. |

### attachments

| attachment | file |
| --- | --- |
| ++screenshot.png++ | a one-pixel PNG pasted in the draft of ++Write the scenarios++ |
| ++a-1.png++ | C:/chats/chat-1/attachments/a-1.png, kept beside ++Write the scenarios++ |

### what the model answers

| model answer | lists |
| --- | --- |
| ++Nothing is left to do++ | no prompt |

### missing prompt

| prompt | id |
| --- | --- |
| ++missing prompt++ | z, an id the queue does not hold |

## Story: Queue Draft Prompt

#### Scenario: Queue the draft as it is at the bottom of the queue

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*And* the prompt box holds the draft ++Run the heavy tier++
*When* the person queues the draft as it is
*Then* the queue holds ++Write the scenarios++, ++Run the unit tier++, then ++Run the heavy tier++
*And* the prompt box is empty

#### Scenario: Keep the queued draft out of the chat

*Given* the person just queued the draft ++Run the heavy tier++ as it is
*When* the chat receives the submission of ++Run the heavy tier++ that follows the key
*Then* the submission is dropped as "Queued for later"
*And* the agent is not sent ++Run the heavy tier++

#### Scenario: Recognise the queued draft whatever line endings it arrives with

*Given* the person just queued the pasted draft ++outstanding items++ with Windows line endings and trailing spaces
*When* the chat receives its submission with plain line endings and a blank last line
*Then* the submission is dropped as "Queued for later"

#### Scenario: Queue nothing for an empty draft

*Given* the chat's prompt queue holds ++Write the scenarios++ (a)
*And* the prompt box holds only spaces
*When* the person queues the draft as it is
*Then* the queue still holds only ++Write the scenarios++

## Story: Place Draft Into Plan

#### Scenario: File the draft as a task of the goal it is about

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*And* the prompt box holds the draft ++also run the heavy tier++
*And* the model places it as ++Run the heavy tier too++
*When* the person places the draft into the plan
*Then* the model is asked where ++also run the heavy tier++ belongs, shown each goal with its id, such as [b] Run the unit tier
*And* ++Run the unit tier++ has the step "[interruption] Run the heavy tier too", not started
*And* the queue still holds two cards
*And* the prompt box is empty

#### Scenario: Queue new work as a card of its own, given to no robot

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*And* the prompt box holds the draft ++also run the heavy tier++
*And* the model places it as ++Run the heavy tier card++, naming the robot Bolt
*When* the person places the draft into the plan
*Then* the queue ends with Run the heavy tier, given to no robot
*And* the model was not asked about robots, which Group Queue Into Robots decides

#### Scenario: Keep the draft when the model cannot place it

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*And* the model cannot answer: "the model is busy"
*When* the person places the draft ++also run the heavy tier++ into the plan
*Then* the queue still holds only ++Write the scenarios++ and ++Run the unit tier++
*And* the prompt box still holds ++also run the heavy tier++
*And* the failure line shows "The draft was not placed on the queue: the model is busy"

#### Scenario: Queue each item of a pasted list in order without asking the model

*Given* the chat's prompt queue is empty
*And* the prompt box holds /queue followed by the pasted list ++outstanding items++
*When* the person runs /queue with that list
*Then* the queue holds the three numbered items of ++outstanding items++, in order, without their numbers
*And* the heading Session roots setup is not queued
*And* /queue answers "Queued 3 prompt(s)."
*And* the model is not asked

## Story: Plan Queue From Conversation

#### Scenario: Queue the prompts the model plans from this conversation

Intended: built (`planFromConversation`) but no test or run shows it; the evidence missing is a plugin test or a walk where the model answers a list.

*Given* the chat's prompt queue is empty
*And* the model, reading this conversation, lists ++Write the scenarios++, then ++Run the unit tier++
*When* the person runs /queue with nothing after it
*Then* the queue holds ++Write the scenarios++, then ++Run the unit tier++
*And* the queue opens
*And* /queue answers "Queued 2 prompt(s) from this conversation."

#### Scenario: Say why nothing was queued

*Given* the chat's prompt queue is empty
*And* the model, reading this conversation, answers ++Nothing is left to do++
*When* the person runs /queue with nothing after it
*Then* /queue answers "Queued 0 prompt(s): the model proposed none. It answered: Nothing is left to do."
*And* the queue is still empty

## Story: Attach Images To Queued Prompt

#### Scenario: Keep a queued draft's image beside its prompt

*Given* the chat's prompt queue holds ++Write the scenarios++, queued with ++screenshot.png++ pasted in its draft
*When* the queue attaches ++screenshot.png++ to ++Write the scenarios++
*Then* ++Write the scenarios++ lists one attached file
*And* that file holds ++screenshot.png++'s bytes, named for the prompt

#### Scenario: Refuse an image for a prompt the queue does not hold

*Given* the chat's prompt queue holds ++Write the scenarios++
*When* the queue attaches ++screenshot.png++ to ++missing prompt++
*Then* it is told no prompt z is on the queue

#### Scenario: Delete a prompt's files when it leaves the queue

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), with ++screenshot.png++ attached
*When* the person removes ++Write the scenarios++
*Then* the file ++screenshot.png++ was saved as is deleted
*And* the queue archive's copy of ++Write the scenarios++ names that file as deleted, no longer as attached

Also when the person flushes the queue with ++Write the scenarios++ done. A file the card names outside the chat's attachments folder is not the queue's, so it stays.

#### Scenario: List each prompt's files for the agent to open

*Given* the prompt queue plays and holds ++Write the scenarios++ (a) with ++a-1.png++ attached, then ++Run the unit tier++ (b) with none
*When* the person sends Fix the Files app
*Then* the queue beside the prompt lists "1. [a] Write the scenarios (attached, open each: C:/chats/chat-1/attachments/a-1.png)"
*And* ++Run the unit tier++ is listed with no files

#### Scenario: Show how many files a card holds

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) with ++a-1.png++ attached, then ++Run the unit tier++ (b) with none
*When* the person opens the prompt queue
*Then* the card of ++Write the scenarios++ shows 📎1
*And* the card of ++Run the unit tier++ shows no 📎

## Story: Open Prompt Queue

#### Scenario: Open the queue as a stack of cards

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*And* the queue is closed, its stack showing 2
*When* the person opens the prompt queue
*Then* a card shows for ++Write the scenarios++, then for ++Run the unit tier++
*And* the open queue and each card fill the chat box's width
*And* each card's buttons sit on a solid dark bar over its right end

#### Scenario: Close the open queue

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*When* the person closes the prompt queue
*Then* only the stack shows, with its count, 2

#### Scenario: Draw a done prompt dim in its place

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b)
*When* the person opens the prompt queue
*Then* the card of ++Write the scenarios++ shows first, dim
*And* the card of ++Run the unit tier++ is not dim
*And* the stack counts 1 prompt still to do

#### Scenario: Show a queue change that failed on the failure line

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*But* no cdd server answers the chat
*When* the person flushes the queue
*Then* the failure line shows failure 1, "The queue did not change: prompt-queue: $.mcp.call: no MCP server plugin:cdd:cdd", from calling queue.flush on the cdd server, tried as cdd then plugin:cdd:cdd
*And* the queue box shows no failure line or Fix button of its own
*When* the person flushes the queue again
*Then* the failure line shows failure 2, so it shows again after Fix or ✕ handled failure 1

## Story: Edit Queued Prompt

#### Scenario: Put a card's prompt in the prompt box to change

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*When* the person edits ++Run the unit tier++
*Then* the prompt box holds Run the unit tier
*And* the card of ++Run the unit tier++ keeps its place, shaded and marked editing

#### Scenario: Put the changed text back in its place

*Given* the person is editing ++Write the scenarios++ (a)
*And* the prompt box holds ++Write the scenarios again++
*When* the person adds the draft to the queue
*Then* the queue holds ++Write the scenarios again++ as a, then ++Run the unit tier++ (b)

#### Scenario: Leave the prompt being edited out of the queue the agent sees

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*And* the person is editing ++Write the scenarios++
*When* the person sends Fix the Files app
*Then* the queue beside the prompt lists only "1. [b] Run the unit tier"

#### Scenario: Keep a card's text when the changed text is only spaces

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*When* the text of b is changed to only spaces
*Then* the queue still holds ++Write the scenarios++, then ++Run the unit tier++

## Story: Reorder Queued Prompts

#### Scenario: Move a prompt up one place

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*When* the person moves ++Run the unit tier++ up
*Then* the queue holds ++Run the unit tier++, then ++Write the scenarios++

#### Scenario: Move a prompt down one place

Intended: built (`movePrompt`, `item.move`); the evidence missing is a test of the mod's ↓ on a card.

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*When* the person moves ++Write the scenarios++ down
*Then* the queue holds ++Run the unit tier++, then ++Write the scenarios++

## Story: Remove Queued Prompts

#### Scenario: Remove one prompt, keeping a copy in the queue archive

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b)
*When* the person removes ++Run the unit tier++
*Then* the queue holds only ++Write the scenarios++
*And* the queue archive holds one copy, holding ++Run the unit tier++

#### Scenario: Keep the archive in the session's work folder

*Given* the chat works in the session simple-queue, whose work folder is .sessions/simple-queue in the ticket's worktree
*And* its prompt queue holds ++Write the scenarios++
*When* the person flushes the queue once ++Write the scenarios++ is done
*Then* .sessions/simple-queue/queue-archive in the ticket's worktree holds one copy

## Story: Flush Prompt Queue

Requested 2026-11-23 (the person): a flush button that takes the finished cards off. Changed 2026-12-08 (card c39d0e3391a5, a defect): flush takes off only the done cards, for the whole queue and for one robot, and never an open card or a robot's theme; a flush on 2026-12-08 that emptied the whole queue took open cards off with it. Taking every card off, open ones too, is `queue.clear` and `bot.clear`, MCP tools for the lead only, which keep a copy of the whole queue file in the queue archive first; no button on the queue band takes open cards off in one press. Evidence: `tools/prompt_queue/prompt_queue_spec.py`, `prompt_queue_heavy_spec.py`, the plugin tests "flush takes off only the finished cards, keeping every open card" and "flush takes nothing off when no card is done", and `flush-prompt-queue/flush_prompt_queue_story.test.py`.

#### Scenario: Flush takes off only the finished cards, keeping every open card

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b), given to ++Spark++, whose theme ++Runs the tiers++ says it runs the test tiers
*When* the person flushes the queue
*Then* the queue holds only ++Run the unit tier++, still given to ++Spark++, whose theme is still ++Runs the tiers++
*And* the queue archive holds one copy, holding ++Write the scenarios++

#### Scenario: Flush takes nothing off when no card is done

Answered 2026-11-23 (sparky-10): flush only ever takes off done prompts, so pressing it a second time never throws away work a robot may be doing.

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b), neither done
*When* the person flushes the queue
*Then* the queue still holds ++Write the scenarios++, then ++Run the unit tier++
*And* the queue archive holds no copy

#### Scenario: Flush one robot's finished cards, keeping its open cards and every other card

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) and ++Run the heavy tier++, done, both given to ++Spark++
*When* the person flushes ++Spark++ on its line
*Then* the queue holds ++Write the scenarios++, then ++Run the unit tier++
*And* the queue archive holds one copy, holding ++Run the heavy tier++

## Story: Show Queue In Brief

Built 2026-12-09 (card 1385cea1476f): the agent checks the queue in brief with queue.show; the band reads the whole queue with queue.show_whole. Evidence: `tools/prompt_queue/prompt_queue_spec.py` "that the agent checks the queue with queue.show, its first card done", and plugin tests "the queue is drawn from the answer of the agent's own queue.show_whole call at once, without waiting for the next read" and "the agent's own queue.show call, answered in brief, has the band read the whole queue again".

#### Scenario: Answer one line for each open card

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b)
*When* the agent calls queue.show
*Then* it is answered that one card is done and [b] is next
*And* it is answered one line for ++Run the unit tier++, its id and its text
*But* it is answered no line for ++Write the scenarios++

#### Scenario: Answer the steps only of a card being worked

*Given* ++Write the scenarios++ (a) has "Read the epic", done, and "Write the stories", under way
*And* ++Run the unit tier++ (b) has steps, none under way
*When* the agent calls queue.show
*Then* it is answered the steps of ++Write the scenarios++, each with its state
*But* none of the steps of ++Run the unit tier++

#### Scenario: Draw the band from the whole queue

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) with steps
*When* the band draws the queue
*Then* it reads it with queue.show_whole, every card with its steps
