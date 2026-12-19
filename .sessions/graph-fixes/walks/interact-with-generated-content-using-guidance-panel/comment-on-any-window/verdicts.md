# Interact With Generated Content Using Guidance Panel > Comment On Any Window

Walked by the AI (Refactor robot), 2026-12-19, live app at bafe5c964, session graph-fixes, on this repository's own files (README.md, .context/story-map.md and the Knowledge Graph's stories), in a tab of its own. Found: Discovery and Implementation on, Specification and Hardening off; Stories, UX and CE on, DDD and BDD off; diagram and markdown on, code off; All files; Rules and Cross-file off; Cdd tool on; "direct to chat" on, chosen chat graph-fixes (the lead chat); panes Knowledge Graph (Parent), File Explorer and Content Viewer (Child); "No comments not sent", "Clear processed (5)", the 5 processed being the person's own.

Every comment made for the walk says "ROBOT WALK TEST by the Refactor robot (card 693e8979e4f3) ... No action needed." The one message sent went to the lead chat (see Sent to the chat).

The page was in a background pane, so screenshots can lag the page; every verdict was checked against the page's own elements and the server's answer.

| Story | Scenario | Step | Screenshot | Verdict | Reason |
|---|---|---|---|---|---|
| Add Comment To Node Or Edge In Any Window | Mark a comment beside the selection's first line | When the Person adds a comment on lines 7 to 8 of README.md in the source view | when-comment-box-lines-7-to-8.jpg | meets | The box says "Comment on lines 7-8". The first Add comment after README opened did nothing while its folds were being read; the second worked (Backlog). |
| | | Then the marker shows beside line 7, not sent, and the count reads 1 | then-marker-beside-line-7-one-not-sent.jpg, then-marker-zoom.png | meets, slow | `file-comments.on README.md` held README.md:L7-L8 not sent. The box stayed open 24.5 s after Add (add 13.5 s, then the open file read 10.8 s), and Add stayed pressable, so a second press added again: defect D1, fixed in ef7e67e51. |
| | Comment on text selected in the rendered view | When the Person selects the Stages paragraph (line 35) rendered and adds a comment | when-rendered-selection-comment-box-line-35.jpg | meets | Right-click on the selection offers Add comment and Add to context; the box says "Comment on line 35". |
| | | Then the comments hold README.md:L35-L35, the same as the source view keeps | then-rendered-add-count-1-box-still-open.jpg, then-source-view-same-comment-line-35.jpg | meets | The right panel listed README.md:L35-L35 not sent, the count read 1, and the source view showed the orange marker beside line 35. The box again stayed open after the count changed (D1). |
| | | And a marker shows beside the selection on the rendered page, not sent | then-opened-from-rendered-marker.jpg | meets, cosmetic | `rendered-comment-marker is-not_sent` on the paragraph. It sits beside the visual line where source line 35 ends, the paragraph's second line, since the marker is placed at the end of the source line. |
| | | And the Person can open, edit, delete and send it from that marker | then-opened-from-rendered-marker.jpg | meets (open, delete) | The marker opened its card with Save, Send, Delete, Close; Delete removed it (count back to none, marker gone once the file was read again, about 15 s). Edit and send were walked from the source view's marker. |
| | | But text selected inside a callout opened in place offers no comment | | not walked | No callout opened in place on README; held by the page-tier test. |
| | Keep file comments when the page reloads | When the Person views README.md again after the page reloads | then-after-reload-marker-beside-line-7.jpg | meets, slow | After a reload of the tab and README opened again, the marker beside line 7 showed, processed. README took about 25 s to open after the reload while the Knowledge Graph read its trees (known, card 9b39e3b56078). |
| | Comment on a node in the Knowledge Graph | When the Person right-clicks Toggle Formats and adds a comment | then-kg-node-comment-open-not-sent.jpg | meets | The box heading reads "Comment on interact-with-generated-content-using-guidance-panel/filter-all-uis-by-format/toggle-formats". |
| | | Then the node carries the comment, not sent, and the count reads 2 | then-kg-add-two-not-sent-box-still-open.jpg | meets, D1 | The KG marker not sent; the box stayed open until the page's reads ended (D1). |
| | A node with no path takes no comment | When the Person right-clicks the area Story Map | then-area-takes-no-comment-cv-still-sent.jpg | meets | The toast: "Story Map takes no comment: a comment is kept on a node's path, and the graph gives it none". |
| | A comment on a node removed since the pane drew it is refused | | | not walked | Would need a story removed from this repository's map; held by the story test. |
| Edit And Delete Comment On Node Or Edge | Open a file comment from its marker | When the Person presses the marker beside line 7 | then-opened-from-marker-not-sent.png | meets | The card shows README.md:L7-L8, "not sent" and the words. |
| | Edit a file comment | When the Person changes the words and saves | then-edited-not-sent.png | meets | Saved, still not sent; `file-comments.on` held the new words. |
| | Delete a file comment | When the Person deletes the comment from its card | | meets | Walked twice: the rendered comment on line 35 and, at clean-up, README.md:L7-L8 (processed). |
| | Open the session's comments in the right panel | When the Person presses the comment count | then-right-panel-lists-session-comments.jpg | meets | Every comment listed with what it is on and its state. Closed again by the reload. |
| | The right panel never says there are no comments before they are read | | | not walked | Too quick to see live; held by the page-tier test. |
| Send Comments To Chat As Draft | Add a comment to the chat's queue | | | not pressed | It writes into the lead chat's prompt box; held by the e2e spec. |
| | Send every open comment at once | When the Person presses Send all | then-send-all-kg-and-panel-sent.jpg | meets | send-open answered in 3.1 s; one message held both comments; the count read "No comments not sent"; the KG marker and the right panel said sent. |
| | Send a comment straight to the chat while fixes send directly | | then-send-all-kg-and-panel-sent.jpg | meets in part | With "direct to chat" on, the message went as a command. Turning it off again was not walked, to keep the person's choice. |
| | Keep the comment unsent when the chat is not connected | | | not walked | The lead chat is connected; held by the story test. |
| | Send the open comments of every pane from the guidance panel | | then-send-all-kg-and-panel-sent.jpg | meets | The file comment and the node comment went in one press. |
| Mark Comment Processed | Mark a comment processed once the chat has worked on it | Then every pane shows it processed | fails-cv-sent-while-processed.jpg | fails in part, fixed | The KG and the right panel showed processed within about 16 s; the Content Viewer's marker and card stayed "sent". Three reads of the open file were out at once after one press and the oldest answered last, putting back the older state: defect D3, fixed in ef7e67e51. A fresh open showed processed. |
| | Keep a comment sent while the chat still works on it | | | not seen | The chat's turn passed faster than the page showed it; held by the story test. |
| | Ask for the comments once while none is sent | | | meets | Over 12 s with none sent, no `file-comments/show`; only fix-sending/show (5, known exception c1) and windows/since-each (11, known exception c2). |
| | Stop asking once the guidance page closes; Say when the comments were not read | | | not walked | Page tier. |
| Show Changed File After Comment | Show the agent's change to the open file | | | not walked | The walk asked the chat for no work, so it changed no file. |
| Clear Processed Comments | Clear the processed comments, keeping the rest | | | not pressed | It would delete the person's 5 processed comments. The walk's own comments were deleted one at a time instead. |
| Show AI Changes As Diff | Mark nothing when the chat left the file as it was | | | meets | After processing, README.md's changes answered []. |
| | The other three scenarios | | | not walked | They need the chat to edit a file. |
| Keep A Node Comment When Its Lines Move | A comment on a story is kept on the story in every pane | Then the Content Viewer shows it on the story's line of the story map | | fails: not built | The Toggle Formats comment showed in the KG and the right panel, but `session.file .context/story-map.md` answered no comment: `FileComments.on(path)` lists only comments on lines of a file, and a node comment has no path. The realization's `comments.on_file` does not exist. No story test holds this story. |
| | A node comment stays on its node when lines above it are added; A comment on a node the graph no longer holds is refused | | | fails: not built | Same cause. |
| Comment On Lines Of A Plain File | A file no practice reads takes a comment on its lines | | then-marker-beside-line-7-one-not-sent.jpg | meets | README.md, which no practice reads: the comment sits on lines 7 to 8. |
| | A comment on the lines of a file a practice reads is kept on the node there | | | fails: not built | A comment on lines of .context/story-map.md is kept on the lines (`add`), not on the story at them; no code turns it into a node comment. No story test holds this story. |

