---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Build Prompt Queue <!-- id:ep-pnf01f -->

The person puts work on the chat's prompt queue and shapes it before it runs. The queue is kept by the cdd server (`tools/prompt_queue/prompt_queue.py`); the prompt-queue mod (`tools/prompt_queue/hooks/queue/prompt-queue.ts`, `queue-view.tsx`) draws what the server answers. Evidence: the mod's plugin tests (`tools/prompt_queue/hooks/register.test.tsx`), the server's specs (`tools/prompt_queue/prompt_queue_spec.py`, `prompt_queue_heavy_spec.py`) and the story test of Attach Images To Queued Prompt, unless a scenario says otherwise.

### Domain terms

- ++prompt queue++ — the prompts one chat has queued, in order, kept by the cdd server in that chat's own folder.
- ++queued prompt++ — one prompt on the queue, drawn as a card: its id, its text, and whether it is done.
- ++draft++ — the text in the chat's prompt box, not yet sent.
- ++goal++ — a queued prompt seen as the goal its tasks, the steps under it, work towards.
- ++queue archive++ — the folder that keeps a JSON copy of every prompt clear, remove or flush took off, and of the whole queue file each time it was flushed: the session's `queue-archive` folder, or beside the chat's queue file when the chat works in no session.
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

## Story: Queue Draft Prompt <!-- id:st-f12rng -->

#### Scenario: Queue the draft as it is at the bottom of the queue <!-- id:sc-9ldddf -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-mp3yx5 -->
*And* the prompt box holds the draft ++Run the heavy tier++ <!-- id:st-5nmsig -->
*When* the person queues the draft as it is <!-- id:st-js1355 -->
*Then* the queue holds ++Write the scenarios++, ++Run the unit tier++, then ++Run the heavy tier++ <!-- id:st-yyjw87 -->
*And* the prompt box is empty <!-- id:st-ng9jv4 -->

#### Scenario: Keep the queued draft out of the chat <!-- id:sc-lrejti -->

*Given* the person just queued the draft ++Run the heavy tier++ as it is <!-- id:st-w8xkp6 -->
*When* the chat receives the submission of ++Run the heavy tier++ that follows the key <!-- id:st-olf809 -->
*Then* the submission is dropped as "Queued for later" <!-- id:st-b8vv47 -->
*And* the agent is not sent ++Run the heavy tier++ <!-- id:st-qwsfel -->

#### Scenario: Recognise the queued draft whatever line endings it arrives with <!-- id:sc-1dwaqn -->

*Given* the person just queued the pasted draft ++outstanding items++ with Windows line endings and trailing spaces <!-- id:st-i1v8cm -->
*When* the chat receives its submission with plain line endings and a blank last line <!-- id:st-q1fbwv -->
*Then* the submission is dropped as "Queued for later" <!-- id:st-44iku8 -->

#### Scenario: Queue nothing for an empty draft <!-- id:sc-zgxxxy -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) <!-- id:st-f3u8cz -->
*And* the prompt box holds only spaces <!-- id:st-tyzhlq -->
*When* the person queues the draft as it is <!-- id:st-chywfm -->
*Then* the queue still holds only ++Write the scenarios++ <!-- id:st-ozaj81 -->

## Story: Place Draft Into Plan <!-- id:st-ac2if6 -->

#### Scenario: File the draft as a task of the goal it is about <!-- id:sc-6hjo7y -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-yp2oht -->
*And* the prompt box holds the draft ++also run the heavy tier++ <!-- id:st-51i0fu -->
*And* the model places it as ++Run the heavy tier too++ <!-- id:st-r5aqf6 -->
*When* the person places the draft into the plan <!-- id:st-g2nza4 -->
*Then* the model is asked where ++also run the heavy tier++ belongs, shown each goal with its id, such as [b] Run the unit tier <!-- id:st-a5xf7s -->
*And* ++Run the unit tier++ has the step "[interruption] Run the heavy tier too", not started <!-- id:st-ega9qf -->
*And* the queue still holds two cards <!-- id:st-9vm4p3 -->
*And* the prompt box is empty <!-- id:st-jeu87y -->

#### Scenario: Queue new work as a card of its own, given to no robot <!-- id:sc-wtgmri -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-2en4zr -->
*And* the prompt box holds the draft ++also run the heavy tier++ <!-- id:st-d2409v -->
*And* the model places it as ++Run the heavy tier card++, naming the robot Bolt <!-- id:st-p7sx6z -->
*When* the person places the draft into the plan <!-- id:st-xn4j9c -->
*Then* the queue ends with Run the heavy tier, given to no robot <!-- id:st-x9ok0r -->
*And* the model was not asked about robots, which Group Queue Into Robots decides <!-- id:st-cn56gl -->

