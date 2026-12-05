# Flick-1: The Files app's graph view on a repository-sized project never shows: session.graph_trees fails with KeyError in Graph serialize, and the page is never told

- **Title:** On a clone of this repository opened as a session, `session.graph_trees` raises `KeyError` in `_written_at_home` (`edges[id(part)]`) after the whole graph is read, the server logs "failed after its caller stopped waiting", and the Files app sits on "Filtering by the new selection…" with no tree, no progress step and no failure.
- **Charter:** 4, Files and Graph apps under fast use (card 7e79c6fde18b). **Tester:** Flick.
- **Story:** Review Generated Work In File Viewer / Switch Files App Between Files And Graph / Switch Files App To Graph View, "The graph view shows the practice trees of the listed files"; Explore Graph In Files App / Show Graph Load Steps In Files App, "The graph view shows the step the load is on" and "A failed load shows the server's reason".
- **Module and class:** `harness/graph/graph.py`, the explorer tree's `_written_at_home` (line 699), reached from `space/session/files/session_explorer.py` `SessionExplorer.graph_trees`; the page side `harness/files_app/app/files/files-graph.ts` `FilesGraph.read` / `files-page.ts` `showSelected`.
- **Severity:** blocks work (the graph view cannot be used on a project this size).

## Steps
1. `git clone --local` the build checkout (834b670f4) into `<sandbox>\project` (needs `core.longpaths true` on Windows), branch `flick-review`, and write `.sessions/flick-review/session.json` = `{"name": "flick-review", "title": "Flick review", "guidance": {"stages": []}}`.
2. Start a cdd server of your own (SpecServer on port 48104, CDD_HOME in the sandbox) and the Files server (`spec-files-server.ts <dist> 9401 <sandbox>\project 9403`).
3. Open `http://127.0.0.1:9401/?files=flick-review&fidelity=<every fidelity slug>&project=<sandbox>\project` in Chromium, press **All session files**, then **Graph**.
4. Wait 10 minutes. Then read `<CDD_HOME>\server.log`.

## Expected
The practice trees show (switch_files_app_between_files_and_graph_story.test.md, sc-eo19y1); while the graph reads the page shows the load's step (explore_graph_in_files_app_story.test.md, sc-oihewe); a failed load shows the server's reason (sc-uinx39).

## Actual
After 600 s the file bar still reads "Filtering by the new selection…" (screenshot `C:\dev\_hardening\every-view\files-graph-apps\shots\01-graph.png`); no tree, no progress step, no failure band, no toast. `ticket.root_files` alone is still running after 600 s when called directly. The server log holds:

```
  File "...\space\session\files\session_explorer.py", line 48, in graph_trees
    return ExplorerTrees(self.graph.explorer_trees(viewed), rebuilt)
  File "...\harness\graph\graph.py", line 857, in explorer_trees
  File "...\harness\graph\graph.py", line 592, in serialize
  File "...\harness\graph\graph.py", line 699, in _written_at_home
    written.extend(part.tree.serialize(seen, child, path, related[part.node_id]).placed_by(edges[id(part)]) for part in child.children)
KeyError: 2338522838848
MCP tool session.graph_trees failed after its caller stopped waiting
```

The graph itself was read and saved (`.sessions/flick-review/graph.json`, 161 MB, session.log "graph rebuilt the whole graph: no graph is saved yet"); the failure is in drawing the tree: a relationship group's child (`child.children`) that no edge `from_parent(child.name, node)` leads to. The small seeded checkout-flow project does not hit it, so some node in this repository's graph holds a part under a relationship group with no matching edge (or the group's children change while it is drawn).

## Tier that should catch it
Heavy: `graph_build_heavy_spec.py`-style read of a real working copy followed by `explorer_trees` over every practice. Unit specs draw small fixtures, whose relationship groups always match their edges; nothing draws the explorer trees of a large real graph.
