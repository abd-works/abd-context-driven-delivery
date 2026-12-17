"""Close And Hand Off Ticket Sessions at the server tier: the shared scenarios through the cdd tools ticket.*, backlog-item.*,
and board.*, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "close-active-session/complete-the-active-ticket-with-its-work-committed",
    "display-latest-handoff/show-the-latest-handoff",
    "close-active-session/close-a-session-whose-work-is-on-main",
    "close-active-session/return-to-main-whatever-is-chosen",
]

globals().update(replay(load_shared(__file__, "close-and-hand-off-ticket-sessions"), ServerTier(), only=WIRING))
