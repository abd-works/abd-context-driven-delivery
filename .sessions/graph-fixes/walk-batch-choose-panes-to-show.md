# Walk batch: Choose Panes To Show

Increment 1, epic *Interact With Generated Content Using Guidance Panel*, sub-epic *Arrange Panes › Choose Panes To Show*.
Answer each with **pass**, **fail** (and what you saw) or **can't check**.

| # | Story | Scenario | Status |
|---|---|---|---|
| 3.1 | Toggle Pane On Or Off | Turn a pane on from the panel | pass |
| 3.2 | Toggle Pane On Or Off | Turn a pane off from its title | pass |
| 3.3 | Toggle Pane On Or Off | Keep a pane whose UI the page does not have yet off | pass |
| 3.4 | Toggle Pane On Or Off | Keep the panes another page of the repo turned off | pass |
| 3.5 | Toggle Pane On Or Off | Leave a pane as it was when CDD does not turn it on | deferred to the end (needs the cdd server off) |
| 3.6 | Notify Panes Of Change | Tell every pane when a filter changes | fail: Story UI ignores the filter and shows no scenarios until the story is picked in the Knowledge Graph (card dd89d47d9438) |
| 3.7 | Notify Panes Of Change | Tell the following panes when the parent selects | **waiting on you** (being reworded off the board) |
| 3.8 | Notify Panes Of Change | Tell every pane when the graph is edited | **waiting on you** (being reworded off the board) |

---

## 3.4 Keep the panes another page of the repo turned off

- *Given* a guidance page open on the main checkout, every pane it has on
- *And* a second guidance page open on the graph-fixes worktree, the same panes on
- *And* the File Explorer turned off on the main checkout's page
- *When* you turn the Knowledge Graph app off on the graph-fixes page, without reloading it
- *Then* both the File Explorer and the Knowledge Graph app stay off
- *And* both pages, reloaded, show only the Story UI, the Content Viewer and the Node Editor on

**How to check:** two tabs, one `?project=C:\dev\abd-context-driven-delivery` (open as the second tab in the browser pane), one `?project=C:\dev\abd-cdd-graph-fixes`. Turn the File Explorer off in the first; turn the Knowledge Graph off in the second without reloading; reload both.

## 3.7 Tell the following panes when the parent selects

As written: the Knowledge Graph is the parent, the board follows, you select the story Toggle Formats, and the board marks the ticket graph-fixes.

**How to check now:** the Knowledge Graph as parent, the File Explorer as child (Parent/Child toggle in each pane's title). Select a story in the Knowledge Graph; the File Explorer should open that story's file.

## 3.8 Tell every pane when the graph is edited

As written: the board, the Story UI and the Knowledge Graph each told once; the Story UI and the Knowledge Graph show the new name.

**How to check now:** with the Story UI and the Knowledge Graph both showing the story Toggle Formats, rename it in the Story UI pane; the Knowledge Graph should show the new name without a reload. Rename it back afterwards.

---

Every result is also kept in `manual-walk-increment-1.md` beside this file.
