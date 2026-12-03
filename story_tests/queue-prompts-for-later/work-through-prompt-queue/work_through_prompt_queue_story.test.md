---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Work Through Prompt Queue <!-- id:ep-lawwyj -->

The agent works through the queue in order and marks each prompt done; the person sets the pace with play, pause, send now and the queue's pointer. Evidence: `tools/prompt_queue/prompt_queue_spec.py`, `prompt_queue_heavy_spec.py`, `space/session` specs for handoffs, and the mod's plugin tests (`tools/prompt_queue/hooks/register.test.tsx`), unless a scenario says otherwise.

### Domain terms

- ++prompt queue++ — the prompts one chat has queued, in order, kept by the cdd server in that chat's own folder (`tools/prompt_queue/prompt_queue.py`).
- ++done++ — the agent has finished a prompt's work and marked it with prompt-queue.done; it stays in its place, drawn dim, until the queue is cleared, and play skips it.
- ++play++ — while the queue plays, every prompt carries the queue beside it and every finished turn asks the agent to take the next prompt; paused, the queue waits.
- ++working prompt++ — the queued prompt the agent was last asked to take, or last gave steps to.
- ++pointer++ — the mark at the left of the next card to do, the first card neither done nor marked [decision required].
- ++decision required++ — a prompt put back on the queue to wait for the person's answer; its text starts "[decision required]" and play passes over it.

> In steps: ++example++ names an example in a table below.

## Examples

### queued prompts

| queued prompt | id |
| --- | --- |
| ++Write the scenarios++ | a |
| ++Run the unit tier++ | b |
| ++Generate the story map drawing++ | c, the queued slash command /actions-generate stories-story-map format=drawio |
| ++[decision required] Which failure route? A or B++ | a, put back to wait for an answer |
| ++Read the handoff++ | the first step of a handoff's Approach for Next Agent |

### messages the person sends

| message | why |
| --- | --- |
| ++Fix the Files app++ | a prompt sent straight to the chat |
| ++Which way?++ | the question the agent's wrap-up ends its turn with |
| ++Take the first way++ | the person's answer |

### what play sends

| request | text |
| --- | --- |
| ++ask for the next prompt++ | Take the next prompt on the queue. |
| ++decision timed out++ | No answer came within a minute. Put prompt [a] back on the queue as unfinished: give it with prompt-queue.edit a text that starts with "[decision required]", then the question and your recommendation. Then take the next prompt on the queue. |

## Story: Queue Prompts Through The Cdd Server <!-- id:st-7y0nb0 -->

#### Scenario: Queue a list of work on the agent's own chat <!-- id:sc-ro28if -->

*Given* the agent's chat has an empty prompt queue <!-- id:st-b6huyu -->
*When* the agent queues ++Write the scenarios++, then ++Run the unit tier++, naming no chat <!-- id:st-bbsuep -->
*Then* its chat's prompt queue holds ++Write the scenarios++, then ++Run the unit tier++ <!-- id:st-9zhsxx -->

#### Scenario: Mark a prompt done once its work is done <!-- id:sc-vf4v5i -->

*Given* the agent's chat queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-4t6fil -->
*When* the agent marks a done <!-- id:st-blsol3 -->
*Then* its chat's prompt queue still holds ++Write the scenarios++, marked done, then ++Run the unit tier++ <!-- id:st-td34on -->
*And* clearing the queue takes off ++Write the scenarios++ and leaves ++Run the unit tier++ <!-- id:st-g4qmxf -->

#### Scenario: Keep each chat's queue apart <!-- id:sc-u9tvq2 -->

*Given* the agent's chat queue holds ++Run the unit tier++ <!-- id:st-1qdskv -->
*When* another chat in the same project reads its prompt queue <!-- id:st-iqb469 -->
*Then* that queue is empty <!-- id:st-d4fo8t -->

## Story: Queue Handoff Steps On Session Start <!-- id:st-co1j1b -->

#### Scenario: Queue the handoff's steps when a chat switches to its session <!-- id:sc-bllco1 -->

*Given* session alpha's latest handoff lists ++Read the handoff++, then ++Run the unit tier++ under Approach for Next Agent <!-- id:st-qh9fyj -->
*When* a chat switches to alpha <!-- id:st-z7w9vd -->
*Then* the chat's prompt queue holds ++Read the handoff++, then ++Run the unit tier++ <!-- id:st-fyvyyu -->
*And* the switch tells the agent to work through them, marking each one done <!-- id:st-m5rj2g -->

#### Scenario: Queue a handoff once <!-- id:sc-gxbq44 -->

*Given* a chat switched to alpha and its prompt queue holds ++Read the handoff++, then ++Run the unit tier++ <!-- id:st-dukm57 -->
*When* the chat switches to alpha again <!-- id:st-oudtd3 -->
*Then* its prompt queue still holds two prompts <!-- id:st-yywgji -->

