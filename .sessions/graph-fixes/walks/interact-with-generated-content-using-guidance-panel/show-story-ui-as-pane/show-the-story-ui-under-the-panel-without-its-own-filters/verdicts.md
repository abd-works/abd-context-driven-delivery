# Show Story UI As Pane > Show the Story UI under the panel without its own filters

Walked by the AI, 2026-12-19, 5dc622551, in a tab of its own. Given: graph-fixes, Implementation, Stories, UX and CE on; Story UI turned on from the panel, then the page opened again (the When).

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Then the Story UI shows below the panel the story map, with its brand and open file, in the page's look, and whether its edits are saved while one is out | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:87 | then-story-ui-under-panel.jpg | meets, after the scenario was corrected | First of the row under the panel: abd.works brand, .context/story-map.md, the epics. No theme switch: the Story UI wears the guidance page's look (FRAMED_LOOK, the person 2026-12-18 "dark mode light mode same"), so the step's "the theme" was stale and was reworded with step.rename. The saving line (SavingView) shows only while an edit is out; none was. |
| But no format toggles, no ticket scope toggle and no failure band of its own | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:88 | but-toolbar-no-filters.png | meets | Toolbar: Increments, Expand All, Collapse All, Descriptions, Hug Titles, Story width. No format toggles, no Ticket scope (drawn only when the session's ticket names stories, toolbar.tsx 33; graph-fixes names none), no band. |

Discrepancy: space/guidance_panel/.context/guidance-panel-model.md line 143 still lists "the theme" among what the Story UI keeps.
Discrepancy: the scenario's But says the Story UI draws no ticket scope toggle, and the model (guidance-panel-model.md 143) says SessionsView's Active session only replaced it, but the toolbar still draws Ticket scope whenever the session's ticket names stories (story-map-canvas.tsx 100, toolbar.tsx 33), and the panel has no Active session only switch. Not removed here: removing it would lose the only way to narrow the map to a ticket until the switch is built. Raised to the lead.
