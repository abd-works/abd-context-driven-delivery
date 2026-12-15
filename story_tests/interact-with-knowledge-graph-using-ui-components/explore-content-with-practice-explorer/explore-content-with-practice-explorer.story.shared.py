"""Explore Content With Practice Explorer: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/
switch_files_app_between_files_and_graph_story.test.md and, for what a selected node opens, story_tests/
review-generated-work-in-file-viewer/open-graph-nodes-in-files-app/open_graph_nodes_in_files_app_story.test.md.
Map: .context/story-map.md, (E) Switch Files App Between Files And Graph and (E) Open Graph Nodes In Files App.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd
tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the Files app's own specs (`space/guidance_panel/app/shared/files/files-graph.spec.ts`), not here, because only the page
shows them: the file bar's Graph button, each tree drawn collapsed, the open file kept open, switching back to the files,
the practice toggles and the chat bar's dots narrowing the graph, files opening below the first, folds opening around the
selected nodes, and the page scrolling to them. The Thens below check what the session answers the page for each: the
practice trees of the files listed, and the lines a selected node covers in each file.
"""

from __future__ import annotations

from expects import equal, expect

from space.kanban.story_test import SharedStories
from space.kanban.graph_view_examples import (
    BOARD_CODE,
    LISTED,
    TICKET_CODE,
    node_id_of,
    seed_checkout_flow_with_graph_files,
    session_of,
)

shared_stories = SharedStories("Explore Content With Practice Explorer")

def lines_of(world, name: str) -> list[tuple[str, int, int]]:
    ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, name, LISTED), paths=LISTED))
    return [(found["path"], found["start_line"], found["end_line"]) for found in ranges]


# --- Switch Files App To Graph View -------------------------------------------------------------------------------


@shared_stories.scenario("Open Several Files From Graph Nodes", "Selecting a node shows its lines")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects Ticket.activate")
    def _(world):
        world.lines = lines_of(world, "activate")

    @s.then("ticket.py opens at the lines Ticket.activate covers")
    def _(world):
        expect(world.lines).to(equal([(TICKET_CODE, 2, 3)]))


@shared_stories.scenario("Open Several Files From Graph Nodes", "Selecting a folder's node shows the lines it covers in every listed file below it")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the Clean Engineering root, which no file's lines hold")
    def _(world):
        world.lines = lines_of(world, "clean_engineering")

    @s.then("ticket.py and board.py both open, board.py at the lines Board covers")
    def _(world):
        expect(sorted(world.lines)).to(equal([(BOARD_CODE, 1, 3), (TICKET_CODE, 1, 9)]))
