---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Act On Files From File Menu <!-- id:ep-x5mxek -->

Map: [story-map.md](../../../.context/story-map.md#e-act-on-files-from-file-menu). Acceptance tests: `space/session/files/session_files_spec.py` (delete, every file in the session's folders), `space/session/validation/changed_artifact_spec.py` (validate a folder), `space/kanban/report_within_spec.py` (violations of a path), `space/session/practices/practice_session_output_spec.py` (add to a practice) for what the session answers; `harness/files_app/app/files/file-menu.spec.ts` for what only the page shows.

Requested (the person, 2026-11-26): "a right-click menu on the file viewer's folder/file tree, on files and folders": Delete, Validate, Display violations, and Add to practice ▸ with the session's practices. The menu already offers Add to chat context and Open in the file browser ([Open File In File Browser](../review-files-in-files-app/review_files_in_files_app_story.test.md#story-open-file-in-file-browser)).

### Domain terms

- root: a file or a folder a practice's fidelity reads and writes under, kept in session.json relative to the folder the session works in (`FidelitySessionOutput.roots`). A practice holds many; only the folder it writes its documents under (`PracticeSessionOutput.choose_root`) must be a folder. The person (2026-11-26): "practice roots can take multiple folders and files; all folders and files get added to the whole of the practice at the point where added."
- the session's roots: the folder the session works in, and every root its practices write under (`SessionFiles.in_root`).

## Story: Validate File Or Folder From File Menu <!-- id:st-q2ybob -->

#### Scenario: Validate a file a fidelity declares <!-- id:sc-0eqta6 -->

*Given* the session shows Stories' story map, which declares *.context/story-map.md* <!-- id:st-ggurei -->
*When* the Person right-clicks *story-map.md* and chooses *Validate* <!-- id:st-j4qoq4 -->
*Then* the session runs the story map's graph rules on it (`session.check_changed_artifact`), saving a report and logging its validate line <!-- id:st-vzxgtr -->
*And* the page says which fidelities checked it <!-- id:st-sehp49 -->

#### Scenario: Validate a folder <!-- id:sc-hx4ffj -->

*Given* the folder *story_tests/checkout* holds scenario files the Stories scenarios fidelity declares <!-- id:st-hr02ge -->
*When* the Person validates *story_tests/checkout* <!-- id:st-mqs1kh -->
*Then* each fidelity declaring a file in it validates the folder <!-- id:st-a16jf2 -->

#### Scenario: Say so when nothing declares the file <!-- id:sc-2l009v -->

*Given* no fidelity the session shows declares *notes.md* <!-- id:st-trc80i -->
*When* the Person validates it <!-- id:st-c2vc4j -->
*Then* the page says no fidelity the session shows declares *notes.md* <!-- id:st-01c6tu -->

## Story: Display Violations Of File Or Folder <!-- id:st-y6ue7g -->

#### Scenario: Show the rules a file breaks <!-- id:sc-5at0ai -->

*Given* the story map's latest report finds *verb-noun-format* broken at *.context/story-map.md* line 12 <!-- id:st-5dykyq -->
*When* the Person right-clicks *story-map.md* and chooses *Display violations* <!-- id:st-49le0e -->
*Then* the page shows *verb-noun-format* with the violation at line 12 (`ticket.violations_of`) <!-- id:st-lw5xeu -->
*When* the Person presses the violation <!-- id:st-fr4wx4 -->
*Then* *story-map.md* opens at line 12 <!-- id:st-2mlv7u -->

#### Scenario: Show the rules broken in a folder <!-- id:sc-qlt2xc -->

*Given* violations in two files of *story_tests/checkout* and one in *.context/story-map.md* <!-- id:st-jkrdci -->
*When* the Person displays the violations of *story_tests/checkout* <!-- id:st-4feczx -->
*Then* only the two files' violations show <!-- id:st-vh0ta9 -->

#### Scenario: Say so when nothing is broken <!-- id:sc-1fo7to -->

*Given* no report finds a rule broken in *notes.md* <!-- id:st-7wg096 -->
*When* the Person displays its violations <!-- id:st-brkhyy -->
*Then* the page says no rule is broken in *notes.md* <!-- id:st-8dvg1s -->
