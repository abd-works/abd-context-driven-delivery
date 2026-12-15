"""A graph built for a call the cdd server answers for a chat is built in a worker process, so the server's own
interpreter keeps answering every other chat, and the graph then holds what a build in the server would have made. The
call says where its build runs; a call made in process builds in its own process."""

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anyio
from expects import be_a, be_above, contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.worker_process import KeptWorkerProcess
from harness.graph.graph_build import GraphBuildFailed, WorkerBuild
from harness.graph.graph_worker import TAKING_CHANGES
from harness.graph.rules_not_run import EVERY_RULE_NOT_YET_RUN
from harness.graph.saved_graph import SavedGraph
from harness.graph.spec_support import graph_state
from harness.mcp.server_watch import ServerWatch
from harness.mcp.tool_calls import _StillRunning, _ToolCalls
from harness.metrics.measure_types import SPEED
from harness.metrics.target import Target
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from harness.git.folder_deletion import FolderDeletion
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_CART = "export class Cart {\n  total() { return 1; }\n  place(a, b, c, d, e, f) { return a; }\n}\n"
_WALLET = "export class Wallet {\n  pay(a, b, c, d, e) { return a; }\n}\n"
_CART_REPOSITORY = "import { Cart } from './cart';\nexport class CartRepository {\n  find(id): Cart { return new Cart(); }\n}\n"

# A working copy every practice reads: code, a story test with its examples, and a server spec.
_SAMPLE = Path(__file__).resolve().parent / "_examples" / "input"
_EVERY_PRACTICE = ("stories", "ddd", "ux", "clean_engineering", "bdd")
# One file each practice reads, which a refresh reads again: Clean Engineering's and DDD's classes, the story test's
# steps, the examples its steps observe, and BDD's spec. UX reads no file of a working copy.
_READ_BY_EACH_PRACTICE = (
    "src/account-credentials/account-credentials.ts",
    "src/customer/customer.ts",
    "tests/onboard-a-customer/authenticate-user/authenticate_user.story.shared.ts",
    "tests/onboard-a-customer/authenticate-user/examples/account-credentials.examples.ts",
    "tests/onboard-a-customer/authenticate-user/authenticate_user.story.server.spec.ts",
)

# A call the cdd server answers for a chat, and one a spec or a script makes in process.
_FROM_A_CHAT = ToolCall(request=ToolRequest(answers_a_chat=True))
_IN_PROCESS = ToolCall()


class _CountingReads(Graph):
    """A graph that counts how often its build reads a working copy into it in this process."""

    def __init__(self) -> None:
        super().__init__()
        self.working_copy_reads = 0
        read = self.build._read_working_copy

        def counted(reach=None, read_again=None, checks=True, rules_batch=EVERY_RULE_NOT_YET_RUN) -> None:
            self.working_copy_reads += 1
            read(reach, read_again, checks, rules_batch)

        self.build._read_working_copy = counted


def _nodes(graph: Graph) -> list[tuple]:
    found = graph.practices.named("clean_engineering").reading.in_graph.nodes()
    return sorted((node.node_id, node.type, node.source.file, node.source.start_line, node.source.end_line) for node in found)


def _violations(graph: Graph) -> list[tuple]:
    found = graph.practices.named("clean_engineering").reading.in_graph.nodes()
    return sorted((violation.rule, violation.node_id, violation.line, violation.message) for node in found for violation in node.rules.violations)


def _ddd_nodes(graph: Graph) -> list[tuple]:
    """DDD's building blocks: the type and the class of each."""
    blocks = ("EntityRoot", "Entity", "ValueObject", "Repository", "DomainService", "Factory", "Specification")
    return sorted((node.type, node.name) for node in graph.practices.named("ddd").reading.in_graph.nodes() if node.type in blocks)


def _ddd_edges(graph: Graph) -> list[tuple]:
    return sorted((edge.kind, edge.parent.node_id, edge.child.node_id) for edge in graph.practices.named("ddd").reading.in_graph.edge_index.of())


