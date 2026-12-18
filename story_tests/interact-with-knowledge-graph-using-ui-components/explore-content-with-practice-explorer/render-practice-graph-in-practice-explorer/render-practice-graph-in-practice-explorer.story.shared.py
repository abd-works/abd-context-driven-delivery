"""Render Practice Graph In Practice Explorer: the shared scenarios the Python tiers replay.

Scenarios: render_practice_graph_in_practice_explorer_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/explore-graph-in-files-app/explore-graph-in-files-app.story.shared.py, whose notes follow.

Explore Graph In Files App: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/
explore_graph_in_files_app_story.test.md. Map: .context/story-map.md, (E) Explore Graph In Files App.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd
tools spec replay the same steps. Only the scenarios built so far are here: Expand Practice Tree In Files App, Follow
Relationships Under Node In Files App, Filter Graph By Node Type And Connector In Files App, Apply Pattern Overlays In
Files App and Open Calls Across Files In Files App. Covered by the Files app's own specs (`space/guidance_panel/app/shared/files/files-graph.spec.ts`),
not here, because only the page shows them: each node's kind mark, the load steps while the graph reads, and a call
opened in place in the source view. The Thens below check what the session answers the page for each.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/switch-files-app-between-files-and-graph/switch-files-app-between-files-and-graph.story.shared.py, whose notes follow.

Switch Files App Between Files And Graph: the shared scenarios the Python tiers replay.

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

import time
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect, contain
from harness.process import whole_path as whole_path_module
from space.kanban.story_test import SharedStories
from harness.graph.spec_support import node_sent
from space.kanban.graph_view_examples import (
    BOARD_CODE,
    CHECKOUT_FLOW_READING_NO_CODE,
    TICKET_CODE,
    LISTED,
    node_id_of,
    seed_checkout_flow_with_graph_files,
    session_of,
    opened_entries,
    opened_entry_named,
    STORY_MAP,
    STORY_MAP_TEXT,
    RESTORE_TEST,
    SCENARIOS,
    SCENARIOS_TEXT,
    SHARED_STORY,
    STEP_STORY,
    STORY_MAP_DRAWIO,
    CODE_ONLY_SCENARIOS,
    seed_story_map_drawing,
    STORY_TEST,
    STORY_TEST_TEXT,
)

shared_stories = SharedStories("Render Practice Graph In Practice Explorer")


# --- Moved from explore-graph-in-files-app.story.shared.py --------------------------------------------------------


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "Opening a node shows one level of its children")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph with the Clean Engineering tree collapsed")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens Ticket")
    def _(world):
        world.ticket = world.data_of(session_of(world).graph_branch(node_id=node_id_of(world, "Ticket", LISTED), paths=LISTED))

    @s.then("Ticket shows its operations and its dependsOn group, but their own children stay hidden until they are opened")
    def _(world):
        shown = world.ticket["children"]
        parts = [node_sent(child)["name"] for child in shown if not child["edge"]]
        groups = list(dict.fromkeys(child["edge"]["kind"] for child in shown if child["edge"]))
        shown_below = [grandchild for child in shown for grandchild in child["children"]]
        expect((parts, groups, shown_below)).to(equal((["activate", "close", "delete"], ["dependsOn"], [])))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "An operation lists the operations it invokes")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph with Ticket opened")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens Ticket.delete")
    def _(world):
        world.delete = world.data_of(session_of(world).graph_branch(node_id=node_id_of(world, "delete", LISTED), paths=LISTED))

    @s.then("Ticket.delete shows an invokes group holding Board.reread")
    def _(world):
        invoked = [node_sent(child)["name"] for child in world.delete["children"] if (child["edge"] or {}).get("kind") == "invokes"]
        expect(invoked).to(equal(["reread"]))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "Selecting a related node opens the related node alone, in its own file")
def _(s):
    @s.given("Ticket.delete is selected and ticket.py is open")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session = session_of(world)
        delete = world.data_of(session.graph_branch(node_id=node_id_of(world, "delete", LISTED), paths=LISTED))
        world.invoked = next(child for child in delete["children"] if (child["edge"] or {}).get("kind") == "invokes")

    @s.when("the Person selects Board.reread under Ticket.delete's invokes")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_sent(world.invoked)["node_id"], paths=LISTED))
        world.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]

    @s.then("board.py opens at Board.reread, but ticket.py, which holds Ticket.delete, is no longer open")
    def _(world):
        expect(world.lines).to(equal([(BOARD_CODE, 2, 3)]))


# --- Moved from switch-files-app-between-files-and-graph.story.shared.py ------------------------------------------


def names_in(world, paths: list[str]) -> list[str]:
    """Every node's name in the trees answered for paths, each branch opened as the page opens it."""
    return [node_sent(entry)["name"] for entry, _above in opened_entries(world, paths)]


