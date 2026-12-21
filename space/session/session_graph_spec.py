"""Specs for the edges of the session's graph operations the Files app's graph view calls (session.graph_trees,
graph_branch, graph_node_ranges): what they answer for no file, an unknown node, and every listed file. What the graph view
needs from them, scenario by scenario, is proved by the story tests in
story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/ and
explore-graph-in-files-app/."""
import gc
import json
import os
import shutil
import sys
import threading
import time
import weakref
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be, be_below, be_none, contain, contain_only, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns a session overlays on its graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue, which a ticket's stage reads
from harness.process.background_worker import BACKGROUND_WORKER
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.chat.chat import Chat
from harness.graph.change_log import ChangeLog, NodeChange
from harness.graph.explorer import ExplorerEntry
from harness.installation.data_class import data_of
from harness.graph.graph import Graph, NodeTree
from harness.graph.graph_build import answers_a_chat
from harness.graph.spec_support import node_sent
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.graph_reads import FILES_OPENED_AT_ONCE, GraphLetGo, GraphReads
from harness.graph.location import Location
from harness.mcp.mcp_annotations import GraphFree
from space.session.files.node_spans import NodeSpans
from space.session.files.session_explorer import SessionExplorer
from harness.graph.practice_rule import SCOPE_ALL
from harness.graph.settled_heap import SETTLED_HEAP
from harness.graph.violation import FoundBy, FoundOn, Violation
from harness.graph.write_failures import FailedWrite, HandEdit, KeptByHand, PutBackOn
from harness.graph.writes_after_answer import WritesAfterAnswer
from harness.guidance.cells_placed import CellsPlaced
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session import Sessions
from space.session.session_graph import IDLE_GRAPH_SECONDS, DocumentGraph
from space.session.validation.accepted_violations import ACCEPTED_VIOLATIONS_FILE, AcceptedViolations
from space.session.files.session_file import VIEWER_SHOWS_LINES, FileTooLongToShowError
from space.session.files.session_files import NamedPathNotFoundError
from space.session.files.graph_changes import ChangedNode, GraphChanges
from space.session.spec_support.session_graph_holding import SessionGraphHolding
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.guidance_presses import choose

PRACTICE_CATALOGUE.create_all()

# Seed: two files the session's root holds, each one class with one operation, as the Files app lists them from the
# project: the ticket code the branch changed and the board code it did not.
TICKET_FILE = "work/kanban/ticket.py"
TICKET_TEXT = "class Ticket:\n    def activate(self) -> None:\n        return None\n\n    def close(self) -> None:\n        return None\n"
BOARD_FILE = "work/kanban/board.py"
BOARD_TEXT = "class Board:\n    def reread(self) -> None:\n        return None\n"
# Seed: the board project's ticket code with Ticket.delete calling Board.reread on the class named outright, as the
# Files app's browser examples seed it.
OUTRIGHT_TICKET_TEXT = "class Ticket:\n    def close(self) -> None:\n        return None\n\n    def delete(self, board) -> None:\n        self.close()\n        Board.reread(board)\n"
# Seconds past now a changed file is stamped, so its change is later than the graph's read on any clock.
A_MOMENT_LATER = 5
# The node the graph reads for the folder both files sit in: a package, read from no file's lines, named from the
# session's root, work/, which the session's whole graph is read from.
KANBAN_PACKAGE = "clean_engineering:Package:kanban"
# Seed: a board file of many classes, each with two operations, as long as the code files a viewer opens get.
MANY_CLASSES = 100
# The longest a viewer waits for the folds of that file once its read is made: comparing each node's file with the file
# opened by looking both up on disk takes several times longer.
FOLDS_WAIT_SECONDS = 0.15
# Seed: a desk file whose open calls its own close on line 3, as the Files app opens it.
DESK_FILE = "work/kanban/desk.py"
DESK_TEXT = "class Desk:\n    def open(self) -> None:\n        self.close()\n\n    def close(self) -> None:\n        return None\n"
# The longest the examples of a warm wait for one of its two sides, the explorer trees placed and the kept worker
# warmed, to reach a point the other waits on; each side reaches it at once when the two run side by side.
SIDE_BY_SIDE_WAIT_SECONDS = 1.0
MANY_CLASSES_TEXT ="".join(f"class Board{number}:\n    def reread(self) -> None:\n        return None\n\n    def close(self) -> None:\n        return None\n\n" for number in range(MANY_CLASSES))


def _session_with_code():
    """A session working in work/, whose kanban folder holds the ticket and board code, with only Clean Engineering on,
    at the Implementation stage, whose code holds classes."""
    repo = Path(SPEC_FOLDERS.made())
    (repo / ".git").mkdir()
    (repo / "work" / "kanban").mkdir(parents=True)
    (repo / TICKET_FILE).write_text(TICKET_TEXT, encoding="utf-8")
    (repo / BOARD_FILE).write_text(BOARD_TEXT, encoding="utf-8")
    Sessions(repo).switch("checkout-flow", repo / "work", create=True)
    session = Sessions(repo).current()
    for practice in session.practices.every:
        if practice.name != "clean_engineering":
            practice.enable(False)
    choose(session, ["implementation"], None)
    return session


class _Settles:
    """Each whole settle of the heap made while it is open, recorded instead of made: a whole collection of a unit tier's
    process takes 300 to 500 ms."""

    def __enter__(self) -> list[str]:
        self.made: list[str] = []
        self._patch = patch.object(SETTLED_HEAP, "settle", lambda: self.made.append("whole"))
        self._patch.start()
        return self.made

    def __exit__(self, *_exc) -> None:
        self._patch.stop()


def _waited_until(condition) -> None:
    """Wait until condition holds, as a thread of the example reaches the point it waits on, or the longest an example
    waits for another thread (``SIDE_BY_SIDE_WAIT_SECONDS``) has passed."""
    deadline = time.monotonic() + SIDE_BY_SIDE_WAIT_SECONDS
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.001)


def _fidelity_named(session, name: str):
    """The fidelity called name of Clean Engineering as session has it."""
    return next(fidelity for fidelity in session.practices["clean_engineering"].guidance.fidelities if fidelity.name == name)


def _session_of_its_own(example) -> None:
    """Give a context's examples a cdd home and a session of their own (example.home, example.session), made once for
    them in its before.all and closed in its after.all: made before each example, they took 40-50 ms of every example
    in this file, most of which never read them, and one went over the unit tier's budget (card 7fd634e383a4)."""
    example.home = ExampleHome()
    example.session = _session_with_code()


def _opened_down_to(session, entries: list) -> list:
    """entries with every entry below them read, each branch opened through the session as a person opens it."""
    opened = []
    for entry in entries:
        branch = session.graph_branch(entry.node.node_id) if entry.children_left_out or not entry.children else entry
        children = [child for child in (branch.children if branch else []) if isinstance(child, ExplorerEntry)]
        opened.append((entry.node.name, _opened_down_to(session, children)))
    return opened


def _entry_named(session, entries: list, name: str):
    """The first entry called name in entries or below them, each branch opened through the session as a person opens it."""
    for entry in entries:
        if entry.node.name == name:
            return entry
        branch = session.graph_branch(entry.node.node_id) if entry.children_left_out or not entry.children else entry
        found = _entry_named(session, [child for child in (branch.children if branch else []) if isinstance(child, ExplorerEntry)], name)
        if found is not None:
            return found
    return None


def _entry_in_file(session, entries: list, file: str, name: str):
    """The first entry called name read from file, in entries or below them, opening only the branches on the way to it,
    as a person opens one class's operation: a class or member of another file is passed by unopened."""
    for entry in entries:
        source = entry.node.source.file if entry.node.source is not None else ""
        if entry.node.type in ("OoadClass", "Operation", "Property") and source != file:
            continue
        if entry.node.name == name:
            return entry
        branch = session.graph_branch(entry.node.node_id) if entry.children_left_out or not entry.children else entry
        found = _entry_in_file(session, [child for child in (branch.children if branch else []) if isinstance(child, ExplorerEntry)], file, name)
        if found is not None:
            return found
    return None


def _entry_opened_on(session, entries: list, name: str, page: str):
    """The first entry called name in entries or below them, each entry above it opened on page as a person opens it,
    and no other."""
    for entry in entries:
        if entry.node.name == name:
            return entry
        branch = session.graph_branch(entry.node.node_id, opened_on=page)
        found = _entry_opened_on(session, [child for child in (branch.children if branch else []) if isinstance(child, ExplorerEntry)], name, page)
        if found is not None:
            return found
        session.graph_nodes_shown(page, [], [entry.node.node_id])
    return None


def _held_below_open(entries: list, found: set) -> list[str]:
    """The name of every entry the trees answer read, walking only below entries answered with their children."""
    for entry in entries:
        found.add(entry.node.name)
        _held_below_open([child for child in entry.children if isinstance(child, ExplorerEntry)], found)
    return sorted(found)


def _flattened(opened: list) -> list[str]:
    return [name for name, below in opened for name in [name, *_flattened(below)]]


def _read_once(read):
    """What read answers on a session of its own, in a cdd home of its own, closed after: each context that reads the
    whole graph reads it once for its examples, which keeps each example within the unit tier's budget."""
    home = ExampleHome()
    try:
        return read(_session_with_code())
    finally:
        home.close()
        gc.collect()


def _folds_of_many_classes(trees_first: bool) -> tuple:
    """How many folds the viewer is answered for the board file of many classes, and the seconds that answer took, read
    once on a session of its own: once the file's own read is made, as the Files app's first open makes it, or once the
    page read its trees (trees_first)."""

    def read(session):
        (Path(session.checkout.root) / BOARD_FILE).write_text(MANY_CLASSES_TEXT, encoding="utf-8")
        if trees_first:
            _opened_down_to(session, session.graph_trees().trees)
        else:
            session.file(BOARD_FILE, folds=True).folds
        started = time.perf_counter()
        folds = session.file(BOARD_FILE, folds=True).folds
        return len(folds), time.perf_counter() - started

    return _read_once(read)


def _counting_builds(session) -> list:
    """The builds session's graph runs from now on, each task appended to the list answered as it runs."""
    build = session.graph.build
    carried_out = build.run
    builds: list = []
    build.run = lambda task, state=None: builds.append(task) or carried_out(task, state)
    return builds


def _builds_after(change):
    """The builds a view's change runs once the whole graph is current: change takes the session after its trees of
    both code files were read, and answers what the example reads, beside the builds."""

    def read(session):
        session.graph_trees()
        builds = _counting_builds(session)
        answered = change(session)
        return builds, answered

    return _read_once(read)


