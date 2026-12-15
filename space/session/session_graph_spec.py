"""Specs for the edges of the session's graph operations the Files app's graph view calls (session.graph_trees,
graph_branch, graph_node_ranges): what they answer for no file, an unknown node, and every listed file. What the graph view
needs from them, scenario by scenario, is proved by the story tests in
story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/ and
explore-graph-in-files-app/."""
import contextlib
import gc
import json
import os
import shutil
import sys
import threading
import time
import weakref
from pathlib import Path
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be, be_below, be_none, contain, contain_only, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue, which a ticket's stage reads
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.agent_tools.worker_process import WorkerStopped
from harness.chat.chat import Chat
from harness.graph.change_log import ChangeLog, NodeChange
from harness.graph.explorer import ExplorerEntry
from harness.graph.graph import Graph, NodeTree
from harness.graph.graph_build import answers_a_chat
from harness.graph.graph_practices import GraphPractices
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.graph_reads import GraphLetGo, GraphReads
from harness.graph.settled_heap import SETTLED_HEAP
from harness.graph.saved_graph import GraphChanges
from harness.graph.write_failures import FailedWrite, HandEdit, KeptByHand, PutBackOn
from harness.graph.writes_after_answer import WritesAfterAnswer
from harness.guidance.cells_placed import CellsPlaced
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session import Sessions
from space.session.session_graph import IDLE_GRAPH_SECONDS
from space.session.files.session_file import VIEWER_SHOWS_LINES, FileTooLongToShowError
from space.session.files.session_files import NamedPathNotFoundError
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS

PRACTICE_CATALOGUE.create_all()

# Seed: two files the session's root holds, each one class with one operation, as the Files app lists them from the
# project: the ticket code the branch changed and the board code it did not.
TICKET_FILE = "work/kanban/ticket.py"
TICKET_TEXT = "class Ticket:\n    def activate(self) -> None:\n        return None\n\n    def close(self) -> None:\n        return None\n"
BOARD_FILE = "work/kanban/board.py"
BOARD_TEXT = "class Board:\n    def reread(self) -> None:\n        return None\n"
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
    for key, practice in session.own_practices.items():
        if key != "clean_engineering":
            practice.enable(False)
    session.guidance.select(["implementation"], None, None)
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


def _session_of_its_own(example) -> None:
    """Give a context's examples a cdd home and a session of their own (example.home, example.session), made once for
    them in its before.all and closed in its after.all: made before each example, they took 40-50 ms of every example
    in this file, most of which never read them, and one went over the unit tier's budget (card 7fd634e383a4)."""
    example.home = ExampleHome()
    example.session = _session_with_code()


def _opened_down_to(session, entries: list, paths: list[str]) -> list:
    """entries with every entry below them read, each branch opened through the session as a person opens it."""
    opened = []
    for entry in entries:
        branch = session.graph_branch(entry.node.node_id, paths) if entry.children_left_out or not entry.children else entry
        children = [child for child in (branch.children if branch else []) if isinstance(child, ExplorerEntry)]
        opened.append((entry.node.name, _opened_down_to(session, children, paths)))
    return opened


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
            session.graph_trees([TICKET_FILE, BOARD_FILE])
        else:
            session.file(BOARD_FILE, folds=True).folds
        started = time.perf_counter()
        folds = session.file(BOARD_FILE, folds=True).folds
        return len(folds), time.perf_counter() - started

    return _read_once(read)