def names_above(world, name: str, paths: list[str]) -> list[str]:
    """The names of the nodes above the node named name in the trees answered for paths, from its tree's root down."""
    return opened_entry_named(world, name, paths)[1]


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "The Knowledge Graph app shows the practice trees the session reads")
def _(s):
    # examples: this checkout, another project
    # outline-examples: {"this checkout": {"example": "this checkout", "project": "the CDD checkout", "ticket operations": "Ticket.activate, Ticket.close and Ticket.delete"}, "another project": {"example": "another project", "project": "++another project++", "ticket operations": "Ticket.close and Ticket.delete alone, not the CDD checkout's Ticket"}}
    @s.given("the guidance page is open on {project}, whose checkout-flow session reads its Stories and Clean Engineering files")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, LISTED)

    @s.then("the Knowledge Graph app shows the Stories and Clean Engineering practice trees")
    def _(world):
        expect(world.names).to(contain("stories", "clean_engineering", "Delete Ticket", "Ticket", "Board"))

    @s.and_("they are the graph of {project}, whose class Ticket holds {ticket operations}")
    def _(world):
        pass


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "The Stories tree holds the project's story map")
def _(s):
    @s.given("the project's .context holds checkout-flow's story map, and an old story map is left in harness/.context/stories")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, [STORY_MAP])

    @s.then("the Stories tree holds Delete Ticket, and none of the old story map's epics")
    def _(world):
        expect(("Delete Ticket" in world.names, "Run Old Layout" in world.names)).to(equal((True, False)))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "The Stories tree holds a story the map holds from its story test in code alone")
def _(s):
    @s.given("the Files app lists only the code formats, so of the Stories files only Delete Ticket's and Restore Ticket's story tests")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        # Delete Ticket's story tests in code are its with-block test and Remove Tickets' shared story test, which both
        # write a ticket is deleted; the session's whole graph places that scenario's Python in the shared one.
        world.names = names_in(world, [STORY_TEST, SHARED_STORY, RESTORE_TEST])

    @s.then("the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket from the story test's folders, with its scenario")
    def _(world):
        expect(world.names).to(contain("Manage Tickets", "Remove Tickets", "Delete Ticket", "a ticket is deleted"))

    @s.then("no Restore Ticket, which only its story test holds and the story map does not")
    def _(world):
        expect("Restore Ticket" in world.names).to(equal(False))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A story map listed with a code story test keeps every epic of the map")
def _(s):
    @s.given("checkout-flow's story map holds Manage Tickets and Plan Releases, with Plan Releases' story Cut Release")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(STORY_MAP, STORY_MAP_TEXT + "(E) Plan Releases\n    (S) Person --> Cut Release\n")

    @s.and_("the session reads the story map with Delete Ticket's and Restore Ticket's story tests")
    def _(world):
        world.listed = [STORY_MAP, STORY_TEST, SHARED_STORY, RESTORE_TEST]

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, world.listed)

    @s.then("the Stories tree holds Manage Tickets and Plan Releases, with Cut Release, read from the story map")
    def _(world):
        expect(world.names).to(contain("Manage Tickets", "Plan Releases", "Cut Release"))

    @s.then("Delete Ticket is the story map's story, holding the scenario its story test holds")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, "Delete Ticket", world.listed), paths=world.listed))
        expect([found["path"] for found in ranges]).to(equal([STORY_MAP, STORY_TEST, SHARED_STORY]))

    @s.and_("holds no Restore Ticket, which only its story test holds, under Manage Tickets or anywhere else")
    def _(world):
        expect(world.names.count("Restore Ticket")).to(equal(0))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A story map listed in markdown and drawio is read once, from its markdown")
