---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Act On Files From File Menu

Map: [story-map.md](../../../.context/story-map.md#e-act-on-files-from-file-menu). Acceptance tests: `space/session/files/session_files_spec.py` (delete, every file in the session's folders), `space/session/validation/changed_artifact_spec.py` (validate a folder), `space/kanban/report_within_spec.py` (violations of a path), `space/session/practices/practice_session_output_spec.py` (add to a practice) for what the session answers; `harness/files_app/app/files/file-menu.spec.ts` for what only the page shows.

Requested (the person, 2026-11-26): "a right-click menu on the file viewer's folder/file tree, on files and folders": Delete, Validate, Display violations, and Add to practice ▸ with the session's practices. The menu already offers Add to chat context and Open in the file browser ([Open File In File Browser](../review-files-in-files-app/review_files_in_files_app_story.test.md#story-open-file-in-file-browser)).

### Domain terms

- root: a file or a folder a practice's fidelity reads and writes under, kept in session.json relative to the folder the session works in (`FidelitySessionOutput.roots`). A practice holds many; only the folder it writes its documents under (`PracticeSessionOutput.choose_root`) must be a folder. The person (2026-11-26): "practice roots can take multiple folders and files; all folders and files get added to the whole of the practice at the point where added."
- the session's roots: the folder the session works in, and every root its practices write under (`SessionFiles.in_root`).

## Story: Validate File Or Folder From File Menu

#### Scenario: Validate a file a fidelity declares

*Given* the session shows Stories' story map, which declares *.context/story-map.md*
*When* the Person right-clicks *story-map.md* and chooses *Validate*
*Then* the session runs the story map's graph rules on it (`session.check_changed_artifact`), saving a report and logging its validate line
*And* the page says which fidelities checked it

#### Scenario: Validate a folder

*Given* the folder *story_tests/checkout* holds scenario files the Stories scenarios fidelity declares
*When* the Person validates *story_tests/checkout*
*Then* each fidelity declaring a file in it validates the folder

#### Scenario: Say so when nothing declares the file

*Given* no fidelity the session shows declares *notes.md*
*When* the Person validates it
*Then* the page says no fidelity the session shows declares *notes.md*

## Story: Display Violations Of File Or Folder

#### Scenario: Show the rules a file breaks

*Given* the story map's latest report finds *verb-noun-format* broken at *.context/story-map.md* line 12
*When* the Person right-clicks *story-map.md* and chooses *Display violations*
*Then* the page shows *verb-noun-format* with the violation at line 12 (`ticket.violations_of`)
*When* the Person presses the violation
*Then* *story-map.md* opens at line 12

#### Scenario: Show the rules broken in a folder

*Given* violations in two files of *story_tests/checkout* and one in *.context/story-map.md*
*When* the Person displays the violations of *story_tests/checkout*
*Then* only the two files' violations show

#### Scenario: Say so when nothing is broken

*Given* no report finds a rule broken in *notes.md*
*When* the Person displays its violations
*Then* the page says no rule is broken in *notes.md*
