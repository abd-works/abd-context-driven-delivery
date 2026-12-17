"""Open Links In Place In Content Viewer at the server tier: the shared scenarios through the cdd tools session.graph_trees,
session.graph_branch, session.graph_node_ranges, session.graph_members, session.graph_filter_choices and
ticket.choose_overlays, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only the
# fewest scenarios that between them call each tool these scenarios use, and pass a node filter through, once.
WIRING = [
    "open-calls-across-files-in-files-app/a-call-to-an-operation-in-another-file-opens-in-place",
    "expand-a-class-s-concepts-in-files-app/a-class-opens-to-its-concepts-each-to-the-members-that-serve-it",
]

globals().update(replay(load_shared(__file__, "open-links-in-place-in-content-viewer"), ServerTier(), only=WIRING))