def _(s):
    @s.given("the session reads checkout-flow's story map in markdown and in drawio")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(".context/story-map.drawio", world.project.root.joinpath(STORY_MAP).read_text(encoding="utf-8").replace("Manage Tickets", "Manage Tickets In Drawio"))

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, [STORY_MAP, ".context/story-map.drawio"])

    @s.then("the Stories tree holds Delete Ticket once, from the markdown")
    def _(world):
        expect((world.names.count("Delete Ticket"), "Manage Tickets In Drawio" in world.names)).to(equal((1, False)))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "The Stories tree holds a story's scenarios listed in markdown")
def _(s):
    @s.given("the session's format filter chooses only the markdown formats, and the session reads checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, [STORY_MAP, SCENARIOS])

    @s.then("Delete Ticket holds its scenario and its steps from the scenarios file")
    def _(world):
        expect(world.names).to(contain("Delete Ticket", "a ticket is deleted", "given a ticket on the board"))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A story map listed with only markdown chosen holds no scenario only code holds")
def _(s):
    @s.given("the session's format filter chooses only the markdown formats, and the session reads checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session_of(world).guidance.select(None, None, ["markdown"])

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, [STORY_MAP, SCENARIOS])

    @s.then("Delete Ticket holds the scenario its markdown holds")
    def _(world):
        expect(world.names).to(contain("Delete Ticket", "a ticket is deleted"))

    @s.then("none of the scenarios only its story tests in code hold")
    def _(world):
        expect([name for name in CODE_ONLY_SCENARIOS if name in world.names]).to(equal([]))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A story map listed with only the diagram chosen holds the map alone")
def _(s):
    @s.given("checkout-flow's story map is drawn in drawio beside its markdown")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        seed_story_map_drawing(world)

    @s.and_("the session's format filter chooses only the diagram formats, and the session reads the story map's drawio")
    def _(world):
        session_of(world).guidance.select(None, None, ["diagram"])

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, [STORY_MAP_DRAWIO])

    @s.then("the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket")
    def _(world):
        expect(world.names).to(contain("Manage Tickets", "Remove Tickets", "Delete Ticket"))

    @s.then("holds no scenario")
    def _(world):
        expect([name for name in ("a ticket is deleted", *CODE_ONLY_SCENARIOS) if name in world.names]).to(equal([]))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A story map listed with code chosen holds its scenarios and its story tests")
def _(s):
    @s.given("the session's format filter chooses the markdown and code formats, and the session reads checkout-flow's story map, Delete Ticket's scenarios and its story tests in code")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        # The scenarios and the story tests are the Specification and Implementation stages' fidelities, which offer code.
        session_of(world).guidance.select(["specification", "implementation"], None, ["markdown", "code"])
        world.listed = [STORY_MAP, SCENARIOS, STORY_TEST, SHARED_STORY, STEP_STORY]

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, world.listed)

    @s.then("Delete Ticket holds the scenario its markdown holds and the scenarios only its story tests in code hold")
    def _(world):
        expect(world.names).to(contain("Delete Ticket", "a ticket is deleted", *CODE_ONLY_SCENARIOS))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A story listed only by its story map holds its scenarios")
def _(s):
    @s.given("the session reads only checkout-flow's story map, .context/story-map.md")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.but_("not Delete Ticket's scenarios file under story_tests")
    def _(world):
        pass

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, [STORY_MAP])

    @s.then("Delete Ticket holds its scenario and its steps, read from its scenarios file")
    def _(world):
        expect(world.names).to(contain("Delete Ticket", "a ticket is deleted", "given a ticket on the board"))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "The Knowledge Graph shows what it is reading until its trees show")
