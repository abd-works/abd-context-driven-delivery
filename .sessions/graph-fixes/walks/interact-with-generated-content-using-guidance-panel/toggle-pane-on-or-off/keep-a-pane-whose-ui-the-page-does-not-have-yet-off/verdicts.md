# Toggle Pane On Or Off > Keep a pane whose UI the page does not have yet off

Walked by the AI, 2026-12-19, 5dc622551.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Then the CDD Kanban's switch is dimmed, saying its UI is not in this application yet | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:93 | then-kanban-dimmed.png | meets | Dimmed and disabled, labelled 'CDD Kanban: not in this application yet'; the press sends nothing. |
| But the layout is not asked and the Kanban does not show | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md:94 | then-kanban-dimmed.png | meets | The button is disabled, so no call is made; no Kanban pane. |
