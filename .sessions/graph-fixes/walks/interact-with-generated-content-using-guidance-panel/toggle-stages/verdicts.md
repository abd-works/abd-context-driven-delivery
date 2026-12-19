# Filter All UIs By Stage And Fidelity > Toggle Stages

Walked by the AI, 2026-12-19, live app at 3d220a64e, session graph-fixes, starting from the person's choices (Implementation only; Stories, UX and CE on; code off; All files; Rules off), put back at the end (put-back-implementation-only.png). Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/toggle-stages/toggle_stages_story.test.md. Increment 1 (.context/thin-slice.md line 527). Each press was read from the button's words ("selected, press to hide" or "press to show") and the screenshot.

| Scenario | Step | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Choose a second stage beside the first | Then the guidance panel shows both stages chosen | then-two-stages-chosen.png | meets | With Implementation chosen, pressing Specification drew Specification and Implementation pressed, orange. |
| Turn a stage off | Then the guidance panel shows only the other stage chosen | then-only-specification-chosen.png | meets | Implementation turned off left Specification alone pressed. |
| Turn the last stage off to show every stage | Then the guidance panel shows no stage chosen | then-no-stage-chosen.png | meets | Specification turned off left no stage pressed. |
| Choose a stage beside the one the ticket stands in before any stage was chosen | Then the panel shows the ticket's stage and the one chosen | specification-alone-after-none.png | not walkable | The session graph-fixes has had stages chosen before, so its selection no longer starts on the ticket's stage (GuidanceSelection._ticket_stage, space/session/practices/guidance_selection.py 259-277): pressing Specification after turning every stage off drew Specification alone, which is "Turn the last stage off" followed by a press, as designed. Proven by toggle_stages_story.test.py on a fresh session. |
| Keep two stage presses made at the same moment | Then all three stages are chosen | none | not walkable | Needs a second chat pressing at the same moment; proven by toggle_stages_story.test.py. |
| A stage turned off no longer counts the violations of its fidelities' rules | Then the chip counts change | none | not walkable | Needs Rules on, which starts a whole check; proven by toggle_stages_story.test.py. |
| Show every stage in the guidance panel, the chosen ones pressed | Then the four stages in order, each with its mark | then-two-stages-chosen.png | meets | Discovery, Specification, Implementation, Hardening, in that order, each with its icon. |
| | And only the chosen stage is drawn pressed, filled orange | put-back-implementation-only.png | meets | Implementation alone filled orange. |
| | Then both are drawn pressed as the session answers the press | then-two-stages-chosen.png | meets | Both orange after the press; the button's words follow the session's answer. |

The story test (toggle_stages_story.test.py, 7 scenarios, and toggle-stages.story.ui.test.tsx for the last) writes the scenarios' steps; nothing to change.