def _(s):
    @s.given("the guidance page opens on checkout-flow's session, and the guidance panel has not yet answered its chosen stages, practices and formats")
    def _(world):
        raise NotImplementedError

    @s.when("the Knowledge Graph pane shows")
    def _(world):
        raise NotImplementedError

    @s.then("the pane shows it waits for the guidance panel's choice")
    def _(world):
        raise NotImplementedError

    @s.and_("once the panel has answered, it shows it reads the session's graph, with the time it has taken, until the Stories and Clean Engineering trees show")
    def _(world):
        raise NotImplementedError

    @s.but_("the pane is never empty with no sign while it waits")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A tree read again for a new choice shows it is reading")
def _(s):
    @s.given("the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees")
    def _(world):
        raise NotImplementedError

    @s.when("the Person chooses another stage in the guidance panel")
    def _(world):
        raise NotImplementedError

    @s.then("the pane shows it reads the session's graph until the trees of the new choice show")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "The Knowledge Graph stops waiting for a guidance panel that does not answer")
def _(s):
    @s.given("the guidance page opens on checkout-flow's session, and the guidance panel has not answered its chosen stages, practices and formats")
    def _(world):
        raise NotImplementedError

    @s.when("10 seconds pass with no answer from the guidance panel")
    def _(world):
        raise NotImplementedError

    @s.then("the pane stops showing it waits, and says the guidance panel has not answered its choice of stages, practices and formats")
    def _(world):
        raise NotImplementedError

    @s.and_("it offers Retry, which asks the guidance panel for its choice again and shows the pane waits for it again")
    def _(world):
        raise NotImplementedError

    @s.and_("when the guidance panel's last read failed, the pane draws no failure, and the failure shows on the guidance panel's error icon")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A read of the trees that ends without trees says what happened")
def _(s):
    # examples: read fails, read holds nothing
    # outline-examples: {"read fails": {"example": "read fails", "ends": "fails with the cdd server's error", "said": "nothing of the failure, which shows on the guidance panel's error icon with the server's error"}, "read holds nothing": {"example": "read holds nothing", "ends": "answers no tree", "said": "the session's graph holds no node of the chosen stages, practices and formats in the files the page lists"}}
    @s.given("the Knowledge Graph pane reads checkout-flow's graph for the guidance panel's choice")
    def _(world):
        raise NotImplementedError

    @s.when("the read {ends}")
    def _(world):
        raise NotImplementedError

    @s.then("the pane stops showing it reads")
    def _(world):
        raise NotImplementedError

    @s.and_("it says {said}")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A read answered after a newer one never shows its trees")
def _(s):
    @s.given("the Knowledge Graph pane reads checkout-flow's trees as it opens")
    def _(world):
        raise NotImplementedError

    @s.and_("before that read answers, an edit of a node at the top of a practice has the trees read whole again")
    def _(world):
        raise NotImplementedError

    @s.when("the read after the edit answers, then the read the pane opened with")
    def _(world):
        raise NotImplementedError

    @s.then("the pane shows the trees the read after the edit answered")
    def _(world):
        raise NotImplementedError

    @s.but_("never the older trees the first read answered")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "Trees read whole again after an edit stay shown while they are read")
def _(s):
    @s.given("the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees")
    def _(world):
        raise NotImplementedError

    @s.when("an edit of a node at the top of a practice has the trees read whole again")
    def _(world):
        raise NotImplementedError

    @s.then("the Stories and Clean Engineering trees stay shown while they are read")
    def _(world):
        raise NotImplementedError

    @s.and_("the load steps show under them, with the time the read has taken, until it answers")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "The File Explorer's graph view shows it waits until its graph is read")
def _(s):
    @s.given("the File Explorer shows its graph view while the page still lists checkout-flow's files")
    def _(world):
        raise NotImplementedError

    @s.when("the files are listed and the graph of them is read")
    def _(world):
        raise NotImplementedError

    @s.then("the graph view says it reads the files the session lists, then that it reads the session's graph, until the Stories and Clean Engineering trees show")
    def _(world):
        raise NotImplementedError

    @s.but_("it never says the graph holds no node of these files before the read answers")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "Retry reads again only what the guidance panel is missing")
