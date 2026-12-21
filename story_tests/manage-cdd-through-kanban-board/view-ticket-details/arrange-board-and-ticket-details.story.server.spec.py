"""Arrange Board And Ticket Details at the server tier: the shared scenarios through the cdd tools board.show and
board.set_wip_limit, and the ticket tools, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

LEFT_OUT = {
}

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "set-stage-wip-limit/set-a-stage-s-limit",
]

globals().update(replay(load_shared(__file__, "arrange-board-and-ticket-details"), ServerTier(), LEFT_OUT, only=WIRING))
