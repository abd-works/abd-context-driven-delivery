# Work In A Session > Select Session Branch And Worktree

Walked by the AI, 2026-12-19, live app at 5dc622551, session graph-fixes (branch graph-fixes, worktree C:\dev\abd-cdd-graph-fixes). Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md lines 173-221.

The guidance panel's session part is `SessionsView` (space/session/app/sessions-view.tsx, 31 lines): the repository's name, whose tooltip is the checkout's path, then a picker of session names. The model's `SessionView` (space/guidance_panel/.context/guidance-panel-model.md line 368, "draws the open Session as `session · branch · worktree` with its Hand off button") and the picker's branches, backlog items, Create and Active session only (`SessionsView`, line 332) are not built.

| Scenario | Step | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Name the open session, its branch and its worktree | Then the guidance panel reads *checkout-flow · checkout-flow · C:\dev\shop-checkout-flow* (:175) | then-panel-head-repo-and-session-only.png | fails, not built | The panel reads "abd-context-driven-delivery / graph-fixes": the repository and the session, no branch, the worktree only in the repository name's tooltip. The File Explorer's head reads "abd-context-driven-delivery · graph-fixes · C:\dev\abd-cdd-graph-fixes", repository, session and worktree, still no branch. |
| Name the main session on the main checkout | Then the guidance panel reads *main · main · C:\dev\shop* (:181) | none | not walked | Opening main in the picker changes what every pane shows; it would fail the same way, since no branch is drawn. |
| Show each session's branch in the session picker | Then the picker lists each session on its branch (:187) | then-panel-head-repo-and-session-only.png | fails, not built | The picker's 20 options each read the session's name alone (read from the page's select: main, comment-on-violations-and-tickets-from-the-board, ... graph-fixes ...). |
| Start a session before its panes show anything | (:191-199) | none | not walked | Start makes a branch and a worktree in the person's repository. No Start is drawn in the panel. |
| List every session not closed and every backlog item in the picker | Then the picker lists the sessions and the backlog item *Gift Cards* (:204) | then-panel-head-repo-and-session-only.png | fails in part, not built | The picker lists 20 sessions, none of .sessions/_complete (the But meets), and no backlog item, though .sessions/_backlog holds many. |
| Name the session a chat switched to in every open panel | (:209-213) | none | not walked | It switches a chat's session. |
| List each folder once | (:215-221) | none | not walked | Intended in the scenarios file: the panel has no session card. |

Which is wrong: the app is missing what Increment 1 asks of it (.context/thin-slice.md line 592), and building it is new work, which this card does not do. Raised with the lead, as "Active session only" was for Show Story UI As Pane. No story test writes this story. One made with story.make_story_test, every scenario pending, fails scripts/test.ps1 (a file that runs no example fails); story.remove_story_test with with_code true answered without removing it, so the file is left uncommitted on disk for the lead (see the report).