def _(s):
    @s.given("the guidance panel has read checkout-flow's chosen stages, practices and formats, but its read of what they show failed, and the pane says the panel has not answered")
    def _(world):
        raise NotImplementedError

    @s.when("the Person retries twice before the guidance panel answers")
    def _(world):
        raise NotImplementedError

    @s.then("the guidance panel reads again what the chosen stages, practices and formats show, once, and reads nothing else again")
    def _(world):
        raise NotImplementedError

    @s.and_("once that read answers, the pane reads checkout-flow's graph for the choice and shows its Stories and Clean Engineering trees")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A new wait for the guidance panel gets its full 10 seconds")
def _(s):
    @s.given("the pane said the guidance panel had not answered, and the panel has answered checkout-flow's choice since")
    def _(world):
        raise NotImplementedError

    @s.when("the Person opens another session in the guidance panel")
    def _(world):
        raise NotImplementedError

    @s.then("the pane shows it waits for the guidance panel's choice of the session opened")
    def _(world):
        raise NotImplementedError

    @s.and_("it says the guidance panel has not answered only once 10 seconds more pass with no answer")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A failure the guidance panel has read past is not said")
def _(s):
    @s.given("the guidance panel's read of checkout-flow's chosen stages and practices failed, and its read of what they show waits on the cdd server")
    def _(world):
        raise NotImplementedError

    @s.when("the guidance panel reads the chosen stages and practices again and they answer")
    def _(world):
        raise NotImplementedError

    @s.then("once 10 seconds pass with no answer of what they show, the pane says the guidance panel has not answered its choice of stages, practices and formats")
    def _(world):
        raise NotImplementedError

    @s.but_("it does not say the failure of the read that has answered since")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "Retry while the guidance panel reads the sessions asks for them once")
def _(s):
    @s.given("the guidance page opens on checkout-flow's session, and the guidance panel's read of the sessions has not answered for 10 seconds")
    def _(world):
        raise NotImplementedError

    @s.when("the Person retries")
    def _(world):
        raise NotImplementedError

    @s.then("the guidance panel waits on the read of the sessions under way and asks for the sessions no second time")
    def _(world):
        raise NotImplementedError

    @s.and_("once the sessions answer, the guidance panel shows checkout-flow's session")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "Retry reads the chosen stages and practices again when the guidance panel has none")
def _(s):
    @s.given("the guidance panel opened checkout-flow's session, but its read of the chosen stages and practices failed, and the pane says the panel has not answered")
    def _(world):
        raise NotImplementedError

    @s.when("the Person retries")
    def _(world):
        raise NotImplementedError

    @s.then("the guidance panel reads checkout-flow's chosen stages and practices again at once")
    def _(world):
        raise NotImplementedError

    @s.and_("once they answer, the pane reads checkout-flow's graph for the choice and shows its Stories and Clean Engineering trees")
    def _(world):
        raise NotImplementedError


# The kanban module's card, which names the module its folder is, so the Clean Engineering tree shows it from its name.
KANBAN_CARD = "space/kanban/.context/module-context.md"
KANBAN_CARD_TEXT = "# space/kanban\nThe board shows every ticket.\n"

# The files the page lists in the scenario below: the story map, Delete Ticket's scenarios, and the ticket and board code.
LISTED_WITH_SCENARIOS = [STORY_MAP, SCENARIOS, TICKET_CODE, BOARD_CODE]


def unread_of(world, files: list[str]) -> list[str]:
    """Those of files, named from the project, that the session's graph has not read."""
    session = session_of(world)
    return [file for file in files if not session.graph.reads.has_read(Path(session.work_root) / file)]


def branch_named(world, entries: list[dict], name: str) -> dict:
    """The entry called name among entries, opened as the page opens it (session.graph_branch)."""
    entry = next((each for each in entries if "node" in each and node_sent(each)["name"] == name), None)
    assert entry is not None, f"no {name} among {[node_sent(each)['name'] if 'node' in each else each for each in entries]}"
    return world.data_of(session_of(world).graph_branch(node_id=node_sent(entry)["node_id"], paths=LISTED_WITH_SCENARIOS))