def _ranges_once_gone(node_id_of, gone: str):
    """The lines graph_node_ranges answers for the node node_id_of finds, once the file or folder gone, from the
    session's root, is removed after the graph read it."""

    def read(session):
        trees = session.graph_trees().trees
        _opened_down_to(session, trees)
        node_id = node_id_of(session)
        target = Path(session.checkout.root) / gone
        shutil.rmtree(target) if target.is_dir() else target.unlink()
        return session.graph_node_ranges(node_id, [TICKET_FILE, BOARD_FILE])

    return _read_once(read)


with description("a session's graph"):
    # The first graph a process reads imports every practice's graph reading, which later reads use as it is; read
    # once here, so the first example does not pay for that import.
    with before.all:
        # Most contexts read a project of their own, made once for their examples; each is removed once they all ran.
        self.made = SPEC_FOLDERS.since()
        warmed_home = ExampleHome()
        _session_with_code().graph_trees()
        # The first graph made current in a process loads what every later one uses.
        _session_with_code().session_graph.current()
        warmed_home.close()

    with after.all:
        self.made.remove()

    with context("asked for the trees of both code files"):
        with before.all:
            self.names = _read_once(lambda session: _flattened(_opened_down_to(session, session.graph_trees().trees)))

        with it("should answer the Clean Engineering tree holding both classes"):
            expect(self.names).to(contain("Ticket", "Board"))

    # Card 17d7688e8ff0, B3: which nodes a page shows open is kept by the session for that page, sent with the branch
    # read that opens a node and answered with the trees, so opening a node and opening the page make no call of their own.
    with context("asked for a branch opened on the Knowledge Graph, then for the trees again"):
        with before.all:
            def opened_then_read(session) -> tuple:
                ticket = _entry_named(session, session.graph_trees().trees, "Ticket")
                session.graph_branch(ticket.node.node_id, opened_on="knowledge-graph")
                return (ticket.node.node_id, session.graph_trees(page="knowledge-graph").open_node_ids, session.graph_trees(page="file-explorer").open_node_ids, session.graph_trees().open_node_ids)

            self.opened, self.on_its_page, self.on_another_page, self.on_no_page = _read_once(opened_then_read)

        with it("should answer the node opened among the trees read for that page"):
            expect(self.on_its_page).to(equal([self.opened]))

        with it("should answer no node open among the trees read for another page"):
            expect(self.on_another_page).to(equal([]))

        with it("should answer no node open among trees read for no page"):
            expect(self.on_no_page).to(equal([]))

    # The page's loading rule: a page opened again draws its open nodes from the one read of its trees, with no read of
    # its own for each, and nothing below a node it shows closed is read.
    with context("asked for the trees again for a page that opened each node down to a class"):
        with before.all:
            def opened_down_then_read(session) -> tuple:
                ticket = _entry_opened_on(session, session.graph_trees().trees, "Ticket", "knowledge-graph")
                session.graph_branch(ticket.node.node_id, opened_on="knowledge-graph")
                return (_held_below_open(session.graph_trees(page="knowledge-graph").trees, set()), _held_below_open(session.graph_trees(page="file-explorer").trees, set()))

            self.on_its_page, self.on_another_page = _read_once(opened_down_then_read)

        with it("should answer each node open on that page with the entries below it, read with the trees"):
            expect(self.on_its_page).to(contain("Ticket"))

        with it("should answer no node below one closed on another page"):
            expect(self.on_another_page).not_to(contain("Ticket"))

    with context("told that a node whose branch was held was opened on the File Explorer, then closed"):
        with before.all:
            def opened_then_closed(session) -> tuple:
                node_id = _entry_named(session, session.graph_trees().trees, "Ticket").node.node_id
                session.graph_nodes_shown("file-explorer", [node_id], [])
                opened = session.graph_trees(page="file-explorer").open_node_ids
                closed = session.graph_nodes_shown("file-explorer", [], [node_id])
                return node_id, opened, session.graph_trees(page="file-explorer").open_node_ids, closed.closed_node_ids

            self.node_id, self.open_while_opened, self.open_after, self.closed_after = _read_once(opened_then_closed)

        with it("should answer the node open among the trees read for that page once it was opened"):
            expect(self.open_while_opened).to(equal([self.node_id]))

        with it("should answer no node open among the trees read for that page once it was closed"):
            expect(self.open_after).to(equal([]))

        with it("should answer the node closed on that page, by the id the graph holds it at, once it was closed"):
            expect(self.closed_after).to(equal([self.node_id]))

    # Card c03d9fe96bb4: the panes tell the session what the person opened and closed on every press, and that call
    # waited 12 s for the graph's reads while an after-edit check held them, though it only keeps view state.
    with context("told that a node was opened on the File Explorer while another call holds the graph's reads"):
        with before.all:
            def opened_while_held(session) -> tuple:
                node_id = _entry_named(session, session.graph_trees().trees, "Ticket").node.node_id
                reads, taken, let_go, answered = session.graph.reads.changing, threading.Event(), threading.Event(), []
                holder = threading.Thread(target=lambda: (reads.take(), taken.set(), let_go.wait(10), reads.release()))
                holder.start()
                taken.wait(10)
                telling = threading.Thread(target=lambda: answered.append(session.graph_nodes_shown("file-explorer", [node_id], [])))
                telling.start()
                telling.join(2)
                told_while_held = bool(answered)
                let_go.set()
                holder.join()
                telling.join()
                return node_id, told_while_held, answered[0].open_node_ids

            self.node_id, self.told_while_held, self.open_ids = _read_once(opened_while_held)

        with it("should answer while the other call still holds the graph's reads"):
            expect(self.told_while_held).to(be(True))

        with it("should answer the node open on that page, by the id the graph holds it at"):
            expect(self.open_ids).to(equal([self.node_id]))

        with it("should be answered on the cdd server's threads for calls that need no graph's hold"):
            expect(GraphFree.annotates(SessionExplorer.graph_nodes_shown)).to(be(True))

    # The person found it live (card 17d7688e8ff0): the Story Map area, at its root's path, was kept open as the stories
    # root, so a reload showed it closed with every epic under it hidden, and closing it closed the root.
    with context("asked for the trees again for a page that opened the Story Map area of the stories root down to a sub-epic"):
        with before.all:
            from space.kanban.graph_view_examples import STORY_MAP, STORY_MAP_TEXT

            _session_of_its_own(self)
            session = self.session
            root = Path(session.checkout.root)
            (root / f"work/{STORY_MAP}").parent.mkdir(parents=True, exist_ok=True)
            (root / f"work/{STORY_MAP}").write_text(STORY_MAP_TEXT, encoding="utf-8")
            next(practice for practice in session.practices.every if practice.name == "stories").enable(True)
            next(practice for practice in session.practices.every if practice.name == "clean_engineering").enable(False)
            paths = [f"work/{STORY_MAP}"]
            sub_epic = _entry_opened_on(session, session.graph_trees().trees, "Remove Tickets", "knowledge-graph")
            session.graph_branch(sub_epic.node.node_id, opened_on="knowledge-graph")
            stories = next(entry for entry in session.graph_trees().trees if entry.node.name == "stories")
            self.area_id = session.graph_branch(stories.node.node_id).children[0].node.node_id
            self.root_id = stories.node.node_id
            reloaded = session.graph_trees(page="knowledge-graph")
            self.open_on_reload, self.shown_on_reload = reloaded.open_node_ids, _held_below_open(reloaded.trees, set())
            session.graph_nodes_shown("file-explorer", [self.area_id], [])
            self.file_explorer_ids = session.graph_nodes_shown("file-explorer", [], []).open_node_ids
            session.graph_nodes_shown("knowledge-graph", [], [self.area_id])
            self.open_once_closed = session.graph_trees(page="knowledge-graph").open_node_ids

        with after.all:
            self.home.close()

        with it("should answer the area open beside its root"):
            expect(self.open_on_reload).to(contain(self.root_id, self.area_id))

        # Card 17d7688e8ff0: the File Explorer, drawn on the Knowledge Graph's trees, found its own open nodes by place,
        # and an area has no path of its own a page can find, so the area it opened alone showed closed after a reload.
        with it("should answer the area another page opened by the id the graph holds it at, as that page asks for its own"):
            expect(self.file_explorer_ids).to(equal([self.area_id]))

        with it("should answer the area with the epics in it, open down to the sub-epic"):
            expect(self.shown_on_reload).to(contain("Manage Tickets", "Remove Tickets", "Delete Ticket"))

        with it("should answer the root still open once the area is closed"):
            expect(self.open_once_closed).to(contain(self.root_id))

        with it("should answer the area closed once it is closed"):
            expect(self.open_once_closed).not_to(contain(self.area_id))

    # Card 5133940082ce: the Files app's graph view read the trees after the call let the graph's reads go, while a read
    # of other files on another thread, such as the read of every file, could hold a node read and not yet placed.
    with context("asked for the trees of a code file and a branch of them"):
        with before.all:
            def held_when_read(session) -> list[bool]:
                held: list[bool] = []
                trees, branch = Graph.explorer_trees, Graph.explorer_branch

                def noted(read):
                    return lambda graph, *arguments, **named: held.append(graph.reads.changing.is_held_here) or read(graph, *arguments, **named)

                with patch.object(Graph, "explorer_trees", noted(trees)), patch.object(Graph, "explorer_branch", noted(branch)):
                    entries = session.graph_trees().trees
                    session.graph_branch(entries[0].node.node_id)
                return held

            self.held = _read_once(held_when_read)

        with it("should read each while the graph's reads are held, so a read under way on another thread never shows a node it has not placed yet"):
            expect(self.held).to(equal([True, True]))

    with context("asked for the lines of a node and the prompt of its Fix buttons"):
        with before.all:
            def held_when_read(session) -> list[bool]:
                held: list[bool] = []
                spans, prompt = NodeSpans.collect, Graph.fix_prompt

                def noted(read, graph_of):
                    return lambda reader, *arguments, **named: held.append(graph_of(reader).reads.changing.is_held_here) or read(reader, *arguments, **named)

                entries = session.graph_trees().trees
                with patch.object(NodeSpans, "collect", noted(spans, lambda nodes: session.graph)), patch.object(Graph, "fix_prompt", noted(prompt, lambda graph: graph)):
                    session.graph_node_ranges(entries[0].node.node_id, [TICKET_FILE])
                    session.graph_fix_prompt([TICKET_FILE])
                return held

            self.held = _read_once(held_when_read)

        with it("should read each while the graph's reads are held, as the trees are read"):
            expect(self.held).to(equal([True, True]))

    # The person, 2026-12-16: "violations should show on graph nodes and aggregate up".
    with context("asked for the trees of both code files while the live graph holds a violation on the class Ticket"):
        with before.all:
            def totals(session):
                from harness.graph.violation import FoundBy, FoundOn, Violation

                paths = [TICKET_FILE, BOARD_FILE]
                ticket = _entry_named(session, session.graph_trees().trees, "Ticket")
                held = [Violation(FoundBy("keep-operations-small-focused", "clean_engineering", FoundOn(ticket.node.node_id)), "too long")]
                with patch.object(type(session.session_graph), "violations_held", lambda graph, practice: held if practice == "clean_engineering" else []):
                    trees = session.graph_trees().trees
                    branch = session.graph_branch(ticket.node.node_id)
                    root = next(tree for tree in trees if tree.node.practice_key == "clean_engineering")
                    counted = session.graph_violation_totals([ticket.node.node_id, root.node.node_id, "no-such-node"])
                from harness.installation.data_class import data_of

                return {data_of(tree)["node"]["practice"]: tree.violation_total for tree in trees}, branch.violation_total, counted, (ticket.node.node_id, root.node.node_id)

            self.root_totals, self.ticket_total, self.counted, (self.ticket_id, self.root_id) = _read_once(totals)

        with it("should give the class Ticket the violation found on it"):
            expect(self.ticket_total).to(equal(1))

        with it("should give the Clean Engineering tree the total of every node under it"):
            expect(self.root_totals["clean_engineering"]).to(equal(1))

        # The person, 2026-12-17, of Rules turned on or off: "it should not redraw the tree just the violation counts"
        # (card 23e0d20ab2a5): the Knowledge Graph app reads each entry's count alone, without its trees.
        with it("should answer each node's count alone, as its entry counts it, and 0 for a node the graph does not hold"):
            expect(self.counted).to(equal({self.ticket_id: 1, self.root_id: 1, "no-such-node": 0}))

    # The person: with Rules off nothing is checked, and turning Rules on redraws the counts only. After a deploy at
    # b966b1276 the page's count with Rules off made the graph current, which read every file the deploy changed and
    # took Clean Engineering's code measures of each, holding the graph so the Knowledge Graph's tree read waited behind
    # it for over 15 minutes (card 9b39e3b56078).
    with context("asked for the violation counts of its trees while Rules is off"):
        with before.all:
            def counts(session):
                ticket = _entry_named(session, session.graph_trees().trees, "Ticket")
                session.rules.count(False)
                made_current = []
                carried_out = type(session.session_graph).current
                with patch.object(type(session.session_graph), "current", lambda graph, *arguments, **named: made_current.append(True) or carried_out(graph, *arguments, **named)):
                    counted = session.graph_violation_totals([ticket.node.node_id])
                return counted, ticket.node.node_id, made_current

            self.counted, self.ticket_id, self.made_current = _read_once(counts)

        with it("should count no violation on any node"):
            expect(self.counted).to(equal({self.ticket_id: 0}))

        with it("should not make the graph current, so no file is read and nothing measured"):
            expect(self.made_current).to(equal([]))

    # A violation two practices both hold, such as one found in a file both read, is one violation: it counts once, by
    # the rule that found it, not once for each practice holding it.
    with context("asked for the trees of both code files while two practices hold the same violation on the class Ticket"):
        with before.all:
            def totals(session):
                from harness.graph.violation import FoundBy, FoundOn, Violation

                paths = [TICKET_FILE, BOARD_FILE]
                ticket = _entry_named(session, session.graph_trees().trees, "Ticket")
                found = FoundBy("keep-operations-small-focused", "clean_engineering", FoundOn(ticket.node.node_id))
                held = {"clean_engineering": [Violation(found, "too long")], "bdd": [Violation(found, "too long")]}
                with patch.object(type(session.session_graph), "violations_held", lambda graph, practice: held.get(practice, [])):
                    return session.graph_branch(ticket.node.node_id).violation_total

            self.ticket_total = _read_once(totals)

        with it("should count it once on the class Ticket"):
            expect(self.ticket_total).to(equal(1))

    # Card 9b39e3b56078: the trees are read wide, and the guidance panel's filter keeps them in the page, so a press of a
    # stage reads nothing; what Discovery shows is the graph filter's node types, which the session answers.
    with context("asked for the trees of both code files while only Discovery is chosen"):
        with before.all:
            def trees(session):
                choose(session, ["discovery"], None)
                names = _flattened(_opened_down_to(session, session.graph_trees().trees))
                return names, _entry_named(session, session.graph_trees().trees, "Ticket").node.type, session.files_filter.node_types_shown

            self.names, self.class_type, self.types = _read_once(trees)

        with it("should hold the classes, read whole"):
            expect(sorted(name for name in self.names if name in ("Ticket", "Board"))).to(equal(["Board", "Ticket"]))

        with it("should leave the class out of the node types the page keeps the trees to, since Discovery writes modules"):
            expect((self.class_type in self.types, "Module" in self.types)).to(equal((False, True)))

    with context("that draws a drawing, in a checkout of two sessions"):
        with before.all:
            _session_of_its_own(self)
            sessions = Sessions(self.session.checkout.root)
            self.drawing = self.session.checkout.root / "map.drawio"
            self.session.graph.render_stamps.places.redrawn(self.drawing, "", "<mxfile/>", CellsPlaced())
            sessions.switch("desk", self.session.checkout.root, create=True)
            self.other = sessions.current().graph.render_stamps.places

        with after.all:
            self.home.close()

        with it("should keep where it drew the cards for the other session's graph too"):
            expect(self.other.last(self.drawing)).not_to(be_none)

    # Card a4f1ebb9cc14, sent back: the session opened its graph by names, then laid its pattern overlay on it, which let
    # go of the manifest of the files read; a graph opened by names with no manifest takes every file for read, so no
    # filter read one, and graph.return_nodes answered [] for every class of the dev lane's fresh graph.
    with context("whose session chose a pattern overlay before the graph was made"):
        with before.all:
            _session_of_its_own(self)
            self.session.pattern_overlays["cdd_architecture"].apply()
            self.found = [data_of(each) for each in self.session.graph.return_nodes({"name": "Board", "types": ["OoadClass"]})]

        with after.all:
            self.home.close()

        with it("should answer a class of a file nobody read"):
            expect([each["node"]["name"] for each in self.found]).to(contain("Board"))

    # The person, 2026-12-16: "we don't create session specific graphs anymore": one graph per checkout, every session
    # on the whole checkout opening from the json any of them saved.
    with context("saved, in a checkout of two sessions"):
        with before.all:
            _session_of_its_own(self)
            sessions = Sessions(self.session.checkout.root)
            sessions.switch("desk", self.session.checkout.root, create=True)
            self.desk = sessions.current()
            sessions.switch("bench", self.session.checkout.root, create=True)
            self.bench = sessions.current()

        with after.all:
            self.home.close()

        with it("should be saved in the checkout's shared folder, not in the session's own"):
            expect(self.desk.session_graph.saved_file).to(equal(Path(self.desk.checkout.root) / ".sessions" / "main" / "graph.json"))

        with it("should be the file the other session's graph opens from"):
            expect(self.bench.graph.saved_file.path).to(equal(self.desk.graph.saved_file.path))

        # A session working in a folder of its own has its graph rooted there, until its folder is a filter.
        with it("should leave a session working in a folder of its own saving in its own folder"):
            expect(self.session.session_graph.saved_file).to(equal(Path(self.session.work_folder) / "graph.json"))

    # Card bdf717056bba: a restore that found a class gone from a file changed since saved, as a merge that deletes
    # space/kanban/overlay_choice.py leaves it, made the removal as a hand edit, which loads the class through the
    # session's graph; asked by the thread making that graph, it waited for the turn that thread held, for ever.
    with context("asked for again by the thread making it, as a hand edit a restore finds loads its node through the session"):
        with before.all:
            _session_of_its_own(self)
            root = self.session.checkout.root
            sessions = Sessions(root)
            sessions.switch("desk", root, create=True)
            desk = sessions.current()
            opened, asked = GraphReads.open_names, []

            def open_names(reads, *arguments, **keywords):
                asked.append(desk.session_graph.graph)
                return opened(reads, *arguments, **keywords)

            made = []
            with patch.object(GraphReads, "open_names", open_names):
                making = threading.Thread(target=lambda: made.append(desk.session_graph.graph), daemon=True)
                making.start()
                making.join(10)
            self.made, self.asked = made, asked

        with after.all:
            self.home.close()

        with it("should be given the graph it is making"):
            expect((len(self.made), self.asked == self.made)).to(equal((1, True)))

    # Card 9b39e3b56078: the live server threw the saved graph away after each restart ("the saved graph applied
    # cdd_architecture, not cdd_architecture, cdd_tool, ..."), since the checkout's one graph took the overlays of the
    # sessions loaded at that moment, fewer just after a restart, and read the whole working copy for about 54 s.
    with context("saved while one of its two sessions overlaid a pattern, then opened again after a restart by the other alone"):
        with before.all:
            _session_of_its_own(self)
            root = self.session.checkout.root
            sessions = Sessions(root)
            sessions.switch("desk", root, create=True)
            desk = sessions.current()
            desk.pattern_overlays["cdd_architecture"].apply()
            sessions.switch("bench", root, create=True)
            bench = sessions.current()
            bench.graph_trees()
            bench.graph.save_json()
            restarted = Sessions(root).named("bench")
            self.answer = restarted.graph_trees()
            self.overlays = [Path(overlay).name for overlay in restarted.graph.overlays]
            restarted.pattern_overlays["cdd_architecture"].apply(False)
            self.after_press = [Path(overlay).name for overlay in restarted.graph.overlays]
            self.manifest_after_press = restarted.graph.manifest

        with after.all:
            self.home.close()

        with it("should open from the saved graph, not read whole again"):
            expect(self.answer.rebuilt_because).to(equal(""))

        with it("should keep the other session's overlay laid on the one graph"):
            expect(self.overlays).to(equal(["cdd_architecture"]))

        with it("should keep it, and what the graph read, when a session turns off an overlay it never chose"):
            expect((self.after_press, self.manifest_after_press is not None)).to(equal((["cdd_architecture"], True)))

    # CDR 0007 of harness/graph, section 3: the sessions of one checkout hold its one graph in memory, each asked for
    # what it switches on and chooses (card 40207a047912).
    with context("held by two sessions of one checkout"):
        with before.all:
            _session_of_its_own(self)
            root = self.session.checkout.root
            sessions = Sessions.of_project(root)
            for name in ("desk", "bench"):
                call = ToolCall({}, root, ToolRequest(chat=ChatPointer(f"{name}-chat")))
                sessions.switch(name, root, create=True, call=call)
                setattr(self, f"{name}_call", call)
            self.desk, self.bench = sessions.current(self.desk_call), sessions.current(self.bench_call)
            self.desk.practices["stories"].enable(False)
            self.bench.practices["stories"].enable(True)
            self.bench.practices["clean_engineering"].of_fidelity(_fidelity_named(self.bench, "modules")).choose_format("claude_artifact", True)
            self.desk.practices["clean_engineering"].of_fidelity(_fidelity_named(self.desk, "modules")).choose_format("claude_artifact", False)
            self.graph = self.desk.session_graph.graph
            self.bench_graph = self.bench.session_graph.graph
            modules = _fidelity_named(self.desk, "modules")
            with CALLS_BEING_ANSWERED.answering(self.bench_call):
                self.bench_formats = list(modules.session_output.chosen_formats)
            with CALLS_BEING_ANSWERED.answering(self.desk_call):
                self.desk_formats = list(modules.session_output.chosen_formats)
            self.desk_shows = self.desk.session_graph.viewed([TICKET_FILE])["practices"]
            self.bench_shows = self.bench.session_graph.viewed([TICKET_FILE])["practices"]
            self.bench_reads_in = self.bench.practices["clean_engineering"].guidance.reading.graph
            later = time.monotonic() + IDLE_GRAPH_SECONDS + 1
            self.desk.session_graph.let_go_when_idle(later)
            self.made_after_let_go = self.desk.session_graph.made
            self.asked_again = self.bench.session_graph.graph

        with after.all:
            self.home.close()

        with it("should be the checkout's one graph for both sessions"):
            expect(self.bench_graph).to(be(self.graph))

        with it("should give the second session's practices the one graph to read"):
            expect(self.bench_reads_in).to(be(self.graph))

        with it("should show each session's views only the practices that session switches on"):
            expect(("stories" in self.desk_shows, "stories" in self.bench_shows)).to(equal((False, True)))

        with it("should write the formats the session of the call being answered chose"):
            expect(("claude_artifact" in self.bench_formats, "claude_artifact" in self.desk_formats)).to(equal((True, False)))

        with it("should let the one graph go once no session asks for it, and make it again at the next ask"):
            expect((self.made_after_let_go, self.asked_again is self.graph)).to(equal((None, False)))

    # Card ba34e08d0c61: an open Knowledge Graph showed a node a chat removed until the person read it again by hand.
    with context("followed by a page waiting past its change log's last position"):
        with before.all:
            _session_of_its_own(self)
            self.log = self.session.session_graph.changes
            self.log.append(NodeChange("stories.Epic", "orders", ".context/story-map.md", "rename", {"name": "Purchases"}, practice="stories", new_path="purchases"))
            self.log.append(NodeChange("stories.Epic", "returns", ".context/story-map.md", "remove", {}, practice="stories", held_in={"drawio": ".context/story-map.drawio"}))

        with after.all:
            self.home.close()

        with it("should answer the last position at once, with no node, to a page that asks before it waits"):
            expect(self.session.graph_changes_after(-1)).to(equal(GraphChanges(2, [])))

        with it("should answer each node edited past its position, where each stands after the edit"):
            expect(self.session.graph_changes_after(0)).to(equal(GraphChanges(2, [ChangedNode("stories", "orders", "purchases", [".context/story-map.md"]), ChangedNode("stories", "returns", None, [".context/story-map.md", ".context/story-map.drawio"])])))

        with context("with no edit past its position"):
            with it("should answer once its wait is up, at the same position with no node"):
                with patch("space.session.files.session_explorer.GRAPH_CHANGES_WAIT_SECONDS", 0.01):
                    expect(self.session.graph_changes_after(2)).to(equal(GraphChanges(2, [])))

        # Card 8db9076feda4: after the cdd server started again its change log began anew below the position every open
        # page had read at, and each page's call held 25 s with nothing drawn before it learned the log had gone back.
        with context("asked past the log's last position, as a page asks after the cdd server started again"):
            with it("should answer at once where the log stands, with no node, so the page reads its trees again"):
                with patch("space.session.files.session_explorer.GRAPH_CHANGES_WAIT_SECONDS", 5):
                    started = time.monotonic()
                    answer = self.session.graph_changes_after(7)
                    expect((answer, time.monotonic() - started < 1)).to(equal((GraphChanges(2, []), True)))

        # Card b4ff53a63098, the judge's first fault: a file the Content Viewer shows whole that a chat's editor or the
        # person's wrote, outside the node tools, never reaches the change log, so the page waited past it for ever.
        with context("showing a file whole that was written outside the node tools"):
            with before.all:
                self.shown = Path(self.session.work_root) / "notes-shown-whole.md"
                self.shown.write_text("as the page read it\n", encoding="utf-8")
                self.read = self.session.read_file("work/notes-shown-whole.md")

            with it("should answer the file at once, when it holds another version than the page read"):
                self.shown.write_text("as a chat's editor wrote it\n", encoding="utf-8")
                with patch("space.session.files.session_explorer.GRAPH_CHANGES_WAIT_SECONDS", 5):
                    expect(self.session.graph_changes_after(2, {self.read.path: self.read.version})).to(equal(GraphChanges(2, [], [self.read.path])))

            with it("should answer the file as soon as it is written while the page waits"):
                now = self.session.read_file("work/notes-shown-whole.md")
                writing = threading.Timer(0.02, lambda: self.shown.write_text("written while the page waits\n", encoding="utf-8"))
                with patch("space.session.files.session_explorer.GRAPH_CHANGES_WAIT_SECONDS", 5), patch("space.session.files.session_explorer.FILES_SHOWN_LOOKED_AT_SECONDS", 0.01):
                    writing.start()
                    expect(self.session.graph_changes_after(2, {now.path: now.version})).to(equal(GraphChanges(2, [], [now.path])))

            with it("should name no file while each holds the version the page read"):
                now = self.session.read_file("work/notes-shown-whole.md")
                with patch("space.session.files.session_explorer.GRAPH_CHANGES_WAIT_SECONDS", 0.01):
                    expect(self.session.graph_changes_after(2, {now.path: now.version})).to(equal(GraphChanges(2, [])))

            with it("should name a file shown that is gone since the page read it"):
                self.shown.unlink()
                with patch("space.session.files.session_explorer.GRAPH_CHANGES_WAIT_SECONDS", 5):
                    expect(self.session.graph_changes_after(2, {self.read.path: self.read.version})).to(equal(GraphChanges(2, [], [self.read.path])))

    with context("made for a checkout whose session kept a change log in its own folder"):
        with before.all:
            self.home = ExampleHome()
            root = Path(SPEC_FOLDERS.made())
            (root / ".git").mkdir()
            sessions = Sessions(root)
            sessions.switch("bench", root, create=True)
            self.bench_log = Path(sessions.current().work_folder) / "change-log.jsonl"
            self.bench_log.write_text('{"last": 3}\n', encoding="utf-8")
            os.utime(self.bench_log, (1, 1))
            sessions.switch("desk", root, create=True)
            desk = sessions.current()
            self.lines = '{"position": 1}\n{"position": 2}\n'
            (Path(desk.work_folder) / "change-log.jsonl").write_text(self.lines, encoding="utf-8")
            (Path(desk.work_folder) / "render-stamps.jsonl").write_text('{"stamp": 1}\n', encoding="utf-8")
            self.main_folder = root / ".sessions" / "main"
            self.log = desk.session_graph.changes

        with after.all:
            self.home.close()

        with it("should keep its change log beside the saved graph with every line the session's held"):
            expect((self.log.file, (self.main_folder / "change-log.jsonl").read_text(encoding="utf-8"))).to(equal((self.main_folder / "change-log.jsonl", self.lines)))

        with it("should keep the session's render stamps beside it"):
            expect((self.main_folder / "render-stamps.jsonl").is_file()).to(be(True))

        with it("should leave the change log of another session that kept one where it was"):
            expect(self.bench_log.read_text(encoding="utf-8")).to(equal('{"last": 3}\n'))

    # Read once, in a session and a cdd home of the context's own, for the same reason as the folder's lines below. A
    # session's graph opens by names (card baf9af6cecfc): it reads the files that name epics, stories, modules, contexts
    # and screens, and nothing whole, so no graph saved is no reason to read the whole working copy.
    with context("made current with no graph saved"):
        with before.all:
            self.current_home = ExampleHome()
            session = _session_with_code()
            with patch("space.session.session_graph.FIRST_READS") as first_reads:
                self.rebuilt = session.session_graph.current()
                self.first_reads = [first_reads.reading.call_count]
                self.logged = session.log.path.read_text(encoding="utf-8")
                self.again = session.session_graph.current()
                self.first_reads.append(first_reads.reading.call_count)
            self.logged_again = session.log.path.read_text(encoding="utf-8")

        with after.all:
            self.current_home.close()

        with it("should answer that it rebuilt nothing, since it opened by names"):
            expect(self.rebuilt).to(be_none)

        with it("should write no line of a whole graph read in the session log"):
            expect(self.logged).not_to(contain("graph opened the graph again"))

        with it("should be one first read, whose seconds the server watch leaves out, and the next read none"):
            expect(self.first_reads).to(equal([1, 1]))

        with context("asked to count the rules over every file, as turning Rules on does"):
            with before.all:
                self.counting_home = ExampleHome()
                session = _session_with_code()
                session.session_graph.current()
                self.version_before = session.guidance.version
                go = threading.Event()
                held = BACKGROUND_WORKER.run("long work given before", go.wait)
                session.session_graph.count_rules_over_every_file()
                session.session_graph.count_rules_over_every_file()
                self.counting_while = (session.session_graph.is_counting, session.guidance_selection().is_counting, BACKGROUND_WORKER.waiting)
                go.set()
                held.join(30)
                session.session_graph.rules_counting.join(30)
                self.counted = (session.graph.reads.holds_whole_read, session.graph.reads.every_file_read.is_running)
                self.counting_after = session.guidance_selection().is_counting
                self.version_after = session.guidance.version
                self.saved_after = session.session_graph.saved_file.exists()

            with after.all:
                self.counting_home.close()

            with it("should read every file and run every rule in the background, once"):
                expect(self.counted).to(equal((True, False)))

            with it("should give the count to the one background worker, after the work given before, and say the counts are not yet counted meanwhile"):
                expect(self.counting_while).to(equal((True, True, 1)))

            with it("should say the counts are counted once it ended"):
                expect(self.counting_after).to(equal(False))

            with it("should raise the guidance selection's version as it begins and once the rules have run, so each page reads the counts again"):
                expect(self.version_after).to(equal(self.version_before + 2))

            # Card f2646756f570: the check's results were kept in memory only, until the process ended, so a server stopped
            # before then counted nothing when it started again, and read every file again.
            with it("should write what the rules found into the graph's file once the check ended"):
                expect(self.saved_after).to(equal(True))

        # Card f2646756f570: with Rules on, a session opened again on its saved check checks only the files changed since.
        with context("counted over every file, saved, then started again with one file changed and Rules still on"):
            with before.all:
                self.restart_home = ExampleHome()
                session = _session_with_code()
                session.session_graph.current()
                session.session_graph.count_rules_over_every_file()
                session.session_graph.rules_counting.join(30)
                changed = Path(session.checkout.root) / BOARD_FILE
                changed.write_text("class Board:\n    @staticmethod\n    def reread() -> None:\n        return None\n", encoding="utf-8")
                later = time.time() + A_MOMENT_LATER
                os.utime(changed, (later, later))
                session.session_graph.forget()
                session.session_graph.warm()
                session.session_graph._warming.join(30)
                counting = session.session_graph.rules_counting
                counting.join(30)
                read = session.graph.reads.every_file_read
                self.checked_again = (counting.is_alive(), read.files_found)
                self.board_broken = sorted(violation.rule for violation in session.session_graph.violations_held("clean_engineering") if (violation.location or "").endswith("board.py"))

            with after.all:
                self.restart_home.close()

            with it("should check, in the background as the session opens, the changed file alone"):
                expect(self.checked_again).to(equal((False, 1)))

            with it("should count what the rules find in the changed file"):
                expect(self.board_broken).to(contain("prefer-instance-operations"))

        with context("opened again from a saved graph no check ran on, Rules on"):
            with before.all:
                self.unchecked_home = ExampleHome()
                session = _session_with_code()
                session.session_graph.current()
                session.graph.save_json()
                session.session_graph.forget()
                session.session_graph.warm()
                session.session_graph._warming.join(30)
                self.counting = session.session_graph.rules_counting

            with after.all:
                self.unchecked_home.close()

            with it("should begin no read of every file, which waits for the person to turn Rules on"):
                expect(self.counting).to(be_none)

        with context("made current again with nothing changed"):
            with it("should answer that it rebuilt nothing"):
                expect(self.again).to(be_none)

            with it("should write no graph line"):
                expect(self.logged_again.count("graph opened the graph again")).to(equal(0))

    # A chat's session warms its graph as it opens (card 8a1011e7fb93): the read runs on a thread of its own, and a view
    # asking while it runs waits for that read instead of starting a second one.
    with context("warmed, then made current while the warm read runs"):
        with before.all:
            def warmed_then_current(session):
                session.session_graph.warm()
                rebuilt = session.session_graph.current()
                return rebuilt, session.log.path.read_text(encoding="utf-8")

            self.rebuilt, self.logged = _read_once(warmed_then_current)

        with it("should answer that it rebuilt nothing"):
            expect(self.rebuilt).to(be_none)

        with it("should read no whole graph, since it opens by names"):
            expect(self.logged.count("graph opened the graph again")).to(equal(0))

    # The warm read only makes the graph current: placing every practice's tree there held every call made current about
    # 4.3 s longer on this repository (card bdf717056bba, E). The first call that reads a place places that tree.
    with context("warmed, then read by a call that reads nodes' places in the explorer trees"):
        with before.all:
            def warmed_then_read(session):
                placed_on: list[str] = []
                rebuild = NodeTree.rebuild

                def rebuilt(tree) -> None:
                    placed_on.append(threading.current_thread().name)
                    rebuild(tree)

                with patch.object(NodeTree, "rebuild", rebuilt):
                    session.session_graph.warm()
                    session.session_graph._warming.join(10)
                    read_on = len(placed_on)
                    session.graph.return_nodes({"types": ["Story"], "name": "Ticket"})
                return placed_on[:read_on], placed_on[read_on:]

            self.by_the_warm_read, self.by_the_call = _read_once(warmed_then_read)

        with it("should have the warm read place no tree"):
            expect(self.by_the_warm_read).to(equal([]))

        with it("should have the call place the trees it reads"):
            expect(self.by_the_call).not_to(equal([]))

    # A warm read a chat's call starts reads as that call (#157): its build runs in the worker, and the changes it makes
    # are written to the graph's file once they stop, so the next server after a restart loads them instead of reading
    # the same files again for minutes.
    with context("warmed for a chat's call"):
        with before.all:
            def warmed_for_a_chat(session):
                answered: list[bool] = []
                chat_call = ToolCall(request=ToolRequest(answers_a_chat=True))
                with patch.object(Graph, "load_json", side_effect=lambda *_: answered.append(answers_a_chat())):
                    session.session_graph.warm(chat_call)
                    session.session_graph._warming.join()
                return answered

            self.answered = _read_once(warmed_for_a_chat)

        with it("should read the graph as the chat's call, so its changes are written once they stop"):
            expect(self.answered).to(equal([True]))

    # Card f9404bdee491: an edit holding the Change Log's turn loaded a story map, which waited for the warm read, while
    # the warm read's replay of the log waited for that turn, and every tool waited behind them.
    with context("warmed, then made current by an edit holding the Change Log's turn, which the warm read waits for"):
        with before.all:
            def warmed_then_current_in_turn(session):
                turn = session.graph.changes.taking_turns
                warm_waits = threading.Event()

                def read(*_):
                    if threading.current_thread() is session.session_graph._warming:
                        warm_waits.set()
                        with turn:
                            return None
                    return None

                def edit() -> None:
                    with turn:
                        session.session_graph.warm()
                        warm_waits.wait(5)
                        session.session_graph.current()

                with patch.object(Graph, "load_json", side_effect=read):
                    made = threading.Thread(target=edit, daemon=True)
                    made.start()
                    made.join(2)
                    answered = not made.is_alive()
                    made.join(5)
                    session.session_graph._warming.join(5)
                return answered

            self.answered = _read_once(warmed_then_current_in_turn)

        with it("should make the graph current without waiting for the warm read"):
            expect(self.answered).to(equal(True))

    # #211: the open sessions' warm reads restore their saved graphs one at a time as the server starts; a call on a
    # session whose warm read still waits its turn behind another session's makes its own graph current at once.
    with context("warmed while another session's warm read holds the background's turn, then made current"):
        with before.all:
            def warmed_behind_another(session):
                holding, done = threading.Event(), threading.Event()

                def other_session_restoring():
                    with BACKGROUND_RUNS.running("warm-graph-other"), BACKGROUND_RUNS.one_at_a_time():
                        holding.set()
                        done.wait(5)

                other = threading.Thread(target=other_session_restoring, daemon=True)
                other.start()
                holding.wait(1)
                try:
                    with patch.object(Graph, "load_json", return_value=None):
                        session.session_graph.warm()
                        while not THREAD_WAITS.is_waiting(session.session_graph._warming.ident):
                            time.sleep(0.001)
                        began = time.perf_counter()
                        session.session_graph.current()
                        took = time.perf_counter() - began
                finally:
                    done.set()
                    other.join(5)
                    session.session_graph._warming.join(5)
                return took

            self.took = _read_once(warmed_behind_another)

        with it("should make the graph current without waiting for the other session's restore"):
            expect(self.took).to(be_below(0.5))

    # A view never builds the graph (CDR 0005 §1): once the whole graph is current, a practice switched on, another
    # file list, or a node filter only narrows it.
    # Card 2f5349326f11: a start warmed a kept worker holding a whole graph for every open session, even those no chat
    # was using, on a machine whose disk, and so its page file, was nearly full. Only a session a live chat working in
    # its checkout has open warms its worker, one session's worker at a time.
    with context("asked for the trees again once the graph is current"):
        with context("with another practice switched on"):
            with before.all:
                switched_on = lambda session: next(practice for practice in session.practices.every if practice.name == "stories").enable(True) and session.graph_trees()
                self.builds, _ = _builds_after(switched_on)

            with it("should build nothing"):
                expect(self.builds).to(equal([]))

        with context("with a stage left out of the guidance selection"):
            with before.all:
                self.builds, _ = _builds_after(lambda session: choose(session, ["discovery"], None) or session.graph_trees())

            with it("should build nothing"):
                expect(self.builds).to(equal([]))

    # Card ae4342470feb: the trees are read whole with no file read (734cdb721), so opening Ticket.delete reads ticket.py
    # with the story test that imports it before board.py, whose class Board the tree holds by its name alone; the read
    # of board.py then counted Board as declared as often as before, and the call naming it outright, `Board.reread(board)`,
    # stayed joined to nothing, though a call on a parameter typed `board: Board` was joined.
    with context("on the board project, asked for the branch of an operation that calls a class's operation named outright"):
        with before.all:
            from space.kanban import graph_view_examples as views
            from space.kanban.board_project_examples import open_board_project

            open_board_project(self)
            views.seed_checkout_flow_with_graph_files(self)
            self.project.seed_file(views.TICKET_CODE, OUTRIGHT_TICKET_TEXT)
            delete = self.data_of(views.session_of(self).graph_branch(node_id=views.node_id_of(self, "delete", views.LISTED)))
            self.invoked = [node_sent(child)["name"] for child in delete["children"] if (child["edge"] or {}).get("kind") == "invokes"]

        with after.all:
            self.project.close()

        with it("should list the operation it invokes under the operation"):
            expect(self.invoked).to(contain("reread"))

    # Card ae4342470feb, cause 2: with Clean Engineering alone, opening Ticket.delete read ticket.py and nothing else, so
    # Board, whose file nobody opened, stayed held by its name alone and the call naming it outright was joined to
    # nothing: the operation showed no invokes and said nothing. Opening an operation reads the files its code imports
    # and those of the classes its imports or folder lead to (``GraphReading.files_linked_in``), as Stories reads a story
    # test's imports with its steps.
    with context("on the board project with Clean Engineering alone, asked for the branch of an operation that calls a class of an unopened file named outright"):
        with before.all:
            from space.kanban import graph_view_examples as views
            from space.kanban.board_project_examples import open_board_project
            from space.kanban.session_board_examples import SessionSeed

            open_board_project(self)
            only_code = {key: {"enabled": False} for key in ("ux", "ddd", "bdd", "stories")}
            views.seed_checkout_flow_with_graph_files(self, SessionSeed(views.CHECKOUT_FLOW.name, views.CHECKOUT_FLOW.title, fields={**views.CHECKOUT_FLOW.fields, "practices": only_code}))
            self.project.seed_file(views.TICKET_CODE, OUTRIGHT_TICKET_TEXT)
            session = views.session_of(self)
            delete = _entry_in_file(session, session.graph_trees().trees, views.TICKET_CODE, "delete")
            branch = session.graph_branch(delete.node.node_id)
            self.invoked = [child.node.name for child in branch.children if isinstance(child, ExplorerEntry) and child.edge is not None and child.edge.type.kind == "invokes"]

        with after.all:
            self.project.close()

        with it("should list the operation it invokes under the operation"):
            expect(self.invoked).to(contain("reread"))

    # Card 9b39e3b56078: the trees were read again, narrowed, on every press of a stage, a format or a files choice,
    # 8-25 s each on this repository. They are read once wide, and each entry names its files and their format groups,
    # by which the page keeps them to the guidance selection's graph filter.
    with context("asked for the trees, then for the branch of the ticket code's class"):
        with before.all:
            self.ticket = _read_once(lambda session: _entry_named(session, session.graph_trees().trees, "Ticket"))

        with it("should name the file the class is read from, from the folder the session works in"):
            expect(self.ticket.files).to(contain(TICKET_FILE.removeprefix("work/")))

        with it("should name its format group"):
            expect(self.ticket.format_groups).to(equal(["code"]))

    # The person, 2026-12-18, of the Knowledge Graph saying "1971 files are not read yet" with only Stories switched on
    # (card e7d15976627e): a practice switched off, held by the session's graph all the same, read the code listed for
    # its tree, ten files a call, and named the rest waiting, though no tree of it shows.
    with context("asked for the trees of code files while only Stories is switched on"):
        with before.all:
            from space.kanban.graph_view_examples import STORY_MAP, STORY_MAP_TEXT

            _session_of_its_own(self)
            root = Path(self.session.checkout.root)
            (root / f"work/{STORY_MAP}").parent.mkdir(parents=True, exist_ok=True)
            (root / f"work/{STORY_MAP}").write_text(STORY_MAP_TEXT, encoding="utf-8")
            next(practice for practice in self.session.practices.every if practice.name == "stories").enable(True)
            next(practice for practice in self.session.practices.every if practice.name == "clean_engineering").enable(False)
            self.answer = self.session.graph_trees()
            self.read = [path for path in (TICKET_FILE, BOARD_FILE) if self.session.graph.reads.has_read(root / path)]

        with after.all:
            self.home.close()

        with it("should read none of the code, which only practices switched off read"):
            expect(self.read).to(equal([]))

    # The person, 2026-12-18 (card e7d15976627e): after a restart the trees come from the saved graph, the files that
    # give each practice its names read again only when they changed, and no file listed read ahead of the node it holds.
    with context("asked for the trees again once its graph was saved and let go of, as a restart does, while only Stories is switched on"):
        with before.all:
            from space.kanban.graph_view_examples import STORY_MAP, STORY_MAP_TEXT

            _session_of_its_own(self)
            root = Path(self.session.checkout.root)
            (root / f"work/{STORY_MAP}").parent.mkdir(parents=True, exist_ok=True)
            (root / f"work/{STORY_MAP}").write_text(STORY_MAP_TEXT, encoding="utf-8")
            next(practice for practice in self.session.practices.every if practice.name == "stories").enable(True)
            next(practice for practice in self.session.practices.every if practice.name == "clean_engineering").enable(False)
            paths = [f"work/{STORY_MAP}", TICKET_FILE, BOARD_FILE]
            self.session.graph_trees()
            self.session.graph.save_json()
            self.session.session_graph.forget()
            self.answer = self.session.graph_trees()
            self.read = [path for path in (TICKET_FILE, BOARD_FILE) if self.session.graph.reads.has_read(root / path)]
            self.names = [entry.node.name for entry in self.answer.trees]

        with after.all:
            self.home.close()

        with it("should answer the Stories tree from the saved graph, not read whole again"):
            expect((self.names, self.answer.rebuilt_because)).to(equal((["stories"], "")))

        with it("should read none of the code listed"):
            expect(self.read).to(equal([]))

    # The person, 2026-12-18, after a restart (card e7d15976627e): pressing a story in the Knowledge Graph showed nothing
    # in the Content Viewer until the story's files were read. The lines of a node read the first ten files the page
    # lists that the graph had not read, whichever they were, and not the node's own, so a project listing more than ten
    # unread files left the story's scenarios unread.
    with context("asked for the lines of a story whose scenarios are listed after more unread story files than a call reads at once"):
        with before.all:
            from space.kanban.graph_view_examples import SCENARIOS, SCENARIOS_TEXT, STORY_MAP, STORY_MAP_TEXT

            _session_of_its_own(self)
            root = Path(self.session.checkout.root)
            self.scenarios = f"work/{SCENARIOS}"
            self.others = [f"work/story_tests/other/other_{number}_story.test.md" for number in range(FILES_OPENED_AT_ONCE + 1)]
            texts = [(f"work/{STORY_MAP}", STORY_MAP_TEXT), *((other, f"## Story: Other {number}\n\n#### Scenario: other {number}\n\n*Given* a cart\n") for number, other in enumerate(self.others)), (self.scenarios, SCENARIOS_TEXT)]
            for path, text in texts:
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            next(practice for practice in self.session.practices.every if practice.name == "stories").enable(True)
            next(practice for practice in self.session.practices.every if practice.name == "clean_engineering").enable(False)
            choose(self.session, ["discovery", "specification"], None)
            paths = [path for path, _ in texts]
            story = _entry_named(self.session, self.session.graph_trees().trees, "Delete Ticket")
            self.ranges = [each.path for each in self.session.graph_node_ranges(story.node.node_id, paths)]
            self.others_read = [other for other in self.others if self.session.graph.reads.has_read(root / other)]

        with after.all:
            self.home.close()

        with it("should answer the story's lines in its scenarios file, read on the press"):
            expect(self.ranges).to(contain(self.scenarios))

        with it("should read none of the other story files listed"):
            expect(self.others_read).to(equal([]))

    # Card b4ff53a63098: the graph names a node's file from its practice's folder (.context/story-map.md), and the
    # Content Viewer and File Explorer guessed the file the page lists by how its path ends (pathOf). The session names
    # it from the project, as graph_node_ranges names its ranges, so no page guesses.
    with context("asked for the source of a story of a session that works in a folder of the project"):
        with before.all:
            from space.kanban.graph_view_examples import SCENARIOS, SCENARIOS_TEXT, STORY_MAP, STORY_MAP_TEXT

            _session_of_its_own(self)
            root = Path(self.session.checkout.root)
            paths = [f"work/{STORY_MAP}", f"work/{SCENARIOS}"]
            for path, text in zip(paths, (STORY_MAP_TEXT, SCENARIOS_TEXT)):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            next(practice for practice in self.session.practices.every if practice.name == "stories").enable(True)
            next(practice for practice in self.session.practices.every if practice.name == "clean_engineering").enable(False)
            choose(self.session, ["discovery", "specification"], None)
            story = _entry_named(self.session, self.session.graph_trees().trees, "Delete Ticket")
            self.source = self.session.graph_source(story.node.node_id)
            self.unknown = self.session.graph_source("no-such-node")
            self.story_map = paths[0]

        with after.all:
            self.home.close()

        with it("should name the story's own file first, from the project"):
            expect(self.source.files[0]).to(equal(self.story_map))

        with it("should name every file it is written in from the project"):
            expect([file.startswith("work/") for file in self.source.files]).to(equal([True] * len(self.source.files)))

        with it("should answer none for a node the graph does not hold"):
            expect(self.unknown).to(equal(None))

    with context("asked for the trees of a story map whose story has scenarios"):
        with before.all:
            from space.kanban.graph_view_examples import SCENARIOS, SCENARIOS_TEXT, STORY_MAP, STORY_MAP_TEXT

            _session_of_its_own(self)
            root = Path(self.session.checkout.root)
            scenarios = f"work/{SCENARIOS}"
            for path, text in ((f"work/{STORY_MAP}", STORY_MAP_TEXT), (scenarios, SCENARIOS_TEXT)):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            next(practice for practice in self.session.practices.every if practice.name == "stories").enable(True)
            choose(self.session, ["specification", "implementation"], None)
            self.session.graph_trees()
            self.scenarios_read = self.session.graph.reads.has_read(root / scenarios)

        with after.all:
            self.home.close()

        with it("should leave the scenarios to be read when their story opens"):
            expect(self.scenarios_read).to(equal(False))

    with context("asked for the trees with every practice turned off"):
        with before.all:
            _session_of_its_own(self)
            next(practice for practice in self.session.practices.every if practice.name == "clean_engineering").enable(False)

        with after.all:
            self.home.close()

        with it("should answer no tree, since no practice reads the files"):
            expect(self.session.graph_trees().trees).to(equal([]))

    with context("asked for the lines of a node it no longer holds"):
        with before.all:
            self.ranges = _read_once(lambda session: session.graph_node_ranges("no-such-node", [TICKET_FILE]))

        with it("should answer none"):
            expect(self.ranges).to(equal([]))

    # The graph is read once, in a session and a cdd home of the context's own, and the example reads what it answered:
    # a read in the example's setup ran over the unit tier's budget for one example.
    with context("asked for the lines of the folder both code files sit in"):
        with before.all:
            self.folder_home = ExampleHome()
            folder_session = _session_with_code()
            folder_session.graph_trees()
            ranges = folder_session.graph_node_ranges(KANBAN_PACKAGE, [TICKET_FILE, BOARD_FILE])
            self.lines = {each.path: (each.start_line, each.end_line) for each in ranges}

        with after.all:
            self.folder_home.close()

        with it("should answer each listed file below the folder, at the lines of the classes it holds"):
            expect(self.lines).to(equal({TICKET_FILE: (1, 6), BOARD_FILE: (1, 3)}))

    with context("asked for the lines of that folder once it has gone since the graph read it"):
        with before.all:
            self.ranges = _ranges_once_gone(lambda session: KANBAN_PACKAGE, "work/kanban")

        with it("should answer none, since the graph made current no longer holds it"):
            expect(self.ranges).to(equal([]))

    # Read once, in a session and a cdd home of the context's own, for the same reason as the folder's lines above.
    with context("asked for the lines of an operation whose file gained two lines above it since the graph read it"):
        with before.all:
            self.moved_home = ExampleHome()
            moved_session = _session_with_code()
            _opened_down_to(moved_session, moved_session.graph_trees().trees)
            close = next(member.node.node_id for member in moved_session.graph_members() if member.node.name == "close")
            ticket = Path(moved_session.checkout.root) / TICKET_FILE
            ticket.write_text("# one\n# two\n" + TICKET_TEXT, encoding="utf-8")
            os.utime(ticket, (time.time() + A_MOMENT_LATER, time.time() + A_MOMENT_LATER))
            ranges = moved_session.graph_node_ranges(close, [TICKET_FILE, BOARD_FILE])
            self.lines = [(each.path, each.start_line, each.end_line) for each in ranges]

        with after.all:
            self.moved_home.close()

        with it("should answer the operation's lines as the file is now, two lines lower"):
            expect(self.lines).to(equal([(TICKET_FILE, 7, 8)]))

    with context("asked for the lines of a class whose file has gone since the graph read it"):
        with before.all:
            ticket_class = lambda session: next(member.node.node_id for member in session.graph_members() if member.node.name == "Ticket")
            self.ranges = _ranges_once_gone(ticket_class, TICKET_FILE)

        with it("should answer none, since the graph made current no longer holds it"):
            expect(self.ranges).to(equal([]))

    with context("asked, as the viewer asks, for a file that has gone since a page listed it"):
        with before.all:
            _session_of_its_own(self)
            (Path(self.session.checkout.root) / TICKET_FILE).unlink()

        with after.all:
            self.home.close()

        with it("should refuse, naming the file that is not there"):
            expect(lambda: self.session.file(TICKET_FILE)).to(raise_error(NamedPathNotFoundError, contain(TICKET_FILE)))

    with context("asked, as the viewer asks, for a file one line longer than the viewer shows"):
        with before.all:
            _session_of_its_own(self)
            (Path(self.session.checkout.root) / BOARD_FILE).write_text("pass" + chr(10) * VIEWER_SHOWS_LINES + "pass", encoding="utf-8")

        with after.all:
            self.home.close()

        with it("should refuse it, naming the file, its lines and the most the viewer shows"):
            expect(lambda: self.session.file(BOARD_FILE)).to(raise_error(FileTooLongToShowError, contain(BOARD_FILE, f"{VIEWER_SHOWS_LINES + 1:,} lines", f"{VIEWER_SHOWS_LINES:,}")))

    with context("asked, as the viewer asks, for a file as long as the viewer shows"):
        with before.all:
            _session_of_its_own(self)
            (Path(self.session.checkout.root) / BOARD_FILE).write_text("pass" + chr(10) * (VIEWER_SHOWS_LINES - 1) + "pass", encoding="utf-8")

        with after.all:
            self.home.close()

        with it("should answer its text"):
            expect(self.session.file(BOARD_FILE).text.count(chr(10))).to(equal(VIEWER_SHOWS_LINES - 1))

    # A read names the same file on every node it holds, so a file of many classes asks for its own place on disk once,
    # not once a node: on Windows each look-up costs a millisecond, and a story test's read holds thousands of nodes.
    with context("asked, as the viewer asks, for the folds of a file of many classes"):
        with before.all:
            # The file's own read is made once, as the Files app's first open makes it; the folds are read again.
            self.count, self.seconds = _folds_of_many_classes(trees_first=False)

        with it("should answer a fold for each class and each of its operations"):
            expect(self.count).to(equal(MANY_CLASSES * 3))

        with it("should answer them within the time a viewer waits"):
            expect(self.seconds).to(be_below(FOLDS_WAIT_SECONDS))

    # A file's folds are the classes and members the session's graph holds for it, with their lines: a viewer opening a
    # file once the page read its trees reads them from that graph, not from a read of its own, which reads every file
    # its practices link it to, such as a story test's whole story map.
    with context("asked, as the viewer asks, for the folds of a file of many classes once the page read its trees"):
        with before.all:
            self.count, self.seconds = _folds_of_many_classes(trees_first=True)

        with it("should answer a fold for each class and each of its operations"):
            expect(self.count).to(equal(MANY_CLASSES * 3))

        with it("should answer them within the time a viewer waits"):
            expect(self.seconds).to(be_below(FOLDS_WAIT_SECONDS))

    with context("asked, as the viewer asks, for what the lines of a code file open in place"):
        with before.all:
            def read(session):
                (Path(session.work_root) / DESK_FILE.removeprefix("work/")).write_text(DESK_TEXT, encoding="utf-8")
                return [(reach.line, reach.node.name, reach.kind) for reach in session.file(DESK_FILE, folds=True).reaches]

            self.reaches = _read_once(read)

        with it("should answer the operation each line calls, on the line the graph's invokes edge keeps"):
            expect(self.reaches).to(equal([(3, "close", "call")]))

    # Ripple-2 (card ea30747ac67b): a file read with its own rules made the session's whole graph current for what its
    # lines open, reading the whole working copy (twelve minutes on this repository) though the rules it breaks are read
    # on its own, under a second.
    with context("asked, as the viewer asks, for the rules a code file breaks read on its own"):
        with before.all:
            def read(session):
                (Path(session.work_root) / DESK_FILE.removeprefix("work/")).write_text(DESK_TEXT, encoding="utf-8")
                made_current = []
                current = session.session_graph.current
                session.session_graph.current = lambda call=None: made_current.append(call) or current(call)
                reaches = [(reach.line, reach.node.name, reach.kind) for reach in session.file(DESK_FILE, rules=True, folds=True).reaches]
                return reaches, len(made_current)

            self.reaches, self.times_made_current = _read_once(read)

        with it("should answer the operation each line calls in the file"):
            expect(self.reaches).to(equal([(3, "close", "call")]))

        with it("should never make the session's whole graph current"):
            expect(self.times_made_current).to(equal(0))

    # ryder-04 (card b8576717bdd3): the folds of a file made the session's whole graph current, which read the whole
    # working copy again (fifteen minutes and more on this repository) once the Graph app had narrowed the graph to its
    # practices' folders, and held the Graph app's next open behind it. A file's folds come from that one file.
    with context("asked, as the viewer asks, for the folds of a code file and what its lines open, with no rules"):
        with before.all:
            def read(session):
                (Path(session.work_root) / DESK_FILE.removeprefix("work/")).write_text(DESK_TEXT, encoding="utf-8")
                made_current = []
                current = session.session_graph.current
                session.session_graph.current = lambda call=None: made_current.append(call) or current(call)
                opened = session.file(DESK_FILE, folds=True)
                folds = [(fold.range.start_line, fold.name) for fold in opened.folds]
                reaches = [(reach.line, reach.node.name, reach.kind) for reach in opened.reaches]
                return folds, reaches, len(made_current)

            self.folds, self.reaches, self.times_made_current = _read_once(read)

        with it("should answer a fold for the class and each of its operations"):
            expect(self.folds).to(equal([(1, "Desk"), (2, "open"), (5, "close")]))

        with it("should answer the operation each line calls"):
            expect(self.reaches).to(equal([(3, "close", "call")]))

        with it("should never make the session's whole graph current"):
            expect(self.times_made_current).to(equal(0))

    # A sketch or a note no practice reads has no File node with sections on the graph, and a person reading it still
    # folds it at its headings, as an IDE does (the person, 2026-12-08: "add regular folds for headings").
    with context("asked, as the viewer asks, for the folds of a markdown file no practice reads"):
        with before.all:
            def read(session):
                # The graph is read before the sketch is written, as a session's graph is before its first sketch.
                session.session_graph.current()
                (Path(session.work_root) / "notes").mkdir(parents=True, exist_ok=True)
                (Path(session.work_root) / "notes" / "sketch.md").write_text(
                    "# Sketch\n\nWhy.\n\n## clean engineering:\n\n### graph/\n\nThe graph.\n\n## stories:\n\nThe map.\n", encoding="utf-8"
                )
                return [(fold.range.start_line, fold.range.end_line, fold.kind, fold.name) for fold in session.file("work/notes/sketch.md", folds=True).folds]

            self.folds = _read_once(read)

        with it("should answer a section fold for each heading, from its own text"):
            expect(self.folds).to(equal([
                (1, 13, "section", "sketch"),
                (5, 9, "section", "clean-engineering"),
                (7, 9, "section", "graph"),
                (11, 13, "section", "stories"),
            ]))

    # Every session a server works in stays held while it runs, so a graph it no longer asks for is let go: the graph is
    # saved in the session's work folder, and is opened from there again when next asked for.
    with context("not asked for in longer than a graph is kept idle"):
        with before.all:
            _session_of_its_own(self)
            self.held = self.session.session_graph.graph
            self.session.session_graph.let_go_when_idle(time.monotonic() + IDLE_GRAPH_SECONDS + 1)

        with after.all:
            self.home.close()

        with it("should count no graph of the session among those the process holds open"):
            expect(self.session.session_graph.node_counter).to(be_none)

        with it("should make the graph again when next asked for"):
            expect(self.session.session_graph.graph).not_to(be(self.held))

        # Card f1085a819f66: a graph let go of cuts each node's ties, so counting frees it at once and a whole walk of the
        # settled heap finds next to nothing; asking for one left a walk waiting to run on a busy server.
        with context("holding as many nodes as are worth settling the heap for"):
            with it("should ask no whole walk of the settled heap once it has let go of the graph"):
                with _Settles() as settles, patch("harness.graph.graph_build.NODES_WORTH_SETTLING", 0):
                    self.session.session_graph.graph
                    self.session.session_graph.let_go_when_idle(time.monotonic() + IDLE_GRAPH_SECONDS + 1)
                expect(settles).to(equal([]))

        # A graph opened by names is saved as any other (the person, 2026-12-16: "you load a json if it exists"), so the
        # next ask opens it from its file and reads only what changed since.
        with context("that was opened by names and changed"):
            with before.all:
                def let_go_changed(session):
                    session.session_graph.current()
                    session.session_graph.graph.reads.changed_unsaved()
                    session.session_graph.let_go_when_idle(time.monotonic() + IDLE_GRAPH_SECONDS + 1)
                    return session.session_graph.saved_file.is_file()

                self.saved = _read_once(let_go_changed)

            with it("should write its graph file as it lets it go"):
                expect(self.saved).to(be(True))

        # Card e7b35642083b: the session gives its graph the session's own practices, which it keeps; each practice's
        # reading went on holding the graph and its nodes after the session let go of it, so no collection freed it.
        with context("with nothing else holding the graph"):
            with before.all:
                self.session.session_graph.current()
                self.let_go = weakref.ref(self.session.session_graph.graph)
                self.session.session_graph.let_go_when_idle(time.monotonic() + IDLE_GRAPH_SECONDS + 1)
                gc.collect()

            with it("should leave its practices holding none of it, so a collection frees it"):
                expect(self.let_go()).to(be_none)

    with context("asked for within the time a graph is kept idle"):
        with before.all:
            _session_of_its_own(self)
            self.held = self.session.session_graph.graph
            self.session.session_graph.let_go_when_idle(time.monotonic())

        with after.all:
            self.home.close()

        with it("should keep the graph it holds"):
            expect(self.session.session_graph.graph).to(be(self.held))

        with it("should count its nodes as the process's, for its repository"):
            nodes = sum(len(practice.reading.in_graph.nodes()) for practice in self.held.practices.opened.values())
            sessions = self.session._sessions
            expect([(each.repository, each.session, each.count_nodes()) for each in sessions.held.graphs_open()]).to(equal([(sessions.repo.main_clone.root, self.session.name, nodes)]))

    # Card ef3fb5c98c36: a session forgets its graph when its root or work folder moves, and its practices then hold none
    # of the graph's nodes (card e7b35642083b), while a call that began on the graph, such as a catch-up after a restart,
    # still read it and found no nodes. Such a call finishes on the graph it began on, or stops with a named error.
    with context("forgotten, as its root or work folder moves"):
        with before.all:
            _session_of_its_own(self)

        with after.all:
            self.home.close()

        with context("while a call reads it"):
            with before.all:
                graph = self.session.session_graph.graph
                practice = graph.practices.held["clean_engineering"]
                forgetting = threading.Thread(target=self.session.session_graph.forget)
                graph.reads.changing.take()
                forgetting.start()
                _waited_until(lambda: graph.reads.changing.waiters or not forgetting.is_alive())
                self.held_while_reading = practice.reading.graph is graph
                graph.reads.changing.release()
                forgetting.join()
                self.held_once_read = practice.reading.graph is graph

            with it("should leave its practices holding it until the call ends, so the call finishes on it"):
                expect(self.held_while_reading).to(be(True))

            with it("should let its practices go of it once the call ends"):
                expect(self.held_once_read).to(be(False))

        with context("reached by a call once it is let go of"):
            with before.all:
                self.let_go_graph = self.session.session_graph.graph
                self.session.session_graph.forget()

            with it("should refuse the call, naming the graph let go of"):
                expect(lambda: self.let_go_graph.reads.current()).to(raise_error(GraphLetGo))

    # Card 9b99bbcde8f2: no call is being answered once an edit's drawing is written, so what the draw had to say went to
    # the chat the checkout was assigned to, or to the server's log alone.
    with context("drawing a chat's edit after its answer, in another chat's call"):
        with before.all:
            home = ExampleHome()
            session = _session_with_code()
            chats_folder = Path(SPEC_FOLDERS.made(prefix="chats-"))
            change = NodeChange("", "sell-books", ".context/story-map.md", "rename", {}, position=4)
            told = [lambda: session.session_graph.places_put_back(PutBackOn("story-map.drawio", ("'Add Book' stood elsewhere.",))),
                    lambda: session.session_graph.kept_by_hand(KeptByHand("story-map.drawio", ("'Add a Book' stays.",))),
                    lambda: session.session_graph.hand_edit(HandEdit(change, "story-map.drawio", "drawio", "")),
                    lambda: session.session_graph.failed(FailedWrite(change, "drawio", "story-map.drawio", "it is read only"))]
            try:
                with patch.dict(os.environ, {"CDD_CHATS_FOLDER": str(chats_folder)}), patch.object(CALLS_BEING_ANSWERED, "once_answered", lambda follow: None):
                    asking = {}
                    for name in ("chat-editing", "chat-rendering"):
                        Chat(chats_folder / name).check_in(folder=str(session.checkout.root))
                        asking[name] = ToolCall(request=ToolRequest(chat=ChatPointer(name)))
                    writes = WritesAfterAnswer(ChangeLog(None))
                    with CALLS_BEING_ANSWERED.answering(asking["chat-editing"]):
                        for each in told:
                            writes.add(each)
                    with CALLS_BEING_ANSWERED.answering(asking["chat-rendering"]):
                        writes.write_waiting()
                    self.sent = {name: [json.loads(message.text)["failure"] for message in Chat(chats_folder / name).messages()] for name in asking}
            finally:
                shutil.rmtree(chats_folder, ignore_errors=True)
                home.close()

        with it("should tell the chat that made the edit which places were put back, what a person's words there hid, that the drawing was changed by hand, and that it was not written"):
            expect(self.sent["chat-editing"]).to(contain_only(contain("stood elsewhere"), contain("'Add a Book' stays"), contain("was changed by hand"), contain("it is read only")))

        with it("should tell the other chat nothing"):
            expect(self.sent["chat-rendering"]).to(equal([]))

    with context("counting the violations it holds on a practice"):
        # A session working in work/ of its project: the session graph names a file from work/, a file's own read from
        # the project's root, as SessionFile reads it.
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="held-"))
            self.work = self.project / "work"
            (self.work / "kanban").mkdir(parents=True)
            self.ticket = self.work / "kanban" / "ticket.py"
            self.ticket.write_text(TICKET_TEXT, encoding="utf-8")
            self.checked = []
            self.read_alone = {}
            session = SimpleNamespace(work_root=self.work, checkout=SimpleNamespace(root=self.project), paths=SimpleNamespace(resolved=lambda path: path), accepted_violations=AcceptedViolations(self.work / ".context" / ACCEPTED_VIOLATIONS_FILE, [self.work, self.project]))
            ruled = SimpleNamespace(ruled_nodes=lambda: [SimpleNamespace(violations=self.checked)])
            graph = SimpleNamespace(practices=SimpleNamespace(opened={"clean_engineering": SimpleNamespace(reading=SimpleNamespace(in_graph=ruled))}))
            self.held_by = SessionGraphHolding(session, SimpleNamespace(working=["clean_engineering"]), graph)
            self.held_by._alone = (["clean_engineering"], SimpleNamespace(files_found=lambda practice: self.read_alone))
            self.accepted = session.accepted_violations

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should count one rule broken on two nodes of one file twice"):
            self.checked.extend([_held("kanban/ticket.py", "Ticket.activate"), _held("kanban/ticket.py", "Ticket.close")])
            expect(len(self.held_by.violations_held("clean_engineering"))).to(equal(2))

        # Card 688da649aba9: a whole path asked of the disk for every violation took most of a board read, 1.7 s of 2 s
        # on this repository's own board, and over 12 s while the unit tier ran beside it.
        with it("should ask the disk for the whole path of a file once, however many violations it holds"):
            self.checked.extend(_held("kanban/ticket.py", f"Ticket.operation_{number}") for number in range(20))
            real_resolve = Path.resolve
            asked = []

            def resolved(path: Path, *arguments) -> Path:
                asked.append(path)
                return real_resolve(path, *arguments)

            with patch.object(Path, "resolve", resolved):
                self.held_by.violations_held("clean_engineering")
            expect(sum(1 for path in asked if path.name == "ticket.py")).to(equal(1))

        with it("should count one rule broken on two lines of one file, on no node, twice"):
            self.checked.extend([_held("kanban/ticket.py", line=2), _held("kanban/ticket.py", line=5)])
            expect(len(self.held_by.violations_held("clean_engineering"))).to(equal(2))

        with it("should count once a violation the session graph and the file's own read both found, each naming the file from its own folder"):
            self.checked.append(_held("kanban/ticket.py", "Ticket.activate"))
            self.read_alone[self.ticket.resolve()] = [_held("work/kanban/ticket.py", "Ticket.activate")]
            expect(len(self.held_by.violations_held("clean_engineering"))).to(equal(1))

        with it("should count none of a file fixed and read again on its own since the session graph checked it"):
            self.checked.append(_held("kanban/ticket.py", "Ticket.activate"))
            self.read_alone[self.ticket.resolve()] = []
            expect(self.held_by.violations_held("clean_engineering")).to(equal([]))

        with it("should count none of a file deleted since it was read"):
            self.checked.append(_held("kanban/ticket.py", "Ticket.activate"))
            self.ticket.unlink()
            expect(self.held_by.violations_held("clean_engineering")).to(equal([]))

        with it("should count no candidate a rule that requires a judge listed"):
            self.checked.append(_held("kanban/ticket.py", "Ticket.activate", candidate=True))
            expect(self.held_by.violations_held("clean_engineering")).to(equal([]))

        with it("should count no violation a person accepted"):
            self.checked.append(_held("kanban/ticket.py", "Ticket.activate"))
            self.accepted.accept(self.checked[0])
            expect(self.held_by.violations_held("clean_engineering")).to(equal([]))

        # Card 0cbe1c81fd73: the file's own read names the node from the project's root, the acceptance from the
        # session's folder, and the two never matched, so every accepted violation of a file opened counted again.
        with it("should count no violation a person accepted under the session graph's naming once its file is read on its own"):
            self.checked.append(_held("kanban/ticket.py", "Ticket.activate"))
            self.accepted.accept(self.checked[0])
            self.read_alone[self.ticket.resolve()] = [_held("work/kanban/ticket.py", "Ticket.activate")]
            expect(self.held_by.violations_held("clean_engineering")).to(equal([]))

        with it("should count no finding on a line a person accepted under the session graph's naming once its file is read on its own"):
            self.checked.append(_held("kanban/ticket.py", line=2))
            self.accepted.accept(self.checked[0])
            self.read_alone[self.ticket.resolve()] = [_held("work/kanban/ticket.py", line=2)]
            expect(self.held_by.violations_held("clean_engineering")).to(equal([]))

        with it("should still count a violation accepted on the same node of another file"):
            (self.work / "kanban" / "board.py").write_text(TICKET_TEXT, encoding="utf-8")
            self.accepted.accept(_held("kanban/board.py", "Ticket.activate"))
            self.read_alone[self.ticket.resolve()] = [_held("work/kanban/ticket.py", "Ticket.activate")]
            expect(len(self.held_by.violations_held("clean_engineering"))).to(equal(1))

        with it("should keep a finding of a rule over the whole working copy beside the file's own read"):
            self.checked.append(_held("kanban/ticket.py", "Ticket.activate", over_all=True))
            self.read_alone[self.ticket.resolve()] = [_held("work/kanban/ticket.py", "Ticket.close")]
            expect(len(self.held_by.violations_held("clean_engineering"))).to(equal(2))


