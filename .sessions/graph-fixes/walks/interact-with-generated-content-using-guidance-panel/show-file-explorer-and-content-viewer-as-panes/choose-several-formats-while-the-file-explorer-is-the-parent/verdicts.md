# Show File Explorer And Content Viewer As Panes > Choose several formats while the File Explorer is the parent

Walked by the AI, 2026-12-19, 5dc622551. Given set from the person's state: Specification turned on beside Implementation (markdown is offered only there), Session files shown (with All files every file is listed whatever the formats, SessionGraph.viewed), markdown alone chosen, the File Explorer made the parent by its sync toggle (Child, Off, Parent). Restored after.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Then the panel shows markdown and code both chosen | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:121 | then-markdown-and-code-listed.jpg | meets | markdown "Master at Specification", code "Master at Specification and Implementation", both pressed. |
| And the File Explorer lists the session's markdown files and its code files | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:122 | then-markdown-and-code-listed.jpg | meets | List view: md 244, py 1424, ts 452, tsx 169, js 48, html 19. |

Observed: each format group chosen is drawn as the master of the stages it leads, so with two chosen both read "Master at ..."; a press on a chosen group makes it the master rather than unchoosing it (title "press to make it the master of every"), and a press on the master sets it off.
