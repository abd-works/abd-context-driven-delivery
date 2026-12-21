"""Organize Ticket Hierarchy at the server tier: the shared scenarios through the cdd tools ticket.* and board.*, on a
cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "add-child-ticket/add-a-child-ticket-by-hand",
    "add-child-ticket/drag-a-ticket-onto-a-parent",
    "detach-child-ticket/pull-a-child-out-of-its-parent",
    "detach-child-ticket/move-a-pulled-out-child-like-any-ticket",
    "detach-child-ticket/drag-a-child-out-of-its-parent-into-another-stage-in-one-move",
    "reassign-ticket-parent/start-a-backlog-item-under-a-ticket",
    "detach-child-ticket/leave-a-child-in-its-parent-when-the-stage-it-is-dragged-into-refuses-it",
    "detach-child-ticket/leave-a-child-in-its-parent-when-its-move-cannot-be-saved",
]

globals().update(replay(load_shared(__file__, "organize-ticket-hierarchy"), ServerTier(), only=WIRING))
