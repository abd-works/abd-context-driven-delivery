# Notify Panes Of Change > Tell every pane when the graph is edited

Walked by the AI, 2026-12-19, 5dc622551, on the story Pull Latest (in place of Toggle Formats, whose rename would move its story test folder in a shared checkout), renamed to Pull Latest Commits from the Knowledge Graph and back.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Given every pane shows the story | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:184 | given-pull-latest-shown-in-every-pane.jpg | meets | Story UI, Knowledge Graph, File Explorer (story-map.md marked), Content Viewer. |
| Then each pane is told the graph changed | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:188 | then-every-pane-shows-new-name.jpg | meets | All four show the new name. |
| And the Story UI and the Knowledge Graph show the new name | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:189 | then-every-pane-shows-new-name.jpg | meets, slow | The Knowledge Graph at once; the Story UI still showed the old name 6 s later (observed-story-ui-old-name-6s-after.png) and the new one by about 15 s. |

The rename wrote story-map.md, thin-slice.md, the scenarios file and ux.json; renamed back, every file returned to HEAD except story-map.md, whose heading now links the story to its scenarios file (sync_session_branch_with_git_story.test.md#story-pull-latest), as the format writes it.