def _class_names(graph: Graph) -> list[str]:
    return sorted(node.name for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass"))


class _CountedTakes:
    """Counts the worker answers a build took as changes, not as a whole graph read back, while it is open."""

    def __init__(self) -> None:
        self.takes = 0
        self._take = WorkerBuild._take

    def __enter__(self) -> "_CountedTakes":
        take = self._take

        def counted(build: WorkerBuild, changes: object) -> None:
            self.takes += 1
            take(build, changes)

        WorkerBuild._take = counted
        return self

    def __exit__(self, *_exception: object) -> None:
        WorkerBuild._take = self._take


class _SerialisedHere:
    """Counts the graphs this process serialises as saved graphs while it is open."""

    def __init__(self) -> None:
        self.graphs = 0
        self._from_graph = SavedGraph.__dict__["from_graph"]

    def __enter__(self) -> "_SerialisedHere":
        counter = self
        made = self._from_graph.__func__

        def counted(cls, graph, files=None):
            counter.graphs += 1
            return made(cls, graph, files)

        SavedGraph.from_graph = classmethod(counted)
        return self

    def __exit__(self, *_exc) -> None:
        SavedGraph.from_graph = self._from_graph


def _states_after_each_refresh(refreshed: dict[str, Graph], key: str) -> dict[str, dict]:
    return {file: graph_state(graph)[key] for file, graph in refreshed.items()}


def _each_file(state: dict) -> dict[str, dict]:
    return {file: state for file in _READ_BY_EACH_PRACTICE}


with description("a graph built for a chat's call"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.here = _CountingReads()
        self.here.load_files(str(self.root), ["clean_engineering"], ["src"])
        self.apart = _CountingReads()
        self.apart.load_files(str(self.root), ["clean_engineering"], ["src"], call=_FROM_A_CHAT)

    with after.all:
        FolderDeletion(self.root).delete_unheld()

    with it("should read the working copy in a worker process, never in the process answering chats"):
        expect(self.apart.working_copy_reads).to(equal(0))

    with it("should hold the nodes a build in this process holds"):
        expect(_nodes(self.apart)).to(equal(_nodes(self.here)))

    with it("should hold the violations a build in this process finds"):
        expect(_violations(self.apart)).to(equal(_violations(self.here)))

    with context("that is refreshed with a file an action wrote"):
        with before.all:
            (self.root / "src" / "wallet.ts").write_text(_WALLET, encoding="utf-8")
            self.apart.refresh(["src/wallet.ts"], _FROM_A_CHAT)

        with it("should hold the new file's classes beside those it held"):
            expect(_class_names(self.apart)).to(equal(["Cart", "Wallet"]))

        with it("should still read nothing in the process answering chats"):
            expect(self.apart.working_copy_reads).to(equal(0))

        # #129: a refresh built on the graph its kept worker held, and wrote only what it changed, never the whole graph.
        with it("should refresh in the worker that built the graph, kept between builds"):
            expect(self.apart.build._worker.generation).to(equal(1))

        with it("should write no whole graph for the refresh, which the worker holds in memory"):
            expect(self.apart.build._answer._file.is_file()).to(equal(False))

        # A build that failed left the graph with its rules' findings dropped, which a validate then read as clean. The
        # file changes again first: a refresh of the files the last refresh read, still as they were, builds nothing.
        with context("again, after the file changes, by a worker that fails"):
            with before.all:
                self.before_failure = (_nodes(self.apart), _violations(self.apart))
                (self.root / "src" / "wallet.ts").write_text(_WALLET.replace("}\n}", "}\n  refund(a) { return a; }\n}"), encoding="utf-8")
                run = KeptWorkerProcess.run

                def failing(worker, arguments):
                    Path(arguments[3]).write_text("the worker failed", encoding="utf-8")
                    return 1

                KeptWorkerProcess.run = failing
                # Written again, so the refresh has a change to read: a file held as it is now is not read again.
                (self.root / "src" / "wallet.ts").write_text(_WALLET + "export const spent = 0;\n", encoding="utf-8")
                try:
                    self.apart.refresh(["src/wallet.ts"], _FROM_A_CHAT)
                except GraphBuildFailed as failure:
                    self.failure = failure
                finally:
                    KeptWorkerProcess.run = run

            with it("should fail the refresh"):
                expect(str(self.failure)).to(contain("the worker failed"))

            with it("should still hold every node and every violation it held"):
                expect((_nodes(self.apart), _violations(self.apart))).to(equal(self.before_failure))

    with context("for a call made in process"):
        with before.all:
            self.in_process = _CountingReads()
            self.in_process.load_files(str(self.root), ["clean_engineering"], ["src/cart.ts"], call=_IN_PROCESS)

        with it("should read the working copy in this process"):
            expect(self.in_process.working_copy_reads).to(equal(1))

    with context("that is opened again from its saved graph"):
        with before.all:
            self.here.save_json()
            self.reopened = _CountingReads()
            self.reopened.reads.open_saved(self.root)

        with it("should hold the violations it was saved with"):
            expect(_violations(self.reopened)).to(equal(_violations(self.here)))

        with it("should run no build to open it"):
            expect(self.reopened.working_copy_reads).to(equal(0))

    with context("that holds DDD beside the Clean Engineering practice it extends"):
        with before.all:
            self.domain = Path(SPEC_FOLDERS.made())
            (self.domain / "cart").mkdir()
            # The folder is a bounded context, so DDD reads the classes' names as the building blocks they name.
            (self.domain / ".context").mkdir()
            (self.domain / ".context" / "bounded-context.md").write_text("# Sales\n", encoding="utf-8")
            (self.domain / "cart" / "cart.ts").write_text(_CART, encoding="utf-8")
            (self.domain / "cart" / "cart_repository.ts").write_text(_CART_REPOSITORY, encoding="utf-8")
            practices = {"clean_engineering": ".", "ddd": "."}
            self.domain_here = Graph()
            self.domain_here.load_working_copy(str(self.domain), practices)
            self.domain_apart = Graph()
            self.domain_apart.load_working_copy(str(self.domain), practices, force=True, call=_FROM_A_CHAT)
            self.domain_reopened = Graph()
            self.domain_reopened.reads.open_saved(self.domain)

        with after.all:
            FolderDeletion(self.domain).delete_unheld()

        with it("should give DDD the building blocks a build in this process gives it"):
            expect(_ddd_nodes(self.domain_apart)).to(equal(_ddd_nodes(self.domain_here)))

        with context("that is refreshed with one of the files it read"):
            with before.all:
                (self.domain / "cart" / "cart_repository.ts").write_text(_CART_REPOSITORY.replace("}\n}", "}\n  remove(cart) { return cart; }\n}"), encoding="utf-8")
                self.domain_here.refresh(["cart/cart_repository.ts"])
                self.domain_apart.refresh(["cart/cart_repository.ts"], _FROM_A_CHAT)
                self.domain_reopened.refresh(["cart/cart_repository.ts"], _FROM_A_CHAT)

            with it("should still give DDD the building block of every class, in a worker"):
                expect(_ddd_nodes(self.domain_apart)).to(equal([("EntityRoot", "Cart"), ("Repository", "CartRepository")]))

            with it("should keep the repository it read again accessing the root it keeps, in a worker"):
                accesses = [(parent, child) for kind, parent, child in _ddd_edges(self.domain_apart) if kind == "accesses"]
                expect(accesses).to(equal([("ddd:Repository:cart/cart_repository.ts:CartRepository", "ddd:EntityRoot:cart/cart.ts:Cart")]))

            with it("should give DDD the building blocks a refresh in this process gives it"):
                expect(_ddd_nodes(self.domain_apart)).to(equal(_ddd_nodes(self.domain_here)))

            with it("should link DDD's blocks as a refresh in this process links them"):
                expect(_ddd_edges(self.domain_apart)).to(equal(_ddd_edges(self.domain_here)))

            with it("should link DDD's blocks the same way in a graph opened again from its saved graph, in a worker"):
                expect(_ddd_edges(self.domain_reopened)).to(equal(_ddd_edges(self.domain_here)))

    # A worker refresh restores every node it does not read again as a plain node holding its saved facts. A reader
    # that read a parsed object's attribute off one of them failed (Stories' step bodies) or quietly found less (Clean
    # Engineering's class fields), so a validate's result hung on which practices other chats had loaded first.
    with context("that holds every practice of a working copy, opened again from its saved graph"):
        with before.all:
            self.every = Path(SPEC_FOLDERS.made()) / "input"
            copy_tree(_SAMPLE, self.every)
            practices = {key: "." for key in _EVERY_PRACTICE}
            fresh = Graph()
            fresh.load_working_copy(str(self.every), practices, overlays=["lern_domain_driven"], force=True)
            self.fresh = graph_state(fresh)
            self.reopened = Graph()
            self.reopened.reads.open_saved(self.every)
            # Each refresh opens a graph of its own and saves nothing, so their workers run side by side.
            def refreshed_with(file: str) -> Graph:
                held = Graph()
                held.reads.open_saved(self.every)
                held.refresh([file], _FROM_A_CHAT)
                return held

            with ThreadPoolExecutor(len(_READ_BY_EACH_PRACTICE)) as refreshing:
                self.refreshed = dict(zip(_READ_BY_EACH_PRACTICE, refreshing.map(refreshed_with, _READ_BY_EACH_PRACTICE)))

        with after.all:
            FolderDeletion(self.every.parent).delete_unheld()

        with it("should hold every practice as the build that saved it held it"):
            expect(graph_state(self.reopened)).to(equal(self.fresh))

        with context("that is refreshed in a worker with a file one practice reads"):
            with it("should give Stories what a fresh build gives it, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "stories")).to(equal(_each_file(self.fresh["stories"])))

            with it("should give Clean Engineering what a fresh build gives it, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "clean_engineering")).to(equal(_each_file(self.fresh["clean_engineering"])))

            with it("should give DDD what a fresh build gives it, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "ddd")).to(equal(_each_file(self.fresh["ddd"])))

            with it("should give BDD what a fresh build gives it, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "bdd")).to(equal(_each_file(self.fresh["bdd"])))

            with it("should give UX what a fresh build gives it, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "ux")).to(equal(_each_file(self.fresh["ux"])))

        # A validate's refresh used to serialise the refreshed files' nodes in the server, under the graph's lock, which
        # stopped every chat's answers for seconds at a time while validators ran (B10).
        with context("that a validate checks in a worker, after another validate refreshed it"):
            with before.all:
                checked = Path(SPEC_FOLDERS.made())
                file = _READ_BY_EACH_PRACTICE[0]
                here = Graph()
                here.reads.open_saved(self.every)
                here.reads.refreshed([file], checked / "here.json")
                apart = Graph()
                apart.reads.open_saved(self.every)
                apart.refresh([_READ_BY_EACH_PRACTICE[1]], _FROM_A_CHAT)
                with _SerialisedHere() as self.serialised:
                    apart.reads.refreshed([file], checked / "apart.json", apart=True)
                self.checked_here = SavedGraph.from_file(checked / "here.json").document
                self.checked_apart = SavedGraph.from_file(checked / "apart.json").document

            with it("should serialise no node in the process answering chats"):
                expect(self.serialised.graphs).to(equal(0))

            with it("should write the nodes of the files it names as a refresh in this process writes them"):
                expect(self.checked_apart).to(equal(self.checked_here))

        # Issue #197: a story map write changed the graph in place by something no file read again accounts for, so the
        # next refresh sent the kept worker the whole graph, and the worker made a graph of its own from it with every
        # cache cold: on this repository its TDD overlay walked every test file's calls again, most of a minute, while
        # every after-edit check waited its turn; and the server read the whole answer back in its own interpreter.
        with context("that changes in place by something no file accounts for, after its kept worker answered"):
            with before.all:
                from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall

                self.changed = Graph()
                self.changed.reads.open_saved(self.every)
                self.changed.refresh([_READ_BY_EACH_PRACTICE[0]], _FROM_A_CHAT)
                self.drawn = next(iter(self.changed.practices.named("stories").reading.in_graph.nodes()))
                self.drawn.set_fact("drawn_in", ".context/story-map.drawio")
                self.heard_taking: list[str] = []
                with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=self.heard_taking.append)), _CountedTakes() as self.taken_after:
                    self.changed.refresh([_READ_BY_EACH_PRACTICE[1]], _FROM_A_CHAT)

            with it("should have the kept worker take the graph sent whole as the changes since its last answer"):
                expect(self.heard_taking).to(contain(TAKING_CHANGES))

            with it("should take back only what the refresh changed"):
                expect(self.taken_after.takes).to(equal(1))

            with it("should keep the fact changed in place"):
                expect(self.drawn.get_fact("drawn_in")).to(equal(".context/story-map.drawio"))

            with it("should hold every practice as a fresh build gives it, besides the fact changed in place"):
                self.drawn.data.pop("drawn_in")
                try:
                    expect(graph_state(self.changed)).to(equal(self.fresh))
                finally:
                    self.drawn.data["drawn_in"] = ".context/story-map.drawio"

        # Validators refresh one session graph one after another. Each order after the first names the worker's last
        # answer instead of the server writing its graph out, and the server takes back only what each refresh changed.
        with context("that is refreshed in a worker with each practice's file in turn"):
            with before.all:
                self.chained = Graph()
                self.chained.reads.open_saved(self.every)
                with _CountedTakes() as self.counted:
                    answers = [self.chained.refresh([file], _FROM_A_CHAT).message for file in _READ_BY_EACH_PRACTICE]
                # A story test is read again with the story map and every story test beside it, so a refresh of another
                # of them, still as the refresh before read it, reads nothing (*RefreshedFiles*) and runs no worker.
                self.read_again = sum(1 for answer in answers if answer.startswith("Refreshed"))

            # The first sends the worker the whole graph, as a graph opened from its saved graph has no answer of a
            # worker's yet; its worker answers the changes too, taken in place on the plain nodes the saved graph gave
            # (card b9cd2b3b9702), rather than the whole graph read back.
            with it("should take each refresh that reads files again, the first too, as the changes its worker answers"):
                expect(self.counted.takes).to(equal(self.read_again))

            with it("should read again with each practice's file, not only the first"):
                expect(self.read_again).to(be_above(2))

            with it("should hold every practice as a fresh build gives it"):
                expect(graph_state(self.chained)).to(equal(self.fresh))

    with context("whose worker reports its progress"):
        with before.all:
            self.heard: list[str] = []
            from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall

            with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=self.heard.append)):
                _CountingReads().load_files(str(self.root), ["clean_engineering"], ["src"], call=_FROM_A_CHAT)

        with it("should pass on the worker's reports, before its own of what the worker built"):
            expect(self.heard.count("Loading saved clean_engineering nodes")).to(equal(2))

    with context("that holds no practice, as the graph of a session with every practice turned off does"):
        with before.all:
            self.folder = Path(SPEC_FOLDERS.made(prefix="graph-no-practice-"))
            (self.folder / "cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")
            self.none_held = Graph([])

        with it("should build in a worker that holds no practice either, and read no node"):
            self.none_held.load_files(str(self.folder), [], ["cart.py"], call=_FROM_A_CHAT)
            expect(list(self.none_held.practices.opened)).to(equal([]))


with description("a session's graph that a worker process saves"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.session = self.root / ".sessions" / "checkout-flow"
        self.session.mkdir(parents=True)
        self.graph = Graph()
        self.graph.kept_in = self.session
        self.graph.load_files(str(self.root), ["clean_engineering"], ["src"], call=_FROM_A_CHAT)
        self.graph.reads.hold_whole(apart=True)

    with after.all:
        FolderDeletion(self.root).delete_unheld()

    with it("should save the graph in the session's own folder"):
        expect((self.session / "graph.json").is_file()).to(equal(True))

    with it("should write no graph into the project's .context"):
        expect((self.root / ".context" / "graph.json").exists()).to(equal(False))


# The budget a render's call may hold its server thread for: shorter than the worker process takes to start and refresh
# the file, longer than the server's own turns around it, making the order and taking the answer, take on a small graph.
_RENDER_BUDGET_SECONDS = 0.5


# Defect #126: render.render refreshed the file it wrote in the session's graph (ActionFiles.wrote, Graph.refresh), its
# thread only waiting on the worker process's build, and its chat was told it held the interpreter.
with description("a render's call that waits past the budget on the worker process refreshing the file it wrote"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        graph = Graph()
        graph.load_files(str(self.root), ["clean_engineering"], ["src"])
        graph.reads.hold_whole()
        (self.root / "src" / "cart.ts").write_text(_CART + _WALLET, encoding="utf-8")

        def render(call: ToolCall, _reporter) -> object:
            return graph.refresh([str(self.root / "src" / "cart.ts")], call=call)

        self.told = []
        call = ToolCall.sent({"paths": ["src"]}, self.root, ToolRequest(tool="render.render", answers_a_chat=True))
        watch = ServerWatch()
        watch.tell_with(self.told.append)
        watch.hold_to([Target(watch.thread_held(call).node_path, SPEED, _RENDER_BUDGET_SECONDS, "one-chat-call")])
        calls = _ToolCalls(render, watch)
        # A warm worker can refresh a small graph inside the budget, so the worker waits past it first, as a worker
        # refreshing a project's graph does; the thread only waits on it, as it waits on the worker's lines.
        run = KeptWorkerProcess.run

        def slow(worker, arguments):
            with THREAD_WAITS.waiting():
                time.sleep(_RENDER_BUDGET_SECONDS * 4)
            return run(worker, arguments)

        KeptWorkerProcess.run = slow

        async def outlive_then_collect():
            self.first = await calls.run(call, _RENDER_BUDGET_SECONDS, None)
            with anyio.fail_after(120):
                while not all(running.has_ended for running in calls._promised.values()):
                    await anyio.sleep(0.01)
            return await calls.run(call, _RENDER_BUDGET_SECONDS, None)

        try:
            self.refreshed = anyio.run(outlive_then_collect)
        finally:
            KeptWorkerProcess.run = run

    with after.all:
        FolderDeletion(self.root).delete_unheld()

    with it("should outlive the budget, as a render's refresh in a worker does"):
        expect(self.first).to(be_a(_StillRunning))

    with it("should refresh the file it wrote"):
        expect(self.refreshed.message).to(contain("Refreshed 1 files"))

    with it("should tell no one, since its thread only waited on the worker"):
        expect(self.told).to(equal([]))


# Exploratory testing, quill-01: a worker's refresh answers only the edges it changed, and the server added the edge to
# a renamed story after the edges it kept, so the story moved below its sibling and the next story map save wrote it there.
_STORY_MAP = """# (E) Manage Orders
## (E) Place Orders
### (S) Customer --> Place Order
### (S) Customer --> Cancel Order
### (S) Customer --> Follow Order
"""


def _stories_of(graph: Graph, sub_epic: str) -> list[str]:
    """The stories under sub_epic, in the order the graph's child list holds them."""
    practice = graph.practices.named("stories")
    parent = next(node for node in practice.reading.in_graph.nodes("SubEpic") if node.name == sub_epic)
    return [edge.child.name for edge in graph.edges.from_parent("decomposedInto", parent)]


with description("a story map's graph built for a chat's call"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / ".context").mkdir()
        self.map = self.root / ".context" / "story-map.md"
        self.map.write_text(_STORY_MAP, encoding="utf-8")
        self.apart = Graph()
        self.apart.load_working_copy(str(self.root), {"stories": "."}, force=True, call=_FROM_A_CHAT)

    with after.all:
        FolderDeletion(self.root).delete_unheld()

    with context("that is refreshed in a worker after the story between two others is renamed"):
        with before.all:
            self.map.write_text(_STORY_MAP.replace("Cancel Order", "Cancel Order By Hand"), encoding="utf-8")
            self.apart.refresh([".context/story-map.md"], _FROM_A_CHAT)

        with it("should hold the renamed story where the file writes it, between its siblings"):
            expect(_stories_of(self.apart, "Place Orders")).to(equal(["Place Order", "Cancel Order By Hand", "Follow Order"]))
