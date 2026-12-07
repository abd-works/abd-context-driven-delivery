---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Review Fidelity Outputs On Board <!-- id:ep-x9xck6 -->

Changed (2026-11-21, design proposal 24, approved by the person): the board's own files panel is gone. Every press here opens the Files app (`harness/files_app`) on what it names: a fidelity's files, the session folder, the folder the session works in, or a file at a line. The tabs, the practice filters, the changed-files filter and the viewer the scenarios below describe are the Files app's now, and its own specs prove them (`story_tests/review-generated-work-in-file-viewer/review-files-in-files-app/`); the board's browser tier proves only the Files app's link each press opens (`review-fidelity-outputs.story.ui.spec.ts`), and the Python tiers what the cdd server lists.

## Story: List Ticket Files <!-- id:st-yhev2p -->

#### Scenario: List a fidelity's files with whether each exists <!-- id:sc-rdlkj1 -->

*Given* checkout-flow's story map .context/story-map.md is there and .context/story-map.drawio is not <!-- id:st-zuofy2 -->
*When* the Person lists checkout-flow's story_map files <!-- id:st-6loxg5 -->
*Then* the Files app shows a .context/story-map.md tab, as there <!-- id:st-iv1f72 -->
*But* no file of another fidelity shows <!-- id:st-mqkufk -->

#### Scenario: List every file of the fidelity, changed or not <!-- id:sc-bqgt3k -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits works on its own branch pet-visits <!-- id:st-uy95i6 -->
*And* its bdd behavior files are src/theirs_spec.py and src/mine_spec.py, and its branch added src/mine_spec.py <!-- id:st-2epyjv -->
*When* the Person lists pet-visits' bdd behavior files <!-- id:st-vigbex -->
*Then* the tabs show src/theirs_spec.py and src/mine_spec.py <!-- id:st-6pttpv -->

#### Scenario: Filter the tabs to the files the ticket's branch changed <!-- id:sc-v3ywwv -->

Intended (the person, 2026-11-12: "this is a filter eg a checkbox on the file viewer at the top where tabs are; you click only changed files listed"). Not built: today the list shows only the changed files, with no filter.

*Given* the tabs show pet-visits' bdd behavior files src/theirs_spec.py and src/mine_spec.py <!-- id:st-o4aqcr -->
*And* pet-visits' branch added src/mine_spec.py <!-- id:st-52tyr6 -->
*When* the Person filters the files to changed files only <!-- id:st-4mbnb6 -->
*Then* the tabs show src/mine_spec.py <!-- id:st-bjyypc -->
*But* no src/theirs_spec.py tab shows <!-- id:st-q0cwwl -->

#### Scenario: Clear the changed-files filter <!-- id:sc-us2ymr -->

*Given* the tabs show only pet-visits' changed file src/mine_spec.py <!-- id:st-g928cg -->
*When* the Person clears the changed-files filter <!-- id:st-i1zljm -->
*Then* the tabs show src/theirs_spec.py and src/mine_spec.py again <!-- id:st-qii0js -->

