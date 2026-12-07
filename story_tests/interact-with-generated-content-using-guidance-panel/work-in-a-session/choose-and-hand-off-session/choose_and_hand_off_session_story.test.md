---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Choose And Hand Off Session

See Work On Session Board holds two sub-epics since 2026-11-24, each with its scenarios in its own folder: [Show Tickets On Board](../../../move-work-forward-on-session-board/see-work-on-session-board/show-tickets-on-board/show_tickets_on_board_story.test.md) and [Arrange Board And Ticket Details](../../../move-work-forward-on-session-board/see-work-on-session-board/arrange-board-and-ticket-details/arrange_board_and_ticket_details_story.test.md). The story left below is an older copy of Restrict Actions To Active Session, which [Activate And Move Ticket Sessions](../../../move-work-forward-on-session-board/steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md) keeps; it stays here unchanged until a person removes it.

## Story: Restrict Actions To Active Session <!-- id:st-vgt4y8 -->

#### Scenario: Lock tickets that are not the active session <!-- id:sc-75jon6 -->

> From `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/choose-and-hand-off-session/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on <!-- id:st-5bky3b -->  
  *And* checkout-flow is the active [ticket](../../../../.context/kanban-model.md#ticket--card) <!-- id:st-lv2sox -->  
*When* the session board draws billing-report's card and tiles <!-- id:st-0ucsw6 -->  
*Then* billing-report's Run next, Run, practice switches, Split, and Handoff are off <!-- id:st-s3tjwe -->  
  *And* billing-report's Run next says Activate this session to run its next step <!-- id:st-8zhm5k -->  
  *And* checkout-flow's actions stay on <!-- id:st-7rwzs4 -->

#### Scenario: Keep information and moves open on a locked ticket <!-- id:sc-9pq0kq -->

> From `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/choose-and-hand-off-session/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on <!-- id:st-4skvyx -->  
  *And* billing-report is not the active [ticket](../../../../.context/kanban-model.md#ticket--card) <!-- id:st-1lnewc -->  
*When* the Person opens billing-report's files <!-- id:st-iwd6jt -->  
*Then* the Files app opens on billing-report's files <!-- id:st-62mvg9 -->  
*When* the Person moves billing-report to Specification <!-- id:st-4oze1x -->  
*Then* billing-report moves to Specification <!-- id:st-ir9k4b -->  
  *And* Activate stays on for billing-report <!-- id:st-e2dinm -->

#### Scenario: Unlock every ticket <!-- id:sc-mxu4lf -->

> From `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/choose-and-hand-off-session/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on <!-- id:st-18ewik -->  
*When* the Person turns Active session only off <!-- id:st-bwn8h2 -->  
*Then* billing-report's actions are on like the active ticket's <!-- id:st-wqqbmr -->
## Story: Switch Session <!-- id:st-vpdxzc -->

#### Scenario: Work on the ticket from a chat in its worktree <!-- id:sc-cx7a61 -->

*Given* billing-report is open in its own worktree <!-- id:st-m75ky1 -->
*When* a chat in that worktree asks which session it works on <!-- id:st-fz3v0r -->
*Then* the answer is billing-report <!-- id:st-6d7ioi -->

#### Scenario: Start the ticket's new chat on the ticket's session <!-- id:sc-kt7w4f -->

*Given* billing-report is open in its own worktree and no chat works on it <!-- id:st-5nzv1i -->
*When* the main chat starts a new chat for billing-report in that worktree <!-- id:st-tvdp2p -->
*Then* the new chat's first step is to switch to the session billing-report <!-- id:st-di5hz6 -->
*And* its chat bar shows billing-report, not main <!-- id:st-t8kmkz -->

#### Scenario: Switching a chat in a ticket's worktree always opens that ticket's session <!-- id:sc-95cq0h -->

*Given* billing-report is open in its own worktree <!-- id:st-7g9f65 -->
*When* a chat in that worktree switches session, naming no session, main, or another ticket <!-- id:st-2m2tm9 -->
*Then* the session it opens is billing-report <!-- id:st-thnato -->
*And* when it named another session, it is told that its worktree belongs to billing-report <!-- id:st-a8ro9u -->

#### Scenario: Refuse to switch a chat to a session nobody has <!-- id:sc-c3ztl5 -->

> Test: unit: space/session/current_session_spec.py 'that a chat switches to a name no session has'.

> Evidence: exploratory-testing question gizmo-10, answered 2026-11-23: a switch to an unknown name is refused unless the person asked for a new session.

*Given* the repository has the sessions main and billing-report <!-- id:st-bzf3xb -->
*When* a chat switches to billng-report <!-- id:st-cbg52n -->
*Then* the switch is refused, naming main and billing-report as the sessions there are <!-- id:st-er0j0k -->
*And* no session folder or card is made for billng-report <!-- id:st-15qb6b -->
*And* the chat keeps the session it had open <!-- id:st-f4zth1 -->
*When* the chat switches to billng-report, asking for a new session <!-- id:st-x12bol -->
*Then* billng-report is made and is the chat's open session <!-- id:st-4kn0e2 -->

#### Scenario: Make a session asked for by a name nobody has <!-- id:sc-1ns94z -->

> Test: unit: space/session/current_session_spec.py 'that asks for it to be made'.

> Evidence: `OpenSessions.switch` (space/session/open_sessions.py): with create, a name no session has is made by `Sessions.create`, which writes its session.json, and opened for the chat; the board shows every work session as a ticket (Display Ticket Card).

*Given* the [repository](../../../../space/kanban/.context/kanban-model.md#repo) has the [sessions](../../../../space/kanban/.context/kanban-model.md#session) main and billing-report <!-- id:st-6el5p8 -->
*When* a chat switches to pet-visits, asking for a new session (sessions.switch name=pet-visits create=true) <!-- id:st-u8qwou -->
*Then* .sessions/pet-visits holds pet-visits' session.json <!-- id:st-mkig0t -->
*And* the board shows pet-visits as a [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-8rk9wa -->
*And* pet-visits is the chat's open session <!-- id:st-jn7kom -->
