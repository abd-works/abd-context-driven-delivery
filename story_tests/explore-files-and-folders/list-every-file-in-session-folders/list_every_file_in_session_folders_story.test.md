---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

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
