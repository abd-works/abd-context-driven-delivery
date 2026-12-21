from __future__ import annotations

import time
from pathlib import Path
from unittest.mock import patch
from expects import equal, expect, contain
from harness.process import whole_path as whole_path_module
from harness.graph.spec_support import node_sent
from space.kanban.graph_view_examples import (
    BOARD_CODE,
    CHECKOUT_FLOW_READING_NO_CODE,
    TICKET_CODE,
    LISTED,
    OLD_MAP,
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

from space.kanban.board_project_examples import open_board_project
from story_test import and_, background, but_, given, pending, scenario, story, then, when
from space.session.spec_support.guidance_presses import choose

NOT_RUN_IN_PYTHON = "no Python step code yet: no Python story test ran this scenario before card 6166bf84557f"
# What the Knowledge Graph pane shows while it waits is drawn by the page alone, where the pane waits on a server that
# answers late, so these scenarios' steps run in the page story test.
DRAWN_BY_THE_PAGE = "what the pane shows while it waits is the page's; render-practice-graph-in-practice-explorer.story.ui.test.tsx runs it"
FILES_GRAPH_VIEW = "the graph view's waits are the page's; panel/apps/guidance_panel/shared/files/files-graph.spec.ts runs it"
PANE_ON_FOCUS = "what the pane reads when the window is focused is the page's; knowledge-graph-pane.test.tsx runs it"


def names_in(world, paths: list[str]) -> list[str]:
    """Every node's name in the trees answered for paths, each branch opened as the page opens it."""
    return [node_sent(entry)["name"] for entry, _above in opened_entries(world, paths)]


def names_above(world, name: str, paths: list[str]) -> list[str]:
    """The names of the nodes above the node named name in the trees answered for paths, from its tree's root down."""
    return opened_entry_named(world, name, paths)[1]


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
    return world.data_of(session_of(world).graph_branch(node_id=node_sent(entry)["node_id"]))


def child_names(entry: dict) -> list[str]:
    return [node_sent(child)["name"] for child in entry["children"] if "node" in child]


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


# The files of a project with no story map: Delete Ticket's scenarios and its story test, whose folders and names are
# its map (card 789435d8660d).
NO_MAP_LISTED = [SCENARIOS, STORY_TEST]


# Card 14a76208644d (the person's page, 2026-12-17: "1976 files are not read yet" for good): a read of the trees took the
# first ten files listed not read yet, whether a practice reads them or not, so ten notes listed first were taken on
# every call, none of them read, and the code behind them never was.
NOTES = [f"notes/a_note_{number:02}.txt" for number in range(12)]


# The person, 2026-12-18 (card e7d15976627e): with Stories alone switched on, the Knowledge Graph said "1971 files are
# not read yet" and the count never went down: a practice switched off, which the session's graph holds all the same,
# read the code listed for its tree, ten files a call.
CODE_LISTED = [TICKET_CODE, BOARD_CODE]


def practices_of(answered: dict) -> list[str]:
    """The practice of each tree a read of the trees answered."""
    return [tree["node"]["practice"] for tree in answered["trees"]]


# Epic: Explore Content With Practice Explorer
# Orders: 0.10.0.1

# Story: Render Practice Graph In Practice Explorer
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
# | | Graph app, Expand Practice Tree (Observed) | `GraphView.tsx` `TreeNode` |
with story("Render Practice Graph In Practice Explorer"):
    with scenario("Each practice tree starts collapsed"):
        pending(NOT_RUN_IN_PYTHON)
        with given("checkout-flow's session reads its Stories and Clean Engineering files"):
            raise NotImplementedError
        with when("the Person opens the Knowledge Graph app"):
            raise NotImplementedError
        with then("the Stories and Clean Engineering practice trees show collapsed"):
            raise NotImplementedError
    with scenario("Opening a node shows one level of its children"):
        with given("the Knowledge Graph app shows checkout-flow's graph with the Clean Engineering tree collapsed"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person opens Ticket"):
            self.ticket = self.data_of(session_of(self).graph_branch(node_id=node_id_of(self, "Ticket", LISTED)))
        with then("Ticket shows its operations, such as Ticket.activate and Ticket.close, and its dependsOn group, for the Board it depends on"):
            shown = self.ticket["children"]
            parts = [node_sent(child)["name"] for child in shown if not child["edge"]]
            groups = list(dict.fromkeys(child["edge"]["kind"] for child in shown if child["edge"]))
            expect((parts, groups)).to(equal((["activate", "close", "delete"], ["dependsOn"])))
        with but_("their own children stay hidden until they are opened"):
            expect([grandchild for child in self.ticket["children"] for grandchild in child["children"]]).to(equal([]))
    with scenario("Each node shows the mark of its kind"):
        pending(NOT_RUN_IN_PYTHON)
        with given("the Knowledge Graph app shows checkout-flow's graph with Ticket opened"):
            raise NotImplementedError
        with when("the Knowledge Graph app draws the Clean Engineering tree"):
            raise NotImplementedError
        with then("Ticket shows the Graph app's class icon, a box with a line under its top, before its name"):
            raise NotImplementedError
        with and_("Ticket.activate and Ticket.close show its operation icon, a pair of angle brackets, before their names"):
            raise NotImplementedError
        with but_("no word naming a node's kind, such as class or operation, beside any of them"):
            raise NotImplementedError
    with scenario("An operation lists the operations it invokes"):
        with given("the Knowledge Graph app shows checkout-flow's graph with Ticket opened"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person opens Ticket.delete"):
            self.delete = self.data_of(session_of(self).graph_branch(node_id=node_id_of(self, "delete", LISTED)))
        with then("Ticket.delete shows an invokes group holding Board.reread"):
            invoked = [node_sent(child)["name"] for child in self.delete["children"] if (child["edge"] or {}).get("kind") == "invokes"]
            expect(invoked).to(equal(["reread"]))
    with scenario("An operation lists its metrics, each with its value and its limit"):
        pending(NOT_RUN_IN_PYTHON)
        with given("the Knowledge Graph app shows checkout-flow's graph with Ticket opened, in a project whose config has a `code_measures` section"):
            raise NotImplementedError
        with when("the Person opens Ticket.delete and its metrics group"):
            raise NotImplementedError
        with then("the metrics group holds the lines of Ticket.delete, 5, with the limit 50"):
            raise NotImplementedError
        with and_("the parameters Ticket.delete takes, 1, with the limit 3"):
            raise NotImplementedError
    with scenario("Selecting a related node opens the related node alone, in its own file"):
        with given("Ticket.delete is selected and ticket.py is open"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            delete = self.data_of(session_of(self).graph_branch(node_id=node_id_of(self, "delete", LISTED)))
            self.invoked = next(child for child in delete["children"] if (child["edge"] or {}).get("kind") == "invokes")
        with when("the Person selects Board.reread under Ticket.delete's invokes"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_sent(self.invoked)["node_id"], paths=LISTED))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("board.py opens at Board.reread"):
            expect(self.lines).to(contain((BOARD_CODE, 2, 3)))
        with but_("ticket.py, which holds Ticket.delete, is no longer open"):
            expect(self.lines).to(equal([(BOARD_CODE, 2, 3)]))
    with scenario("The Knowledge Graph app shows the practice trees the session reads"):
        # examples: this checkout, another project
        # outline-examples: {"this checkout": {"example": "this checkout", "project": "the CDD checkout", "ticket operations": "Ticket.activate, Ticket.close and Ticket.delete"}, "another project": {"example": "another project", "project": "++another project++", "ticket operations": "Ticket.close and Ticket.delete alone, not the CDD checkout's Ticket"}}
        with given("the guidance page is open on {project}, whose checkout-flow session reads its Stories and Clean Engineering files"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person opens the Knowledge Graph app"):
            self.names = names_in(self, LISTED)
        with then("the Knowledge Graph app shows the Stories and Clean Engineering practice trees"):
            expect(self.names).to(contain("stories", "clean_engineering", "Delete Ticket", "Ticket", "Board"))
        with and_("they are the graph of {project}, whose class Ticket holds {ticket operations}"):
            pass
    with scenario("The Stories tree holds the project's story map"):
        with given("the project's .context holds checkout-flow's story map"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with and_("an old story map is left in harness/.context/stories, from before maps moved to the project's .context"):
            expect(Path(self.project.root, OLD_MAP).is_file()).to(equal(True))
        with when("the Person opens the Knowledge Graph app"):
            self.names = names_in(self, [STORY_MAP])
        with then("the Stories tree holds Delete Ticket, read from .context/story-map.md"):
            expect(self.names).to(contain("Delete Ticket"))
        with and_("holds none of the old story map's epics"):
            expect("Run Old Layout" in self.names).to(equal(False))
    with scenario("The Stories tree holds a story the map holds from its story test in code alone"):
        with given("the session's format filter chooses only the code formats, so of checkout-flow's Stories files the session reads only Delete Ticket's and Restore Ticket's story tests"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person opens the Knowledge Graph app"):
            # Delete Ticket's story tests in code are its with-block test and Remove Tickets' shared story test, which both
            # write a ticket is deleted; the session's whole graph places that scenario's Python in the shared one.
            self.names = names_in(self, [STORY_TEST, SHARED_STORY, RESTORE_TEST])
        with then("the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket, read from the folders the story test sits in under story_tests"):
            expect(self.names).to(contain("Manage Tickets", "Remove Tickets", "Delete Ticket"))
        with and_("Delete Ticket holds the scenario its story test holds"):
            expect(self.names).to(contain("a ticket is deleted"))
        with but_("no Restore Ticket, which only its story test holds and the story map does not"):
            expect("Restore Ticket" in self.names).to(equal(False))
    with scenario("A story map listed with a code story test keeps every epic of the map"):
        with given("checkout-flow's story map holds Manage Tickets and Plan Releases, with Plan Releases' story Cut Release"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            self.project.seed_file(STORY_MAP, STORY_MAP_TEXT + "(E) Plan Releases\n    (S) Person --> Cut Release\n")
        with and_("the session reads the story map with Delete Ticket's and Restore Ticket's story tests"):
            self.listed = [STORY_MAP, STORY_TEST, SHARED_STORY, RESTORE_TEST]
        with when("the Person opens the Knowledge Graph app"):
            # The Stories tree alone, opened once for every Then below: each whole walk reads the story files again.
            self.stories_opened = [node_sent(entry) for entry, _above in opened_entries(self, self.listed, {"practices": ["stories"]})]
            self.names = [node["name"] for node in self.stories_opened]
        with then("the Stories tree holds Manage Tickets and Plan Releases, with Cut Release, read from the story map"):
            expect(self.names).to(contain("Manage Tickets", "Plan Releases", "Cut Release"))
        with and_("Delete Ticket is the story map's story, holding the scenario its story test holds"):
            delete_ticket = next(node["node_id"] for node in self.stories_opened if node["name"] == "Delete Ticket")
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=delete_ticket, paths=self.listed))
            expect([found["path"] for found in ranges]).to(equal([STORY_MAP, STORY_TEST, SHARED_STORY]))
        with and_("holds no Restore Ticket, which only its story test holds, under Manage Tickets or anywhere else"):
            expect(self.names.count("Restore Ticket")).to(equal(0))
    with scenario("A story map listed in markdown and drawio is read once, from its markdown"):
        with given("the session reads checkout-flow's story map in markdown and in drawio"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            self.project.seed_file(".context/story-map.drawio", self.project.root.joinpath(STORY_MAP).read_text(encoding="utf-8").replace("Manage Tickets", "Manage Tickets In Drawio"))
        with when("the Person opens the Knowledge Graph app"):
            self.names = names_in(self, [STORY_MAP, ".context/story-map.drawio"])
        with then("the Stories tree holds each story once, read from the markdown: when one thing is written in several formats, code is read before markdown and markdown before a diagram"):
            expect((self.names.count("Delete Ticket"), "Manage Tickets In Drawio" in self.names)).to(equal((1, False)))
    with scenario("The Stories tree holds a story's scenarios listed in markdown"):
        with given("the session's format filter chooses only the markdown formats, and the session reads checkout-flow's story map and Delete Ticket's scenarios"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person opens the Knowledge Graph app"):
            self.names = names_in(self, [STORY_MAP, SCENARIOS])
        with then("Delete Ticket holds its scenario and its steps from the scenarios file"):
            expect(self.names).to(contain("Delete Ticket", "a ticket is deleted", "given a ticket on the board"))
    with scenario("A story listed only by its story map holds its scenarios"):
        with given("the session reads only checkout-flow's story map, .context/story-map.md"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with but_("not Delete Ticket's scenarios file under story_tests"):
            pass
        with when("the Person opens the Knowledge Graph app"):
            self.names = names_in(self, [STORY_MAP])
        with then("Delete Ticket holds its scenario and its steps, read from its scenarios file"):
            expect(self.names).to(contain("Delete Ticket", "a ticket is deleted", "given a ticket on the board"))
    with scenario("A story map listed with only markdown chosen holds no scenario only code holds"):
        with given("the session's format filter chooses only the markdown formats, and the session reads checkout-flow's story map and Delete Ticket's scenarios"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            choose(session_of(self), None, None, ["markdown"])
        with when("the Person opens the Knowledge Graph app"):
            self.names = names_in(self, [STORY_MAP, SCENARIOS])
        with then("Delete Ticket holds the scenario its markdown holds"):
            expect(self.names).to(contain("Delete Ticket", "a ticket is deleted"))
        with and_("none of the scenarios only its story tests in code hold"):
            expect([name for name in CODE_ONLY_SCENARIOS if name in self.names]).to(equal([]))
    with scenario("A story map listed with only the diagram chosen holds the map alone"):
        with given("checkout-flow's story map is drawn in drawio beside its markdown"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            seed_story_map_drawing(self)
        with and_("the session's format filter chooses only the diagram formats, and the session reads the story map's drawio"):
            choose(session_of(self), None, None, ["diagram"])
        with when("the Person opens the Knowledge Graph app"):
            self.names = names_in(self, [STORY_MAP_DRAWIO])
        with then("the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket"):
            expect(self.names).to(contain("Manage Tickets", "Remove Tickets", "Delete Ticket"))
        with and_("holds no scenario"):
            expect([name for name in ("a ticket is deleted", *CODE_ONLY_SCENARIOS) if name in self.names]).to(equal([]))
    with scenario("A story map listed with code chosen holds its scenarios and its story tests"):
        with given("the session's format filter chooses the markdown and code formats, and the session reads checkout-flow's story map, Delete Ticket's scenarios and its story tests in code"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            # The scenarios and the story tests are the Specification and Implementation stages' fidelities, which offer code.
            choose(session_of(self), ["specification", "implementation"], None, ["markdown", "code"])
            self.listed = [STORY_MAP, SCENARIOS, STORY_TEST, SHARED_STORY, STEP_STORY]
        with when("the Person opens the Knowledge Graph app"):
            self.names = names_in(self, self.listed)
        with then("Delete Ticket holds the scenario its markdown holds and the scenarios only its story tests in code hold"):
            expect(self.names).to(contain("Delete Ticket", "a ticket is deleted", *CODE_ONLY_SCENARIOS))
    with scenario("The Knowledge Graph shows what it is reading until its trees show"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the guidance page opens on checkout-flow's session, and the guidance panel has not yet answered its chosen stages, practices and formats"):
            open_board_project(self)
            raise NotImplementedError
        with when("the Knowledge Graph pane shows"):
            raise NotImplementedError
        with then("the pane shows it waits for the guidance panel's choice"):
            raise NotImplementedError
        with and_("once the panel has answered, it shows it reads the session's graph, with the time it has taken, until the Stories and Clean Engineering trees show"):
            raise NotImplementedError
        with but_("the pane is never empty with no sign while it waits"):
            raise NotImplementedError
    with scenario("A new choice keeps the trees held and reads none"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees"):
            open_board_project(self)
            raise NotImplementedError
        with when("the Person chooses another stage in the guidance panel"):
            raise NotImplementedError
        with then("the pane shows the trees of the new choice at once, kept from those it holds, and asks the cdd server for no tree"):
            raise NotImplementedError
    with scenario("The Knowledge Graph stops waiting for a guidance panel that does not answer"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the guidance page opens on checkout-flow's session, and the guidance panel has not answered its chosen stages, practices and formats"):
            open_board_project(self)
            raise NotImplementedError
        with when("10 seconds pass with no answer from the guidance panel"):
            raise NotImplementedError
        with then("the pane stops showing it waits, and says the guidance panel has not answered its choice of stages, practices and formats"):
            raise NotImplementedError
        with and_("it offers Retry, which asks the guidance panel for its choice again and shows the pane waits for it again"):
            raise NotImplementedError
        with and_("when the guidance panel's last read failed, the pane draws no failure, and the failure shows on the guidance panel's error icon"):
            raise NotImplementedError
    with scenario("A read of the trees that ends without trees says what happened"):
        pending(DRAWN_BY_THE_PAGE)
        # examples: read fails, read holds nothing
        # outline-examples: {"read fails": {"example": "read fails", "ends": "fails with the cdd server's error", "said": "nothing of the failure, which shows on the guidance panel's error icon with the server's error"}, "read holds nothing": {"example": "read holds nothing", "ends": "answers no tree", "said": "the session's graph holds no node of the practices on"}}
        with given("the Knowledge Graph pane reads checkout-flow's graph for the guidance panel's choice"):
            open_board_project(self)
            raise NotImplementedError
        with when("the read {ends}"):
            raise NotImplementedError
        with then("the pane stops showing it reads"):
            raise NotImplementedError
        with and_("it says {said}"):
            raise NotImplementedError
    with scenario("A read answered after a newer one never shows its trees"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the Knowledge Graph pane reads checkout-flow's trees as it opens"):
            open_board_project(self)
            raise NotImplementedError
        with and_("before that read answers, an edit of a node at the top of a practice has the trees read whole again"):
            raise NotImplementedError
        with when("the read after the edit answers, then the read the pane opened with"):
            raise NotImplementedError
        with then("the pane shows the trees the read after the edit answered"):
            raise NotImplementedError
        with but_("never the older trees the first read answered"):
            raise NotImplementedError
    with scenario("Trees read whole again after an edit stay shown while they are read"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees"):
            open_board_project(self)
            raise NotImplementedError
        with when("an edit of a node at the top of a practice has the trees read whole again"):
            raise NotImplementedError
        with then("the Stories and Clean Engineering trees stay shown while they are read"):
            raise NotImplementedError
        with and_("the load steps show under them, with the time the read has taken, until it answers"):
            raise NotImplementedError
    with scenario("An edit while the pane shows no node of the choice asks for no trees again"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the Knowledge Graph pane says the session's graph holds no node of the practices on"):
            open_board_project(self)
            raise NotImplementedError
        with when("a chat edits a node at the top of a practice in the session's graph"):
            raise NotImplementedError
        with then("the pane asks the cdd server for no trees again"):
            raise NotImplementedError
        with and_("it still says the session's graph holds no node of the practices on"):
            raise NotImplementedError
    with scenario("The File Explorer's graph view shows it waits until its graph is read"):
        pending(FILES_GRAPH_VIEW)
        with given("the File Explorer shows its graph view while the page still lists checkout-flow's files"):
            open_board_project(self)
            raise NotImplementedError
        with when("the files are listed and the graph of them is read"):
            raise NotImplementedError
        with then("the graph view says it reads the files the session lists, then that it reads the session's graph, until the Stories and Clean Engineering trees show"):
            raise NotImplementedError
        with but_("it never says the graph holds no node of these files before the read answers"):
            raise NotImplementedError
    with scenario("Retry reads again only what the guidance panel is missing"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the guidance panel has read checkout-flow's chosen stages, practices and formats, but its read of what they show failed, and the pane says the panel has not answered"):
            open_board_project(self)
            raise NotImplementedError
        with when("the Person retries twice before the guidance panel answers"):
            raise NotImplementedError
        with then("the guidance panel reads again what the chosen stages, practices and formats show, once, and reads nothing else again"):
            raise NotImplementedError
        with and_("once that read answers, the pane reads checkout-flow's graph for the choice and shows its Stories and Clean Engineering trees"):
            raise NotImplementedError
    with scenario("A new wait for the guidance panel gets its full 10 seconds"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the pane said the guidance panel had not answered, and the panel has answered checkout-flow's choice since"):
            open_board_project(self)
            raise NotImplementedError
        with when("the Person opens another session in the guidance panel"):
            raise NotImplementedError
        with then("the pane shows it waits for the guidance panel's choice of the session opened"):
            raise NotImplementedError
        with and_("it says the guidance panel has not answered only once 10 seconds more pass with no answer"):
            raise NotImplementedError
    with scenario("A failure the guidance panel has read past is not said"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the guidance panel's read of checkout-flow's chosen stages and practices failed, and its read of what they show waits on the cdd server"):
            open_board_project(self)
            raise NotImplementedError
        with when("the guidance panel reads the chosen stages and practices again and they answer"):
            raise NotImplementedError
        with then("once 10 seconds pass with no answer of what they show, the pane says the guidance panel has not answered its choice of stages, practices and formats"):
            raise NotImplementedError
        with but_("it does not say the failure of the read that has answered since"):
            raise NotImplementedError
    with scenario("Retry while the guidance panel reads the sessions asks for them once"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the guidance page opens on checkout-flow's session, and the guidance panel's read of the sessions has not answered for 10 seconds"):
            open_board_project(self)
            raise NotImplementedError
        with when("the Person retries"):
            raise NotImplementedError
        with then("the guidance panel waits on the read of the sessions under way and asks for the sessions no second time"):
            raise NotImplementedError
        with and_("once the sessions answer, the guidance panel shows checkout-flow's session"):
            raise NotImplementedError
    with scenario("Retry reads the chosen stages and practices again when the guidance panel has none"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the guidance panel opened checkout-flow's session, but its read of the chosen stages and practices failed, and the pane says the panel has not answered"):
            open_board_project(self)
            raise NotImplementedError
        with when("the Person retries"):
            raise NotImplementedError
        with then("the guidance panel reads checkout-flow's chosen stages and practices again at once"):
            raise NotImplementedError
        with and_("once they answer, the pane reads checkout-flow's graph for the choice and shows its Stories and Clean Engineering trees"):
            raise NotImplementedError
    with scenario("The tree reads a node's file only when the node is opened"):
        with given("the session lists checkout-flow's ++story map++, ++Delete Ticket++'s scenarios and its ++ticket code++ and ++board code++, and its graph holds the story map and the kanban module's card"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            self.project.seed_file(KANBAN_CARD, KANBAN_CARD_TEXT)
        with when("the Person opens the ++Knowledge Graph app++"):
            self.trees = self.data_of(session_of(self).graph_trees())["trees"]
            # Every When runs before any Then (story_test), so what each later Then reads of the graph is taken here,
            # before the next When opens Delete Ticket and reads its scenarios.
            self.unread_with_trees = unread_of(self, [SCENARIOS, TICKET_CODE, BOARD_CODE])
        with then("the Stories ++practice tree++ shows, with Delete Ticket's scenarios still not read"):
            stories = [tree for tree in self.trees if node_sent(tree)["node_id"].startswith("stories:")]
            expect((len(stories), [SCENARIOS] if SCENARIOS in self.unread_with_trees else [])).to(equal((1, [SCENARIOS])))
        with and_("the Clean Engineering ++practice tree++ shows, with the ticket code and the board code still not read"):
            engineering = [tree for tree in self.trees if node_sent(tree)["node_id"].startswith("clean_engineering:")]
            expect((len(engineering), [file for file in self.unread_with_trees if file != SCENARIOS])).to(equal((1, [TICKET_CODE, BOARD_CODE])))
        with when("the Person opens the epic Manage Tickets, then its sub-epic Remove Tickets"):
            stories = next(tree for tree in self.trees if node_sent(tree)["node_id"].startswith("stories:"))
            opened = self.data_of(session_of(self).graph_branch(node_id=node_sent(stories)["node_id"]))
            story_map = branch_named(self, opened["children"], "Story Map")
            self.remove_tickets = branch_named(self, branch_named(self, story_map["children"], "Manage Tickets")["children"], "Remove Tickets")
            self.unread_with_remove_tickets = unread_of(self, [SCENARIOS])
        with then("Remove Tickets shows ++Delete Ticket++, from the story map alone, with Delete Ticket's scenarios still not read"):
            expect(("Delete Ticket" in child_names(self.remove_tickets), self.unread_with_remove_tickets)).to(equal((True, [SCENARIOS])))
        with when("the Person opens ++Delete Ticket++"):
            self.delete_ticket = branch_named(self, self.remove_tickets["children"], "Delete Ticket")
        with then("Delete Ticket shows its scenario a ticket is deleted, read from its scenarios file"):
            expect(("a ticket is deleted" in child_names(self.delete_ticket), unread_of(self, [SCENARIOS]))).to(equal((True, [])))
        with and_("the ticket code and the board code are still not read"):
            expect(unread_of(self, [TICKET_CODE, BOARD_CODE])).to(equal([TICKET_CODE, BOARD_CODE]))
    with scenario("A node opens at once with every file of a large project listed"):
        with given("the session lists every file of a project of thousands of files, and the Knowledge Graph app has opened Ticket once"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            self.ticket_id = node_id_of(self, "Ticket", LISTED)
            session_of(self).graph_branch(node_id=self.ticket_id)
        with and_("it has opened Ticket again with only Ticket's code listed, noting each file it looked up on the disk"):
            looked_up_on_disk(self, lambda: session_of(self).graph_branch(node_id=self.ticket_id))
            self.looked_up_with_ticket_code = listed_among(self.looked_up)
        with when("the Knowledge Graph app opens Ticket again"):
            started = time.perf_counter()
            self.ticket = self.data_of(looked_up_on_disk(self, lambda: session_of(self).graph_branch(node_id=self.ticket_id)))
            self.seconds = time.perf_counter() - started
        with then("Ticket shows its operations within 1 second on dataset checkout-flow-and-3000-listed-notes-not-on-disk"):
            operations = [node_sent(child)["name"] for child in self.ticket["children"] if not child["edge"]]
            expect((operations, self.seconds < NODE_OPENS_SECONDS)).to(equal((["activate", "close", "delete"], True)))
        with and_("none of the listed files is looked up on the disk again"):
            expect(listed_among(self.looked_up)).to(equal(self.looked_up_with_ticket_code))
    with scenario("The Stories tree of a project with no story map holds the epics and stories of its story files"):
        with given("checkout-flow's project holds no story map, only Delete Ticket's scenarios and its story test under story_tests/manage-tickets/remove-tickets"):
            open_board_project(self)
            self.project.seed_session(CHECKOUT_FLOW_READING_NO_CODE)
            for path, text in ((SCENARIOS, SCENARIOS_TEXT), (STORY_TEST, STORY_TEST_TEXT)):
                self.project.seed_file(path, text)
        with when("the Person opens the Knowledge Graph app"):
            self.names = names_in(self, NO_MAP_LISTED)
        with then("the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket, read from the folders and names of its story files"):
            expect(self.names).to(contain("Manage Tickets", "Remove Tickets", "Delete Ticket"))
        with and_("Delete Ticket holds its scenario a ticket is deleted"):
            expect(names_above(self, "a ticket is deleted", NO_MAP_LISTED)[-1:]).to(equal(["Delete Ticket"]))
    with scenario("Files no practice reads never hold back a class's file"):
        with given("the page lists twelve notes in text files, which no practice reads, before checkout-flow's ticket.py, which holds Ticket, and the session's graph has read none of them"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            for note in NOTES:
                self.project.seed_file(note, "A note no practice reads.\n")
            self.listed = [*NOTES, TICKET_CODE]
        with when("the Knowledge Graph pane reads its trees"):
            self.answered = self.data_of(session_of(self).graph_trees())
            self.unread_with_trees = unread_of(self, self.listed)
            # The Person then opens the Clean Engineering tree down to Ticket, which reads ticket.py: done here, since
            # every When runs before any Then (story_test) and the Then reads what each step left.
            engineering = opened_entries(self, self.listed, {"practices": ["clean_engineering"]})
            self.ticket = next((node_sent(entry)["name"] for entry, _above in engineering if node_sent(entry)["name"] == "Ticket"), None)
        with then("the read reads none of the files listed, and the Clean Engineering tree shows Ticket once the Person opens it, which reads ticket.py"):
            expect((TICKET_CODE in self.unread_with_trees, self.ticket, unread_of(self, [TICKET_CODE]))).to(equal((True, "Ticket", [])))
        with and_("none of the notes is read, since no practice reads them"):
            expect(unread_of(self, NOTES)).to(equal(NOTES))
    with scenario("A practice switched off reads no file for the trees"):
        with given("only Stories is switched on for checkout-flow, and the session lists its story map, its ticket code and its board code, which the graph has not read"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self, CHECKOUT_FLOW_READING_NO_CODE)
            self.listed = [STORY_MAP, *CODE_LISTED]
        with when("the Person opens the Knowledge Graph app"):
            self.answered = self.data_of(session_of(self).graph_trees())
        with then("the Stories tree shows, and neither the ticket code nor the board code is read, since only practices switched off read them"):
            expect((practices_of(self.answered), unread_of(self, CODE_LISTED))).to(equal((["stories"], CODE_LISTED)))
    with scenario("Coming back to the window reads no tree again"):
        pending(PANE_ON_FOCUS)
        with given("the Knowledge Graph app shows the Clean Engineering tree"):
            open_board_project(self)
            raise NotImplementedError("the page's; knowledge-graph-pane.test.tsx runs it")
        with when("the Person leaves the window and comes back to it"):
            raise NotImplementedError("the page's; knowledge-graph-pane.test.tsx runs it")
        with then("the Knowledge Graph app reads none of its trees again, since only an edit moving the change log or a choice moving the guidance version changes what it shows"):
            raise NotImplementedError("the page's; knowledge-graph-pane.test.tsx runs it")
    with scenario("After a restart the trees come from the saved graph"):
        with given("only Stories is switched on for checkout-flow, its graph was saved with its story map, and the cdd server started again since"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self, CHECKOUT_FLOW_READING_NO_CODE)
            self.listed = [STORY_MAP, *CODE_LISTED]
            session = session_of(self)
            session.graph_trees()
            session.graph.save_json()
            # What a restart leaves: the saved graph, and no graph in memory.
            session.session_graph.forget()
        with when("the Person opens the Knowledge Graph app with the story map, the ticket code and the board code listed"):
            self.answered = self.data_of(session_of(self).graph_trees())
        with then("the Stories tree shows from the saved graph, without the graph being read whole again"):
            expect((practices_of(self.answered), self.answered["rebuilt_because"])).to(equal((["stories"], "")))
        with and_("neither the ticket code nor the board code is read"):
            expect(unread_of(self, CODE_LISTED)).to(equal(CODE_LISTED))
