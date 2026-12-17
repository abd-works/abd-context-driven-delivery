"""Explore Content With Practice Explorer at the server tier: the shared scenarios through the cdd tools
session.graph_trees, session.graph_branch, session.graph_node_ranges and session.file with the file view's filters, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only the
# fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "open-several-files-from-graph-nodes/selecting-a-folder-s-node-shows-the-lines-it-covers-in-every-listed-file-below-it",
]

globals().update(replay(load_shared(__file__, "explore-content-with-practice-explorer"), ServerTier(), only=WIRING))
