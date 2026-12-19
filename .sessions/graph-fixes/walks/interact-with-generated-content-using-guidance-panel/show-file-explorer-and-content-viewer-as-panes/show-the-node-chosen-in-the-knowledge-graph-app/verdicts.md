# Show File Explorer And Content Viewer As Panes > Show the node chosen in the Knowledge Graph app

Walked by the AI, 2026-12-19, 5dc622551, on the scenario Turn a pane off from its title (Toggle Pane On Or Off) in place of the Bookshop's Add a book in stock, which this repository does not hold. Knowledge Graph the parent, Content Viewer a child; Specification on so the tree holds scenarios.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Then the Content Viewer shows that scenario alone: its file's name, then its lines rendered, with Source a press away | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:146 | then-content-viewer-shows-scenario.png | meets | Heading "Turn a pane off from its title", choose_panes_to_show_story.test.md, Edit, Whole file, the story test's link, Rendered / Source, then the scenario's lines rendered. |
| And it shows the rules that scenario runs above its lines, each coloured by what it found | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:147 | then-content-viewer-shows-scenario.png | meets | 13 rule names above the lines, green for passed, dark for the rest. |
| But the Knowledge Graph app draws no source of its own | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:148 | when-scenario-pressed.jpg | meets | The tree only, the scenario marked. |
