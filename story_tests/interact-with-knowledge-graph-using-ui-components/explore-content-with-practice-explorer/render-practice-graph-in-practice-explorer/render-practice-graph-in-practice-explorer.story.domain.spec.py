"""Explore Graph In Files App at the domain tier: the shared scenarios on the session's graph."""

from space.kanban.session_board_tiers import DomainTier
from space.kanban.story_test import load_shared, replay

# What the Knowledge Graph pane shows while it waits is drawn by the page alone, so its scenarios run in the page tier
# (render-practice-graph-in-practice-explorer.story.ui.test.tsx), where the pane waits on a server that answers late.
DRAWN_BY_THE_PAGE = "what the pane shows while it waits is the page's; render-practice-graph-in-practice-explorer.story.ui.test.tsx runs it"
LEFT_OUT = {
    "The Knowledge Graph shows what it is reading until its trees show": DRAWN_BY_THE_PAGE,
    "A tree read again for a new choice shows it is reading": DRAWN_BY_THE_PAGE,
}

globals().update(replay(load_shared(__file__, "render-practice-graph-in-practice-explorer"), DomainTier(), left_out=LEFT_OUT))
