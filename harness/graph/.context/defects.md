# Defects

Historical fixes for the knowledge graph explorer under `panel/apps/knowledge_graph`, which was `harness/graph/app` until 2026-12-15 and `space/guidance_panel/app/knowledge-graph` until 2026-12-18. Tests live in `panel/apps/knowledge_graph/knowledge-graph-pane.test.tsx`, `harness/graph/graph_spec.py`, and related specs.

- **Practices opened fully expanded.** The tree stays collapsed until a node is opened.
- **One invoke child hidden.** Both invoke children render under the operation.
- **Folder control would not accept a directory.** Choose folder writes the path and opens the graph on that working copy (`Graph.load_json`, which reads the files holding the hierarchy and opens the rest as their nodes are opened).
- **Last folder forgotten on restart.** Stored in `cdd-graph-folder` and loaded on open.
- **Source canvas ate the mouse wheel.** Monaco scrollbar uses `handleMouseWheel: false` and `alwaysConsumeMouseWheel: false` in `app/source/SourceView.tsx`.
- **Class fold missing on a variable of a class type.** The class a member reaches through a variable of its type opens under each line its class's `dependsOn` edge keeps (`named_on`), as `NodeSource.reaches` answers it from *LinesReached* (`harness/graph/lines_reached.py`), which `app/source/reached-members.ts` *ReachedMembers* draws.
- **Violations switch ignored rule failures.** Turning it on sends `return_nodes` with `violations: true`.
- **Scenario and step order.** Stories, backgrounds, scenarios, and steps (given, when, then, and and/but) follow their source lines: `NodeTree.populate` sorts them by line, and `NodeTree.serialize` keeps that order. `graph_spec.py` checks it ("should list the steps in source order").
