"""Explore Graph In Files App at the server tier: the shared scenarios through the cdd tools session.graph_trees,
session.graph_branch, session.graph_node_ranges, session.graph_members, session.graph_filter_choices and
ticket.choose_overlays, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only the
# fewest scenarios that between them call each tool these scenarios use, and pass a node filter through, once.
WIRING = [
    "show-only-chosen-stages-and-fidelities-in-every-open-ui/choosing-a-node-type-keeps-only-those-nodes",
    "show-only-chosen-stages-and-fidelities-in-every-open-ui/show-a-practice-turned-on-in-the-files-app-on-the-chat-bar",
]

globals().update(replay(load_shared(__file__, "show-only-chosen-stages-and-fidelities"), ServerTier(), only=WIRING))