def _workers_warmed(sessions: list, chats: dict) -> tuple[list[str], int]:
    """Warm the graph of each of sessions as a start does (``SessionGraph.warm``), the kept worker's warm only counted,
    with chats checked in now: each chat's id keyed to the folder it works in and the session it has open, None for
    none. Answers the folder of each session whose graph's worker was warmed, and the most warmed at once."""
    chats_folder = Path(SPEC_FOLDERS.made(prefix="chats-"))
    by_reads = {id(session.session_graph.graph.reads): str(session.checkout.root) for session in sessions}
    warmed: list[str] = []
    at_once = [0, 0]
    guard = threading.Lock()

    def warm_worker(reads):
        with guard:
            at_once[0] += 1
            at_once[1] = max(at_once)
        time.sleep(0.02)
        with guard:
            at_once[0] -= 1
            warmed.append(by_reads[id(reads)])

    try:
        with patch.dict(os.environ, {"CDD_CHATS_FOLDER": str(chats_folder)}):
            for chat, (folder, opened) in chats.items():
                Chat(chats_folder / chat).check_in(folder=str(folder))
                if opened is not None:
                    opened.sessions.opened.open(opened, chat)
            with patch.object(Graph, "load_json", return_value=None), patch.object(GraphReads, "warm_worker", autospec=True, side_effect=warm_worker):
                for session in sessions:
                    session.session_graph.warm()
                for session in sessions:
                    session.session_graph._warming.join(5)
    finally:
        shutil.rmtree(chats_folder, ignore_errors=True)
    return sorted(warmed), at_once[1]


def _warmed_open_in_a_live_chat(session, warm_worker, rebuild=None, place_each_tree=None) -> None:
    """Warm session's graph as a start does, with the whole graph read, while a live chat working in its checkout has it
    open, so its kept worker is warmed: warm_worker stands for the worker's warm (``GraphReads.warm_worker``), given the
    graph's reads, and rebuild for a tree's placement (``NodeTree.rebuild``), given the tree, when given; place_each_tree
    stands for the warm's placing of every tree (``GraphPractices.place_each_tree``), given the graph's practices."""
    chats_folder = Path(SPEC_FOLDERS.made(prefix="chats-"))
    patches = [patch.object(GraphReads, "warm_worker", autospec=True, side_effect=warm_worker)]
    if rebuild is not None:
        patches.append(patch.object(NodeTree, "rebuild", rebuild))
    if place_each_tree is not None:
        patches.append(patch.object(GraphPractices, "place_each_tree", place_each_tree))
    try:
        with patch.dict(os.environ, {"CDD_CHATS_FOLDER": str(chats_folder)}):
            Chat(chats_folder / "chat-open").check_in(folder=str(session.checkout.root))
            session.sessions.opened.open(session, "chat-open")
            with contextlib.ExitStack() as patched:
                for each in patches:
                    patched.enter_context(each)
                session.session_graph.warm()
                session.session_graph._warming.join(10)
    finally:
        shutil.rmtree(chats_folder, ignore_errors=True)


def _placed_beside_the_worker_warm(session) -> list[bool]:
    """Whether each tree the warm placed was placed once the worker's warm had begun."""
    worker_warming = threading.Event()
    placed_while: list[bool] = []
    rebuild = NodeTree.rebuild

    def rebuilt(tree) -> None:
        placed_while.append(worker_warming.wait(SIDE_BY_SIDE_WAIT_SECONDS))
        rebuild(tree)

    _warmed_open_in_a_live_chat(session, lambda _reads: worker_warming.set(), rebuilt)
    return placed_while


def _caught_up_after_the_worker_warm(session) -> list[str]:
    """What happened, in order, as a start warmed session's graph: the kept worker's warm and the catch-up of the files
    changed since the graph was saved (``GraphReads.catch_up``)."""
    happened: list[str] = []
    with patch.object(GraphReads, "catch_up", autospec=True, side_effect=lambda _reads: happened.append("caught up")):
        _warmed_open_in_a_live_chat(session, lambda _reads: happened.append("worker warmed"))
    return happened


def _logged_once_the_worker_warm_raised(failure: BaseException) -> tuple[str, list[str]]:
    """The session log of a session whose graph a start warmed, while a live chat had it open, once the warm of its
    kept worker raised failure; and what the warm's own thread raised, which no call waits to hear, each as its text,
    taken from the hook a thread's unhandled failure goes to (``threading.excepthook``) so none is printed."""
    raised: list[str] = []

    def read(session) -> str:
        def warm_worker(_reads) -> None:
            raise failure

        with patch.object(threading, "excepthook", lambda unhandled: raised.append(str(unhandled.exc_value))):
            _warmed_open_in_a_live_chat(session, warm_worker)
        return session.log.path.read_text(encoding="utf-8")

    return _read_once(read), raised


