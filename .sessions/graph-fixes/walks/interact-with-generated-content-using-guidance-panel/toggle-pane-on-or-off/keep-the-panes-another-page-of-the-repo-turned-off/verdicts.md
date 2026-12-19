# Toggle Pane On Or Off > Keep the panes another page of the repo turned off

Walked by the AI, 2026-12-19, 5dc622551, with fewer panes on than the example (Knowledge Graph and File Explorer). Second tab on the main checkout (project C:\dev\abd-context-driven-delivery).

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Given the File Explorer turned off in the main page after graph-fixes read the panes | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:100 | given-graph-fixes-page-still-shows-file-explorer-on.png | meets | The graph-fixes page still showed the File Explorer on. |
| Then the layout holds both off | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:102 | then-graph-fixes-page-both-off.jpg | meets | The graph-fixes page shows 'Every pane is off' after the Knowledge Graph was turned off there. |
| And both pages open with only the others on | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:103 | then-main-page-opens-with-both-off.jpg | meets | The main page, opened again, shows every pane off. Observed beside it: the main page left open still showed the Knowledge Graph 5 s later (observed-main-page-open-keeps-kg-5s-later.jpg); the scenario asks only about opening, so this is noted, not failed. |
