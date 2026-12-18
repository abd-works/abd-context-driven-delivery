"""Explore Graph In Files App at the domain tier: the shared scenarios on the session's graph."""

from space.kanban.session_board_tiers import DomainTier
from space.kanban.story_test import load_shared, replay

# What the Knowledge Graph pane shows while it waits is drawn by the page alone, so its scenarios run in the page tier
# (render-practice-graph-in-practice-explorer.story.ui.test.tsx), where the pane waits on a server that answers late.
DRAWN_BY_THE_PAGE = "what the pane shows while it waits is the page's; render-practice-graph-in-practice-explorer.story.ui.test.tsx runs it"
LEFT_OUT = {
    "render-practice-graph-in-practice-explorer/the-knowledge-graph-shows-what-it-is-reading-until-its-trees-show": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/a-tree-read-again-for-a-new-choice-shows-it-is-reading": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/the-knowledge-graph-stops-waiting-for-a-guidance-panel-that-does-not-answer": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/a-read-of-the-trees-that-ends-without-trees-says-what-happened": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/a-read-answered-after-a-newer-one-never-shows-its-trees": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/trees-read-whole-again-after-an-edit-stay-shown-while-they-are-read": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/an-edit-while-the-pane-shows-no-node-of-the-choice-asks-for-no-trees-again": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/the-file-explorer-s-graph-view-shows-it-waits-until-its-graph-is-read": "the graph view's waits are the page's; space/guidance_panel/app/shared/files/files-graph.spec.ts runs it",
    "render-practice-graph-in-practice-explorer/retry-reads-again-only-what-the-guidance-panel-is-missing": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/a-new-wait-for-the-guidance-panel-gets-its-full-10-seconds": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/a-failure-the-guidance-panel-has-read-past-is-not-said": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/retry-while-the-guidance-panel-reads-the-sessions-asks-for-them-once": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/retry-reads-the-chosen-stages-and-practices-again-when-the-guidance-panel-has-none": DRAWN_BY_THE_PAGE,
    "render-practice-graph-in-practice-explorer/coming-back-to-the-window-reads-no-tree-again": "what the pane reads when the window is focused is the page's; knowledge-graph-pane.test.tsx runs it",
}

globals().update(replay(load_shared(__file__, "render-practice-graph-in-practice-explorer"), DomainTier(), left_out=LEFT_OUT))
