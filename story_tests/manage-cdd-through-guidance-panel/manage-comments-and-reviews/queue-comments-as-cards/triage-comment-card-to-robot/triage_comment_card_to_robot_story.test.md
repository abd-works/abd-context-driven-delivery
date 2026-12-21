---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Triage Comment Card To Robot

### Domain terms

- ++comment card++ — a card the prompt queue made from a sent comment, holding the comment's words and its node's details (Queue Sent Comment As Card).
- ++robot++ — a sub-agent the lead chat starts on its own cards, with a name and a theme (`tools/prompt_queue/prompt_queue.py` *Bot*).
- ++theme++ — what a robot works on, such as a practice's files, set with `bot.set_theme`.
- ++lead++ — the chat that hands the queue's cards to robots in sub-agent mode, and works the cards it keeps itself.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "if bots enabled then leader triages it to the correct bot"; "you triage to a new bot or the lead" |
| Assign Queued Prompt To Robot | Observed: the cdd server keeps the robot each card is given (`item.assign`) |
| Create Bot With Its Items | Observed: `bot.new` makes a robot with its theme and its cards in one call |

In every scenario lens-chat's prompt queue is on and holds the ++comment card++ *Name whose cart it is*, about the story *Add Book To Cart* (Stories, story map), given to no robot.

#### Scenario: Give a comment card to the robot whose theme covers its node

*Given* lens-chat is in sub-agent mode  
  *And* it has the ++robot++ Scribe, whose ++theme++ is *the story map and the scenarios*, and the robot Pixel, whose theme is *the UX map and its screens*  
*When* the ++lead++ triages the comment card  
*Then* the card is Scribe's  
  *But* Pixel is given nothing

#### Scenario: Give a comment card to a new robot when no robot's theme covers its node

*Given* lens-chat is in sub-agent mode  
  *But* its only ++robot++ is Pixel, whose ++theme++ is *the UX map and its screens*  
*When* the ++lead++ triages the comment card to a new robot  
*Then* lens-chat has a new robot, whose theme covers the story map  
  *And* the card is that new robot's

#### Scenario: Keep a comment card on the lead when no robot's theme covers its node

*Given* lens-chat is in sub-agent mode  
  *But* its only ++robot++ is Pixel, whose ++theme++ is *the UX map and its screens*  
*When* the ++lead++ triages the comment card to itself  
*Then* the card stays with the lead, to be worked in lens-chat itself  
  *But* Pixel is given nothing

#### Scenario: Leave a comment card on the chat's own queue while sub-agent mode is off

*Given* lens-chat is not in sub-agent mode  
*When* the ++lead++ triages the comment card  
*Then* the card stays on lens-chat's own queue, given to no ++robot++
