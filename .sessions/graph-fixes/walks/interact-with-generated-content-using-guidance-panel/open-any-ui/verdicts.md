# Open Any UI

Looked at by the AI, 2026-12-19, 5dc622551, in a tab of its own. No scenario of this story could be walked on the live page without changing what others work on; each is listed with why and its proof. Story test: story_tests/interact-with-generated-content-using-guidance-panel/open-uis-and-keep-cdd-running/open-any-ui/open_any_ui_story.test.py (moved from the three-file layout in b22a669d2; 6 examples run, 16 pending).

| Scenario | Verdict | Why not walked | Proof |
|---|---|---|---|
| Open a whiteboard's board in Claude (both examples) | not walked | No whiteboard of this checkout keeps a board's address (.context/story-map.whiteboard, modules.whiteboard and thin-slice.whiteboard hold no "board"), and keeping one means publishing a board, which only the person decides. | open-any-ui.story.ui_e2e_spec.py (e2e, to run); panel/apps/guidance_panel/shared/files/files-page.spec.ts |
| A whiteboard not on a board yet | not walked | Its Given holds here, but the diagram format is offered only with Discovery on, and the panel showed "diagram changes not written" beside it: turning diagram on would write the drawings those changes wait for into the shared checkout. Discovery was turned on to see the formats and turned off again. | panel/apps/guidance_panel/shared/files/file-bar.spec.ts |
| Open the board from every session file | not walked | Same as the first: no board address kept. | open-any-ui.story.ui_e2e_spec.py; files-page.spec.ts |
| The story-map row's editor widget opens the Story UI editor on the ticket's stories | not walked | The CDD Kanban is not a pane of the guidance page yet (its tab is drawn disabled), and the graph-fixes ticket names no stories. | none reaches the Ticket scope; the row's widget is proven by the outline below |
| The person turns the ticket's scope off to see the whole map | not walked | The Story UI draws Ticket scope only when the session's ticket names stories (toolbar.tsx 33); graph-fixes names none. | none: pending in the story test |
| Only the Stories story-map row carries the editor widget | not walked | The board is not a pane of this page. | open_any_ui_story.test.py, runs |
| A backlog item without a session has no editor widget | not walked | The board is not a pane of this page. | open_any_ui_story.test.py, runs |
| The ticket's graph widget shows the ticket's areas of the graph | not walked | The graph widget is on the board's ticket. Opening another session's graph from the panel was walked in Show KG App As Pane. | open_any_ui_story.test.py, runs |
| Another ticket's graph widget shows that ticket's areas of the graph | not walked | Same. | open_any_ui_story.test.py, runs |
| The explorer plays the active ticket's stories on their design canvas screens | not walked | The story explorer is drawn by Python on the UX design canvas, not a pane of this page (Story Explorer tab disabled). | none: pending |
| Another ticket's explorer plays that ticket's stories | not walked | Same. | none: pending |

Discrepancy, raised: the story "Open Any UI" sits under Open UIs And Keep CDD Running in this epic, but its scenarios are about the CDD Kanban's ticket rows, a whiteboard in the File Explorer and the story explorer, none of which the guidance page shows as Open Any UI; its scenarios file still names the old stories it was gathered from (Integrate Practice Content Editor Apps On Board, Open Whiteboard In Files App).
