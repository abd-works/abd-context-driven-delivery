---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Filter Files In Files App

Map: [story-map.md](../../../.context/story-map.md#e-filter-files-in-files-app). Acceptance tests: `space/session/practices/practice_session_output_spec.py` and `space/kanban/kanban_tools_spec.py` for what the session answers; `harness/files_app/app/files/file-bar.spec.ts` for what only the page shows. The other scenarios of this epic are in [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md).

### Domain terms

- design canvas: a Claude Design canvas the UX mockup writes as files, one numbered version after another, under the UX root's `design-canvas/` folder (`design-canvas/version-N/project/canvas.json`); `design-canvas/versions.json` keeps the link each version was published at (`harness/design_canvas/versions.py` *CanvasVersions*).
- format group: the formats a filter chip stands for (`harness/markdown/format.py` `Format.GROUPS`): canvas is `claude_design`, drawn ▦.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md#example-another-project) names it.

## Story: Keep Folders Open In Files App

Requested (the person, 2026-12-02): "we should only open top level folders by default - and remember open and closed state of folders when changing the filter"; "when you open a folder reveal its immediate children not the whole tree expanded". Seen live on pml-web's main session the same day: All files opened all 515 of its folders, and opening one showed every folder under it open. Browser test: `keep-folders-open-in-files-app.story.ui_e2e_spec.py`; unit: `harness/files_app/app/files/file-bar.spec.ts`.

#### Scenario: Open on All files, changed work in orange

*Given* the branch of ticket checkout-flow changed *space/kanban/ticket.py*
*When* the Person opens the Files app on checkout-flow
*Then* All files is the scope shown
*And* *space/kanban*, the top folder holding the changed file, shows in orange

#### Scenario: Show only the top folders, each closed, as the tree shows

Corrected by the person (2026-12-02): every folder starts closed, so All files shows only the top folders, as their screenshot of *src* and *tests/.context* both closed shows.

*Given* the session of ticket design-review lists files in the top folder *design*, and in the folders inside it *design/.context* and *design/ux/design-canvas*
*When* the file bar shows All files in their folders
*Then* *design* is closed
*And* *design/.context* and *design/ux/design-canvas* do not show

#### Scenario: Open a folder one level

*Given* *design* is closed, holding the folders *design/.context* and *design/ux/design-canvas*
*When* the Person opens *design*
*Then* *design* is open, showing *design/ux/design-canvas* closed

#### Scenario: Keep each folder open or closed when the filter changes

*Given* the Person opened *design*, and opened *design/.context* and closed it again
*When* the Person lists This session, then All files again
*Then* *design/.context* is still closed and *design* still open
*And* *design/ux/design-canvas*, which the Person never opened, is still closed

#### Scenario: Keep a folder open when the filter shows it apart from the folder it held alone

*Given* the Person opened *design/ux/design-canvas/version-1/project*, shown as one row because *design/ux/design-canvas* held nothing else
*When* a filter lists *design/ux/design-canvas/versions.json* too, so the two folders show as rows of their own
*Then* *design/ux/design-canvas* is open

## Story: Filter Files By Format In Files App

Requested 2026-11-16, the person: "Make sure design canvas is a filter option for UX, and that if selected a design canvas entry appears in the folder tree at the location where design canvas files / pointers live locally."

#### Scenario: Offer the canvas format while UX is on

*Given* the session of ticket checkout-flow has UX on and its Specification stage selected
*When* the Files app shows its format chips
*Then* the canvas chip ▦ is among them, standing for claude_design, because the UX mockup writes a design canvas

#### Scenario: Show a design canvas in its design-canvas folder

*Given* the UX root of checkout-flow holds `design-canvas/version-2/project/canvas.json`, published at its link in `design-canvas/versions.json`
*And* the canvas chip ▦ is selected
*When* the file bar shows its files in their folders
*Then* the design canvas is listed by the title it is published under, such as ux-mockup.version-2, in the `design-canvas` folder, beside `versions.json`, not three folders down in `version-2/project`
*And* pressing it opens the design canvas at its link in a tab of its own, not the text of `canvas.json`

##### Example: another project

*Given* the Files app is opened on ++another project++, whose design-review session holds `design/ux/design-canvas/version-1/project/canvas.json`, published at its link in `design/ux/design-canvas/versions.json`
*When* the file bar lists design-review's UX mockup and story map files
*Then* the design canvas is listed by the title it is published under, ux-mockup.version-1, marked as a design canvas
*And* pressing it opens the design canvas at the link that project keeps, not the text of `canvas.json`

#### Scenario: List the canvas a session folder or the root holds

*Given* the session's root holds a published design canvas the UX mockup does not name, such as one under a finished session's folder
*When* the Files app lists every file under the session's root
*Then* the canvas's `canvas.json` is listed with the link it is published at, so it opens as the design canvas there too

#### Scenario: A format press made while the list is read again is still made

Found by the hardening regression run, 2026-11-26 (`bolt-2-format-press-dropped-while-list-read-again.md`).

*Given* the Files app is reading the list again for a selection it was given, as it does as it opens or after a chip is pressed on the chat bar, and says it is filtering by the new selection
*When* the Person presses the markdown chip
*Then* the session's selection has markdown chosen, and the markdown chip shows selected
*And* a second press while the Person's own press is still filtering starts no second change

## Story: List Every File In Session Folders

Requested (the person, 2026-11-26): an "All files" scope button, placed before the file bar's ▤ and Δ scope buttons, that shows every file and folder in the session's folders, "everything that is there, not only the files the fidelities name or the changed ones". Corrected by the person (2026-12-02): "all files should respect practice filters": All files shows a file in a format selected when it belongs to a fidelity listed, and a file no fidelity declares only while no practice is selected (`SessionFiles.listed_by`, the rule `ticket.root_files` follows). Browser test: `list-all-files-for-selection.story.ui_e2e_spec.py`.

#### Scenario: List every file in the session's folders

*Given* the session works in *board*, and Stories writes under *board/.context* and *story_tests/checkout*
*And* *board/notes.txt* is a file no fidelity declares
*And* no practice is selected
*When* the Person lists all files, pressing *All files*, the first of the scope buttons
*Then* the session reads every file under *board* and under *story_tests/checkout*, *notes.txt* among them (`session.all_files`)
*And* each says whether the stages, practices and formats selected list it, so the file bar shows the files they list
*And* with no practice selected they list every one of them, so the file bar lists each file once, *notes.txt* and *board/.context/story-map.md* among them

#### Scenario: Leave out the files of a practice turned off

Found live on pml-web's main session (2026-12-02): with Stories and DDD on and UX, Clean Engineering and BDD off, All files still listed *.claude*, *agents*, *src*, *tests* and root files such as *package.json*.

*Given* the session of ticket checkout-flow has Stories and Clean Engineering on, and UX, DDD and BDD off
*And* its project holds the story test *delete-ticket.story.shared.py*, the design canvas *design/ux/design-canvas/version-1/project/canvas.json* and *README.md*, a file no fidelity declares
*When* the Files app opens on All files
*Then* the file bar lists the story test, a file of Stories
*And* it leaves out the design canvas, a file of UX, a practice turned off
*And* it leaves out *README.md*, a file no fidelity declares, while a practice is selected

#### Scenario: List each file once when roots overlap

*Given* *board/.context* is a root inside *board*, the folder the session works in
*When* the Person lists all files
*Then* each file under *board/.context* is listed once

#### Scenario: Leave out what git ignores

*Given* *board/node_modules* is ignored by git
*When* the Person lists all files
*Then* no file under *board/node_modules* is listed

#### Scenario: List no file through a link

*Given* *board/link-in* is a link to *board/drafts*, and *board/link-out* a link to *outside*, outside every root
*When* the Person lists all files
*Then* each file in *board/drafts* is listed once, under *board/drafts*
*And* no file in *outside* is listed

#### Scenario: Leave out what a change to session.json leaves beside it

*Given* a *session.json* under the session's roots has its lock file beside it
*When* the Person lists all files
*Then* the lock file is not listed

#### Scenario: Keep listing when git's own folder is a root

*Given* an older session.json keeps *.git* as a root of a practice
*When* the Person lists all files
*Then* the files of the session's other roots are listed, and nothing from *.git*

#### Scenario: Go back to the selected files

*Given* the Person listed all files
*When* the Person presses ▤ All session files
*Then* the file bar lists again only the files the stages, practices and formats selected
