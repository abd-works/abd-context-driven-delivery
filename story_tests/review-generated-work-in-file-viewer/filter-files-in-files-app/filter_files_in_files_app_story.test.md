---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Filter Files In Files App <!-- id:ep-zw4tie -->

Map: [story-map.md](../../../.context/story-map.md#e-filter-files-in-files-app). Acceptance tests: `space/session/practices/practice_session_output_spec.py` and `space/kanban/kanban_tools_spec.py` for what the session answers; `harness/files_app/app/files/file-bar.spec.ts` for what only the page shows. The other scenarios of this epic are in [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md).

### Domain terms

- design canvas: a Claude Design canvas the UX mockup writes as files, one numbered version after another, under the UX root's `design-canvas/` folder (`design-canvas/version-N/project/canvas.json`); `design-canvas/versions.json` keeps the link each version was published at (`harness/design_canvas/versions.py` *CanvasVersions*).
- format group: the formats a filter chip stands for (`harness/markdown/format.py` `Format.GROUPS`): canvas is `claude_design`, drawn ▦.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md#example-another-project) names it.

## Story: Keep Folders Open In Files App <!-- id:st-f7zzv4 -->

Requested (the person, 2026-12-02): "we should only open top level folders by default - and remember open and closed state of folders when changing the filter"; "when you open a folder reveal its immediate children not the whole tree expanded". Seen live on pml-web's main session the same day: All files opened all 515 of its folders, and opening one showed every folder under it open. Browser test: `keep-folders-open-in-files-app.story.ui_e2e_spec.py`; unit: `harness/files_app/app/files/file-bar.spec.ts`.

#### Scenario: Open on All files, changed work in orange <!-- id:sc-ei73jf -->

*Given* the branch of ticket checkout-flow changed *space/kanban/ticket.py* <!-- id:st-ifftkw -->
*When* the Person opens the Files app on checkout-flow <!-- id:st-75emtz -->
*Then* All files is the scope shown <!-- id:st-msvnpe -->
*And* *space/kanban*, the top folder holding the changed file, shows in orange <!-- id:st-6jrj3l -->

#### Scenario: Show only the top folders, each closed, as the tree shows <!-- id:sc-1xmz3j -->

Corrected by the person (2026-12-02): every folder starts closed, so All files shows only the top folders, as their screenshot of *src* and *tests/.context* both closed shows.

*Given* the session of ticket design-review lists files in the top folder *design*, and in the folders inside it *design/.context* and *design/ux/design-canvas* <!-- id:st-nlug3b -->
*When* the file bar shows All files in their folders <!-- id:st-61ia7n -->
*Then* *design* is closed <!-- id:st-xnhmbl -->
*And* *design/.context* and *design/ux/design-canvas* do not show <!-- id:st-6aowf7 -->

#### Scenario: Open a folder one level <!-- id:sc-wt4zv1 -->

*Given* *design* is closed, holding the folders *design/.context* and *design/ux/design-canvas* <!-- id:st-ibyv58 -->
*When* the Person opens *design* <!-- id:st-6f2uwv -->
*Then* *design* is open, showing *design/ux/design-canvas* closed <!-- id:st-f6v0rf -->

#### Scenario: Keep each folder open or closed when the filter changes <!-- id:sc-npwoku -->

*Given* the Person opened *design*, and opened *design/.context* and closed it again <!-- id:st-jgv5gt -->
*When* the Person lists This session, then All files again <!-- id:st-qoj78a -->
*Then* *design/.context* is still closed and *design* still open <!-- id:st-4dy6jz -->
*And* *design/ux/design-canvas*, which the Person never opened, is still closed <!-- id:st-qreywe -->

#### Scenario: Keep a folder open when the filter shows it apart from the folder it held alone <!-- id:sc-pghs93 -->

*Given* the Person opened *design/ux/design-canvas/version-1/project*, shown as one row because *design/ux/design-canvas* held nothing else <!-- id:st-ve427a -->
*When* a filter lists *design/ux/design-canvas/versions.json* too, so the two folders show as rows of their own <!-- id:st-a7lh2y -->
*Then* *design/ux/design-canvas* is open <!-- id:st-16ubci -->

## Story: Filter Files By Format In Files App <!-- id:st-5j3s6b -->

Requested 2026-11-16, the person: "Make sure design canvas is a filter option for UX, and that if selected a design canvas entry appears in the folder tree at the location where design canvas files / pointers live locally."

#### Scenario: Offer the canvas format while UX is on <!-- id:sc-9ocrt7 -->

*Given* the session of ticket checkout-flow has UX on and its Specification stage selected <!-- id:st-vcl2yw -->
*When* the Files app shows its format chips <!-- id:st-8h23wi -->
*Then* the canvas chip ▦ is among them, standing for claude_design, because the UX mockup writes a design canvas <!-- id:st-whsai7 -->

#### Scenario: Show a design canvas in its design-canvas folder <!-- id:sc-vh52g0 -->

*Given* the UX root of checkout-flow holds `design-canvas/version-2/project/canvas.json`, published at its link in `design-canvas/versions.json` <!-- id:st-a1lhcl -->
*And* the canvas chip ▦ is selected <!-- id:st-rdde72 -->
*When* the file bar shows its files in their folders <!-- id:st-e0wc4k -->
*Then* the design canvas is listed by the title it is published under, such as ux-mockup.version-2, in the `design-canvas` folder, beside `versions.json`, not three folders down in `version-2/project` <!-- id:st-7qg7bw -->
*And* pressing it opens the design canvas at its link in a tab of its own, not the text of `canvas.json` <!-- id:st-clpb0b -->

##### Example: another project

*Given* the Files app is opened on ++another project++, whose design-review session holds `design/ux/design-canvas/version-1/project/canvas.json`, published at its link in `design/ux/design-canvas/versions.json` <!-- id:st-x1vbbw -->
*When* the file bar lists design-review's UX mockup and story map files <!-- id:st-lk5tnq -->
*Then* the design canvas is listed by the title it is published under, ux-mockup.version-1, marked as a design canvas <!-- id:st-0j8wzd -->
*And* pressing it opens the design canvas at the link that project keeps, not the text of `canvas.json` <!-- id:st-m278hr -->

#### Scenario: List the canvas a session folder or the root holds <!-- id:sc-a3lfd0 -->

*Given* the session's root holds a published design canvas the UX mockup does not name, such as one under a finished session's folder <!-- id:st-q4o8tv -->
*When* the Files app lists every file under the session's root <!-- id:st-vd9dlx -->
*Then* the canvas's `canvas.json` is listed with the link it is published at, so it opens as the design canvas there too <!-- id:st-g2az0l -->

#### Scenario: A format press made while the list is read again is still made <!-- id:sc-suxqxc -->

Found by the hardening regression run, 2026-11-26 (`bolt-2-format-press-dropped-while-list-read-again.md`).

*Given* the Files app is reading the list again for a selection it was given, as it does as it opens or after a chip is pressed on the chat bar, and says it is filtering by the new selection <!-- id:st-un2dbs -->
*When* the Person presses the markdown chip <!-- id:st-d2c8zs -->
*Then* the session's selection has markdown chosen, and the markdown chip shows selected <!-- id:st-5d8jlv -->
*And* a second press while the Person's own press is still filtering starts no second change <!-- id:st-0wggn3 -->

## Story: List Every File In Session Folders <!-- id:st-roscrt -->

Requested (the person, 2026-11-26): an "All files" scope button, placed before the file bar's ▤ and Δ scope buttons, that shows every file and folder in the session's folders, "everything that is there, not only the files the fidelities name or the changed ones". Corrected by the person (2026-12-02): "all files should respect practice filters": All files shows a file in a format selected when it belongs to a fidelity listed, and a file no fidelity declares only while no practice is selected (`SessionFiles.listed_by`, the rule `ticket.root_files` follows). Browser test: `list-all-files-for-selection.story.ui_e2e_spec.py`.

#### Scenario: List every file in the session's folders <!-- id:sc-iv5qjn -->

*Given* the session works in *board*, and Stories writes under *board/.context* and *story_tests/checkout* <!-- id:st-zpxp14 -->
*And* *board/notes.txt* is a file no fidelity declares <!-- id:st-vrmivt -->
*And* no practice is selected <!-- id:st-jqwb9w -->
*When* the Person lists all files, pressing *All files*, the first of the scope buttons <!-- id:st-f9nbat -->
*Then* the session reads every file under *board* and under *story_tests/checkout*, *notes.txt* among them (`session.all_files`) <!-- id:st-fwfebq -->
*And* each says whether the stages, practices and formats selected list it, so the file bar shows the files they list <!-- id:st-1mgfom -->
*And* with no practice selected they list every one of them, so the file bar lists each file once, *notes.txt* and *board/.context/story-map.md* among them <!-- id:st-49d8cp -->

#### Scenario: Leave out the files of a practice turned off <!-- id:sc-hahi1q -->

Found live on pml-web's main session (2026-12-02): with Stories and DDD on and UX, Clean Engineering and BDD off, All files still listed *.claude*, *agents*, *src*, *tests* and root files such as *package.json*.

*Given* the session of ticket checkout-flow has Stories and Clean Engineering on, and UX, DDD and BDD off <!-- id:st-qhh1z5 -->
*And* its project holds the story test *delete-ticket.story.shared.py*, the design canvas *design/ux/design-canvas/version-1/project/canvas.json* and *README.md*, a file no fidelity declares <!-- id:st-wua0i0 -->
*When* the Files app opens on All files <!-- id:st-a5lt81 -->
*Then* the file bar lists the story test, a file of Stories <!-- id:st-wtb9lr -->
*And* it leaves out the design canvas, a file of UX, a practice turned off <!-- id:st-fbo5eh -->
*And* it leaves out *README.md*, a file no fidelity declares, while a practice is selected <!-- id:st-trg2rx -->

#### Scenario: List each file once when roots overlap <!-- id:sc-bvdyqv -->

*Given* *board/.context* is a root inside *board*, the folder the session works in <!-- id:st-s99jca -->
*When* the Person lists all files <!-- id:st-rz835v -->
*Then* each file under *board/.context* is listed once <!-- id:st-uncfnw -->

#### Scenario: Leave out what git ignores <!-- id:sc-w82ito -->

*Given* *board/node_modules* is ignored by git <!-- id:st-tzzjfj -->
*When* the Person lists all files <!-- id:st-t2zi1o -->
*Then* no file under *board/node_modules* is listed <!-- id:st-xapf6t -->

#### Scenario: List no file through a link <!-- id:sc-6gw3xy -->

*Given* *board/link-in* is a link to *board/drafts*, and *board/link-out* a link to *outside*, outside every root <!-- id:st-quorp4 -->
*When* the Person lists all files <!-- id:st-isoqk2 -->
*Then* each file in *board/drafts* is listed once, under *board/drafts* <!-- id:st-2j2lgg -->
*And* no file in *outside* is listed <!-- id:st-9pf6ci -->

#### Scenario: Leave out what a change to session.json leaves beside it <!-- id:sc-pew8kb -->

*Given* a *session.json* under the session's roots has its lock file beside it <!-- id:st-v5outh -->
*When* the Person lists all files <!-- id:st-v2ja5t -->
*Then* the lock file is not listed <!-- id:st-pfbcpi -->

#### Scenario: Keep listing when git's own folder is a root <!-- id:sc-czalwr -->

*Given* an older session.json keeps *.git* as a root of a practice <!-- id:st-7kbs70 -->
*When* the Person lists all files <!-- id:st-wil149 -->
*Then* the files of the session's other roots are listed, and nothing from *.git* <!-- id:st-g10455 -->

#### Scenario: Go back to the selected files <!-- id:sc-5lozza -->

*Given* the Person listed all files <!-- id:st-56dnhw -->
*When* the Person presses ▤ All session files <!-- id:st-s92p8e -->
*Then* the file bar lists again only the files the stages, practices and formats selected <!-- id:st-zh9um2 -->
