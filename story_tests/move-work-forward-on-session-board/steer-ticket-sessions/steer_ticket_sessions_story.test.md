---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Steer Ticket Sessions <!-- id:ep-2bulr7 -->

Steer Ticket Sessions holds three sub-epics since 2026-11-24, each with its scenarios in its own folder: [Open Ticket Sessions](open-ticket-sessions/open_ticket_sessions_story.test.md), [Activate And Move Ticket Sessions](activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md) and [Close And Hand Off Ticket Sessions](close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md). The stories left below are older copies of stories that [Maintain Tickets](../maintain-tickets/maintain_tickets_story.test.md) and [Organize Ticket Hierarchy](../organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md) keep in their own files; they stay here unchanged until a person removes them.

### Domain terms

- ++ticket chat++ — the Claude Code chat a ticket's session ran in.

## Story: Add Backlog Item <!-- id:st-zop5l9 -->

#### Scenario: Add an idea to the Backlog <!-- id:sc-oma2aj -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* the Backlog column has no backlog item titled Gift cards <!-- id:st-phypd2 -->  
*When* the Person adds the backlog item Gift cards with the text Sell gift cards. <!-- id:st-1m8ig7 -->  
*Then* the Backlog shows Gift cards with the text Sell gift cards. <!-- id:st-9bw1ay -->

#### Scenario: Keep Add off with no title <!-- id:sc-qz3zt1 -->

> From `story_tests/move-work-forward-on-session-board/maintain-tickets/add-backlog-item/add_backlog_item_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* the new backlog item form is open <!-- id:st-n9lmlm -->  
  *But* the Person has typed no title <!-- id:st-fv4roq -->  
*When* the Person tries to add the item <!-- id:st-xcjufz -->  
*Then* Add stays off <!-- id:st-lvhti9 -->  
  *And* no [backlog item](../../../.context/kanban-model.md#backlogitem--card) is written <!-- id:st-fo31rk -->

## Story: Start Backlog Item <!-- id:st-0wl58d -->

#### Scenario: Start a backlog item in a chosen folder <!-- id:sc-ijoqd5 -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* the backlog item Gift cards is in the Backlog <!-- id:st-xw9l80 -->  
  *And* the repository has the folders src/billing and src/visits <!-- id:st-83bo2q -->  
*When* the Person starts Gift cards <!-- id:st-bzzxrv -->  
*Then* the roots dialog lists the top folders of the repository <!-- id:st-l9abcs -->  
  *And* Gift cards is still in the Backlog <!-- id:st-vlj3i1 -->  
*When* the Person chooses src/visits as its root <!-- id:st-zfddfl -->  
*Then* the ticket gift-cards is In progress in Discovery with root src/visits <!-- id:st-364cgt -->

#### Scenario: Keep the idea file with the new ticket <!-- id:sc-7ru4in -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* the backlog item Returns and refunds is the file .sessions/_backlog/returns-and-refunds.md <!-- id:st-9clfod -->  
*When* the Person starts Returns and refunds on the whole repository <!-- id:st-lhc1oh -->  
*Then* the ticket returns-and-refunds is In progress in Discovery <!-- id:st-tfgsyj -->  
  *And* its session folder holds returns-and-refunds.md, text and all <!-- id:st-xqxp6c -->  
  *And* its session log names the item's file <!-- id:st-wj4xc8 -->  
  *But* the Backlog no longer shows Returns and refunds <!-- id:st-357706 -->

#### Scenario: Bring a ticket back from the Backlog with its work <!-- id:sc-asprpv -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* the ticket sign-up was moved back out of Discovery and waits in the Backlog as the backlog item Sign up <!-- id:st-zqt6z8 -->  
  *And* its folder .sessions/_backlog/sign-up/ keeps its session log <!-- id:st-j2ztqo -->  
*When* the Person starts Sign up <!-- id:st-kr7u19 -->  
*Then* sign-up is back on the board with its session log and session.json <!-- id:st-spit77 -->  
  *But* no new ticket is opened <!-- id:st-1owmtz -->

## Story: Split Ticket Into Child Tickets <!-- id:st-q799sy -->

#### Scenario: Ask the chat to split a ticket into child tickets <!-- id:sc-v8svpa -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow is the active ticket and a chat is connected <!-- id:st-biiyai -->  
*When* the chat opens a child ticket Enter card details with parent checkout-flow <!-- id:st-1hqbz4 -->  
*Then* enter-card-details is In progress in Discovery <!-- id:st-vjcm98 -->  
  *And* its details read enter-card-details · story of checkout-flow <!-- id:st-2ikf7u -->

#### Scenario: Keep Split off where nothing can take the prompt <!-- id:sc-u4xjaf -->

> From `story_tests/move-work-forward-on-session-board/organize-ticket-hierarchy/split-ticket-into-child-tickets/split_ticket_into_child_tickets_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow is the active [ticket](../../../.context/kanban-model.md#ticket--card) <!-- id:st-qj11y3 -->  
  *But* no chat is connected <!-- id:st-nmgi4y -->  
*When* the session board draws checkout-flow's card <!-- id:st-4nhuz2 -->  
*Then* Split is off <!-- id:st-s6vvpj -->

#### Scenario: Keep Split off on a closed ticket <!-- id:sc-vmlzm3 -->

> From `story_tests/move-work-forward-on-session-board/organize-ticket-hierarchy/split-ticket-into-child-tickets/split_ticket_into_child_tickets_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* the [ticket](../../../.context/kanban-model.md#ticket--card) browse-pets is closed in Complete <!-- id:st-xntm5r -->  
*When* the session board draws browse-pets' card <!-- id:st-u67fpi -->  
*Then* Split is off <!-- id:st-13kxrs -->

#### Scenario: Keep Split off on a locked ticket <!-- id:sc-tfu851 -->

> From `story_tests/move-work-forward-on-session-board/organize-ticket-hierarchy/split-ticket-into-child-tickets/split_ticket_into_child_tickets_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on <!-- id:st-q9emge -->  
  *And* billing-report is not the active [ticket](../../../.context/kanban-model.md#ticket--card) <!-- id:st-5yl48n -->  
*When* the session board draws billing-report's card <!-- id:st-c2kubg -->  
*Then* Split is off <!-- id:st-v9kfm0 -->

## Story: Archive Ticket <!-- id:st-wbe7cd -->

#### Scenario: Archive a ticket off the board <!-- id:sc-rklae4 -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* the ticket pet-visits is In progress in Discovery with its story map generated <!-- id:st-dtgti2 -->  
*When* the Person archives pet-visits <!-- id:st-guih4r -->  
*Then* no column shows pet-visits <!-- id:st-j59kq1 -->  
  *And* its folder is in .sessions/_archive/pet-visits <!-- id:st-ixe47o -->

#### Scenario: Refuse to archive a ticket the board does not have <!-- id:sc-dmtbeo -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* the board shows no ticket named no-such-ticket <!-- id:st-a6n6uc -->  
*When* the Person archives no-such-ticket <!-- id:st-l6934j -->  
*Then* the board says no ticket named 'no-such-ticket' on the board <!-- id:st-ljx9tn -->  
  *But* nothing is moved to .sessions/_archive <!-- id:st-p88l95 -->
