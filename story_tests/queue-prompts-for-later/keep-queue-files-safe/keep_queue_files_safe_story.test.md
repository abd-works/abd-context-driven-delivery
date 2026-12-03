---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Keep Queue Files Safe <!-- id:ep-voet0t -->

Story map: [Keep Queue Files Safe](../../../.context/story-map.md#e-keep-queue-files-safe). The cdd server keeps each chat's prompt queue in one file in that chat's own folder (`tools/prompt_queue/prompt_queue.py`), and every caller, the mod, the agent and both lanes' cdd servers, changes that one file. These stories keep it safe: every caller's change is kept, a file nobody can read is refused and left for a person to repair, and no queue file is written outside the chats folder. They were in Build Prompt Queue until 2026-11-24 (closing choice 13 of the release-1-2-fixes exploratory testing); their scenarios are as they were there. Evidence: the server's specs (`tools/prompt_queue/prompt_queue_spec.py`, `prompt_queue_heavy_spec.py`, `prompt_queue_processes_heavy_spec.py`), unless a scenario says otherwise. No story test file runs them yet.

### Domain terms

- ++prompt queue++ — the prompts one chat has queued, in order, kept by the cdd server in that chat's own folder.
- ++queued prompt++ — one prompt on the queue, drawn as a card: its id, its text, and whether it is done.
- ++queue file++ — the JSON file that holds one chat's prompt queue, in that chat's folder under the chats folder.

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

### callers changing the queue at once

| caller | process | change |
| --- | --- | --- |
| ++stable lane caller++ | the stable lane's cdd server | queues ++Run the heavy tier++ |
| ++dev lane caller++ | the dev lane's cdd server | queues ++Run the e2e tier++ |
| ++finishing caller++ | a third process | marks ++Write the scenarios++ (a) done |
| ++reading caller++ | a fourth process | reads the queue while the others change it |
| ++killed caller++ | a process ended while it held the queue's file for a change | none |

### queue files a person must repair

| queue file | holds |
| --- | --- |
| ++cut-off file++ | the first half of the file that held ++Write the scenarios++ and ++Run the unit tier++ |
| ++empty file++ | nothing |
| ++list file++ | `[1, 2]`, a list in place of a queue |
| ++marked file++ | the queue of ++Write the scenarios++ and ++Run the unit tier++, saved by an editor with a byte-order mark at its start |
| ++no-list file++ | `{"prompts": null}` |
| ++no-id file++ | ++Write the scenarios++ (a), then a card with the text Run the unit tier and no id |
| ++shared-id file++ | two cards with the id a |

### chat ids

| chat id | value |
| --- | --- |
| ++chat-1++ | chat-1, the id of the chat whose folder is C:/chats/chat-1 |
| ++escaping chat id++ | `..\escape-chat`, a path to a folder beside the chats folder |
| ++separated chat id++ | `chats/chat-2`, which holds a folder separator |
| ++drive chat id++ | `C:chat-2`, which names a drive |
| ++empty chat id++ | only spaces, from a call that came from no chat |

## Story: Keep Every Caller's Queue Change <!-- id:st-j6m7st -->

#### Scenario: Keep every caller's change when several change the queue at the same moment <!-- id:sc-c6eyef -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-hok4tl -->
*When* ++stable lane caller++, ++dev lane caller++ and ++finishing caller++ change the queue at the same moment <!-- id:st-z8nbej -->
*Then* every caller is answered without a refusal <!-- id:st-pgbn5x -->
*And* the queue holds ++Write the scenarios++, done, then ++Run the unit tier++, then ++Run the heavy tier++ and ++Run the e2e tier++ in the order their callers took their turn <!-- id:st-66xgyu -->

#### Scenario: Show a reader the whole queue while another caller changes it <!-- id:sc-1juvf5 -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-esgpv9 -->
*When* ++reading caller++ reads the queue while ++stable lane caller++ changes it <!-- id:st-8zz7mu -->
*Then* ++reading caller++ is shown ++Write the scenarios++ and ++Run the unit tier++ at the front of the queue every time it reads <!-- id:st-58dbsc -->

#### Scenario: Take the next change after a caller holding the queue's file is killed <!-- id:sc-2h2ad8 -->

*Given* ++killed caller++ held the queue's file for a change when its process ended <!-- id:st-6ohjlc -->
*When* the agent queues ++Run the heavy tier++ <!-- id:st-eff1fl -->
*Then* the queue holds ++Run the heavy tier++ at its bottom <!-- id:st-3f7hw9 -->

#### Scenario: Say the queue's file is held when a change waits for it in vain <!-- id:sc-nhpdvu -->

*Given* another caller holds the queue's file for a change and does not let go <!-- id:st-qsmptr -->
*When* the agent queues ++Run the heavy tier++ <!-- id:st-xp3r2u -->
*Then* the agent is told the queue's file is held for a change by another caller, with the file's path <!-- id:st-kp6wzx -->
*And* the queue is as it was <!-- id:st-my6uop -->

## Story: Refuse Queue File That Holds No Queue <!-- id:st-gjkrp3 -->

The queue's file is a person's to repair once it is damaged: `JsonFileUnreadable` promises that nothing is written over such a file. Evidence: `tools/prompt_queue/prompt_queue_spec.py`, `harness/installation/json_file_spec.py`.

#### Scenario: Read a queue file saved with a byte-order mark <!-- id:sc-u3xh94 -->

*Given* the chat's queue file is ++marked file++ <!-- id:st-nisbsb -->
*When* the agent queues ++Run the heavy tier++ <!-- id:st-u4jjul -->
*Then* the queue holds ++Write the scenarios++, ++Run the unit tier++, then ++Run the heavy tier++ <!-- id:st-u5pz79 -->

#### Scenario: Refuse to show a queue whose file is damaged <!-- id:sc-re4ofn -->

*Given* the chat's queue file is ++cut-off file++ <!-- id:st-6v54c2 -->
*When* the agent asks for the queue <!-- id:st-ccv3k4 -->
*Then* the agent is told the prompt queue file does not hold a prompt queue, with the file's path <!-- id:st-wm771u -->
*And* the agent is not shown an empty queue <!-- id:st-b5biw2 -->

Also for ++empty file++ and ++list file++.

#### Scenario: Write nothing over a queue file that is damaged <!-- id:sc-p47wf4 -->

*Given* the chat's queue file is ++cut-off file++ <!-- id:st-cm6bpl -->
*When* the agent queues ++Run the heavy tier++ <!-- id:st-fuw20u -->
*Then* the agent is told the prompt queue file does not hold a prompt queue, with the file's path <!-- id:st-0gs2ci -->
*And* the file still holds what it held, for a person to repair <!-- id:st-fcbe6o -->

#### Scenario: Refuse a queue file whose prompts are not a list of cards <!-- id:sc-6l89y2 -->

*Given* the chat's queue file is ++no-list file++ <!-- id:st-scmp0k -->
*When* the agent asks for the queue <!-- id:st-j4xoex -->
*Then* the agent is told the prompt queue file does not hold a prompt queue, with the file's path and what its prompts are <!-- id:st-nxnpqo -->

#### Scenario: Refuse a queue file that holds a card with no id <!-- id:sc-654474 -->

*Given* the chat's queue file is ++no-id file++ <!-- id:st-nql1hy -->
*When* the agent marks a done <!-- id:st-ir9tlv -->
*Then* the agent is told the prompt queue file does not hold a prompt queue, with the file's path and the card that has no id <!-- id:st-tn5tgy -->
*And* ++Write the scenarios++ is not marked done <!-- id:st-hit33q -->

#### Scenario: Refuse a queue file in which two cards share an id <!-- id:sc-j4fna2 -->

*Given* the chat's queue file is ++shared-id file++ <!-- id:st-aghnlj -->
*When* the agent marks a done <!-- id:st-ses149 -->
*Then* the agent is told the prompt queue file does not hold a prompt queue, with the file's path and the id the two cards share <!-- id:st-0im9x6 -->
*And* neither card is marked done <!-- id:st-hgfd6z -->

## Story: Name Queue By Chat Id <!-- id:st-lflkam -->

A chat's queue is kept in that chat's own folder under the chats folder, so the chat a call names is an id, one folder's name. Evidence: `tools/prompt_queue/prompt_queue_spec.py`, `prompt_queue_heavy_spec.py`.

#### Scenario: Keep a chat's queue in that chat's own folder <!-- id:sc-u50zc4 -->

*Given* no queue is kept for ++chat-1++ <!-- id:st-6bxox9 -->
*When* the agent queues ++Write the scenarios++ on the queue of ++chat-1++ <!-- id:st-dhhw27 -->
*Then* the queue's file is kept in the folder of ++chat-1++ under the chats folder <!-- id:st-97vqt2 -->

#### Scenario: Refuse a chat id that is a path <!-- id:sc-unbi8m -->

*Given* the chats folder holds no folder for ++escaping chat id++ <!-- id:st-q6zlk9 -->
*When* the agent queues ++Write the scenarios++ on the queue of ++escaping chat id++ <!-- id:st-wt4txf -->
*Then* the agent is told ++escaping chat id++ is not a chat id <!-- id:st-l6gna5 -->
*And* no queue file is written outside the chats folder <!-- id:st-iso7r3 -->

Also for ++separated chat id++, ++drive chat id++ and ++empty chat id++.