def child_names(entry: dict) -> list[str]:
    return [node_sent(child)["name"] for child in entry["children"] if "node" in child]


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "The tree reads a node's file only when the node is opened")
def _(s):
    @s.given("the session lists checkout-flow's story map, Delete Ticket's scenarios and its ticket code and board code, and its graph holds the story map and the kanban module's card")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(KANBAN_CARD, KANBAN_CARD_TEXT)

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.trees = world.data_of(session_of(world).graph_trees(paths=LISTED_WITH_SCENARIOS))["trees"]

    @s.then("the Stories practice tree shows, with Delete Ticket's scenarios still not read")
    def _(world):
        stories = [tree for tree in world.trees if node_sent(tree)["node_id"].startswith("stories:")]
        expect((len(stories), unread_of(world, [SCENARIOS]))).to(equal((1, [SCENARIOS])))

    @s.and_("the Clean Engineering practice tree shows, with the ticket code and the board code still not read")
    def _(world):
        engineering = [tree for tree in world.trees if node_sent(tree)["node_id"].startswith("clean_engineering:")]
        expect((len(engineering), unread_of(world, [TICKET_CODE, BOARD_CODE]))).to(equal((1, [TICKET_CODE, BOARD_CODE])))

    @s.when("the Person opens the epic Manage Tickets, then its sub-epic Remove Tickets")
    def _(world):
        stories = next(tree for tree in world.trees if node_sent(tree)["node_id"].startswith("stories:"))
        opened = world.data_of(session_of(world).graph_branch(node_id=node_sent(stories)["node_id"], paths=LISTED_WITH_SCENARIOS))
        story_map = branch_named(world, opened["children"], "Story Map")
        world.remove_tickets = branch_named(world, branch_named(world, story_map["children"], "Manage Tickets")["children"], "Remove Tickets")

    @s.then("Remove Tickets shows Delete Ticket, from the story map alone, with Delete Ticket's scenarios still not read")
    def _(world):
        expect(("Delete Ticket" in child_names(world.remove_tickets), unread_of(world, [SCENARIOS]))).to(equal((True, [SCENARIOS])))

    @s.when("the Person opens Delete Ticket")
    def _(world):
        world.delete_ticket = branch_named(world, world.remove_tickets["children"], "Delete Ticket")

    @s.then("Delete Ticket shows its scenario a ticket is deleted, read from its scenarios file")
    def _(world):
        expect(("a ticket is deleted" in child_names(world.delete_ticket), unread_of(world, [SCENARIOS]))).to(equal((True, [])))

    @s.and_("the ticket code and the board code are still not read")
    def _(world):
        expect(unread_of(world, [TICKET_CODE, BOARD_CODE])).to(equal([TICKET_CODE, BOARD_CODE]))


# The notes a large project lists beside checkout-flow's files, none of them on the disk: the Knowledge Graph app sends
# every file the page lists with each node it opens, 9,052 of them on this repository (card 789435d8660d). Dataset
# checkout-flow-and-3000-listed-notes-not-on-disk; session_graph_heavy_spec times the same call on a git project of
# 9,000 files, 4,300 of them not tracked yet (a-project-of-9000-files-4300-untracked).
MANY_NOTES = 3000
LISTED_MANY = [*LISTED, *(f"notes/note-{number}.md" for number in range(MANY_NOTES))]
# The most folders deep a listed file is named, so a path the disk was asked for is matched to the file listed by its end.
LISTED_DEPTH = max(len(Path(listed).parts) for listed in LISTED_MANY)
# The most a person waits for a node to open once the page has opened it before.
NODE_OPENS_SECONDS = 1.0


def listed_among(looked_up: list[Path]) -> list[str]:
    """Each of looked_up that names a file of LISTED_MANY, by the name it is listed with, in order."""
    listed = set(LISTED_MANY)
    named = ("/".join(path.parts[-depth:]) for path in looked_up for depth in range(1, LISTED_DEPTH + 1))
    return sorted(name for name in named if name in listed)


