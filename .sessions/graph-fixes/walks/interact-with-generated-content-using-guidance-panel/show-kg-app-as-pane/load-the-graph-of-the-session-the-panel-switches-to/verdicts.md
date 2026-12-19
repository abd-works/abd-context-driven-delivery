# Show KG App As Pane > Load the graph of the session the panel switches to

Walked by the AI, 2026-12-19, 5dc622551, in a tab of its own. Given: the page on graph-fixes, the Knowledge Graph pane on showing graph-fixes' trees (given-graph-fixes-graph.jpg). When: main chosen in the panel's session list (SessionsView), which opens the session for this page only (sessions.open keeps nothing for any chat or checkout).

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Then the Knowledge Graph app shows the graph of the main session | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:290 | then-main-session-graph.png | meets | The page's address moved to project=C:\dev\abd-context-driven-delivery (main's clone), the panel shows main with its own choices (Discovery and Specification, Stories only), the File Explorer lists main's folders, and the Knowledge Graph shows one root, stories, holding Story Map and Increments: main's graph with Stories alone. The root was opened to see it and closed again. |
