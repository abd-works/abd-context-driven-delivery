---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Share Queue Among Robots <!-- id:ep-rufdh3 -->

In sub-agent mode the queue's work is shared among robots, sub-agents that run side by side, each with its own queue of the queue's cards. The cdd server keeps each card's robot (`tools/prompt_queue/prompt_queue.py`, `prompt-queue.assign`); the mod groups the work, draws the robots' queues and starts the sub-agents (`tools/prompt_queue/hooks/queue/prompt-queue.ts`, `queue-view.tsx`). Evidence: `tools/prompt_queue/prompt_queue_spec.py` and the mod's plugin tests (`tools/prompt_queue/hooks/register.test.tsx`).

### Domain terms

- ++prompt queue++ — the prompts one chat has queued, in order, kept by the cdd server in that chat's own folder.
- ++queued prompt++ — one prompt on the queue, drawn as a card: its id, its text, whether it is done, and its robot.
- ++sub-agent mode++ — the queue's agents button: on, the work is grouped into robots and sending starts one sub-agent for each.
- ++robot++ — a sub-agent the queue's work is given to: a fun name, what it does, and the cards given to it, drawn as a Claude-orange robot on top of its own queue.
- ++grouping++ — the model's answer to which queued prompts can run side by side: tasks, each a short description and its prompts in order.

> In steps: ++example++ names an example in a table below.

## Examples

### queued prompts

| queued prompt | id |
| --- | --- |
| ++Write the scenarios++ | a |
| ++Run the unit tier++ | b |
| ++[for Bolt] Run the heavy tier++ | c, queued for Bolt by name |
| ++[for  bolt ] Run the heavy tier++ | c, queued for Bolt by name, typed in lower case with spaces |

### grouping

| grouping | description | prompts |
| --- | --- | --- |
| ++story map task++ | Write the story map | ++Write the scenarios++ |
| ++tests task++ | Run the tests | ++Run the unit tier++ |

### robots

| robot | does | cards |
| --- | --- | --- |
| ++Sparky++ | Write the story map | ++Write the scenarios++ (a) |
| ++Bolt++ | Run the tests | ++Run the unit tier++ (b) |
| ++Captain Tests++ | the name the person gives a robot from the prompt box | |

## Story: Group Queue Into Robots <!-- id:st-3fkb9h -->

#### Scenario: Give each card its robot <!-- id:sc-ztwmc2 -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b), given to no robot <!-- id:st-xgjfe2 -->
*And* the model groups them into ++story map task++ and ++tests task++ <!-- id:st-fy5zv9 -->
*When* the person switches sub-agent mode on <!-- id:st-7nps4u -->
*Then* ++Write the scenarios++ is given to ++Sparky++ and ++Run the unit tier++ to ++Bolt++ <!-- id:st-lc1qrz -->
*And* the open queue shows ++Sparky++'s queue holding ++Write the scenarios++ beside ++Bolt++'s holding ++Run the unit tier++, each under its own robot drawing and name, sharing the width evenly <!-- id:st-muzqni -->
*And* every robot's queue is open, each with its own pointer <!-- id:st-ck58ei -->

#### Scenario: Group only the work not done <!-- id:sc-cymw19 -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) <!-- id:st-msixho -->
*When* the person switches sub-agent mode on <!-- id:st-0za4n6 -->
*Then* the model is asked to group only ++Run the unit tier++ <!-- id:st-y79qtv -->

#### Scenario: Name new robots apart from the robots already on the queue <!-- id:sc-8dntlo -->

*Given* the open prompt queue holds ++Write the scenarios++ (a), done and given to ++Sparky++, then ++Run the unit tier++ (b), given to no robot <!-- id:st-unw6kp -->
*And* the model groups ++Run the unit tier++ into ++tests task++ <!-- id:st-x2sbj0 -->
*When* the person switches sub-agent mode on <!-- id:st-4rdwa8 -->
*Then* ++Run the unit tier++ is given to ++Bolt++ <!-- id:st-8wbhou -->
*And* ++Write the scenarios++ stays with ++Sparky++ <!-- id:st-ds87vd -->

