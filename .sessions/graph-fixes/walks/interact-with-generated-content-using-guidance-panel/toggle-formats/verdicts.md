# Filter All UIs By Format > Toggle Formats (walk started, not finished)

Started by the AI, 2026-12-19, on the live app at 6173, session graph-fixes, in a tab of its own, from the person's choices (Implementation only, offering only the code chip, which was Off; Knowledge Graph Parent). Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-format/toggle-formats/toggle_formats_story.test.md. The story test passes, 12 examples (2026-12-19).

The robot stopped here because its context was full. What it saw so far, for the robot that finishes the walk:

| Scenario | What was done | Screenshot | Seen | Verdict so far |
|---|---|---|---|---|
| Make one chosen format the master | Discovery turned on (markdown Master, diagram and code Off), then the diagram chip pressed, with the Knowledge Graph the parent | kg-parent-diagram-pressed-alone-master.png | diagram became Master and markdown went Off: with a pane other than the File Explorer the parent, a format pressed takes the place of the others (PaneLayout.chooses_one_format, story map note of 2026-12-07) | Not yet judged. The scenario's Given has diagram and markdown both chosen, which only the File Explorer as the parent allows: walk it again with the File Explorer the parent. |
| Refuse a format press no chip stands for | session.toggle_guidance, part format, name drawio | | Refused: "the guidance selection offers no format 'drawio': it offers code"; nothing written | Meets (the stage was Implementation, so the only chip named is code). |
| Turn off a format chip that holds a fidelity's only format | Discovery on, markdown pressed off then on (session.toggle_guidance) | | The generate command lost "format=markdown" when markdown went off and had it again when markdown was pressed on; markdown came back as the Master at Discovery | Meets for the command; the chip's look was not checked in the page. |
| Keep two format presses made at the same moment; Set off the master a chosen stage does not offer; Start a format chosen by its chip where the change log stands; Pass the edits another fidelity wrote in the same story test | | | | Not walked. The last two are domain behaviour with no screen: the story test holds them. |

Put back after the walk: Discovery off, Implementation on, code Off, markdown the master at Discovery as it was (version 289).
