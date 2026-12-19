# Track And Sync Changes In Git > View Changes In Every UI

Walked by the AI, 2026-12-19, live app at 5dc622551, as View Changes In Panel was, with line 13 of story_tests/interact-with-generated-content-using-guidance-panel/track-and-sync-changes-in-git/view-changes-in-panel/view_changes_in_panel_story.test.py changed for the walk and put back. Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/track-and-sync-changes-in-git/track_changes_in_git_story.test.md lines 158-186. Increment 1 (.context/thin-slice.md line 656).

| Scenario | Step | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| The File Explorer shows changed files in orange | Then the changed file and the folder holding it show in orange, and an unchanged file as before | ../view-changes-in-panel/then-changes-pressed-again-session-files.jpg | fails, fixed in 6a9db69bc, not served yet | With one file changed since the last commit, All files in Folders showed 11 top folders orange (.cdd, .context, .sessions, cdd_guidance, debug, harness, panel/apps, scripts, space, story_tests, tools) and Session files showed most files orange: the mark was drawn from is_changed, what the branch changed against main, not from is_in_changes, what changed since the last commit, which the panel's Changes counts and lists. Fixed in FileBar (failing example first, file-bar.spec.ts). To walk again once served. |
| The Content Viewer marks each changed line with a bar to its left | Then the changed line shows a bar on its left | then-content-viewer-bar-left-of-changed-line.jpg | meets | Line 13 alone carries the change bar (file-change is-changed) by its line number. |
| | And the lines they replaced show on hover over the bar | then-content-viewer-replaced-line-on-hover.png | meets, with a note | Hovering the changed line shows "Changed by the chat / Replaced: # Epic: Track And Sync Changes In Git". Hovering the bar itself shows nothing (the editor shows a decoration's hover on its line's text), and the words say "the chat" though the person or anyone made the change. Small; noted for the Backlog. |
| The Story UI and the Story Explorer mark the changed story | Then the story shows the changed mark in both | ../view-changes-in-panel/then-story-ui-not-narrowed-kg-changed-nodes-unmarked.jpg | fails: not built | No change mark exists in the Story UI's presentation (cdd_guidance/practices/stories/web/story_ui); the Story Explorer is not in the app. |
| The Knowledge Graph app marks the changed nodes | Then both nodes show the changed mark | ../view-changes-in-panel/then-story-ui-not-narrowed-kg-changed-nodes-unmarked.jpg | fails: not built | The Knowledge Graph draws no change mark on any node (no such class in panel/apps/knowledge_graph, the practices' knowledge_graph presentations or the base). |

No story test exists for this story; none is made, since its two built scenarios are proven on the page (file-bar.spec.ts, the Content Viewer's file-marks) and the other two are not built.

## Raised

- Discrepancy: List Files In File Explorer's "Open on Session files, changed work in orange" (story_tests/review-generated-work-in-file-windows/list-files-in-file-explorer/list_files_in_file_explorer_story.test.md line 23) says the branch's change shows orange; Track Changes In Git says changed since the last commit. The panel's Changes was moved to "since the last commit" (7bd2c6059) and this walk follows it. That scenario and its e2e spec (keep-folders-open-in-files-app.story.ui_e2e_spec.py, seeded with a branch change) belong to the File Explorer card (891f4839e733) and need the same wording and seed.

## Walked again, 2026-12-19, live app at 3d220a64e (serves 6a9db69bc)

With line 15 of view_changes_in_panel_story.test.py changed (and put back after), All files, Folders view.

| Scenario | Step | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| The File Explorer shows changed files in orange | Then the changed file shows in orange | then-file-explorer-orange-changed-file-only.png | meets | view_changes_in_panel_story.test.py drawn rgb(229, 83, 26). |
| | And the folder holding it shows in orange | then-file-explorer-orange-changed-file-only.png | meets | view-changes-in-panel, track-and-sync-changes-in-git, interact-with-generated-content-using-guidance-panel and story_tests orange. Of the top folders only story_tests and .sessions (whose session files are changed since the last commit) are orange, where 11 were before the fix. |
| | And an unchanged file shows as before | then-file-explorer-orange-changed-file-only.png | meets | track_changes_in_git_story.test.md, push-work, push-session-to-main and interact-with-knowledge-graph-using-ui-components drawn rgb(17, 17, 19). |

The four folders opened for the walk were closed again.
