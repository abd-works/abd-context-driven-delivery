# harness/windows

*Windows* keeps every open UI window of one project in step: the File Explorer and the Content Viewer (the Files app's two windows, `harness/files_app`, `?window=explorer|viewer`), the Knowledge Graph app (`harness/graph/app`) and, as they are built, the practice explorers. Each app runs on its own server and port, so the browser gives them no channel of their own; every window joins its project's hub on the cdd server instead, says what a person selected or filtered in it, and asks once a second what it should follow. Stories: the main map's (E) Drive Child Windows From A Parent and (E) Decouple UIs (`.context/story-map.md`); thin slice Increment 1, Decoupled And Synchronized UIs.

**What the hub decides.** Whether a window follows another is decided here, never by a page (`Windows.since`): while synchronization is on, a window follows the selection of the parent a person chose to drive the others, or of every other window when none is chosen, and a parent follows no other window's selection; every window follows every filter, since the filter is global across the windows; while it is off, each window works on its own. A window that has not asked for two minutes is closed, and a parent that closed drives nothing. The stages, practices and formats selected are not sent through the hub: they are the session's guidance selection, which every window already follows (`session.guidance_selection_after`).

**Seam (terms):** the toolset `windows` (`join`, `leave`, `turn`, `choose_parent`, `publish`, `since`), its topics `selection` and `filter`, a payload as JSON, and the generated TypeScript `windowsRoutes` each app server serves. In the browser, `harness/graph/app/sync/window-sync.ts` *WindowSync* is one window's way to the hub, and `WindowSyncBar.tsx` the switch and the parent chooser every window shows; a selection is `{ nodeIds, files: [{ path, start, end, nodeId }] }` and a filter the graph's *FilterSelection*.

**Depends on:** harness/agent_tools, harness/installation (`language_adapter`, `data_field`), harness/mcp. Nothing in it imports an app.

## Constraint

The hub lives in the cdd server's process and holds nothing on disk: a restart forgets the windows open and what they said, and each window joins again on its next ask. A window never says back what it did while following another (*WindowSync* drops it), so two windows never answer each other for ever.
