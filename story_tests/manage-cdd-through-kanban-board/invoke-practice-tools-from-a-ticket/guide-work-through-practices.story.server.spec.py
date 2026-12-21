"""Guide Work Through Practices at the server tier: the shared scenarios through the cdd tools ticket.* and
board.help, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "choose-practices-within-a-ticket/turn-a-practice-off-for-a-ticket",
    "open-help/open-a-practice-s-help",
    "mark-ticket-done-in-stage/mark-a-ticket-done-in-its-stage",
    "mark-ticket-done-in-stage/mark-a-ticket-back-in-progress",
    "open-help/open-a-fidelity-s-help",
    "send-next-fidelity-action/open-the-report-while-violations-hold-the-ticket",
]

globals().update(replay(load_shared(__file__, "guide-work-through-practices"), ServerTier(), only=WIRING))
