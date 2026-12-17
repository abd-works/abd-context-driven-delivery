"""Explore Graph In Files App at the server tier: the shared scenarios through the cdd tools session.graph_trees,
session.graph_branch, session.graph_node_ranges, session.graph_members, session.graph_filter_choices and
ticket.choose_overlays, ticket.toggle_overlay and ticket.add_overlay_folder, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only the
# fewest scenarios that between them call each tool these scenarios use, and pass a node filter through, once.
WIRING = [
    "toggle-practices-and-patterns/an-overlay-taken-off-leaves-the-knowledge-graph-app",
    "toggle-practices-and-patterns/a-pattern-turned-on-in-the-guidance-panel-shows-in-every-pane",
    "toggle-practices-and-patterns/a-pattern-is-turned-on-by-its-folder",
]

globals().update(replay(load_shared(__file__, "toggle-practices-and-patterns"), ServerTier(), only=WIRING))