#### Scenario: List only what the ticket's branch changed <!-- id:sc-d0nikj -->

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/list-ticket-files/list_ticket_files_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* the [ticket](../../../.context/kanban-model.md#ticket--card) pet-visits works on the whole [repository](../../../.context/kanban-model.md#repo) on its own branch pet-visits <!-- id:st-crgs3t -->  
  *And* the repository holds src/theirs_spec.py and its branch added src/mine_spec.py <!-- id:st-jpqn6d -->  
*When* the Person lists pet-visits' bdd behavior files <!-- id:st-pe5abu -->  
*Then* the Files app lists src/mine_spec.py <!-- id:st-9283b0 -->  
  *But* src/theirs_spec.py is not listed <!-- id:st-u3yhp0 -->

#### Scenario: Say in a toast when the list cannot be read <!-- id:sc-e28xem -->

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/list-ticket-files/list_ticket_files_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* the board shows no ticket named no-such-ticket <!-- id:st-h7au5s -->  
*When* the Person lists no-such-ticket's story_map files <!-- id:st-6a8dcg -->  
*Then* a toast says cdd fidelity-progress.files failed: TicketNotFoundError: no ticket named 'no-such-ticket' on the board <!-- id:st-mn0amj -->  
  *But* no panel opens <!-- id:st-7yzazs -->

## Story: Browse Ticket Files By Practice <!-- id:st-d5hfp0 -->

Evidence:
- Observed (`file-views-view.tsx`): the folder mode of the Files app groups files under their folders. That grouping is replaced.
- Intended (the person, 2026-11-11, `.sessions/review-work-in-board-files/review-work-in-board-files.md`): files are grouped by the roots of the knowledge graph, such as each practice. A click selects a file.
- Requested (the person, 2026-11-12): "these are just filters on left; all files are shown in tabs above grouped by practice colored by practice color", then "just put the filter toggles on the top, it will waste less space". So the filters sit along the top with the tabs, and nothing is on the left.
- Requested (the person, 2026-11-12): "list a shortened form/image of each practice top to bottom on left side, filters preset when clicking files button in chat ui, user can toggle them; top has file tabs like now but colored to practice".

None of this is built. Confirmed (the person, 2026-11-12): the chat bar's Files button presets the filters to the practice the chat bar is on, "it works like it currently does".

#### Scenario: Show the practice filters and every file as a tab along the top <!-- id:sc-zg9o84 -->

*Given* the [session](../../../../space/kanban/.context/kanban-model.md#session) of [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow works on Stories and BDD <!-- id:st-gsalwz -->
*And* its Stories files are stories/story-map.md and stories/checkout_story.test.md, and its BDD file is src/order_spec.py <!-- id:st-7a998d -->
*When* the Person browses checkout-flow's files <!-- id:st-jibogm -->
*Then* the top of the Files app shows a Stories filter and a BDD filter, each by its short form <!-- id:st-3fwl7u -->
*And* the tabs below them show story-map.md and checkout_story.test.md together in Stories' color, then order_spec.py in BDD's color <!-- id:st-ga13b0 -->

#### Scenario: Preset the practice filters from the chat bar's Files button <!-- id:sc-olkl8n -->

*Given* the chat bar shows ticket checkout-flow at Stories scenarios <!-- id:st-zapxau -->
*When* the Person opens checkout-flow's files from the chat bar <!-- id:st-2kie6e -->
*Then* the Stories filter is on, and the tabs show story-map.md and checkout_story.test.md <!-- id:st-36ae3a -->
*But* the BDD filter is off, and no order_spec.py tab shows <!-- id:st-lhb2ve -->

#### Scenario: Turn a practice filter on <!-- id:sc-5ly2bf -->

*Given* checkout-flow's files show with only the Stories filter on <!-- id:st-f087ti -->
*When* the Person turns the BDD filter on <!-- id:st-tjfc0w -->
*Then* an order_spec.py tab shows in BDD's color, after the Stories tabs <!-- id:st-naf9x5 -->

#### Scenario: Select a tab to view its file <!-- id:sc-duenf1 -->

*Given* the tabs show story-map.md, checkout_story.test.md and order_spec.py <!-- id:st-1a0vub -->
*When* the Person selects the order_spec.py tab <!-- id:st-kr2z8x -->
*Then* the viewer shows src/order_spec.py <!-- id:st-23r4be -->

## Story: View Fidelity Files <!-- id:st-4chx4j -->

The Files app shows the practice filters and then every file, both along the top, each tab in its practice's color (the person, 2026-11-12; see Browse Ticket Files By Practice). The tabs never go away, so closing one needs no scenario.

#### Scenario: Open one tab per format, colored by its practice, generated or not <!-- id:sc-0ssj8r -->

*Given* checkout-flow's story map is .context/story-map.md and .context/story-map.drawio is not there <!-- id:st-5882ir -->
*When* the Person views checkout-flow's story_map files <!-- id:st-6irn4v -->
*Then* the tabs along the top show the story map's files, .context/story-map.md, .context/story-map.drawio and .context/story-map.whiteboard, and the thin slice's, .context/thin-slice.md, .context/thin-slice.drawio and .context/thin-slice.whiteboard, all in Stories' color <!-- id:st-1zol60 -->
*And* the .context/story-map.md tab shows # Check Out Order <!-- id:st-qlrvyt -->
*And* the drawio tab says it is not generated yet <!-- id:st-o6ec23 -->

#### Scenario: Open one tab per format, generated or not <!-- id:sc-a4vrgz -->

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/view-fidelity-files/view_fidelity_files_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow's story map is .context/story-map.md and .context/story-map.drawio is not there <!-- id:st-ayoe3m -->  
*When* the Person views checkout-flow's story_map files <!-- id:st-az4xl5 -->  
*Then* the Files app shows the tabs .context/story-map.md and .context/story-map.drawio <!-- id:st-2gx9bm -->  
  *And* the .context/story-map.md tab shows # Check Out Order <!-- id:st-jg2vik -->  
  *And* the drawio tab says it is not generated yet <!-- id:st-324b6u -->

#### Scenario: Go back to the list when the last tab closes <!-- id:sc-7wbe16 -->

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/view-fidelity-files/view_fidelity_files_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* the tabs .context/story-map.md and .context/story-map.drawio are open <!-- id:st-xojx3r -->  
*When* the Person closes both tabs <!-- id:st-unpaby -->  
*Then* the Files app shows the list <!-- id:st-plv2ty -->

#### Scenario: Refuse a file outside the repository <!-- id:sc-4oyugb -->

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/view-fidelity-files/view_fidelity_files_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow's repository is the project folder <!-- id:st-rsrgu4 -->  
*When* a file outside the repository is asked for <!-- id:st-vzv3a0 -->  
*Then* the board says ../secrets.txt is not a file in this repository <!-- id:st-f5piuk -->

#### Scenario: Open the files beside the chat, never in it <!-- id:sc-kw3q8a -->

Moved (2026-11-14) to `story_tests/review-generated-work-in-file-viewer/review-files-in-files-app/review_files_in_files_app_story.test.md`, Open Stage Files From Chat Bar.

## Story: Open Session Files From Details <!-- id:st-0wkqcv -->

The latest handoff opening from the details is Display Latest Handoff's (`close_and_hand_off_ticket_sessions_story.test.md`), so it is not repeated here.

Evidence: `space/kanban/app/src/kanban/ticket/details-view.tsx:37-55` (checked 2026-11-12) shows the session folder, the stage's files and the latest handoff, each opening from its link. The workpath link opens the root chooser. That it should open the workpath folder is intended, from `.sessions/_backlog/review-work-in-board-files.md` ("session information -> link to file or folders"), and was not observed.

#### Scenario: Open the session folder from the session button <!-- id:sc-8sotv8 -->

Requested (the person, 2026-11-12: "make this super simple - clicking on a session button when the button is in session mode eg no expand no main; opens the file view on .session/session"). Today the board's details open the session folder from the ticket's name (`details-view.tsx:38`), and the chat bar's session name toggles the session card (`chat-bar-view.tsx:103`).

*Given* the [session](../../../../space/kanban/.context/kanban-model.md#session) button shows [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow's own session <!-- id:st-dn4ba7 -->
*But* not main, and not expanded <!-- id:st-57fw9r -->
*When* the Person opens checkout-flow's session from its session button <!-- id:st-0cn2n5 -->
*Then* the file view shows .sessions/checkout-flow <!-- id:st-9x9w3c -->

#### Scenario: Open the workpath folder from the details <!-- id:sc-3wllkm -->

*Given* the session of ticket checkout-flow works in the workpath harness/.context <!-- id:st-2anu1c -->
*When* the Person opens checkout-flow's workpath from its details <!-- id:st-cbkpr3 -->
*Then* the Files app lists the entries of harness/.context <!-- id:st-yxnoz4 -->
*But* the root chooser does not open <!-- id:st-zrnm02 -->

## Story: Browse Ticket Folder <!-- id:st-3s5nps -->

#### Scenario: Group a stage's files under their folders <!-- id:sc-x8tt47 -->

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/browse-ticket-folder/browse_ticket_folder_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow's Discovery files are tests/a.md, tests/deep/b.md, and src/c.ts <!-- id:st-qrlwjz -->  
*When* the Person browses checkout-flow's Discovery files <!-- id:st-504r8k -->  
*Then* the Files app groups a.md and deep/b.md under tests/ and c.ts under src/ <!-- id:st-g7ll04 -->

#### Scenario: Browse the ticket's session folder <!-- id:sc-4m96g8 -->

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/browse-ticket-folder/browse_ticket_folder_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow's [session](../../../.context/kanban-model.md#session) folder holds its log and validation-reports/stories-story-map-20261101T100000.md <!-- id:st-oxdtwm -->  
*When* the Person browses checkout-flow's session folder <!-- id:st-4w6980 -->  
*Then* the Files app lists .sessions/checkout-flow/validation-reports/stories-story-map-20261101T100000.md under its folder <!-- id:st-cf60jh -->
