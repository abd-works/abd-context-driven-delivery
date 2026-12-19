# Work In A Session > Switch Session

Looked at by the AI, 2026-12-19, not walked. Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md lines 224-270. Increment 1 (.context/thin-slice.md line 525).

Every scenario switches a chat's session or starts a chat (sessions.switch), which the walk may not do to the person's chat, and none is drawn by the guidance panel.

| Scenario | Verdict | What proves it |
|---|---|---|
| Work on the ticket from a chat in its worktree | not walkable | switch-session/switch_session_story.test.py and work-in-a-session.story.shared.py ("Switch Session", replayed by work-in-a-session.story.domain.spec.py) |
| Start the ticket's new chat on the ticket's session | not walkable | no story test holds it |
| Switching a chat in a ticket's worktree always opens that ticket's session | not walkable | no story test holds it |
| Refuse to switch a chat to a session nobody has | not walkable | no story test holds it |
| Make a session asked for by a name nobody has | not walkable | no story test holds it |

Raised: switch_session_story.test.py holds one of the five scenarios, and the sub-epic's story tests are still in the old three-file layout (work-in-a-session.story.domain.spec.py, .story.shared.py, .story.ui.spec.ts). Not moved on this card, since no scenario here was walked or changed.
