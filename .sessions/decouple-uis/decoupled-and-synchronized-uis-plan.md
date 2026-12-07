# Decoupled And Synchronized UIs: Clean Engineering model and plan

Thin slice Increment 1 (`.context/thin-slice.md`, `in-fmmbo0`), worked on the graph-fixes branch in `C:\dev\abd-cdd-graph-fixes`, with this folder as the ticket's own session folder (the person, 2026-12-06: "use that branch and just have separate session file folder"). The technical stories are explored through this model rather than acceptance tests, as the increment's slicing notes say.

## Model

| Class | Where | Job |
|---|---|---|
| *Windows* | `harness/windows/windows.py` (toolset `windows`) | The hub of one project's open windows on the cdd server: which are open, whether they are synchronized, the parent, and what each said, numbered. Decides what each window follows (`since`). |
| *OpenWindow*, *WindowMessage* | same | One open window (id, kind, title); one thing a window said (topic `selection` or `filter`, JSON payload). |
| *WindowSync* | `harness/graph/app/sync/window-sync.ts` | One window's way to the hub: joins, says what a person selected or filtered, follows what the hub answers once a second, and never says back what it did while following. |
| *WindowSyncBar* | `harness/graph/app/sync/WindowSyncBar.tsx` | The switch (Synchronize windows) and the parent chooser (Driven by) every window shows. |
| *FilesPage* as a window | `harness/files_app/app/files/files-page.ts`, `files-link.ts` | `?window=explorer` is the File Explorer alone (list and graph, reads no file), `?window=viewer` the Content Viewer alone (follows selections), none both on one page. |
| Knowledge Graph app as a window | `harness/graph/app/explorer/window-following.ts` | Says the node chosen (with its file lines) and the filter set; follows a selected node and a filter. |

Why a hub on the cdd server: each app runs on its own port, so the windows are different origins and no browser channel (BroadcastChannel, storage events) reaches between them. Every app server already reaches the cdd server, so the hub is one more toolset each serves (`windowsRoutes`).

What is not sent through the hub: the stages, practices and formats selected. They are the session's guidance selection, which every window and the chat bar already follow by long poll (`session.guidance_selection_after`), so Filter Fidelity Format And Practice Across All UIs is the session's selection plus the hub's node filter.

## Stories and where they stand

| Story | State |
|---|---|
| Enable Or Disable Synchronization Across UIs | Built: `windows.turn`, the bar's switch. Not walked. |
| Select Parent UI To Drive Synchronization | Built: `windows.choose_parent`, the bar's Driven by. Not walked. |
| Filter Fidelity Format And Practice Across All UIs | Built in part: node filter through the hub; stages, practices and formats through the session. The Graph app's practice filter does not yet follow the session's practices. |
| Refactor File Explorer To Be Independent And Synchronized | Built: `?window=explorer`. Not walked. |
| Refactor Content Viewer To Be Independent And Synchronized | Built: `?window=viewer`. Not walked. |
| Refactor KG App To Be Independent And Synchronized | Built: selection and filter followed and said. Not walked. |
| Filter Other Practice Node Children To Items Linked To Parent UI Selected Node | To do. |
| Practice explorer stories (Render, Edit, Display, Link, Filter Node Children, Sync Filters, Sync And Filter Across Stories UX CE, Edit Stories / CE / UX graphs) | To do: the Story UI becomes the Stories practice explorer window first. |
| Comment stories (Add, Edit And Delete, Send As Draft) | To do. |

## Testing order

The hub is a boundary crossed for the first time (Flow A): run it for real across two windows on the dev lane, have the person verify, capture it in an e2e spec, then the stubbed unit specs. `harness/windows/windows_spec.py` covers the hub's rules (no boundary stubbed); the apps' vitest specs pass with the hub's calls answered by their fake servers.
