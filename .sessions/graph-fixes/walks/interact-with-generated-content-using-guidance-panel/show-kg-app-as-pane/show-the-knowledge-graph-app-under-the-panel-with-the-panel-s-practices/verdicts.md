# Show KG App As Pane > Show the Knowledge Graph app under the panel with the panel's practices

Walked by the AI, 2026-12-19, 5dc622551, in a tab of its own. Given: graph-fixes, Implementation, Stories and CE on, UX turned off from the panel for the walk (DDD and BDD off), Knowledge Graph pane on as Parent; the When: the page opened again.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Then the Knowledge Graph app shows below the guidance panel the practice trees of Stories and Clean Engineering only, the practices the panel has on | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:280 | then-stories-and-ce-trees.jpg | meets | First pane of the row under the panel. Its practice roots, read from the accessibility tree: "Practice stories" and "Practice clean_engineering", no ux (UX off) and no ddd or bdd. |
| But it draws no Filters button, no site navigation and no list of connectors, no source of a node, no practice, pattern, node type or rules list, no Violations switch, no session choice, no failure toasts and no sync bar of its own | show_every_ui_as_a_pane_story.test.md:281 | but-header-force-reload-and-sync.png | meets | The pane draws its title, Force reload and the sync toggle (Parent) on its header's one line, then the tree. None of the listed controls; the sync toggle is the pane header's (PaneSync, as every pane's), not a bar of the Knowledge Graph's own. Force reload is the one action the model keeps (SiteNav holds only that button). |