#### Scenario: Show a card queued for a robot by name in that robot's queue <!-- id:sc-hff70b -->

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a) and ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-ibkllg -->
*And* the queue also holds ++[for Bolt] Run the heavy tier++ (c) <!-- id:st-seldc3 -->
*When* the person opens the prompt queue <!-- id:st-9ya9zr -->
*Then* ++Bolt++'s queue shows ++[for Bolt] Run the heavy tier++ <!-- id:st-e7hepk -->

#### Scenario: Show a card queued for a robot by a name typed in another case in that robot's queue <!-- id:sc-cb1wsj -->

Answered 2026-11-23 (sparky-06): an agent types a robot's name by hand, so case and outer spaces do not make another robot.

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a) and ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-4xerxw -->
*And* the queue also holds ++[for  bolt ] Run the heavy tier++ (c) <!-- id:st-r9ucbl -->
*When* the person opens the prompt queue <!-- id:st-n7i8nf -->
*Then* ++Bolt++'s queue shows ++[for  bolt ] Run the heavy tier++ <!-- id:st-0kr2aw -->

#### Scenario: Show a card given to one robot only in that robot's queue, whatever robot its text names <!-- id:sc-fbrehu -->

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a) and ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-r0ny3l -->
*And* the queue also holds ++[for Bolt] Run the heavy tier++ (c), given to ++Sparky++ <!-- id:st-64zru2 -->
*When* the person opens the prompt queue <!-- id:st-0sd05o -->
*Then* ++Sparky++'s queue shows ++[for Bolt] Run the heavy tier++ <!-- id:st-89xkdn -->
*And* ++Bolt++'s queue does not show ++[for Bolt] Run the heavy tier++ <!-- id:st-lhcbuo -->

#### Scenario: Take every robot off the queue when sub-agent mode is switched off <!-- id:sc-kql1op -->

Built 2026-11-24 (commit 3c5dbc74b): out of sub-agent mode the work is the chat's own again.

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a) and ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-ittocp -->
*And* ++Sparky++'s sub-agent was started for ++Write the scenarios++ <!-- id:st-vhx2h5 -->
*When* the person switches sub-agent mode off <!-- id:st-m1ss8x -->
*Then* ++Write the scenarios++ and ++Run the unit tier++ are given to no robot <!-- id:st-6bz92j -->
*And* the queue forgets ++Sparky++ and ++Bolt++, ++Sparky++'s sub-agent and every robot's open queue <!-- id:st-pc5iyy -->

Evidence: plugin tests "switching sub-agent mode off takes every robot off the queue" and "switching sub-agent mode off forgets the robots and their sub-agents".

## Story: Assign Queued Prompt To Robot <!-- id:st-7aftgj -->

#### Scenario: Keep a card's robot on the queue <!-- id:sc-vt3qz2 -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), then ++Run the unit tier++ (b) <!-- id:st-bvcn0v -->
*When* the cdd server is asked to give ++Write the scenarios++ to ++Bolt++ <!-- id:st-9pu0ia -->
*Then* the queue answers ++Write the scenarios++ with the robot ++Bolt++ and ++Run the unit tier++ with none <!-- id:st-4lbvs4 -->

#### Scenario: Give a card to a robot already on the queue by the spelling the queue holds <!-- id:sc-u35njx -->

*Given* ++Write the scenarios++ (a) is given to ++Bolt++, and ++Run the unit tier++ (b) to no robot <!-- id:st-367xua -->
*When* the cdd server is asked to give ++Run the unit tier++ to "  bOLT  " <!-- id:st-k73rp6 -->
*Then* the queue answers ++Run the unit tier++ with the robot ++Bolt++ <!-- id:st-pq2dho -->
*And* the open queue in sub-agent mode shows one robot ++Bolt++, holding both cards <!-- id:st-r5vw9q -->

Evidence: `prompt_queue_spec.py` "gives a card a robot already on the queue by its first spelling" and the plugin test "a card given to a robot spelled in another case stands in that robot's queue, not in a second robot's".

#### Scenario: Give a card to a robot the queue holds only a theme for by the theme's spelling <!-- id:sc-4u7wsk -->

*Given* the lead gave the robot Gizmo the theme Files menu, and no card is given to Gizmo yet <!-- id:st-5z0g8g -->
*When* the cdd server is asked to give ++Write the scenarios++ (a) to " gizmo" <!-- id:st-xggtm4 -->
*Then* the queue answers ++Write the scenarios++ with the robot Gizmo, the spelling its theme holds <!-- id:st-0aizq6 -->