def looked_up_on_disk(world, call):
    """call's answer, noting in world.looked_up each path the session asked the disk for while it ran (``whole_path``,
    ``Path.resolve``): the lookup that took most of every branch read of the Knowledge Graph app."""
    asked_of_disk, resolve = whole_path_module._asked_of_disk, Path.resolve
    world.looked_up = []

    def asked(path):
        world.looked_up.append(Path(path))
        return asked_of_disk(path)

    def resolved(path, strict=False):
        world.looked_up.append(path)
        return resolve(path, strict)

    with patch.object(whole_path_module, "_asked_of_disk", asked), patch.object(Path, "resolve", resolved):
        return call()


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A node opens at once with every file of a large project listed")
def _(s):
    @s.given("the session lists every file of a project of thousands of files, and the Knowledge Graph app has opened Ticket once")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.ticket_id = node_id_of(world, "Ticket", LISTED)
        session_of(world).graph_branch(node_id=world.ticket_id, paths=LISTED_MANY)

    # The lookups the graph makes whatever is listed, the baseline the last And compares with (from the review of card
    # 8712105d8c54: opening it inside that And hid a second open in a check).
    @s.and_("it has opened Ticket again with only Ticket's code listed, noting each file it looked up on the disk")
    def _(world):
        looked_up_on_disk(world, lambda: session_of(world).graph_branch(node_id=world.ticket_id, paths=[TICKET_CODE]))
        world.looked_up_with_ticket_code = listed_among(world.looked_up)

    @s.when("the Knowledge Graph app opens Ticket again")
    def _(world):
        started = time.perf_counter()
        world.ticket = world.data_of(looked_up_on_disk(world, lambda: session_of(world).graph_branch(node_id=world.ticket_id, paths=LISTED_MANY)))
        world.seconds = time.perf_counter() - started

    @s.then("Ticket shows its operations within 1 second on dataset checkout-flow-and-3000-listed-notes-not-on-disk")
    def _(world):
        operations = [node_sent(child)["name"] for child in world.ticket["children"] if not child["edge"]]
        expect((operations, world.seconds < NODE_OPENS_SECONDS)).to(equal((["activate", "close", "delete"], True)))

    # Every listed file, not the notes alone (from the review of card e82520a21492): a lookup made for the list shows as
    # one the same open makes with only Ticket's code listed does not. The graph itself checks the story map Stories
    # names its tree from and the code file Ticket is read from, whatever is listed, so those count only beyond that.
    @s.and_("none of the listed files is looked up on the disk again")
    def _(world):
        expect(listed_among(world.looked_up)).to(equal(world.looked_up_with_ticket_code))


# The files of a project with no story map: Delete Ticket's scenarios and its story test, whose folders and names are
# its map (card 789435d8660d).
NO_MAP_LISTED = [SCENARIOS, STORY_TEST]


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "The Stories tree of a project with no story map holds the epics and stories of its story files")
def _(s):
    @s.given("checkout-flow's project holds no story map, only Delete Ticket's scenarios and its story test under story_tests/manage-tickets/remove-tickets")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW_READING_NO_CODE)
        for path, text in ((SCENARIOS, SCENARIOS_TEXT), (STORY_TEST, STORY_TEST_TEXT)):
            world.project.seed_file(path, text)

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.names = names_in(world, NO_MAP_LISTED)

    @s.then("the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket, read from the folders and names of its story files")
    def _(world):
        expect(world.names).to(contain("Manage Tickets", "Remove Tickets", "Delete Ticket"))

    @s.and_("Delete Ticket holds its scenario a ticket is deleted")
    def _(world):
        expect(names_above(world, "a ticket is deleted", NO_MAP_LISTED)[-1:]).to(equal(["Delete Ticket"]))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "An edit while the pane shows no node of the choice asks for no trees again")
def _(s):
    @s.given("the Knowledge Graph pane says the session's graph holds no node of the chosen stages, practices and formats in checkout-flow's files")
    def _(world):
        raise NotImplementedError

    @s.when("a chat edits a node at the top of a practice in the session's graph")
    def _(world):
        raise NotImplementedError

    @s.then("the pane asks the cdd server for no trees again")
    def _(world):
        raise NotImplementedError

    @s.and_("it still says the session's graph holds no node of the chosen stages, practices and formats")
    def _(world):
        raise NotImplementedError


