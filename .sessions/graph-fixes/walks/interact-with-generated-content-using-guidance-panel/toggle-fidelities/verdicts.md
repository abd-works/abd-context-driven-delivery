# Filter All UIs By Stage And Fidelity > Toggle Fidelities

Walked by the AI, 2026-12-19, live app at 3d220a64e, session graph-fixes, from the person's choices, put back after (Implementation only, All files, Story UI off). Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/filter_all_uis_by_stage_and_fidelity_story.test.md lines 33-129. Increment 1 (.context/thin-slice.md line 594).

| Scenario | Step | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Select a fidelity; Select a second fidelity for one command on both; Take a fidelity out of the selection; Selecting a fidelity of a stage not chosen chooses its stage | Then the panel shows the fidelity selected | then-stage-and-practice-switches-no-fidelity.png | fails: not built | The panel has no control for a fidelity (read from its accessibility tree: four stage buttons, five practice buttons, the format, files and Rules buttons). The story's own Evidence says FidelitySessionOutput.select is intended, in the panel model only. Discrepancy, below. |
| Every open pane shows only the stages and fidelities chosen (outline) | Then within a second the pane shows what the chosen stage writes, and not the rest | then-discovery-only-panes-after-specification-off.jpg, then-story-ui-stories-without-scenarios.jpg | fails on time | With Discovery and Specification chosen and Session files, Specification turned off: the File Explorer dropped story_tests and listed the Discovery folders; the Knowledge Graph dropped the scenarios and examples of Toggle Pane On Or Off; the Story UI drew the epics and stories with their cards closed. But the Knowledge Graph took 2.6 s once and over 5 s once to drop them (timed in the page), and showed "Filtering by the new selection…" in the File Explorer meanwhile: not within a second. Cause: the tree is read again on a filter change, the lead's card 9b39e3b56078 ("a filter narrows what is already drawn"). The Content Viewer row needs Rules on: not walkable. |
| A stage turned off leaves every open pane | Then within a second no pane shows a Specification file, node or scenario | the same | fails on time | As above: the content goes, in 2.6 to 7 s. |
| Offer a switch for each stage and practice and none for a fidelity | Then a switch for each stage and each practice | then-stage-and-practice-switches-no-fidelity.png | meets | Discovery, Specification, Implementation, Hardening; Stories, DDD, UX, CE, BDD. |
| | But no switch for a fidelity | then-stage-and-practice-switches-no-fidelity.png | meets | None in the accessibility tree. |
| | And the fidelities that count are those Discovery names | none | not on screen | The chat bar shows them, which is deferred; proven by the story test. |
| Choosing a stage adds its fidelities to every action; Turning a practice off takes its fidelities out of every action; Refuse a fidelity chosen on its own | Then the fidelities that count / the command / the refusal | none | not walkable | What every action runs on and a chat's refusal show in no pane; proven by the story test. |

## Changed

- The story test had every step `raise NotImplementedError`, so the whole file failed. It now runs the four built scenarios through the session's calls (GuidancePageProject), and keeps the four fidelity scenarios pending as not built and the two pane scenarios pending naming the e2e spec that draws them, with the time the walk measured.
- The refusal names nine parts, rules_counted among them (SELECTION_PARTS, space/session/practices/guidance_selection.py 46, since the Rules switch); the scenario named eight. Its Then was reworded with step.rename to add rules_counted.

## Raised

- Discrepancy: Toggle Fidelities' first four scenarios have the Person select a fidelity in the panel, while its scenario "Offer a switch for each stage and practice and none for a fidelity" says the panel offers none, a stage and a practice together naming the fidelities. The app follows the second. Either the four scenarios move to a later increment or are removed; left as they are, pending.
- Speed: a stage turned off takes 2.6 to 7 s to leave the Knowledge Graph (target: within a second). On the lead's card 9b39e3b56078.
