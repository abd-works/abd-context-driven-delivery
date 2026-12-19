# Filter All UIs By Format > Toggle Formats

Started by the AI, 2026-12-19, on the live app at 6173, session graph-fixes, in a tab of its own, from the person's choices (Implementation only, offering only the code chip, which was Off; Knowledge Graph Parent). Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-format/toggle-formats/toggle_formats_story.test.md. The story test passes, 12 examples (2026-12-19).

The robot stopped here because its context was full. What it saw so far, for the robot that finishes the walk:

| Scenario | What was done | Screenshot | Seen | Verdict so far |
|---|---|---|---|---|
| Make one chosen format the master | Discovery turned on (markdown Master, diagram and code Off), then the diagram chip pressed, with the Knowledge Graph the parent | kg-parent-diagram-pressed-alone-master.png | diagram became Master and markdown went Off: with a pane other than the File Explorer the parent, a format pressed takes the place of the others (PaneLayout.chooses_one_format, story map note of 2026-12-07) | Not yet judged. The scenario's Given has diagram and markdown both chosen, which only the File Explorer as the parent allows: walk it again with the File Explorer the parent. |
| Refuse a format press no chip stands for | session.toggle_guidance, part format, name drawio | | Refused: "the guidance selection offers no format 'drawio': it offers code"; nothing written | Meets (the stage was Implementation, so the only chip named is code). |
| Turn off a format chip that holds a fidelity's only format | Discovery on, markdown pressed off then on (session.toggle_guidance) | | The generate command lost "format=markdown" when markdown went off and had it again when markdown was pressed on; markdown came back as the Master at Discovery | Meets for the command; the chip's look was not checked in the page. |
| Keep two format presses made at the same moment; Set off the master a chosen stage does not offer; Start a format chosen by its chip where the change log stands; Pass the edits another fidelity wrote in the same story test | | | | Not walked. The last two are domain behaviour with no screen: the story test holds them. |

Put back after the walk: Discovery off, Implementation on, code Off, markdown the master at Discovery as it was (version 289).

## Finished on the live app, 2026-12-19 (live checkout at bb92180a9, session graph-fixes, a tab of the robot's own)

The File Explorer was made the parent (its sync switch pressed Child, Off, Parent), so two formats can be chosen together, as the Givens need. Each chip's state is read from its title (Off, On, Master, Master at a stage); the session's guidance version from session.json.

| Scenario | Step | Screenshot | Seen | Verdict |
|---|---|---|---|---|
| Make one chosen format the master | Given Discovery, diagram and markdown chosen, diagram the master | master-given-fe-parent-diagram-master-markdown-on.png | Discovery on; diagram pressed from Off became Master and markdown On (diagram is Discovery's own master) | given holds |
| | When markdown pressed; Then markdown Master, diagram On | master-then-markdown-master-diagram-on.png | markdown Master, diagram On, code Off, in 1.1 s | MEETS |
| Set off the master that a chosen stage does not offer | Given Discovery and Implementation, markdown and code chosen, code the master | set-off-given-code-master.png | code pressed from Off: "Master at Implementation", pressed again: "Master" (of every stage); markdown "Master at Discovery", diagram Off | given holds |
| | When code pressed; Then code Off | set-off-then-code-off.png | code Off, markdown Master, in 0.3 s | MEETS |
| Keep two format presses made at the same moment | Given Discovery alone, markdown chosen (Master), diagram not; version 302 | two-presses-given-markdown-master-diagram-off.png | as said | given holds |
| | When the markdown chip is pressed in the page while, at the same moment, a second press of diagram is posted to the same session's toggle-guidance (the call another chat's press makes); Then diagram chosen and markdown not, version raised once for each | two-presses-then-diagram-chosen-markdown-off.png | both posts answered 200; diagram Master, markdown Off; session.json version 304, chips diagram true, markdown false | MEETS |
| Turn off a format chip that holds a fidelity's only format | the chip's look, left from the first walk | two-presses-then-diagram-chosen-markdown-off.png | markdown pressed from Master shows Off (its chip drawn not pressed); pressed again it shows On | MEETS (the command part met in the first walk) |
| Refuse a format press no chip stands for | | | met in the first walk | MEETS |
| Start a format chosen by its chip where the change log stands; Pass the edits another fidelity wrote in the same story test | | | domain behaviour with no screen: the story test holds them (12 pass) | not on a screen |

Discrepancy, settled by the lead 2026-12-19: the scenario "Keep two format presses" named the chat bar for the Person's press; the walk pressed the guidance panel's chip, which reaches the same session operation, so its When now names the guidance panel (step.rename).

Put back after the walk: Implementation only, code Off, markdown the master at Discovery (session.json chips as before, version 308), the Knowledge Graph the parent, the File Explorer on Folders, DDD off, Cdd tool on.