Evidence: `prompt_queue_spec.py` "gives a card the spelling of a robot the queue holds only a theme for".

#### Scenario: Keep a robot's theme as one line <!-- id:sc-t22bun -->

*Given* ++Write the scenarios++ (a) is given to ++Bolt++ <!-- id:st-nls3pf -->
*When* the lead gives ++Bolt++ a theme written on two lines, "line one" then "line two" <!-- id:st-j9t5v1 -->
*Then* the queue keeps ++Bolt++'s theme as the one line "line one line two" <!-- id:st-cb7z8g -->

#### Scenario: Refuse a theme for a robot with no name <!-- id:sc-bbp3jb -->

*Given* ++Bolt++ has the theme Whiteboard class diagram arrows <!-- id:st-6r257z -->
*When* the lead gives a theme to a robot named only spaces <!-- id:st-wq83nj -->
*Then* the call is refused, saying it names no robot <!-- id:st-sw4n1b -->
*And* the queue keeps only ++Bolt++'s theme <!-- id:st-ix07uc -->

Evidence: `prompt_queue_spec.py` "keeps a theme given on several lines as one line" and "refuses a theme for a robot with no name, keeping every theme".

#### Scenario: Take a card off its robot <!-- id:sc-gu4ix3 -->

*Given* ++Write the scenarios++ (a) is given to ++Bolt++ <!-- id:st-82gopu -->
*When* the cdd server is asked to give ++Write the scenarios++ to no robot <!-- id:st-pmetqe -->
*Then* the queue answers ++Write the scenarios++ with no robot <!-- id:st-1yjxsm -->

#### Scenario: Bring each robot's queue back after a reload <!-- id:sc-rys4ra -->

*Given* sub-agent mode is on and the queue keeps ++Write the scenarios++ (a) given to ++Sparky++ and ++Run the unit tier++ (b) given to ++Bolt++ <!-- id:st-xf7h1s -->
*But* the mod no longer holds the grouping, as after a reload <!-- id:st-ds43hr -->
*When* the person opens the prompt queue <!-- id:st-x10zv6 -->
*Then* ++Sparky++'s queue shows ++Write the scenarios++ <!-- id:st-21h1cg -->
*And* ++Bolt++'s queue shows ++Run the unit tier++ <!-- id:st-d3kee6 -->

## Story: Send Queued Prompts To Sub-Agents <!-- id:st-kvsus0 -->

#### Scenario: Start one sub-agent for each robot <!-- id:sc-jwig0c -->

*Given* sub-agent mode is on and the queue plays, ++Sparky++ holding ++Write the scenarios++ (a) and ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-fmtqj2 -->
*When* a turn ends <!-- id:st-hgksse -->
*Then* two sub-agents start, each described by its robot, ++Sparky++ or ++Bolt++, and what that robot does <!-- id:st-wu7qtm -->
*And* the queue still holds ++Write the scenarios++ and ++Run the unit tier++, so each sub-agent marks its own card done <!-- id:st-fa8nrm -->

#### Scenario: Keep a robot's finished work dim in its queue <!-- id:sc-1om57t -->

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a) and ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-vcfw81 -->
*And* ++Sparky++'s sub-agent marked ++Write the scenarios++ done <!-- id:st-6nf4ae -->
*When* the person opens the prompt queue <!-- id:st-b4okok -->
*Then* ++Sparky++'s queue still shows ++Write the scenarios++, dim <!-- id:st-hmpl45 -->

#### Scenario: Work a robot's card as a card of the single queue <!-- id:sc-3cqdzd -->

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a) <!-- id:st-vpzums -->
*When* the person opens the prompt queue <!-- id:st-w7lvoj -->
*Then* ++Write the scenarios++'s card in ++Sparky++'s queue has send now, edit, move up, move down and remove, shown on hover <!-- id:st-wr5zaf -->

#### Scenario: Start a robot's sub-agent under the name of the card's robot <!-- id:sc-smumuy -->

Built 2026-11-24 (commit b123d6925): the task in the chat and the robot on the queue share one name.

