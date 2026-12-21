"""Count Violations at the domain tier: the shared scenarios on the session's live graph."""

from space.kanban.session_board_tiers import DomainTier
from space.kanban.story_test import load_shared, replay

# What the Knowledge Graph pane reads and keeps as Rules turns on or off is the page's, so that scenario runs in the
# page tier, where the pane counts its entries again on a server that answers them.
LEFT_OUT = {
    "count-violations/rules-turned-on-or-off-reads-only-the-counts-of-the-knowledge-graph": "what the pane reads and keeps is the page's; count-violations.story.ui.test.tsx runs it",
}

globals().update(replay(load_shared(__file__, "count-violations"), DomainTier(), left_out=LEFT_OUT))