#### Scenario: Keep the draft when the model cannot place it <!-- id:sc-ur80eu -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-hgbtnd -->
*And* the model cannot answer: "the model is busy" <!-- id:st-x5rmuz -->
*When* the person places the draft ++also run the heavy tier++ into the plan <!-- id:st-kw414g -->
*Then* the queue still holds only ++Write the scenarios++ and ++Run the unit tier++ <!-- id:st-j69vbk -->
*And* the prompt box still holds ++also run the heavy tier++ <!-- id:st-fm37sr -->
*And* the failure line shows "The draft was not placed on the queue: the model is busy" <!-- id:st-r5elbv -->

#### Scenario: Queue each item of a pasted list in order without asking the model <!-- id:sc-7tyf8v -->

*Given* the chat's prompt queue is empty <!-- id:st-5zzfqd -->
*And* the prompt box holds /queue followed by the pasted list ++outstanding items++ <!-- id:st-mb3vv6 -->
*When* the person runs /queue with that list <!-- id:st-xf0a0k -->
*Then* the queue holds the three numbered items of ++outstanding items++, in order, without their numbers <!-- id:st-h7k2ij -->
*And* the heading Session roots setup is not queued <!-- id:st-cqbf5f -->
*And* /queue answers "Queued 3 prompt(s)." <!-- id:st-qczcqk -->
*And* the model is not asked <!-- id:st-mmszeb -->

## Story: Plan Queue From Conversation <!-- id:st-f24h4k -->

#### Scenario: Queue the prompts the model plans from this conversation <!-- id:sc-ofxgmu -->

Intended: built (`planFromConversation`) but no test or run shows it; the evidence missing is a plugin test or a walk where the model answers a list.

*Given* the chat's prompt queue is empty <!-- id:st-i8afl9 -->
*And* the model, reading this conversation, lists ++Write the scenarios++, then ++Run the unit tier++ <!-- id:st-9ll9xk -->
*When* the person runs /queue with nothing after it <!-- id:st-buxub3 -->
*Then* the queue holds ++Write the scenarios++, then ++Run the unit tier++ <!-- id:st-axxqvb -->
*And* the queue opens <!-- id:st-w77bsy -->
*And* /queue answers "Queued 2 prompt(s) from this conversation." <!-- id:st-pktbl7 -->

#### Scenario: Say why nothing was queued <!-- id:sc-7d53sy -->

*Given* the chat's prompt queue is empty <!-- id:st-v1q5eb -->
*And* the model, reading this conversation, answers ++Nothing is left to do++ <!-- id:st-tribbw -->
*When* the person runs /queue with nothing after it <!-- id:st-yoqjha -->
*Then* /queue answers "Queued 0 prompt(s): the model proposed none. It answered: Nothing is left to do." <!-- id:st-8tss6c -->
*And* the queue is still empty <!-- id:st-zurf14 -->

## Story: Attach Images To Queued Prompt <!-- id:st-hz1zv1 -->

#### Scenario: Keep a queued draft's image beside its prompt <!-- id:sc-adopqq -->

*Given* the chat's prompt queue holds ++Write the scenarios++, queued with ++screenshot.png++ pasted in its draft <!-- id:st-jxmcsq -->
*When* the queue attaches ++screenshot.png++ to ++Write the scenarios++ <!-- id:st-dho3al -->
*Then* ++Write the scenarios++ lists one attached file <!-- id:st-jtldp2 -->
*And* that file holds ++screenshot.png++'s bytes, named for the prompt <!-- id:st-s6dijv -->

#### Scenario: Refuse an image for a prompt the queue does not hold <!-- id:sc-t1swiz -->

*Given* the chat's prompt queue holds ++Write the scenarios++ <!-- id:st-dsirhq -->
*When* the queue attaches ++screenshot.png++ to ++missing prompt++ <!-- id:st-5mjwef -->
*Then* it is told no prompt z is on the queue <!-- id:st-s1e87v -->

#### Scenario: Delete a prompt's files when it leaves the queue <!-- id:sc-ow8bgw -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), with ++screenshot.png++ attached <!-- id:st-94p6yg -->
*When* the person removes ++Write the scenarios++ <!-- id:st-ug0z5t -->
*Then* the file ++screenshot.png++ was saved as is deleted <!-- id:st-0unipe -->
*And* the queue archive's copy of ++Write the scenarios++ names that file as deleted, no longer as attached <!-- id:st-kvni0w -->

Also when the person clears the queue with ++Write the scenarios++ done. A file the card names outside the chat's attachments folder is not the queue's, so it stays.