*Given* sub-agent mode is on, ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-2ctibm -->
*And* the hand-out asks that each robot's sub-agent be started with its card's id, its prompt starting "Card [b]: " <!-- id:st-o9ysek -->
*When* this chat starts a sub-agent described as "Robot 20: run the tests" with the prompt "Card [b]: Run the unit tier" <!-- id:st-eovhc7 -->
*Then* the sub-agent starts described as "Bolt: run the tests" <!-- id:st-cvm3ta -->
*And* the queue remembers that sub-agent as ++Bolt++'s <!-- id:st-i3o3o6 -->

Evidence: plugin tests "a sub-agent started for a card goes by the name of the card's robot on the queue, whatever name this chat wrote", "a sub-agent started for a card is remembered as the card's robot", "this chat's Agent call that starts a robot is remembered: the robot's name goes with that sub-agent's id" and "the hand-out asks that each robot's sub-agent be started with its card's id, so the task and the robot share one name".

#### Scenario: Hand a robot its next card through the sub-agent it goes by <!-- id:sc-l3to7q -->

Built 2026-11-24 (commit b123d6925).

*Given* sub-agent mode is on and the queue plays, ++Sparky++ holding ++Write the scenarios++ (a), done, then "Validate them" (c) <!-- id:st-9hfsk0 -->
*And* the queue remembers sub-agent s1 as ++Sparky++'s <!-- id:st-220qzp -->
*When* a turn ends <!-- id:st-10p4h8 -->
*Then* this chat is asked to send "Validate them" to s1 with SendMessage, under the name ++Sparky++ <!-- id:st-9fr9fd -->

Evidence: plugin tests "a robot whose sub-agent is known is handed its next card by that sub-agent's id" and "a robot is handed out under the name it goes by, so this chat can message it by name".

## Story: Rename Robot <!-- id:st-qwjdsg -->

#### Scenario: Name a robot from the prompt box <!-- id:sc-fhv09l -->

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a) and ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-91pxmd -->
*And* the prompt box holds ++Captain Tests++ <!-- id:st-qd74fy -->
*When* the person renames ++Bolt++ <!-- id:st-lnsmzc -->
*Then* ++Run the unit tier++ is given to ++Captain Tests++ <!-- id:st-aemegi -->
*And* ++Write the scenarios++ stays with ++Sparky++ <!-- id:st-jjy45h -->
*And* the prompt box is empty <!-- id:st-l7jpif -->

#### Scenario: Start the sub-agent with its robot's new name <!-- id:sc-apzfu4 -->

*Given* sub-agent mode is on and the queue plays, ++Captain Tests++ holding ++Write the scenarios++ (a) for Write the story map and ++Bolt++ holding ++Run the unit tier++ (b) <!-- id:st-ozqzhi -->
*When* a turn ends <!-- id:st-dqjq25 -->
*Then* the first sub-agent starts described by ++Captain Tests++ and what that robot does <!-- id:st-p2760v -->

## Story: Collapse Robot Queue <!-- id:st-ul09br -->

#### Scenario: Collapse a robot's queue to the robot alone <!-- id:sc-tbkb3k -->

*Given* sub-agent mode is on, ++Sparky++'s queue and ++Bolt++'s queue both open <!-- id:st-rr0c2l -->
*When* the person collapses ++Sparky++'s queue <!-- id:st-14syca -->
*Then* ++Sparky++ shows without ++Write the scenarios++'s card <!-- id:st-drngih -->
*And* ++Bolt++'s queue takes the room <!-- id:st-qeage1 -->

#### Scenario: Show how many of a collapsed robot's items are done <!-- id:sc-vrgckz -->

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b) <!-- id:st-9g64zm -->
*And* ++Sparky++'s queue is collapsed <!-- id:st-ry2809 -->
*When* the person opens the prompt queue <!-- id:st-1o8cok -->
*Then* ++Sparky++ shows 1/2 under it <!-- id:st-hsrneh -->

#### Scenario: Expand a collapsed robot's queue <!-- id:sc-6l96yg -->

*Given* sub-agent mode is on and ++Sparky++'s queue is collapsed <!-- id:st-cvtgb8 -->
*When* the person expands ++Sparky++'s queue <!-- id:st-kz8p9b -->
*Then* ++Sparky++'s queue shows ++Write the scenarios++'s card again <!-- id:st-9uvecj -->

#### Scenario: Show a robot's running sub-agent when the robot is pressed <!-- id:sc-xxkr6c -->

