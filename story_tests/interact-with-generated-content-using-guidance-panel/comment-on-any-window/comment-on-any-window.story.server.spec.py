"""Comment On Any Window at the server tier: the shared scenarios through the cdd tools session.read_file,
session.write_file, the file-comments tools and the chat tools, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "add-comment-to-node-or-edge-in-any-window/mark-a-comment-beside-the-selection-s-first-line",
    "edit-and-delete-comment-on-node-or-edge/edit-a-file-comment",
    "edit-and-delete-comment-on-node-or-edge/delete-a-file-comment",
    "send-comments-to-chat-as-draft/send-every-open-comment-at-once",
    "clear-processed-comments/clear-the-processed-comments-keeping-the-rest",
]

globals().update(replay(load_shared(__file__, "comment-on-any-window"), ServerTier(), only=WIRING))