## Story: Show Prompt Queue To Agent <!-- id:st-jzwqkb -->

#### Scenario: Carry the queue beside each prompt while it plays <!-- id:sc-ztqe9a -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-0uk7u3 -->
*When* the person sends ++Fix the Files app++ <!-- id:st-frmvf6 -->
*Then* the agent reads the queue beside the prompt, in order, with each prompt's id <!-- id:st-wcm22g -->
*And* it is told to finish its work, then take the first prompt, and mark each one done <!-- id:st-xwooki -->

#### Scenario: Carry no queue while paused <!-- id:sc-2y3lf1 -->

*Given* the prompt queue is paused and holds ++Write the scenarios++ (a) <!-- id:st-r0ge6p -->
*When* the person sends ++Fix the Files app++ <!-- id:st-n032j8 -->
*Then* the agent reads no queue beside the prompt <!-- id:st-tdjl8k -->

#### Scenario: Leave out the prompts already done <!-- id:sc-fp4lga -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) <!-- id:st-ws1esu -->
*When* the person sends ++Fix the Files app++ <!-- id:st-47oy2v -->
*Then* the queue beside the prompt lists ++Run the unit tier++ <!-- id:st-xsjq2d -->
*And* it does not list ++Write the scenarios++ <!-- id:st-k73xou -->

#### Scenario: Tell the agent to keep one card for each goal <!-- id:sc-i77cz7 -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-d34eki -->
*When* the person sends ++Fix the Files app++ <!-- id:st-yccj5n -->
*Then* the queue beside the prompt tells the agent to keep one card for each goal <!-- id:st-oar6h1 -->
*And* to make a message that belongs to a goal already on the queue a task of that goal <!-- id:st-std6vf -->

## Story: Play Prompt Queue <!-- id:st-9b9wya -->

#### Scenario: Ask for the next prompt when play is pressed <!-- id:sc-c19sbr -->

*Given* the prompt queue is paused and holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-yqm7h1 -->
*But* no turn is running <!-- id:st-o05u3i -->
*When* the person plays the queue <!-- id:st-w9n411 -->
*Then* the chat is sent ++ask for the next prompt++ <!-- id:st-5dw0g2 -->
*And* the queue still holds ++Write the scenarios++, then ++Run the unit tier++ <!-- id:st-l7txiq -->

#### Scenario: Ask for the next prompt when a turn ends <!-- id:sc-bg6qa1 -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a) <!-- id:st-a8uvpx -->
*When* a turn ends <!-- id:st-jpdmjc -->
*Then* the chat is sent ++ask for the next prompt++ <!-- id:st-eofdwm -->
*And* ++Write the scenarios++ stays on the queue until the agent marks it done <!-- id:st-4whipj -->

#### Scenario: Pass over done prompts <!-- id:sc-sf86gt -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) <!-- id:st-v9qmcb -->
*And* the agent was last asked to take ++Write the scenarios++ <!-- id:st-5oelyy -->
*When* a turn ends <!-- id:st-np5mu6 -->
*Then* the chat is sent ++ask for the next prompt++, for ++Run the unit tier++ <!-- id:st-3hawjk -->

#### Scenario: Run a queued slash command as the command <!-- id:sc-njfbfm -->

*Given* the open prompt queue holds only ++Generate the story map drawing++ (c) <!-- id:st-qiw83a -->
*When* the person plays the queue <!-- id:st-svn7si -->
*Then* the chat runs the command actions-generate with stories-story-map format=drawio, not a prompt <!-- id:st-wqwxwh -->
*And* ++Generate the story map drawing++ is marked done <!-- id:st-upiq8q -->

#### Scenario: Pause when the agent left the prompt it was asked to take <!-- id:sc-nwy3fn -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-ioququ -->
*And* the agent was asked to take ++Write the scenarios++ <!-- id:st-z2zign -->
*But* the agent did not mark ++Write the scenarios++ done <!-- id:st-3r2j86 -->
*When* the turn ends <!-- id:st-kocenk -->
*Then* the queue pauses and says the agent left ++Write the scenarios++ on the queue <!-- id:st-zea68q -->

## Story: Pause Prompt Queue <!-- id:st-osm1p1 -->

#### Scenario: Stop asking for the next prompt once paused <!-- id:sc-wz2z0e -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-ibwfx2 -->
*When* the person pauses the queue <!-- id:st-xf4qz5 -->
*Then* the play button offers to play again <!-- id:st-c55741 -->
*When* a turn ends <!-- id:st-uv62hq -->
*Then* the chat is sent nothing <!-- id:st-8m771x -->
*And* the queue still holds ++Write the scenarios++, then ++Run the unit tier++ <!-- id:st-shlgsw -->

## Story: Wait For Answer Before Moving On <!-- id:st-0csczo -->

