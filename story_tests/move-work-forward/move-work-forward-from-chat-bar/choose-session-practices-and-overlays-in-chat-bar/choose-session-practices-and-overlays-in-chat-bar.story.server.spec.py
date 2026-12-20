"""Choose Session Practices And Overlays In Chat Bar at the server tier: the shared scenarios through the cdd tools
pattern-overlays.show and pattern-overlays.choose, on a cdd server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

LEFT_OUT = {
    "choose-graph-overlays/apply-the-chosen-overlays-to-the-session-s-graph": "the cdd tools hand back the overlays' answers, never the session's graph object",
}

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "list-available-patterns/offer-every-pattern-the-patterns-folder-holds",
    "choose-graph-overlays/choose-a-pattern-as-the-session-s-overlay",
]

globals().update(replay(load_shared(__file__, "choose-session-practices-and-overlays-in-chat-bar"), ServerTier(), LEFT_OUT, only=WIRING))