#### Scenario: List each prompt's files for the agent to open <!-- id:sc-e1ssg9 -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a) with ++a-1.png++ attached, then ++Run the unit tier++ (b) with none <!-- id:st-7ikye6 -->
*When* the person sends Fix the Files app <!-- id:st-yoh8yu -->
*Then* the queue beside the prompt lists "1. [a] Write the scenarios (attached, open each: C:/chats/chat-1/attachments/a-1.png)" <!-- id:st-zkefq9 -->
*And* ++Run the unit tier++ is listed with no files <!-- id:st-6hlk0o -->

#### Scenario: Show how many files a card holds <!-- id:sc-b1elym -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a) with ++a-1.png++ attached, then ++Run the unit tier++ (b) with none <!-- id:st-5i6586 -->
*When* the person opens the prompt queue <!-- id:st-b3vn0r -->
*Then* the card of ++Write the scenarios++ shows 📎1 <!-- id:st-m3wgkf -->
*And* the card of ++Run the unit tier++ shows no 📎 <!-- id:st-lwi05o -->

## Story: Open Prompt Queue <!-- id:st-fhparf -->

#### Scenario: Open the queue as a stack of cards <!-- id:sc-x09e8g -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-nrkkpj -->
*And* the queue is closed, its stack showing 2 <!-- id:st-15m5nd -->
*When* the person opens the prompt queue <!-- id:st-zyiioc -->
*Then* a card shows for ++Write the scenarios++, then for ++Run the unit tier++ <!-- id:st-e4mu1w -->
*And* the open queue and each card fill the chat box's width <!-- id:st-f73mw3 -->
*And* each card's buttons sit on a solid dark bar over its right end <!-- id:st-3qv81t -->

#### Scenario: Close the open queue <!-- id:sc-9at5vd -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-zird07 -->
*When* the person closes the prompt queue <!-- id:st-f1ilpw -->
*Then* only the stack shows, with its count, 2 <!-- id:st-nd7ssq -->

#### Scenario: Draw a done prompt dim in its place <!-- id:sc-95kcpt -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) <!-- id:st-z1lxkc -->
*When* the person opens the prompt queue <!-- id:st-0jju3m -->
*Then* the card of ++Write the scenarios++ shows first, dim <!-- id:st-cctd0h -->
*And* the card of ++Run the unit tier++ is not dim <!-- id:st-5y9p44 -->
*And* the stack counts 1 prompt still to do <!-- id:st-3mbqjq -->

#### Scenario: Show a queue change that failed on the failure line <!-- id:sc-vclq09 -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-ttxihh -->
*But* no cdd server answers the chat <!-- id:st-ashi5j -->
*When* the person clears the queue <!-- id:st-q2icb0 -->
*Then* the failure line shows failure 1, "The queue did not change: prompt-queue: $.mcp.call: no MCP server plugin:cdd:cdd", from calling prompt-queue.clear on the cdd server, tried as cdd then plugin:cdd:cdd <!-- id:st-4jxb3f -->
*And* the queue box shows no failure line or Fix button of its own <!-- id:st-yhxu7z -->
*When* the person clears the queue again <!-- id:st-9muc4p -->
*Then* the failure line shows failure 2, so it shows again after Fix or ✕ handled failure 1 <!-- id:st-bcex9a -->

## Story: Edit Queued Prompt <!-- id:st-7fzxrx -->

#### Scenario: Put a card's prompt in the prompt box to change <!-- id:sc-2bc7u5 -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-zmlc43 -->
*When* the person edits ++Run the unit tier++ <!-- id:st-1wcr6s -->
*Then* the prompt box holds Run the unit tier <!-- id:st-x7i02w -->
*And* the card of ++Run the unit tier++ keeps its place, shaded and marked editing <!-- id:st-izxwlw -->

#### Scenario: Put the changed text back in its place <!-- id:sc-ezaufp -->

*Given* the person is editing ++Write the scenarios++ (a) <!-- id:st-0fapjj -->
*And* the prompt box holds ++Write the scenarios again++ <!-- id:st-ffdph3 -->
*When* the person adds the draft to the queue <!-- id:st-p7em3y -->
*Then* the queue holds ++Write the scenarios again++ as a, then ++Run the unit tier++ (b) <!-- id:st-ofuhmy -->

#### Scenario: Leave the prompt being edited out of the queue the agent sees <!-- id:sc-cyqk3a -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-qtj2b4 -->
*And* the person is editing ++Write the scenarios++ <!-- id:st-7aaq2a -->
*When* the person sends Fix the Files app <!-- id:st-hb7g7b -->
*Then* the queue beside the prompt lists only "1. [b] Run the unit tier" <!-- id:st-xptu10 -->