#### Scenario: Wait a minute when a turn ends with a question <!-- id:sc-tfkg0q -->

*Given* the prompt queue plays and holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-o5nhuu -->
*And* the agent was asked to take ++Write the scenarios++ <!-- id:st-y1l2wy -->
*And* the agent's wrap-up asks the person ++Which way?++ <!-- id:st-512ga4 -->
*When* the turn ends <!-- id:st-4yrioa -->
*Then* the chat is sent nothing <!-- id:st-unbwwl -->
*And* play waits one minute for the answer <!-- id:st-q5xco0 -->

#### Scenario: Put the prompt back as needing a decision when no answer comes <!-- id:sc-4pj4tw -->

*Given* play waits for the answer to ++Which way?++ on ++Write the scenarios++ (a) <!-- id:st-5oyk7w -->
*When* the minute passes with no answer <!-- id:st-sdrpqt -->
*Then* the chat is sent ++decision timed out++, naming prompt [a] <!-- id:st-a17bzx -->

#### Scenario: End the wait when the person answers <!-- id:sc-z1rx80 -->

*Given* play waits for the answer to ++Which way?++ on ++Write the scenarios++ (a) <!-- id:st-cuy7xt -->
*When* the person answers ++Take the first way++ within the minute <!-- id:st-9c775o -->
*Then* the chat is sent nothing when the minute passes <!-- id:st-y353h9 -->

#### Scenario: Pass over a prompt that waits for a decision <!-- id:sc-h12yhe -->

*Given* the prompt queue plays and holds ++[decision required] Which failure route? A or B++ (a), then ++Run the unit tier++ (b) <!-- id:st-yqv4fh -->
*When* the person sends ++Fix the Files app++ <!-- id:st-c3tjna -->
*Then* the queue beside the prompt lists only "1. [b] Run the unit tier" <!-- id:st-myho50 -->

## Story: Send Queued Prompt Now <!-- id:st-8hy2ti -->

#### Scenario: Send a card to the chat at once <!-- id:sc-lzs9lc -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-0lkam9 -->
*But* the queue does not play <!-- id:st-oeojf4 -->
*When* the person sends ++Run the unit tier++ now <!-- id:st-tuqv37 -->
*Then* the queue holds ++Run the unit tier++, then ++Write the scenarios++ <!-- id:st-gj50bw -->
*And* the chat is sent "Take prompt [b] on the queue now: Run the unit tier" <!-- id:st-98gv7s -->
*And* ++Run the unit tier++ is the working prompt, so its steps follow the agent's task list, as in Copy Task List Onto Working Prompt <!-- id:st-z8lfd1 -->

## Story: Move Queue Pointer <!-- id:st-gfq7yz -->

#### Scenario: Point at the next card to do <!-- id:sc-dwukje -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) <!-- id:st-tpbi3w -->
*When* the person opens the prompt queue <!-- id:st-bayy1s -->
*Then* the pointer stands at the left of ++Run the unit tier++, and of no other card <!-- id:st-2ddbnf -->
*And* the orange working mark is on ++Run the unit tier++'s card <!-- id:st-636d8x -->

#### Scenario: Move the pointer up to run a done card again <!-- id:sc-vh4gqi -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), done, with its step Write them done, then ++Run the unit tier++ (b) <!-- id:st-95tcyo -->
*When* the person moves the pointer up <!-- id:st-n8vjvt -->
*Then* ++Write the scenarios++ is no longer done and its step Write them is not started <!-- id:st-wphvfn -->
*And* the pointer stands at ++Write the scenarios++, so play runs it again <!-- id:st-frrwly -->

#### Scenario: Move the pointer down to pass a card <!-- id:sc-ynt7ef -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) <!-- id:st-7bvffp -->
*When* the person moves the pointer down <!-- id:st-9enaeh -->
*Then* ++Run the unit tier++ is done, so play moves past it <!-- id:st-nzft75 -->

#### Scenario: Move the pointer up from under the last card <!-- id:sc-a54lh9 -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b), both done <!-- id:st-p1t8uz -->
*And* the pointer stands under ++Run the unit tier++ <!-- id:st-qdd965 -->
*When* the person moves the pointer up <!-- id:st-zhdyus -->
*Then* ++Run the unit tier++ is no longer done <!-- id:st-u4vq4z -->
*And* ++Write the scenarios++ is still done <!-- id:st-ju232u -->

#### Scenario: Keep the working mark on the pointer's card <!-- id:sc-r6f75b -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b), neither done <!-- id:st-ceklqq -->
*And* the agent last touched ++Run the unit tier++ <!-- id:st-tyqknl -->
*When* the person opens the prompt queue <!-- id:st-4452dr -->
*Then* the orange working mark is on ++Write the scenarios++'s card, where the pointer stands <!-- id:st-zc127c -->
*And* ++Run the unit tier++'s card has no working mark <!-- id:st-dkxbd9 -->
