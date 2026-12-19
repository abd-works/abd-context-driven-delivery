# Show Panes Left To Right > Lay out the panes that are on in their order

Walked by the AI, 2026-12-19, 5dc622551. Story UI, Knowledge Graph, File Explorer turned on in that order, page opened again.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Then they show left to right | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md:100 | then-order.jpg | meets | Story UI, Knowledge Graph, File Explorer. |
| And the Story UI takes 0.4, the others 0.3 | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md:101 | then-order.jpg | not walkable | Each takes a third. No operation of Increment 1 gives a pane a share (Resize Pane is not in the increment; pane-layout.show answered width 0.0 for every pane), so the example's shares cannot be set by a person. Discrepancy raised; the page-tier test proves the share with a fake layout. |
