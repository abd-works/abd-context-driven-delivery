"""Maintain Tickets at the server tier: the shared scenarios through the cdd tools ticket.*, backlog-item.*, and
board.*, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "add-backlog-item/add-an-idea-to-the-backlog",
]

globals().update(replay(load_shared(__file__, "add-backlog-item"), ServerTier(), only=WIRING))
