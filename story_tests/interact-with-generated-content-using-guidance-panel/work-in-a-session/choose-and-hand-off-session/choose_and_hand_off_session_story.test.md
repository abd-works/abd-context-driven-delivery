---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: See Work On Session Board <!-- id:ep-my6vxg -->

See Work On Session Board holds two sub-epics since 2026-11-24, each with its scenarios in its own folder: [Show Tickets On Board](show-tickets-on-board/show_tickets_on_board_story.test.md) and [Arrange Board And Ticket Details](arrange-board-and-ticket-details/arrange_board_and_ticket_details_story.test.md). The story left below is an older copy of Restrict Actions To Active Session, which [Activate And Move Ticket Sessions](../steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md) keeps; it stays here unchanged until a person removes it.

## Story: Restrict Actions To Active Session <!-- id:st-vgt4y8 -->

#### Scenario: Lock tickets that are not the active session <!-- id:sc-75jon6 -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/activate-and-move-ticket-sessions/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on <!-- id:st-5bky3b -->  
  *And* checkout-flow is the active [ticket](../../../.context/kanban-model.md#ticket--card) <!-- id:st-lv2sox -->  
*When* the session board draws billing-report's card and tiles <!-- id:st-0ucsw6 -->  
*Then* billing-report's Run next, Run, practice switches, Split, and Handoff are off <!-- id:st-s3tjwe -->  
  *And* billing-report's Run next says Activate this session to run its next step <!-- id:st-8zhm5k -->  
  *And* checkout-flow's actions stay on <!-- id:st-7rwzs4 -->

#### Scenario: Keep information and moves open on a locked ticket <!-- id:sc-9pq0kq -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/activate-and-move-ticket-sessions/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on <!-- id:st-4skvyx -->  
  *And* billing-report is not the active [ticket](../../../.context/kanban-model.md#ticket--card) <!-- id:st-1lnewc -->  
*When* the Person opens billing-report's files <!-- id:st-iwd6jt -->  
*Then* the Files app opens on billing-report's files <!-- id:st-62mvg9 -->  
*When* the Person moves billing-report to Specification <!-- id:st-4oze1x -->  
*Then* billing-report moves to Specification <!-- id:st-ir9k4b -->  
  *And* Activate stays on for billing-report <!-- id:st-e2dinm -->

#### Scenario: Unlock every ticket <!-- id:sc-mxu4lf -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/activate-and-move-ticket-sessions/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on <!-- id:st-18ewik -->  
*When* the Person turns Active session only off <!-- id:st-bwn8h2 -->  
*Then* billing-report's actions are on like the active ticket's <!-- id:st-wqqbmr -->