def _tree_read_while_the_answer_is_taken(session) -> tuple[bool, int]:
    """Whether a call reading a node's place in the explorer trees, while the graph takes the answer of the worker the
    warm warms, waited, counted as waiting; and how many trees were placed while the answer was taken."""
    taking, taken = threading.Event(), threading.Event()
    placed: list[str] = []
    waited: list[bool] = []
    rebuild, rebuild_trees, place_each_tree = NodeTree.rebuild, GraphPractices.rebuild_trees, GraphPractices.place_each_tree

    def rebuilt(tree) -> None:
        placed.append("while taken" if taking.is_set() and not taken.is_set() else "")
        rebuild(tree)

    def placed_once_taking(practices) -> None:
        taking.wait(SIDE_BY_SIDE_WAIT_SECONDS)
        place_each_tree(practices)

    def answer_taken(practices, changed=None) -> None:
        taking.set()
        reader = threading.Thread(target=lambda: session.graph.return_nodes({"name": "Ticket"}), daemon=True)
        reader.start()
        until = time.monotonic() + SIDE_BY_SIDE_WAIT_SECONDS
        while not THREAD_WAITS.is_waiting(reader.ident) and reader.is_alive() and time.monotonic() < until:
            time.sleep(0.001)
        waited.append(THREAD_WAITS.is_waiting(reader.ident))
        rebuild_trees(practices, changed)
        taken.set()

    def warm_worker(_reads) -> None:
        with patch.object(GraphPractices, "rebuild_trees", answer_taken):
            session.graph.practices.take(GraphChanges({}))

    _warmed_open_in_a_live_chat(session, warm_worker, rebuilt, placed_once_taking)
    return waited == [True], placed.count("while taken")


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
        session.graph_trees([TICKET_FILE, BOARD_FILE])
        builds = _counting_builds(session)
        answered = change(session)
        return builds, answered

    return _read_once(read)