## Defects found and fixed

- **D1, the comment box stays open after Add.** `FilesPage.attempt` awaited `refreshShown()` before answering the press, so the box closed only after the open file had been read again (24.5 s on the live graph), and Add could be pressed again meanwhile. Fixed in ef7e67e51: the press is answered once the session answers, and the page reads again after. Failing example first in `files-page.spec.ts`.
- **D3, the Content Viewer showed a processed comment as sent.** `refreshOpen` kept whichever read of the open file answered last, and three were out at once after one press. Fixed in ef7e67e51: the open file's reads go one at a time through the base's `ReadInTurn`, one for each file opened, so the newest read asked is the one kept. Failing example first.
- Both walked again on the live app at 6bacf15f6 (2026-12-19, see below): both meet.

## Walked again after the deploy of ef7e67e51 and 6bacf15f6

Live app at 6bacf15f6, same panel choices as found above, in a tab of the robot's own; README.md opened from the File Explorer, Source view.

| Story | Scenario | Step | Screenshot | Verdict | Reason |
|---|---|---|---|---|---|
| Add Comment To Node Or Edge In Any Window | Mark a comment beside the selection's first line | When the Person adds a comment on lines 7 to 8 of README.md in the source view | redeploy-when-add-box-typed.jpg | meets | The box says "Comment on lines 7 to 8". Add was pressed twice, the second press at once after the first. |
| | | Then the marker shows beside line 7, not sent, and the count reads 1 | redeploy-then-add-box-closed-at-once-count-1.jpg, redeploy-then-marker-beside-line-7.jpg | meets (D1 fixed) | The screenshot taken straight after the two presses shows the box closed and "1 comment not sent"; the orange marker beside line 7 within 2 s. `file-comments.show` held one comment, README.md:L7-L8, not sent: the second press posted nothing. |
| Send Comments To Chat As Draft | Send every open comment at once | When the Person presses Send all | redeploy-then-send-all-cv-sent.jpg | meets | Within 3 s the marker turned blue (sent) and the count read "No comments not sent". |
| Mark Comment Processed | Mark a comment processed once the chat has worked on it | Then every pane shows it processed | redeploy-then-cv-processed.jpg, redeploy-then-cv-and-right-panel-processed.jpg | meets (D3 fixed) | Under 45 s after the send (the lead chat was busy), `file-comments.show` answered processed; the Content Viewer's marker was green without a reload, its card said processed, the right panel listed README.md:L7-L8 processed and Clear processed read 6. The Knowledge Graph shows node comments only, so a file comment has no marker there; its processed node comment was walked before. |

