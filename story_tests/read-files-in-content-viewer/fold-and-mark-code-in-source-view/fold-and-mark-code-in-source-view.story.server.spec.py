"""Fold And Mark Code In Source View at the server tier: the shared scenarios through the cdd tools session.read_file,
session.write_file, the file-comments tools and the chat tools, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "fold-classes-and-operations/fold-the-file-s-class-its-operations-and-their-blocks",
    "mark-lines-a-broken-rule-names/mark-the-lines-a-broken-rule-names",
]

globals().update(replay(load_shared(__file__, "fold-and-mark-code-in-source-view"), ServerTier(), only=WIRING))
