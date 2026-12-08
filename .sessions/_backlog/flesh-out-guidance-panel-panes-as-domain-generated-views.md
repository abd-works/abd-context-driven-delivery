# Flesh Out Guidance Panel Panes As Domain Generated Views

Flesh out the guidance panel and its panes, building each pane as a domain-generated view, from the graph-fixes guidance panel scenarios and story canvas. Handed off from the graph-fixes chat (decouple-uis) on 2026-12-08; not started.

**Start with** the drive-child-windows-from-a-parent stories.

**Sources**
- Handoff: `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\handoff-20261208T221422.md` (branch graph-fixes, commit fd5242285).
- The three guidance panel scenario files under `story_tests/interact-with-generated-content-using-guidance-panel/`.
- The panes model: `harness/panes/.context/panes-model.md` (`Pane.sync`, `Pane.make_parent`, `PaneLayout.sync_all`).
- The story canvas: https://claude.ai/artifact/BNwCPoEZpmcorzT1qVrCMJ, version 1796719011-d506.

**What the scenarios say**
- One pane per Given line, each on or off and synced or not.
- A single click on a pane's sync row button syncs it; a double click makes it the parent.
- Sync runs both ways.

**Relates to** the Increment 3 clean engineering and stories sketch, `.context/main-sketch.md`: each pane's app is a composition root in its practice's `ui/{ui}/`, its views hold only their domain object's generated client, and view state lives on the Python domain (cdd_architecture `view-state-lives-in-the-domain`, `ui-beside-the-model`).