# Card 14a76208644d (the person's page, 2026-12-17: "1976 files are not read yet" for good): a read of the trees took the
# first ten files listed not read yet, whether a practice reads them or not, so ten notes listed first were taken on
# every call, none of them read, and the code behind them never was.
NOTES = [f"notes/a_note_{number:02}.txt" for number in range(12)]


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "Files no practice reads never hold back a class's file")
def _(s):
    @s.given("the page lists twelve notes in text files, which no practice reads, before checkout-flow's ticket.py, which holds Ticket, and the session's graph has read none of them")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        for note in NOTES:
            world.project.seed_file(note, "A note no practice reads.\n")
        world.listed = [*NOTES, TICKET_CODE]

    @s.when("the Knowledge Graph pane reads its trees")
    def _(world):
        world.answered = world.data_of(session_of(world).graph_trees(paths=world.listed))

    @s.then("the read reads ticket.py, and the Clean Engineering tree shows Ticket")
    def _(world):
        expect((unread_of(world, [TICKET_CODE]), node_sent(opened_entry_named(world, "Ticket", world.listed)[0])["name"])).to(equal(([], "Ticket")))

    @s.and_("the pane says no file is left not read yet, since the notes are files no practice reads")
    def _(world):
        expect(world.answered["files_waiting"]).to(equal([]))


# The person, 2026-12-18 (card e7d15976627e): with Stories alone switched on, the Knowledge Graph said "1971 files are
# not read yet" and the count never went down: a practice switched off, which the session's graph holds all the same,
# read the code listed for its tree, ten files a call.
CODE_LISTED = [TICKET_CODE, BOARD_CODE]


def practices_of(answered: dict) -> list[str]:
    """The practice of each tree a read of the trees answered."""
    return [tree["node"]["practice"] for tree in answered["trees"]]


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "A practice switched off reads no file for the trees")
def _(s):
    @s.given("only Stories is switched on for checkout-flow, and the session lists its story map, its ticket code and its board code, which the graph has not read")
    def _(world):
        seed_checkout_flow_with_graph_files(world, CHECKOUT_FLOW_READING_NO_CODE)
        world.listed = [STORY_MAP, *CODE_LISTED]

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.answered = world.data_of(session_of(world).graph_trees(paths=world.listed))

    @s.then("the Stories tree shows, and neither the ticket code nor the board code is read, since only practices switched off read them")
    def _(world):
        expect((practices_of(world.answered), unread_of(world, CODE_LISTED))).to(equal((["stories"], CODE_LISTED)))

    @s.and_("the pane says no file is left not read yet")
    def _(world):
        expect(world.answered["files_waiting"]).to(equal([]))


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "Coming back to the window reads no tree again")
def _(s):
    @s.given("the Knowledge Graph app shows the Clean Engineering tree")
    def _(world):
        raise NotImplementedError("the page's; knowledge-graph-pane.test.tsx runs it")

    @s.when("the Person leaves the window and comes back to it")
    def _(world):
        raise NotImplementedError("the page's; knowledge-graph-pane.test.tsx runs it")

    @s.then("the Knowledge Graph app reads none of its trees again, since only an edit moving the change log or a choice moving the guidance version changes what it shows")
    def _(world):
        raise NotImplementedError("the page's; knowledge-graph-pane.test.tsx runs it")


@shared_stories.scenario("Render Practice Graph In Practice Explorer", "After a restart the trees come from the saved graph")
def _(s):
    @s.given("only Stories is switched on for checkout-flow, its graph was saved with its story map, and the cdd server started again since")
    def _(world):
        seed_checkout_flow_with_graph_files(world, CHECKOUT_FLOW_READING_NO_CODE)
        world.listed = [STORY_MAP, *CODE_LISTED]
        session = session_of(world)
        session.graph_trees(paths=world.listed)
        session.graph.save_json()
        # What a restart leaves: the saved graph, and no graph in memory.
        session.session_graph.forget()

    @s.when("the Person opens the Knowledge Graph app with the story map, the ticket code and the board code listed")
    def _(world):
        world.answered = world.data_of(session_of(world).graph_trees(paths=world.listed))

    @s.then("the Stories tree shows from the saved graph, without the graph being read whole again")
    def _(world):
        expect((practices_of(world.answered), world.answered["rebuilt_because"])).to(equal((["stories"], "")))

    @s.and_("neither the ticket code nor the board code is read")
    def _(world):
        expect(unread_of(world, CODE_LISTED)).to(equal(CODE_LISTED))


