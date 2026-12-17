"""Explore Graph In Files App at the domain tier: the shared scenarios on the session's graph."""

from space.kanban.session_board_tiers import DomainTier
from space.kanban.story_test import load_shared, replay

# What the Knowledge Graph pane shows while it waits is drawn by the page alone, so its scenarios run in the page tier
# (render-practice-graph-in-practice-explorer.story.ui.test.tsx), where the pane waits on a server that answers late.
DRAWN_BY_THE_PAGE = "what the pane shows while it waits is the page's; render-practice-graph-in-practice-explorer.story.ui.test.tsx runs it"
LEFT_OUT = {
    "The Knowledge Graph shows what it is reading until its trees show": DRAWN_BY_THE_PAGE,
    "A tree read again for a new choice shows it is reading": DRAWN_BY_THE_PAGE,
    "The Knowledge Graph stops waiting for a guidance panel that does not answer": DRAWN_BY_THE_PAGE,
    "A read of the trees that ends without trees says what happened": DRAWN_BY_THE_PAGE,
    "A read answered after a newer one never shows its trees": DRAWN_BY_THE_PAGE,
    "Trees read whole again after an edit stay shown while they are read": DRAWN_BY_THE_PAGE,
    "The File Explorer's graph view shows it waits until its graph is read": "the graph view's waits are the page's; space/guidance_panel/app/shared/files/files-graph.spec.ts runs it",
    "Retry reads again only what the guidance panel is missing": DRAWN_BY_THE_PAGE,
    "A new wait for the guidance panel gets its full 10 seconds": DRAWN_BY_THE_PAGE,
    "A failure the guidance panel has read past is not said": DRAWN_BY_THE_PAGE,
    "Retry while the guidance panel reads the sessions asks for them once": DRAWN_BY_THE_PAGE,
    "Retry reads the chosen stages and practices again when the guidance panel has none": DRAWN_BY_THE_PAGE,
}

globals().update(replay(load_shared(__file__, "render-practice-graph-in-practice-explorer"), DomainTier(), left_out=LEFT_OUT))