Put back: the comment deleted from its card (Clear processed back to 5), the right panel closed. Sent to the lead chat by Send all, with "direct to chat" on: README.md:7-8, "ROBOT WALK TEST by the Refactor robot (card 693e8979e4f3): walking Add again after the deploy. No action needed.", with lines 7-8 quoted.

## Not built (discrepancy, raised to the lead)

Keep A Node Comment When Its Lines Move and the second scenario of Comment On Lines Of A Plain File are on the story map and the thin slice (Increment 1 list) but have no code and no story test: a node comment is never shown on its node's lines in the Content Viewer, and a comment on lines of a practice's file is never kept on the node. This is new work across `space/session/files/file_comments.py`, `session_file.py` and the graph, not a walk fix.

## Sent to the chat

One message, by Send all, with "direct to chat" on, to the lead chat 5d0a76f1: README.md:7-8 with its words "ROBOT WALK TEST by the Refactor robot (card 693e8979e4f3), edited: walking Edit A File Comment. No action needed." and lines 7-8 quoted; then "Comment on interact-with-generated-content-using-guidance-panel/filter-all-uis-by-format/toggle-formats: ROBOT WALK TEST by the Refactor robot (card 693e8979e4f3): a node comment to walk Comment On Any Window. No action needed.", "stories Story Toggle Formats, in .context/story-map.md", and the session line.

## Put back after the walk

The comments made for the walk deleted (README.md:L7-L8 and L35-L35 by their cards, the timing comment on Keep Chosen Formats Across Actions by its card, Toggle Formats by its marker in the Knowledge Graph). The right panel closed. Nothing else in the panel was pressed: stages, practices, formats, Rules, Cross-file, direct to chat and the chosen chat as found. The person's processed comments left as they were.

## Slow calls seen

- `file-comments add-on-node` 13.5 s.
- `session.file README.md` 10.8 s and 11.9 s after a press.
- The processed state answered 15.6 s after the send.
- README opening 25 s after a reload, while the Knowledge Graph read its trees.

## E2E spec to match this walk

`add-comment-to-node-or-edge-in-any-window.story.ui_e2e_spec.py` and `send-comments-to-chat-as-draft.story.ui_e2e_spec.py` in the story test folder; not run.
