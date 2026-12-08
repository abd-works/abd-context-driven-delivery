---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Choose And Hand Off Session

See Work On Session Board holds two sub-epics since 2026-11-24, each with its scenarios in its own folder: [Show Tickets On Board](../../../move-work-forward-on-session-board/see-work-on-session-board/show-tickets-on-board/show_tickets_on_board_story.test.md) and [Arrange Board And Ticket Details](../../../move-work-forward-on-session-board/see-work-on-session-board/arrange-board-and-ticket-details/arrange_board_and_ticket_details_story.test.md). The story left below is an older copy of Restrict Actions To Active Session, which [Activate And Move Ticket Sessions](../../../move-work-forward-on-session-board/steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md) keeps; it stays here unchanged until a person removes it.

## Story: Restrict Actions To Active Session

#### Scenario: Lock tickets that are not the active session

> From `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/choose-and-hand-off-session/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on  
  *And* checkout-flow is the active [ticket](../../../../.context/kanban-model.md#ticket--card)  
*When* the session board draws billing-report's card and tiles  
*Then* billing-report's Run next, Run, practice switches, Split, and Handoff are off  
  *And* billing-report's Run next says Activate this session to run its next step  
  *And* checkout-flow's actions stay on

#### Scenario: Keep information and moves open on a locked ticket

> From `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/choose-and-hand-off-session/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on  
  *And* billing-report is not the active [ticket](../../../../.context/kanban-model.md#ticket--card)  
*When* the Person opens billing-report's files  
*Then* the Files app opens on billing-report's files  
*When* the Person moves billing-report to Specification  
*Then* billing-report moves to Specification  
  *And* Activate stays on for billing-report

#### Scenario: Unlock every ticket

> From `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/choose-and-hand-off-session/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on  
*When* the Person turns Active session only off  
*Then* billing-report's actions are on like the active ticket's
## Story: Switch Session

#### Scenario: Work on the ticket from a chat in its worktree

*Given* billing-report is open in its own worktree
*When* a chat in that worktree asks which session it works on
*Then* the answer is billing-report

#### Scenario: Start the ticket's new chat on the ticket's session

*Given* billing-report is open in its own worktree and no chat works on it
*When* the main chat starts a new chat for billing-report in that worktree
*Then* the new chat's first step is to switch to the session billing-report
*And* its chat bar shows billing-report, not main

#### Scenario: Switching a chat in a ticket's worktree always opens that ticket's session

*Given* billing-report is open in its own worktree
*When* a chat in that worktree switches session, naming no session, main, or another ticket
*Then* the session it opens is billing-report
*And* when it named another session, it is told that its worktree belongs to billing-report

#### Scenario: Refuse to switch a chat to a session nobody has

> Test: unit: space/session/current_session_spec.py 'that a chat switches to a name no session has'.

> Evidence: exploratory-testing question gizmo-10, answered 2026-11-23: a switch to an unknown name is refused unless the person asked for a new session.

*Given* the repository has the sessions main and billing-report
*When* a chat switches to billng-report
*Then* the switch is refused, naming main and billing-report as the sessions there are
*And* no session folder or card is made for billng-report
*And* the chat keeps the session it had open
*When* the chat switches to billng-report, asking for a new session
*Then* billng-report is made and is the chat's open session

#### Scenario: Make a session asked for by a name nobody has

> Test: unit: space/session/current_session_spec.py 'that asks for it to be made'.

> Evidence: `OpenSessions.switch` (space/session/open_sessions.py): with create, a name no session has is made by `Sessions.create`, which writes its session.json, and opened for the chat; the board shows every work session as a ticket (Display Ticket Card).

*Given* the [repository](../../../../space/kanban/.context/kanban-model.md#repo) has the [sessions](../../../../space/kanban/.context/kanban-model.md#session) main and billing-report
*When* a chat switches to pet-visits, asking for a new session (sessions.switch name=pet-visits create=true)
*Then* .sessions/pet-visits holds pet-visits' session.json
*And* the board shows pet-visits as a [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card)
*And* pet-visits is the chat's open session
