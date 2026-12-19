# Show Story UI As Pane > Narrow the Story UI to the ticket with Active session only in the panel

Not walked, 2026-12-19, 5dc622551: the guidance panel has no Active session only switch. SessionsView (panel/apps/guidance_panel/guidance-panel-view.tsx 29) draws the session picker only; the model's SessionsView (space/guidance_panel/.context/guidance-panel-model.md 334) names the switch, and the Story UI's own Ticket scope button is still drawn when a ticket names stories (cdd_guidance/practices/stories/web/story_ui/toolbar.tsx 33). Building the switch is new work, outside this card (only fixes and the refactor). The graph-fixes ticket also names no stories, so the Given cannot be set up on the live session.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Then the Story UI shows Toggle Formats, in the ticket's scope | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:97 | none | fails: not built | No Active session only switch in the panel. |
| But it no longer shows Toggle Stages, outside it | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:98 | none | fails: not built | As above. |