def _held(file: str, node: str = "", line: int | None = None, candidate: bool = False, over_all: bool = False) -> Violation:
    """A violation of one rule with one message, on node of file when one is named (its id names the file, as the
    graph's do), else on line of it; over_all, of a rule that runs over the whole working copy."""
    found_on = FoundOn(f"{file}#{node}", node) if node else FoundOn()
    scope = {"scope": SCOPE_ALL} if over_all else {}
    return Violation(FoundBy("keep-operations-small-focused", "clean_engineering", found_on, requires_judge=candidate, **scope), "too long", Location(file, line))


with description("a document read on its own"):
    with before.each:
        self.project = Path(SPEC_FOLDERS.made(prefix="alone-"))
        self.file = self.project / "ticket.py"
        self.file.write_text(TICKET_TEXT, encoding="utf-8")
        self.document = DocumentGraph([])
        self.document.read(self.project, self.file)

    with after.each:
        self.document.close()
        shutil.rmtree(self.project, ignore_errors=True)

    with it("should keep what the file's own read found"):
        expect(list(self.document.files_found("clean_engineering"))).to(equal([self.file.resolve()]))

    with it("should keep nothing of the file once it is deleted"):
        self.file.unlink()
        expect(self.document.files_found("clean_engineering")).to(equal({}))
