---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Diagnose And Align Session Formats

Requested 2026-11-20, the person: "we need a diagnose and align button that goes on context viewer through graph and selected stages, fidelities, formats and determines gaps and then syncs, failures can be fixed; check graphs for alignment; check callouts match".

Decided in the code, since the request leaves it open (`cdd_guidance/align/format_alignment.py`): a missing file is rendered from the fidelity's leading format, its first chosen document format; a file that lacks what another holds is rendered from the one that holds more; two files that each hold something the other lacks are a person's decision, and while they conflict no file of that document is rendered.

##### Example: fill-cart

The session fill-cart works on Stories alone, with markdown, drawio and whiteboard chosen for its story map. Its story map `.context/story-map.md` holds the epic Fill Cart, the sub-epic Review Cart, and the stories Change Cart Line Quantity and Remove Cart Line.

#### Scenario: Report a chosen format whose file is missing

*Given* the session ++fill-cart++ has written its story map as markdown alone
*When* the Person diagnoses the session's formats
*Then* the diagnosis reports `.context/story-map.drawio` as a missing file, aligned from `.context/story-map.md`
*And* the diagnosis reports `.context/story-map.whiteboard` as a missing file, aligned from `.context/story-map.md`

#### Scenario: Render the missing formats

*Given* the session ++fill-cart++ has written its story map as markdown alone
*When* the Person aligns the session's formats
*Then* the alignment renders `.context/story-map.drawio` and `.context/story-map.whiteboard` from `.context/story-map.md`
*And* the alignment says the whiteboard still goes on its board in Claude
*And* the diagnosis afterwards holds no gap

#### Scenario: Name the nodes and edges one format lacks

*Given* the session ++fill-cart++ has its story map written in every chosen format
*And* the card of the story Remove Cart Line was dropped from `.context/story-map.drawio`
*When* the Person diagnoses the session's formats
*Then* the diagnosis reports that `.context/story-map.drawio` lacks Story 'Remove Cart Line' and the edge SubEpic 'Review Cart' decomposedInto Story 'Remove Cart Line', which `.context/story-map.md` holds
*And* the gap names `.context/story-map.md` as the file it is aligned from

#### Scenario: Align the format that lacks from the format that holds more

*Given* the session ++fill-cart++ has its story map written in every chosen format
*And* the card of the story Remove Cart Line was dropped from `.context/story-map.drawio`
*And* a person moved the card of the story Change Cart Line Quantity in the drawing
*When* the Person aligns the session's formats
*Then* `.context/story-map.drawio` draws Remove Cart Line again
*And* the card of Change Cart Line Quantity stays where the person put it
*And* the diagnosis afterwards holds no gap

#### Scenario: Leave formats that conflict to the person

*Given* the session ++fill-cart++ has its story map written in every chosen format
*And* the story Remove Cart Line was dropped from `.context/story-map.drawio` alone
*And* the story Change Cart Line Quantity was dropped from `.context/story-map.md` alone
*When* the Person diagnoses the session's formats
*Then* the diagnosis reports the two files as a conflict, naming what each holds alone, with no file to align from
*And* the diagnosis leaves `.context/story-map.md`, which lacks what the whiteboard holds, to the person too
*When* the Person aligns the session's formats
*Then* every file of the story map is left as it is

#### Scenario: Diagnose and align from the Files app

*Given* the session ++fill-cart++ has written its story map as markdown alone, and the Person has the Files app open on it
*When* the Person presses Diagnose
*Then* the Files app lists the two missing files as gaps, each marked as one Align closes
*When* the Person presses Align
*Then* the Files app lists `.context/story-map.drawio` and `.context/story-map.whiteboard` as rendered from `.context/story-map.md`
*And* the Files app says no gap is left

#### Scenario: Send a gap a render does not close to be fixed

*Given* the Files app shows a gap that waits for a person, or a failure the alignment met
*When* the Person presses Fix on it
*Then* the failure band shows it in the session's own words with the file it is in, where its Fix sends it to the chat as [Send Failure To Be Fixed](../../../manage-cdd-through-guidance-panel/show-and-fix-errors/send-error-to-chat-to-fix/send_error_to_chat_to_fix_story.test.md#story-send-error-to-chat-to-fix) describes
