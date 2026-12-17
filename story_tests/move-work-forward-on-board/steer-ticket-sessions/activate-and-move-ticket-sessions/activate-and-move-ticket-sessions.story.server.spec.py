"""Activate And Move Ticket Sessions at the server tier: the shared scenarios through the cdd tools ticket.*, backlog-item.*,
and board.*, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "move-ticket/move-a-ticket-on-to-the-next-column",
    "move-ticket/drag-a-ticket-into-a-stage-s-done-whatever-its-work",
    "move-ticket/move-a-ticket-back-to-the-previous-column",
]

globals().update(replay(load_shared(__file__, "activate-and-move-ticket-sessions"), ServerTier(), only=WIRING))
