---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: List Files In File Explorer

Map: [story-map.md](../../../.context/story-map.md#e-list-files-in-file-explorer). Acceptance tests: `space/session/practices/practice_session_output_spec.py` and `space/kanban/kanban_tools_spec.py` for what the session answers; `panel/apps/guidance_panel/shared/files/file-bar.spec.ts` for what only the page shows. The other scenarios of this epic are in [review_files_in_files_app_story.test.md](../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md).

### Domain terms

- design canvas: a Claude Design canvas the UX mockup writes as files, one numbered version after another, under the UX root's `design-canvas/` folder (`design-canvas/version-N/project/canvas.json`); `design-canvas/versions.json` keeps the link each version was published at (`harness/design_canvas/versions.py` *CanvasVersions*).
- format group: the formats a filter chip stands for (`harness/markdown/format.py` `Format.GROUPS`): the diagram chip, drawn ◇, stands for `drawio`, `miro` and `claude_artifact`, and the UX mockup's design canvas is its `claude_artifact` (CDR 0006).

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

## Story: Keep Folders Open In Files App

Requested (the person, 2026-12-02): "we should only open top level folders by default - and remember open and closed state of folders when changing the filter"; "when you open a folder reveal its immediate children not the whole tree expanded". Seen live on pml-web's main session the same day: All files opened all 515 of its folders, and opening one showed every folder under it open. Browser test: `keep-folders-open-in-files-app.story.ui_e2e_spec.py`; unit: `panel/apps/guidance_panel/shared/files/file-bar.spec.ts`.

#### Scenario: Open on Session files, changed work in orange

*Given* ticket checkout-flow's *space/kanban/ticket.py* changed since its last commit
*When* the Person opens the Files app on checkout-flow
*Then* Session files are shown, those of the chosen practices, stages, fidelities and formats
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

## Story: List Every File In Session Folders

Requested (the person, 2026-11-26): an "All files" scope button, placed before the file bar's ▤ and Δ scope buttons, that shows every file and folder in the session's folders, "everything that is there, not only the files the fidelities name or the changed ones". Defined by the person (2026-12-05), replacing the correction of 2026-12-02 that All files should respect practice filters: All files is every file under the session's root and its child folders, with no other filter; the practice, fidelity and format filters apply from Session files onwards (`session.all_files`, *SessionFiles.every_one_by* with *FileListing.of_any*). Browser test: `list-all-files-for-selection.story.ui_e2e_spec.py`.

#### Scenario: List every file in the session's folders

*Given* the session works in *board*, and Stories writes under *board/.context* and *story_tests/checkout*
*And* *board/notes.txt* is a file no fidelity declares
*And* no practice is selected
*When* the Person lists all files, pressing *All files*, the first of the scope buttons
*Then* the session reads every file under *board* and under *story_tests/checkout*, *notes.txt* among them (`session.all_files`)
*And* the file bar lists every one of them, whatever stages, practices and formats are selected
*And* it lists each file once, *notes.txt* and *board/.context/story-map.md* among them

#### Scenario: List the files of a practice turned off

The person's definition (2026-12-05): All files is every file under the session's roots, with no other filter; a practice turned off and a file no fidelity declares leave Session files and Changed, never All files.

*Given* the session of ticket checkout-flow has Stories and Clean Engineering on, and UX, DDD and BDD off
*And* its project holds the story test *delete-ticket.story.shared.py*, the design canvas *design/ux/design-canvas/version-1/project/canvas.json* and *README.md*, a file no fidelity declares
*When* the Files app opens on All files
*Then* the file bar lists the story test, a file of Stories
*And* it lists the design canvas, a file of UX, a practice turned off
  *And* it leaves out *README.md*, a file no fidelity declares, while a practice is selected  
*And* it lists *README.md*, a file no fidelity declares, while a practice is selected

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

#### Scenario: List only the files of the session's areas

*Given* the session's primary area of change holds the sub-epic *Fill Cart*, whose scenarios are in *story_tests/sell-books/fill-cart*  
*When* the Person presses ▤ All session files  
*Then* the file bar lists the story map, which names *Fill Cart*, and the files in *story_tests/sell-books/fill-cart*  
  *But* it lists no file in *story_tests/sell-books/pay*, a sub-epic no area holds  
*When* the Person presses All files  
*Then* the file bar lists every file in the session's folders, those in *story_tests/sell-books/pay* among them

## Story: Resize File Bar

Requested (the person, 2026-11-15): "can allow drag resize for folder pane in file viewer". Only the page shows it, so it has no step in the Python story tiers.

#### Scenario: Drag the file bar wider

*Given* the Files app shows its file bar at its usual width, 288 pixels
*When* the Person drags the line between the file bar and the open file to 420 pixels
*Then* the file bar is 420 pixels wide
*And* the next Files page this browser opens shows it 420 pixels wide

#### Scenario: Stop at the narrowest and widest widths

*Given* the Files app shows its file bar
*When* the Person drags the line to 20 pixels, then to 5000
*Then* the file bar stops at 160 pixels, then at 900
