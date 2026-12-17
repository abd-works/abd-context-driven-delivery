"""Maintain Tickets at the server tier: the shared scenarios through the cdd tools ticket.*, backlog-item.*, and
board.*, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "edit-ticket-text/edit-a-ticket-s-text",
    "edit-ticket-text/edit-a-backlog-item-s-text",
    "reorder-tickets-in-column/keep-a-ticket-where-it-was-moved-in-its-column",
    "reorder-tickets-in-column/keep-a-backlog-item-where-it-was-moved",
    "delete-ticket/delete-a-ticket-and-its-session-folder",
    "delete-ticket/delete-a-backlog-item-and-its-file",
    "tag-ticket-session/tag-a-ticket-s-session",
    "comment-on-ticket/comment-on-a-ticket-and-send-it-to-the-chat",
    "add-backlog-item/add-an-idea-to-the-backlog",
    "archive-ticket/archive-a-ticket-off-the-board",
    "start-backlog-item/start-a-backlog-item-in-a-chosen-folder",
]

globals().update(replay(load_shared(__file__, "maintain-tickets"), ServerTier(), only=WIRING))
