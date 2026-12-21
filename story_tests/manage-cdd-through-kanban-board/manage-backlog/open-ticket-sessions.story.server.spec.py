"""Open Ticket Sessions at the server tier: the shared scenarios through the cdd tools ticket.*, backlog-item.*,
and board.*, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "start-backlog-item/open-a-new-ticket",
    "start-backlog-item/start-a-backlog-item-in-a-chosen-folder",
    "choose-ticket-workpath-and-areas/choose-a-ticket-s-workpath",
]

globals().update(replay(load_shared(__file__, "open-ticket-sessions"), ServerTier(), only=WIRING))
