# Show Panes Left To Right > Keep each pane in its own place in the row whenever it was turned on

Walked by the AI, 2026-12-19, 5dc622551. Given: Story UI, Knowledge Graph, Content Viewer on; File Explorer and Node Editor off.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Given (File Explorer off) | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md:131 | given-file-explorer-off.jpg | meets | Story UI, Knowledge Graph, Content Viewer. |
| Then the row shows Story UI, Knowledge Graph, File Explorer, Content Viewer | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md:134 | then-order.jpg | meets | The File Explorer came in third, before the Content Viewer, not at the end. |