#### Scenario: Keep a card's text when the changed text is only spaces <!-- id:sc-0zvp2p -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-r4my8h -->
*When* the text of b is changed to only spaces <!-- id:st-w59mpa -->
*Then* the queue still holds ++Write the scenarios++, then ++Run the unit tier++ <!-- id:st-wfewom -->

## Story: Reorder Queued Prompts <!-- id:st-k9q7im -->

#### Scenario: Move a prompt up one place <!-- id:sc-ez49g2 -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-mygwlf -->
*When* the person moves ++Run the unit tier++ up <!-- id:st-jchudt -->
*Then* the queue holds ++Run the unit tier++, then ++Write the scenarios++ <!-- id:st-mffflq -->

#### Scenario: Move a prompt down one place <!-- id:sc-2h2qyc -->

Intended: built (`movePrompt`, `prompt-queue.move`); the evidence missing is a test of the mod's ↓ on a card.

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-cingzg -->
*When* the person moves ++Write the scenarios++ down <!-- id:st-aibsmb -->
*Then* the queue holds ++Run the unit tier++, then ++Write the scenarios++ <!-- id:st-nes4ue -->

## Story: Remove Queued Prompts <!-- id:st-2lvzfo -->

#### Scenario: Remove one prompt, keeping a copy in the queue archive <!-- id:sc-fp64gc -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-8a6gjd -->
*When* the person removes ++Run the unit tier++ <!-- id:st-wkgkzs -->
*Then* the queue holds only ++Write the scenarios++ <!-- id:st-9xifvn -->
*And* the queue archive holds one copy, holding ++Run the unit tier++ <!-- id:st-wpbrfu -->

#### Scenario: Clear the done prompts first, leaving the work still to do <!-- id:sc-83jk53 -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) <!-- id:st-36e0qf -->
*When* the person clears the queue <!-- id:st-1kol3f -->
*Then* the queue holds only ++Run the unit tier++ <!-- id:st-ufdt4i -->
*And* the queue archive holds one copy, holding ++Write the scenarios++ <!-- id:st-3ov67j -->

#### Scenario: Clear nothing when no prompt is done <!-- id:sc-fa2zuh -->

Answered 2026-11-23 (sparky-10): clear only ever takes off done prompts, so pressing it a second time never throws away work a robot may be doing.

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b), neither done <!-- id:st-j59vpa -->
*When* the person clears the queue <!-- id:st-lrhnfw -->
*Then* the queue still holds ++Write the scenarios++, then ++Run the unit tier++ <!-- id:st-udh4kf -->
*And* the queue archive holds no copy <!-- id:st-4ohki2 -->

#### Scenario: Keep the archive in the session's work folder <!-- id:sc-rxp2yh -->

*Given* the chat works in the session simple-queue, whose work folder is .sessions/simple-queue in the ticket's worktree <!-- id:st-8jjczm -->
*And* its prompt queue holds ++Write the scenarios++ <!-- id:st-2h89mf -->
*When* the person clears the queue once ++Write the scenarios++ is done <!-- id:st-cxazzc -->
*Then* .sessions/simple-queue/queue-archive in the ticket's worktree holds one copy <!-- id:st-qav992 -->

## Story: Flush Prompt Queue <!-- id:st-5a25mt -->

Requested 2026-11-23 (the person): a flush button that keeps a timestamped copy of the queue file, then takes the finished cards off. Evidence: `tools/prompt_queue/prompt_queue_spec.py`, `prompt_queue_heavy_spec.py`, the plugin tests "flush keeps a copy of the queue as it stood, then takes the finished cards off" and "flush with nothing finished keeps the copy and every card", and `flush-prompt-queue/flush_prompt_queue_story.test.py`.

#### Scenario: Flush keeps a copy of the whole queue file, then takes the done prompts off <!-- id:sc-38e0ck -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) <!-- id:st-rte3f7 -->
*When* the person flushes the queue <!-- id:st-ftb0dk -->
*Then* the queue archive holds a copy of the whole queue file as it stood, named prompt-queue and the time it was flushed <!-- id:st-kb40ej -->
*And* the queue holds only ++Run the unit tier++ <!-- id:st-42uqas -->

#### Scenario: Flush with no prompt done keeps the copy and takes nothing off <!-- id:sc-2vjgkb -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b), neither done <!-- id:st-828gdq -->
*When* the person flushes the queue <!-- id:st-05d9jl -->
*Then* the queue archive holds one copy of the whole queue file <!-- id:st-oziikj -->
*And* the queue still holds ++Write the scenarios++, then ++Run the unit tier++ <!-- id:st-foubgy -->
