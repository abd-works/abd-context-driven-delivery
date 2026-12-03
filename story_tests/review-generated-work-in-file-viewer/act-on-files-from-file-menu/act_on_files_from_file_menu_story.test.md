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

## Story: Delete File Or Folder From File Menu <!-- id:st-a92zoo -->

#### Scenario: Delete a file after confirming <!-- id:sc-43att5 -->

*Given* the Files app lists *board/.context/notes.md*, under the session's roots <!-- id:st-7q3uee -->
*When* the Person right-clicks *notes.md* and chooses *Delete* <!-- id:st-v6xiro -->
*Then* the page asks *Delete board/.context/notes.md? This cannot be undone.* <!-- id:st-bo9ci1 -->
*When* the Person confirms <!-- id:st-12khc4 -->
*Then* the session deletes *board/.context/notes.md* (`session.delete_file`) <!-- id:st-31ued2 -->
*And* the file list is read again, without it <!-- id:st-vzx2od -->

#### Scenario: Keep the file when the Person does not confirm <!-- id:sc-luv24d -->

*Given* the page asks to confirm deleting *notes.md* <!-- id:st-tdtabq -->
*When* the Person cancels <!-- id:st-poe8l3 -->
*Then* nothing is deleted and the menu closes <!-- id:st-4ovr2g -->

#### Scenario: Delete a folder and every file in it <!-- id:sc-xeoem9 -->

*Given* the folder *board/drafts* holds two files <!-- id:st-fcf6x4 -->
*When* the Person deletes *board/drafts* from its menu and confirms <!-- id:st-wxl9m5 -->
*Then* the folder and both files are gone <!-- id:st-0f3wya -->

#### Scenario: Delete a link, keeping what it points to <!-- id:sc-fvf48g -->

*Given* *board/link-in* is a link (a junction on Windows) to the folder *board/drafts*, which holds two files <!-- id:st-kipulp -->
*When* the Person deletes *board/link-in* from its menu and confirms <!-- id:st-ifv2tc -->
*Then* the link is gone, and the session answers *board/link-in* <!-- id:st-nxayu1 -->
*And* *board/drafts* and both its files stay <!-- id:st-nasxz8 -->

#### Scenario: Keep what a link in a deleted folder points to <!-- id:sc-h0tky6 -->

*Given* the folder *board/drafts* holds a link to the folder *outside*, outside every root <!-- id:st-mwejra -->
*When* the Person deletes *board/drafts* and confirms <!-- id:st-pcjp64 -->
*Then* *board/drafts* is gone, and every file in *outside* stays <!-- id:st-fmxjru -->

#### Scenario Outline: Refuse what may not be deleted <!-- id:sc-amhtt9 -->

*Given* the session works in *board* <!-- id:st-wm2nan -->
*When* the Person deletes <path> <!-- id:st-8oj99g -->
*Then* the session refuses it with <refusal>, and nothing is deleted <!-- id:st-gdnsku -->
*And* the chat that opened the Files app is told *<path> was not deleted*, with the reason <!-- id:st-vnlszp -->

| path | refusal |
|---|---|
| notes.md, outside the session's roots | PathOutsideRootsError |
| board, a root itself | RootDeleteRefused |
| board/deep, a folder holding the root board/deep/nested/root a person added | RootDeleteRefused, naming the root it holds |
| board/notes.md, a file a person added to a practice | RootDeleteRefused, saying it is a file a practice reads as a root |
| .sessions/checkout-flow/session.json | SessionRecordWriteRefused |
| .sessions/checkout-flow, the folder holding session.json | SessionRecordWriteRefused |
| board/.git/config | VersionControlPathRefused |
| board/vendor, a folder holding a nested repository's .git | VersionControlPathRefused, naming the .git folder it holds |
| board/ro, a folder holding a read-only file | ReadOnlyDeleteRefused, naming the read-only file |
| board/missing.md, not there | NamedPathNotFoundError |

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

## Story: Add File Or Folder To Practice <!-- id:st-rcbfkr -->

#### Scenario: Add a folder to a practice <!-- id:sc-tf1sar -->

*Given* the session's practices are Stories, DDD and Clean Engineering <!-- id:st-gdg4h1 -->
*When* the Person right-clicks *story_tests/checkout* and points at *Add to practice* <!-- id:st-eg7lko -->
*Then* a submenu lists Stories, DDD and Clean Engineering <!-- id:st-wxqo7x -->
*When* the Person chooses Stories <!-- id:st-exe4lh -->
*Then* *story_tests/checkout* is a root of each Stories fidelity beside the roots it had (`practice-session-output.add_root`), kept in session.json <!-- id:st-2c03t8 -->
*And* the page says *story_tests/checkout added to Stories* <!-- id:st-iuzeak -->

#### Scenario: Add a file to a practice <!-- id:sc-g707fq -->

*Given* *c/vb/hr/e/story-1.md* is a file deep in the project <!-- id:st-s35ed7 -->
*When* the Person adds *story-1.md* to Stories <!-- id:st-veln68 -->
*Then* the file itself is a root of each Stories fidelity (`practice-session-output.add_root`) <!-- id:st-g45mjx -->
*And* the file bar shows *story-1.md* at its top, under its own name (`PracticeSessionOutput.added_roots`) <!-- id:st-2oga52 -->

#### Scenario: Show an added folder at the top of the file bar <!-- id:sc-0two9h -->

*Given* the Person added *src/orders/refund* to Clean Engineering <!-- id:st-tuodqp -->
*When* the file bar shows its files in their folders <!-- id:st-6ac2v3 -->
*Then* *refund* is a folder at the top of the tree, holding the files under *src/orders/refund* <!-- id:st-07hdje -->

#### Scenario: Refuse a path outside the project <!-- id:sc-io9uqo -->

*When* a path outside the project is added to a practice <!-- id:st-b92kij -->
*Then* the session refuses it with OutputRootRefused, and session.json is unchanged <!-- id:st-zta8eb -->

#### Scenario: Refuse git's own folder <!-- id:sc-2eu9kr -->

*When* *.git*, or a path inside it, is added to a practice <!-- id:st-xgdz5n -->
*Then* the session refuses it with OutputRootRefused, saying it holds git's own record, and session.json is unchanged <!-- id:st-x75hc4 -->

#### Scenario: Refuse a root the practice already has <!-- id:sc-v47h9e -->

*Given* *board/.context* is a root of every Stories fidelity <!-- id:st-97xwos -->
*When* the Person adds *board/.context* to Stories <!-- id:st-7cac31 -->
*Then* the session refuses it with OutputRootRefused, saying *board/.context is already a root of Stories* <!-- id:st-jdij08 -->
*And* the page says *board/.context was not added to Stories*, with that reason, and session.json is unchanged <!-- id:st-tqb6wo -->

#### Scenario: Name the project's top folder added as a root <!-- id:sc-smramv -->

*Given* the session works in *board* <!-- id:st-etbp40 -->
*When* the Person adds the project's top folder to Stories <!-- id:st-it90yu -->
*Then* the practice's added roots name it *.* (`PracticeSessionOutput.added_roots`), never an empty name <!-- id:st-282thp -->
