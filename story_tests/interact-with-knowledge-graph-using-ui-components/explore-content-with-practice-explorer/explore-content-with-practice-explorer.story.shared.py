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

from pathlib import Path

from expects import equal, expect

from space.kanban.story_test import SharedStories
from harness.graph.spec_support import node_sent
from space.kanban.graph_view_examples import (
    BOARD_CODE,
    CHECKOUT_FLOW_READING_NO_CODE,
    LISTED,
    SCENARIOS,
    STORY_MAP,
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


# The person, 2026-12-18, after a restart (card e7d15976627e): pressing a story showed nothing in the Content Viewer
# until its files were read. The lines of a node read the first ten files listed that the graph had not read, whichever
# they were, and not the node's own.
OTHER_STORY_FILES = [f"story_tests/other/other_{number}_story.test.md" for number in range(11)]


def story_entry_unopened(world, name: str, paths: list[str]) -> dict:
    """The entry of the story called name, found by opening only the practice, its areas, epics and sub-epics above it,
    as a person reaches a story to press it without opening it."""
    session = session_of(world)
    pending = list(world.data_of(session.graph_trees(paths=paths))["trees"])
    while pending:
        entry = pending.pop(0)
        if node_sent(entry)["name"] == name:
            return entry
        if node_sent(entry)["type"] in ("Practice", "Area", "Epic", "SubEpic"):
            branch = world.data_of(session.graph_branch(node_id=node_sent(entry)["node_id"], paths=paths)) or entry
            pending = [*branch["children"], *pending]
    raise AssertionError(f"no story named {name} in the trees of {paths}")


@shared_stories.scenario("Open Several Files From Graph Nodes", "Selecting a story whose scenarios are not read yet reads them on the press")
def _(s):
    @s.given("the session lists checkout-flow's story map, eleven other story files and Delete Ticket's scenarios after them, none of the story files read yet")
    def _(world):
        seed_checkout_flow_with_graph_files(world, CHECKOUT_FLOW_READING_NO_CODE)
        for number, other in enumerate(OTHER_STORY_FILES):
            world.project.seed_file(other, f"## Story: Other {number}\n\n#### Scenario: other {number}\n\n*Given* a cart\n")
        world.listed = [STORY_MAP, *OTHER_STORY_FILES, SCENARIOS]
        world.story = story_entry_unopened(world, "Delete Ticket", world.listed)

    @s.when("the Person selects Delete Ticket in the Knowledge Graph app")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_sent(world.story)["node_id"], paths=world.listed))
        world.paths = [found["path"] for found in ranges]

    @s.then("the Content Viewer shows Delete Ticket's lines in its scenarios file, read on the press")
    def _(world):
        expect(SCENARIOS in world.paths).to(equal(True))

    @s.and_("none of the other story files listed is read")
    def _(world):
        session = session_of(world)
        expect([other for other in OTHER_STORY_FILES if session.graph.reads.has_read(Path(session.work_root) / other)]).to(equal([]))