def _ranges_once_gone(node_id_of, gone: str):
    """The lines graph_node_ranges answers for the node node_id_of finds, once the file or folder gone, from the
    session's root, is removed after the graph read it."""

    def read(session):
        trees = session.graph_trees([TICKET_FILE, BOARD_FILE]).trees
        _opened_down_to(session, trees, [TICKET_FILE, BOARD_FILE])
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
        _session_with_code().graph_trees([TICKET_FILE, BOARD_FILE])
        # The first graph made current in a process loads what every later one uses.
        _session_with_code().session_graph.current()
        warmed_home.close()

    with after.all:
        self.made.remove()

    with context("asked for the trees of both code files"):
        with before.all:
            self.names = _read_once(lambda session: _flattened(_opened_down_to(session, session.graph_trees([TICKET_FILE, BOARD_FILE]).trees, [TICKET_FILE, BOARD_FILE])))

        with it("should answer the Clean Engineering tree holding both classes"):
            expect(self.names).to(contain("Ticket", "Board"))

    with context("asked for the trees of both code files while only Discovery is chosen"):
        with before.all:
            def trees(session):
                session.guidance.select(["discovery"], None, None)
                return _flattened(_opened_down_to(session, session.graph_trees([TICKET_FILE, BOARD_FILE]).trees, [TICKET_FILE, BOARD_FILE]))

            self.names = _read_once(trees)

        with it("should hold no class, since Discovery writes modules"):
            expect([name for name in self.names if name in ("Ticket", "Board")]).to(equal([]))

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

    # CDR 0007, kept by the whole check since a session's graph opens by names.
    with context("checked whole for the first time, in a repository whose main session was"):
        with before.all:
            _session_of_its_own(self)
            sessions = Sessions(self.session.checkout.root)
            sessions.switch("main")
            sessions.current().graph.reads.checked_whole().reads.save_whole()
            sessions.switch("desk", self.session.checkout.root, create=True)
            with patch.object(GraphReads, "_read_whole", side_effect=AssertionError("the whole working copy was read")):
                self.found = {node.name for node in Sessions(self.session.checkout.root).current().graph.reads.checked_whole().member_nodes()}

        with after.all:
            self.home.close()

        with it("should start from what the main session's check saved, reading nothing whole"):
            expect(self.found).to(contain("Ticket", "Board"))

    # Read once, in a session and a cdd home of the context's own, for the same reason as the folder's lines below. A
    # session's graph opens by names (card baf9af6cecfc): it reads the files that name epics, stories, modules, contexts
    # and screens, and nothing whole, so no graph saved is no reason to read the whole working copy.
    with context("made current with no graph saved"):
        with before.all:
            self.current_home = ExampleHome()
            session = _session_with_code()
            self.rebuilt = session.session_graph.current()
            self.logged = session.log.path.read_text(encoding="utf-8")
            self.again = session.session_graph.current()
            self.logged_again = session.log.path.read_text(encoding="utf-8")

        with after.all:
            self.current_home.close()

        with it("should answer that it rebuilt nothing, since it opened by names"):
            expect(self.rebuilt).to(be_none)

        with it("should write no line of a whole graph read in the session log"):
            expect(self.logged).not_to(contain("graph rebuilt the whole graph"))

        with context("made current again with nothing changed"):
            with it("should answer that it rebuilt nothing"):
                expect(self.again).to(be_none)

            with it("should write no graph line"):
                expect(self.logged_again.count("graph rebuilt the whole graph")).to(equal(0))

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
            expect(self.logged.count("graph rebuilt the whole graph")).to(equal(0))

    # #216: the first graph.return_nodes after a restore placed every practice's explorer tree on the call's own thread,
    # about 8 s of Python on this repository that every other call waited behind. The warm read places them.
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
                    session.graph.return_nodes({"name": "Ticket"})
                return placed_on[:read_on], placed_on[read_on:]

            self.by_the_warm_read, self.by_the_call = _read_once(warmed_then_read)

        with it("should have the warm read place the trees"):
            expect(self.by_the_warm_read).to(contain("warm-graph-checkout-flow"))

        with it("should leave no tree for the call to place"):
            expect(self.by_the_call).to(equal([]))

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
    with context("warmed as a start warms it"):
        with before.all:
            self.warm_home = ExampleHome()
            self.alone = _session_with_code()
            self.open_in_chat = _session_with_code()
            self.beside = _session_with_code()
            self.elsewhere = _session_with_code()
            self.other_checkout = Path(SPEC_FOLDERS.made(prefix="other-checkout-"))
            main_of_beside = self.beside.sessions.named("main")
            self.warmed, _ = _workers_warmed([self.alone], {})
            self.warmed_open, _ = _workers_warmed([self.open_in_chat], {"chat-open": (self.open_in_chat.checkout.root, self.open_in_chat)})
            self.warmed_beside, _ = _workers_warmed([self.beside], {"chat-beside": (self.beside.checkout.root, main_of_beside)})
            self.warmed_elsewhere, _ = _workers_warmed([self.elsewhere], {"chat-elsewhere": (self.other_checkout, self.elsewhere)})
            first, second = _session_with_code(), _session_with_code()
            self.warmed_both, self.most_at_once = _workers_warmed([first, second], {"chat-first": (first.checkout.root, first), "chat-second": (second.checkout.root, second)})
            self.both = sorted([str(first.checkout.root), str(second.checkout.root)])

        with after.all:
            shutil.rmtree(self.other_checkout, ignore_errors=True)
            self.warm_home.close()

        with context("while no live chat has it open"):
            with it("should not warm its graph's kept worker"):
                expect(self.warmed).to(equal([]))

        with context("while a live chat working in its checkout has it open"):
            with it("should warm its graph's kept worker"):
                expect(self.warmed_open).to(equal([str(self.open_in_chat.checkout.root)]))

        with context("while a live chat working in its checkout has another session open"):
            with it("should not warm its graph's kept worker"):
                expect(self.warmed_beside).to(equal([]))

        with context("while a live chat working in another checkout has it open"):
            with it("should not warm its graph's kept worker"):
                expect(self.warmed_elsewhere).to(equal([]))

        with context("beside another session, each open in a live chat"):
            with it("should warm both sessions' kept workers"):
                expect(self.warmed_both).to(equal(self.both))

            with it("should warm one session's worker at a time"):
                expect(self.most_at_once).to(equal(1))

    # Card b14fc4051d25: the warm placed every explorer tree, 6.2-6.4 s on this repository, and only then warmed the
    # kept worker, which mostly waits on the worker process, so the warm after a start took 34 s where it took 27-29 s.
    with context("warmed as a start warms it, while a live chat working in its checkout has it open"):
        # Card 01e03b756548: a graph held as saved was made current only for the practice each view named, and saved
        # only as the server's process ended, which a swap cut short, so each restart read again the same files and more.
        with context("with files changed since its graph was saved"):
            with before.all:
                self.happened = _read_once(_caught_up_after_the_worker_warm)

            with it("should catch them up once its kept worker is warmed"):
                expect(self.happened).to(equal(["worker warmed", "caught up"]))

        # Card 5c2ff9398558: a server stop that ended the kept worker's warm was written to the session error log as a
        # failure on every restart, which trains everyone to ignore that log.
        with context("whose kept worker's warm a server stop cuts off"):
            with before.all:
                self.logged, self.raised = _logged_once_the_worker_warm_raised(WorkerStopped("harness.graph.graph_worker"))

            with it("should write no error line for the warm"):
                expect(self.logged).not_to(contain("error session graph worker warm"))

            with it("should write a graph line saying the stop cut the warm off"):
                expect(self.logged).to(contain("graph kept worker's warm cut off: the cdd server is stopping"))

            with it("should raise nothing on the warm's own thread"):
                expect(self.raised).to(equal([]))

        with context("whose kept worker's warm fails"):
            with before.all:
                self.logged, self.raised = _logged_once_the_worker_warm_raised(RuntimeError("the worker process died"))

            with it("should write an error line for the warm"):
                expect(self.logged).to(contain("error session graph worker warm"))

            with it("should raise the failure on the warm's own thread, after writing it"):
                expect(self.raised).to(equal(["the worker process died"]))

        with context("with its explorer trees still to place"):
            with before.all:
                self.placed_while = _read_once(_placed_beside_the_worker_warm)

            with it("should place them while its kept worker warms"):
                expect(self.placed_while).to(contain(True))

        with context("read by a call that reads a node's place while the graph takes the warmed worker's answer"):
            with before.all:
                self.waited, self.placed_while_taken = _read_once(_tree_read_while_the_answer_is_taken)

            with it("should have the call wait for the answer, counted as waiting"):
                expect(self.waited).to(equal(True))

            with it("should place no tree while the answer is taken"):
                expect(self.placed_while_taken).to(equal(0))

    with context("asked for the trees again once the graph is current"):
        with context("with another practice switched on"):
            with before.all:
                switched_on = lambda session: session.own_practices["stories"].enable(True) and session.graph_trees([TICKET_FILE, BOARD_FILE])
                self.builds, _ = _builds_after(switched_on)

            with it("should build nothing"):
                expect(self.builds).to(equal([]))

        with context("with only the ticket code listed"):
            with before.all:
                ticket_only = lambda session: _flattened(_opened_down_to(session, session.graph_trees([TICKET_FILE]).trees, [TICKET_FILE]))
                self.builds, self.names = _builds_after(ticket_only)

            with it("should build nothing"):
                expect(self.builds).to(equal([]))

            with it("should hold only the ticket code's class"):
                expect((self.names.count("Ticket"), self.names.count("Board"))).to(equal((1, 0)))

        with context("with a node filter"):
            with before.all:
                self.builds, _ = _builds_after(lambda session: session.graph_trees([TICKET_FILE, BOARD_FILE], {"violations": True}))

            with it("should build nothing"):
                expect(self.builds).to(equal([]))

    with context("asked for the trees of no file"):
        with before.all:
            _session_of_its_own(self)

        with after.all:
            self.home.close()

        with it("should answer no tree"):
            expect(self.session.graph_trees([]).trees).to(equal([]))

    with context("asked for the trees of both code files with every practice turned off"):
        with before.all:
            _session_of_its_own(self)
            self.session.own_practices["clean_engineering"].enable(False)

        with after.all:
            self.home.close()

        with it("should answer no tree, since no practice reads the files"):
            expect(self.session.graph_trees([TICKET_FILE, BOARD_FILE]).trees).to(equal([]))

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
            folder_session.graph_trees([TICKET_FILE, BOARD_FILE])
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
            moved_session.graph_trees([TICKET_FILE, BOARD_FILE])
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

        # A graph opened by names holds what its files write and no more (card baf9af6cecfc): the files are what the next
        # ask reads, so letting it go writes no graph file.
        with context("that was opened by names and changed"):
            with before.all:
                def let_go_changed(session):
                    session.session_graph.current()
                    session.session_graph.graph.reads.changed_unsaved()
                    session.session_graph.let_go_when_idle(time.monotonic() + IDLE_GRAPH_SECONDS + 1)
                    return session.session_graph.saved_file.is_file()

                self.saved = _read_once(let_go_changed)

            with it("should write no graph file as it lets it go"):
                expect(self.saved).to(be(False))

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

        with context("while a catch-up reads the files changed since it was saved"):
            with before.all:
                graph = self.session.session_graph.graph
                practice = graph.practices.held["clean_engineering"]
                self.read_on = []

                def read_put_off(reads, paths, checks):
                    reads.changing.take()
                    self.read_on.append((list(paths), practice.reading.graph is graph))
                    reads.changing.release()

                with patch.object(GraphReads, "read_put_off", read_put_off):
                    forgetting = threading.Thread(target=self.session.session_graph.forget)
                    graph.reads.changing.take()
                    graph.reads.put_off.add([TICKET_FILE, BOARD_FILE], checks=False)
                    _waited_until(lambda: graph.reads.changing.waiters)
                    forgetting.start()
                    _waited_until(lambda: graph.reads.put_off.waiting == [TICKET_FILE] or not forgetting.is_alive())
                    graph.reads.changing.release()
                    forgetting.join()
                    graph.reads.put_off.wait_until_read()

            with it("should finish the file it was reading on the graph, and read no other"):
                expect(self.read_on).to(equal([([TICKET_FILE], True)]))

        with context("reached by a call once it is let go of"):
            with before.all:
                self.let_go_graph = self.session.session_graph.graph
                self.session.session_graph.forget()

            with it("should refuse the call, naming the graph let go of"):
                expect(lambda: self.let_go_graph.reads.current(False)).to(raise_error(GraphLetGo))

    # Card 7e9689727958: what the graph's reads in the background tell the chat once the disk refuses them for lack of
    # space, as card 239bd14224e3 sent it, had no example of its own.
    with context("whose reads in the background the disk refused for lack of space"):
        with before.all:
            home = ExampleHome()
            session = _session_with_code()
            chats_folder = Path(SPEC_FOLDERS.made(prefix="chats-"))
            try:
                with patch.dict(os.environ, {"CDD_CHATS_FOLDER": str(chats_folder)}):
                    Chat(chats_folder / "chat-asking").check_in(folder=str(session.checkout.root))
                    with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(chat=ChatPointer("chat-asking")))):
                        session.session_graph.no_space("The graph's reads in the background could not write graph.json: No space left on device.")
                    self.sent = Chat(chats_folder / "chat-asking").messages()
            finally:
                shutil.rmtree(chats_folder, ignore_errors=True)
                home.close()

        with it("should send the chat whose call it answered a failure"):
            expect([message.kind for message in self.sent]).to(equal(["failure"]))

        with it("should say what the reads could not write"):
            expect(json.loads(self.sent[0].text)["failure"]).to(contain("could not write graph.json"))

        with it("should tell the person to free space, with nothing to call again"):
            expect(json.loads(self.sent[0].text)["context"]).to(equal("Free space on the drive; nothing needs calling again."))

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
