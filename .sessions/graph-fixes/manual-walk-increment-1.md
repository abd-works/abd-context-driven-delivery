# Manual walk of Increment 1, 2026-12-17

The person checks each built story of Increment 1 by eye, one story at a time, before hardening goes on.

| # | Story | Result |
|---|---|---|
| 1 | Show Guidance Panel Across The Top | pass |
| 2.4 | Show Panes Left To Right: Keep each pane in its own place in the row whenever it was turned on | pass |
| 2.5 | Show Panes Left To Right: Show no pane while the panes cannot be read | pass |
| 3.1 | Toggle Pane On Or Off: Turn a pane on from the panel (checked with the File Explorer; the board is not in the page yet) | pass |
| 3.2 | Toggle Pane On Or Off: Turn a pane off from its title (checked with the Story UI) | pass |
| 3.3 | Toggle Pane On Or Off: Keep a pane whose UI the page does not have yet off | pass |
| 3.5 | Toggle Pane On Or Off: Leave a pane as it was when CDD does not turn it on | deferred to the end of the walk (needs the cdd server off) |
| 3.6 | Notify Panes Of Change: Tell every pane when a filter changes | fail: the Knowledge Graph follows the filter, the Story UI does not; and the Story UI shows no scenarios until the story is selected in the Knowledge Graph (card dd89d47d9438) |
| 3.4 | Toggle Pane On Or Off: Keep the panes another page of the repo turned off | pass |
| 3.6 | (again) Notify Panes Of Change: Tell every pane when a filter changes | pass for the Knowledge Graph and File Explorer; the Story UI waits on card dd89d47d9438 |
| 3.7 | Notify Panes Of Change: Tell the following panes when the parent selects | partial: Knowledge Graph to Content Viewer and File Explorer to Content Viewer work; Knowledge Graph to File Explorer and back do not (the file must be found from the node, the node from the file) |
| 3.8 | Notify Panes Of Change: Tell every pane when the graph is edited | rename passes; adding an epic, story and scenario named test on the main checkout's page wrote them under another epic, they vanished from the Knowledge Graph, and the parent epic reloads in a loop |
| 4.1 | Show File Explorer And Content Viewer As Panes: Show the file list and the open files as two panes | pass |
| 4.2 | Show File Explorer And Content Viewer As Panes: Choose several formats while the File Explorer is the parent | fail: "cant toggle code off". With Discovery and Implementation both on, code can be the master of only some stages, so each press makes it the master again and never sets it off |
