---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

Map: [story-map.md](../../../../.context/story-map.md#e-act-on-files-from-file-menu). Acceptance tests: `space/session/files/session_files_spec.py` (delete, every file in the session's folders), `space/session/validation/changed_artifact_spec.py` (validate a folder), `space/kanban/report_within_spec.py` (violations of a path), `space/session/practices/practice_session_output_spec.py` (add to a practice) for what the session answers; `panel/apps/guidance_panel/shared/files/file-menu.spec.ts` for what only the page shows.

Requested (the person, 2026-11-26): "a right-click menu on the file viewer's folder/file tree, on files and folders": Delete, Validate, Display violations, and Add to practice ▸ with the session's practices. The menu already offers Add to chat context and Open in the file browser ([Open File In File Browser](../../../review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md#story-open-file-in-file-browser)).

### Domain terms

- the session's roots: the folder the session works in, and each folder its practices read and write under, as the repository's `.context/config.json` names it or by the practice's default (`SessionFiles.in_root`).

## Story: Open Violations Window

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

#### Scenario: A fidelity's count opens its violations in the right panel

*Given* the guidance panel shows a count of 2 on the Stories story map's rules, for Manage Tickets and Remove Tickets, each an epic with a single child, while an older story map the session also lists, whose Run Old Layout holds a single child, is not read yet  
*When* the Person opens the story map's violations from that count  
*Then* the right panel opens at the right of the panes, the whole height under the guidance panel, listing the three violations of the story map's rules with their rule, file and lines, the older map read in turn, and the panes share the width it leaves  
*When* the Person closes the right panel  
*Then* the panes take the whole width again, and the count says 3, the violations the right panel listed

#### Scenario: The practice chip shows one count of the violations of every fidelity the Person chose

*Given* the Person chose the Discovery and Specification stages and the Stories practice, and the live graph holds 2 violations of the story map's rules and 1 of the scenarios' rules  
*When* the guidance panel shows the session  
*Then* the Stories chip shows one count, 3, the violations of the story map's and the scenarios' rules together, and no fidelity is drawn in the guidance panel with a chip or a count of its own  
  *And* the count is inside the Stories chip, beside its name, in the look every count of violations wears

#### Scenario: A count in the Knowledge Graph opens its practice's violations in the right panel

*Given* the Knowledge Graph app counts 3 violations on Stories, 2 of the story map's rules and 1 of the scenarios'  
*When* the Person presses the count on Stories in the Knowledge Graph app  
*Then* the right panel opens listing the 3 violations of every Stories fidelity the Person chose, each with its rule, file and lines

#### Scenario: Fix on a violation in the right panel sends it to the chat as a comment

*Given* the right panel lists the story map's violation of epic-has-more-than-one-child on Manage Tickets, and the guidance panel chose a chat for messages  
*When* the Person presses Fix on that violation  
*Then* the fix goes to the chosen chat as the session's comments go, a comment on the story map's lines of that rule sent through file-comments.fix, as the Kanban board's violations report and the Content Viewer's Fix rule send theirs, and the button says Sent to chat

#### Scenario: The right panel tells each file it reads while the report is read

*Given* the session lists two files of the Stories story map, *.context/story-map.md* and an older map, *harness/.context/stories/story-map.md*  
*When* the Person opens the story map's violations from its count  
*Then* while the session reads the report, the right panel is headed *Violations report* and lists each step the session tells, *Reading 1 of 2 files: .context/story-map.md* then *Reading 2 of 2 files: harness/.context/stories/story-map.md*  
  *And* once the report is read, the right panel is headed with the title the session gives it, *stories story map*
