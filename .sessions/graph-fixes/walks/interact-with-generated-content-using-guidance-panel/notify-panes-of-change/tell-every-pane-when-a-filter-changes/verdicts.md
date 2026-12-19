# Notify Panes Of Change > Tell every pane when a filter changes

Walked by the AI, 2026-12-19, 5dc622551. Given: Discovery only (from the person's Implementation; restored after), Stories, UX and CE on, Story UI and Knowledge Graph on; the story Toggle Pane On Or Off open in both.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Given filtered to Discovery | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:158 | given-discovery-only.jpg | meets | Neither pane shows the story's scenarios. |
| Then each pane is told once | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:162 | then-both-show-discovery-and-specification.jpg | meets | Network: one toggle-guidance, then one graph-trees read for the Knowledge Graph; the Story UI takes the filter from the page and made no read. |
| And both show Discovery and Specification work | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:163 | then-both-show-discovery-and-specification.jpg | meets | Scenarios back under the story in both; the Knowledge Graph kept its open branches. |
| But they send each other nothing | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:164 | then-both-show-discovery-and-specification.jpg | meets | No call between the panes in the network list. |

Observed: with Implementation alone, both panes also show scenarios (observed-*.jpg).
