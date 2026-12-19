# Work In A Session > Restrict Actions To Active Session

Looked at by the AI, 2026-12-19, live app at 5dc622551. Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md lines 323-385. Increment 1 (.context/thin-slice.md line 526).

The guidance panel has no Active session only switch (the page's accessibility tree, read for List Session Files, holds none; screenshot ../choose-session-workpath-and-areas/then-panel-head-no-areas-dialog.png).

| Scenario | Verdict | Reason, and what proves it |
|---|---|---|
| Lock tickets that are not the active session | not walkable | The CDD Kanban's tickets; the Kanban is not a pane of the page. work-in-a-session.story.ui.spec.ts and restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py. |
| Keep information and moves open on a locked ticket | not walkable | As above. |
| Unlock every ticket | not walkable | As above. |
| Every pane shows the active session while Active session only is on (outline, five panes) | fails: not built | No Active session only in the panel. Backlog: "Active session only switch in the panel's SessionsView", named in "Session part of the guidance panel". |
| Every pane follows the session the Person switches to | fails: not built | As above. |
| Every pane shows the main checkout while Active session only is off | fails: not built | As above. |

No story test is changed: its three scenarios that run are the Kanban's, and the three not built cannot run.