Built 2026-11-24 (commit b123d6925): pressing a robot opens that sub-agent's view, the one the background tasks panel opens.

*Given* sub-agent mode is on, ++Sparky++ holding ++Write the scenarios++ (a), its queue closed <!-- id:st-fq99il -->
*And* the queue remembers sub-agent s1 as ++Sparky++'s <!-- id:st-pqrr8i -->
*When* the person presses ++Sparky++ <!-- id:st-ro8jsm -->
*Then* the chat shows sub-agent s1's view in place of the main conversation <!-- id:st-azbixy -->
*And* ++Sparky++'s queue opens <!-- id:st-g0791c -->

Evidence: plugin tests "pressing a closed robot whose sub-agent is running shows that sub-agent's task in the main view" and "pressing a closed robot opens its queue".

#### Scenario: Go back to the main conversation when the open robot is pressed <!-- id:sc-7wy0vr -->

Built 2026-11-24 (commit b123d6925).

*Given* sub-agent mode is on, ++Sparky++'s queue open and its sub-agent s1's view shown <!-- id:st-fdwb5q -->
*When* the person presses ++Sparky++ <!-- id:st-gbydeq -->
*Then* the chat shows the main conversation again <!-- id:st-j82owg -->
*And* ++Sparky++'s queue closes, leaving the robots alone <!-- id:st-lt5vt5 -->

Evidence: plugin tests "pressing the open robot goes back to the main conversation" and "pressing the open robot closes its queue, leaving the robots alone".

## Story: Send Queued Prompts To Another Chat <!-- id:st-b2ps3f -->

Built 2026-11-26 on `ui-fixes-as-i-use-it` (`prompt-queue.send_to_chat`); scenarios written in the hardening round from Rivet's defect reports. No story of the story map holds it yet: it belongs beside Assign Queued Prompt To Robot, and the map needs the story added.

#### Scenario: Take the sent cards off this queue only once the other chat has them <!-- id:sc-26tbug -->

*Given* the chat's prompt queue holds ++Write the scenarios++ (a), ++Run the unit tier++ (b) and Report the defect, and another chat, Fixes, is connected <!-- id:st-ntg3zq -->
*But* the queue archive cannot be written, or Fixes stops being connected as the cards are sent <!-- id:st-vo1fkj -->
*When* the lead sends ++Write the scenarios++ to Fixes <!-- id:st-fzqsf0 -->
*Then* the send is refused with the failure <!-- id:st-ylo4xx -->
*And* Fixes has no message waiting <!-- id:st-iox2cz -->
*And* this queue still holds all three cards, with no copy of ++Write the scenarios++ in the queue archive <!-- id:st-pelbgh -->

Evidence: `prompt_queue_spec.py` "whose queue archive cannot be written" and "that the other chat stops being connected as the cards are sent".

#### Scenario: Send a card whose text holds several lines as one card <!-- id:sc-2yo4ze -->

*Given* the chat's prompt queue holds a card whose text is a pasted list of several lines, one of them reading "done: yes", with the step s1, being worked, whose text also holds a second line <!-- id:st-odso21 -->
*When* the lead sends the card to Fixes <!-- id:st-sdl11u -->
*Then* the message holds the card once: its text's first line after its number, and each later line marked > as going on from the line above <!-- id:st-m6n1zx -->
*And* the card reads done: no, and its step's later line is marked > under the step <!-- id:st-ap0c1j -->
*And* the message tells Fixes that a line starting > goes on from the line above it, never a card of its own <!-- id:st-6ziblo -->

Evidence: `prompt_queue_spec.py` "whose card's text and step hold several lines".

#### Scenario: Send a card with its robot's theme however the queue spells the robot <!-- id:sc-ngcmch -->

*Given* the chat's prompt queue holds ++Run the unit tier++ (b) given to gizmo, and keeps the theme Files menu for Gizmo, as a queue kept before robots were matched with no regard to case may <!-- id:st-56c165 -->
*When* the lead sends ++Run the unit tier++ to Fixes <!-- id:st-cxui6l -->
*Then* the message names the card's robot as gizmo - Files menu <!-- id:st-ppffcy -->

Evidence: `prompt_queue_spec.py` "names the theme of a card's robot that the queue spells otherwise".
