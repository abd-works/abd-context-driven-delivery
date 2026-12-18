from __future__ import annotations

from pathlib import Path
from expects import contain, equal, expect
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

from space.kanban.practice_explorer_examples import open_board_project
from story_test import and_, background, but_, given, pending, scenario, story, then, when

NOT_RUN_IN_PYTHON = "no Python step code yet: no Python story test ran this scenario before card 6166bf84557f"
WALKED_IN_THE_BROWSER = "only the page shows it: open-several-files-from-graph-nodes.story.ui_e2e_spec.py walks it in a browser"


# The person, 2026-12-18, after a restart (card e7d15976627e): pressing a story showed nothing in the Content Viewer
# until its files were read. The lines of a node read the first ten files listed that the graph had not read, whichever
# they were, and not the node's own.
OTHER_STORY_FILES = [f"story_tests/other/other_{number}_story.test.md" for number in range(11)]


def story_entry_unopened(world, name: str, paths: list[str]) -> dict:
    """The entry of the story called name, found by opening only the practice, its areas, epics and sub-epics above it,
    as a person reaches a story to press it without opening it."""
    session = session_of(world)
    to_look_at = list(world.data_of(session.graph_trees(paths=paths))["trees"])
    while to_look_at:
        entry = to_look_at.pop(0)
        if node_sent(entry)["name"] == name:
            return entry
        if node_sent(entry)["type"] in ("Practice", "Area", "Epic", "SubEpic"):
            branch = world.data_of(session.graph_branch(node_id=node_sent(entry)["node_id"], paths=paths)) or entry
            to_look_at = [*branch["children"], *to_look_at]
    raise AssertionError(f"no story named {name} in the trees of {paths}")


# Epic: Explore Content With Practice Explorer
# Orders: 0.10.0.5

# Story: Open Several Files From Graph Nodes
# Actor: Person
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | user request, 2026-11-15 | "except for you're now selecting file(s), eg more than one file opens" |
with story("Open Several Files From Graph Nodes"):
    with scenario("Selecting a node shows its lines"):
        with given("the Knowledge Graph app shows checkout-flow's graph"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with but_("no file is open"):
            self.lines = []
        with when("the Person selects Ticket.activate"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_id_of(self, "activate", LISTED), paths=LISTED))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("the Content Viewer shows lines 460 to 465 of ticket.py, the lines of Ticket.activate, and no other line of it"):
            expect(self.lines).to(equal([(TICKET_CODE, 2, 3)]))
    with scenario("Selecting a node whose file has moved says so"):
        pending(NOT_RUN_IN_PYTHON)
        with given("the Knowledge Graph app shows the class Ticket, read from *ticket.py*, and *ticket.py* was moved on disk since the graph was read"):
            raise NotImplementedError
        with when("the Person selects Ticket"):
            raise NotImplementedError
        with then("the Content Viewer says in Ticket's place that nothing is at *ticket.py*, naming the file"):
            raise NotImplementedError
        with and_("the node selected before stays selected, with its own file on show"):
            raise NotImplementedError
    with scenario("Selecting a node whose file changed since the graph read it shows the node's lines as the file is now"):
        pending(NOT_RUN_IN_PYTHON)
        with given("the Knowledge Graph app shows Ticket.close, read from lines 5 to 6 of *ticket.py*, and two lines were added at the top of *ticket.py* since the graph was read"):
            raise NotImplementedError
        with when("the Person selects Ticket.close"):
            raise NotImplementedError
        with then("the Content Viewer shows lines 7 to 8 of *ticket.py*, where Ticket.close is now"):
            raise NotImplementedError
    with scenario("Selecting nodes in two files shows the lines of both"):
        pending(NOT_RUN_IN_PYTHON)
        with given("the Knowledge Graph app shows checkout-flow's graph, with Ticket.activate selected"):
            raise NotImplementedError
        with when("the Person also selects Board.reread"):
            raise NotImplementedError
        with then("the Content Viewer shows the lines of Ticket.activate in ticket.py, then those of Board.reread in board.py"):
            raise NotImplementedError
    with scenario("Collapse one open file, then every open file"):
        pending(WALKED_IN_THE_BROWSER)
        with given("the Content Viewer shows nodes of ticket.py, board.py and story-map.md, one below another"):
            raise NotImplementedError
        with when("the Person collapses board.py"):
            raise NotImplementedError
        with then("board.py's node shows only its name, and those of ticket.py and story-map.md keep their lines"):
            raise NotImplementedError
        with when("the Person presses Collapse all"):
            raise NotImplementedError
        with then("every node shows only its name"):
            raise NotImplementedError
        with when("the Person presses Expand all"):
            raise NotImplementedError
        with then("every node shows its lines again"):
            raise NotImplementedError
    with scenario("Selecting a folder's node shows the lines it covers in every listed file below it"):
        with given("the Knowledge Graph app shows checkout-flow's graph"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person selects the Clean Engineering root, which no file's lines hold"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_id_of(self, "clean_engineering", LISTED), paths=LISTED))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("the Content Viewer shows the lines of ticket.py its classes cover"):
            expect(self.lines).to(contain((TICKET_CODE, 1, 9)))
        with and_("below them lines 104 to 397 of board.py, the lines Board covers"):
            expect(sorted(self.lines)).to(equal([(BOARD_CODE, 1, 3), (TICKET_CODE, 1, 9)]))
    with scenario("Selecting a package's node shows the lines it covers in every listed file below it"):
        pending(NOT_RUN_IN_PYTHON)
        with given("the Knowledge Graph app shows checkout-flow's graph, whose package kanban is the folder holding ticket.py and board.py"):
            raise NotImplementedError
        with when("the Person selects the package kanban"):
            raise NotImplementedError
        with then("the Content Viewer shows the lines of the class ticket.py holds and those of the class board.py holds"):
            raise NotImplementedError
        with but_("a package whose folder was moved since the graph was read is refused, naming the folder"):
            raise NotImplementedError
    with scenario("Selecting a node of another project shows that project's file"):
        pending(WALKED_IN_THE_BROWSER)
        with given("the Knowledge Graph app is opened on ++another project++ and shows checkout-flow's graph, whose class Ticket defines delete"):
            raise NotImplementedError
        with when("the Person selects Ticket.delete"):
            raise NotImplementedError
        with then("the Content Viewer shows Ticket.delete's lines in that project's ticket.py, not the CDD checkout's"):
            raise NotImplementedError
    with scenario("Selecting a story whose scenarios are not read yet reads them on the press"):
        with given("the session lists checkout-flow's story map, eleven other story files and Delete Ticket's scenarios after them, none of the story files read yet"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self, CHECKOUT_FLOW_READING_NO_CODE)
            for number, other in enumerate(OTHER_STORY_FILES):
                self.project.seed_file(other, f"## Story: Other {number}\n\n#### Scenario: other {number}\n\n*Given* a cart\n")
            self.listed = [STORY_MAP, *OTHER_STORY_FILES, SCENARIOS]
            self.story = story_entry_unopened(self, "Delete Ticket", self.listed)
        with when("the Person selects Delete Ticket in the Knowledge Graph app"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_sent(self.story)["node_id"], paths=self.listed))
            self.paths = [found["path"] for found in ranges]
        with then("the Content Viewer shows Delete Ticket's lines in its scenarios file, read on the press"):
            expect(SCENARIOS in self.paths).to(equal(True))
        with and_("none of the other story files listed is read"):
            session = session_of(self)
            expect([other for other in OTHER_STORY_FILES if session.graph.reads.has_read(Path(session.work_root) / other)]).to(equal([]))
