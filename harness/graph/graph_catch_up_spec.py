"""A graph held as it was saved, as a restarted cdd server holds a session's, caught up in the background: every file
changed since the save is read after the call answers, a batch at a time, giving way to the calls waiting for the graph,
and the graph is saved again once they are read (card 01e03b756548). The main session's saved graph was hours and 241
files behind, since a swapped-out server never saved it, and every restart and every check after it read them again."""

import errno
import json
import shutil
import threading
import time
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.agent_tools.worker_process import WorkerStopped
from harness.graph.graph import Graph
from harness.graph.graph_build import NO_SPACE_EXIT, BuildOrderNotWritten
from harness.graph.graph_manifest import GraphManifest
from harness.graph.rules_not_run import RulesNotRun
from harness.graph.write_failures import WriteFailuresLogged
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Enough files kept as saved that the two changed are under a quarter of them, which a current reads whole instead.
_KEPT = [f"shop/{name}.py" for name in ("cart", "till", "shelf", "stock", "price", "offer", "order", "refund")]
_CHANGED = "shop/basket.py"
_ADDED = "shop/receipt.py"
# A file kept as saved that changes while the graph's worker reads it.
_TILL = "shop/till.py"
# A call the cdd server answers for a chat, whose builds run in a worker.
_FROM_A_CHAT = ToolCall(request=ToolRequest(answers_a_chat=True))
# How long a thread waits for another to get where an example needs it.
_SETTLE_SECONDS = 0.05


def _class_file(folder: Path, path: str, total: int = 1) -> None:
    name = Path(path).stem.capitalize()
    (folder / path).parent.mkdir(parents=True, exist_ok=True)
    (folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return {total}\n", encoding="utf-8")


def _static_file(folder: Path, path: str) -> None:
    """A class whose operation is static, which prefer-instance-operations finds."""
    name = Path(path).stem.capitalize()
    (folder / path).write_text(f"class {name}:\n    @staticmethod\n    def total() -> int:\n        return 4\n", encoding="utf-8")


def _not_run(graph: Graph) -> RulesNotRun:
    return RulesNotRun(graph.practices.held["clean_engineering"].reading.in_graph.root)


def _graph() -> Graph:
    return Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])


def _saved_shop() -> Path:
    """A shop read whole and saved with its manifest, as a cdd server leaves a session's graph."""
    folder = Path(SPEC_FOLDERS.made(prefix="catch-up-"))
    for path in [*_KEPT, _CHANGED]:
        _class_file(folder, path)
    graph = _graph()
    graph.reads.open_saved(folder)
    graph.current()
    graph.save_json()
    return folder


class _PutOff:
    """A graph's put-off reads that note what each call put off, and read nothing."""

    def __init__(self) -> None:
        self.added: list[tuple[list[str], bool, bool]] = []

    def add(self, paths: list[str], checks: bool = True, saves: bool = False) -> None:
        self.added.append((list(paths), checks, saves))


def _restarted(folder: Path) -> tuple[Graph, _PutOff]:
    """The graph a restarted server holds for folder, from its saved file, whose put-off reads only note."""
    graph = _graph()
    graph.reads.open_saved(folder)
    put_off = graph.reads.put_off = _PutOff()
    return graph, put_off


def _named(folder: Path, added: list[tuple[list[str], bool, bool]]) -> list[str]:
    return sorted(Path(path).resolve().relative_to(folder.resolve()).as_posix() for paths, _checks, _saves in added for path in paths)


with description("a graph held as it was saved, caught up after a restart"):

    with before.all:
        self.folder = _saved_shop()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with no file changed since it was saved"):

        with it("should put off reading nothing"):
            graph, put_off = _restarted(self.folder)
            answering = CALLS_BEING_ANSWERED.answering(_FROM_A_CHAT)
            with answering:
                graph.reads.catch_up()
            expect(put_off.added).to(equal([]))

    # Card b0242b16771f: a saved graph may have rules not yet run that a catch-up before it left.
    with context("with no file changed since it was saved, and rules not yet run"):

        with it("should put off reading nothing, and ask for the graph saved and the rules run"):
            graph, put_off = _restarted(self.folder)
            _not_run(graph).add({"eliminate-duplication"}, set())
            answering = CALLS_BEING_ANSWERED.answering(_FROM_A_CHAT)
            with answering:
                graph.reads.catch_up()
            expect(put_off.added).to(equal([([], False, True)]))

    with context("with a file changed and another added since it was saved"):

        with before.all:
            _class_file(self.folder, _CHANGED, total=2)
            _class_file(self.folder, _ADDED)

        with context("for a chat's call"):

            with before.all:
                self.graph, self.put_off = _restarted(self.folder)
                answering = CALLS_BEING_ANSWERED.answering(_FROM_A_CHAT)
                with answering:
                    self.graph.reads.catch_up()

            with it("should put off reading each file changed or added since"):
                expect(_named(self.folder, self.put_off.added)).to(equal([_CHANGED, _ADDED]))

            with it("should run no rules on them"):
                expect([checks for _paths, checks, _saves in self.put_off.added]).to(equal([False]))

            with it("should have the graph saved once they are read"):
                expect([saves for _paths, _checks, saves in self.put_off.added]).to(equal([True]))

        with context("for no chat, as a spec's or a command's call"):

            with it("should put off reading nothing, the next current reading them"):
                graph, put_off = _restarted(self.folder)
                graph.reads.catch_up()
                expect(put_off.added).to(equal([]))


def _given_way_while(graph: Graph, waiting) -> list[str]:
    """What happened, in order, when a read run in the background gave way, holding the graph's reads, while waiting
    waited on a thread of its own for the reads: waiting takes them and notes it, then the background read notes it
    has them back."""
    happened: list[str] = []
    reads = graph.reads

    def background() -> None:
        changing = reads.changing
        with reads.in_background(), changing:
            started.set()
            while not reads.changing.waiters:
                time.sleep(_SETTLE_SECONDS / 10)
            reads.give_way()
            happened.append("background read has the reads")

    started = threading.Event()
    runs = threading.Thread(target=background)
    runs.start()
    started.wait(1)
    waits = threading.Thread(target=waiting, args=(happened,))
    waits.start()
    runs.join(1)
    waits.join(1)
    return happened


def _call_takes_the_reads(graph: Graph):
    def call(happened: list[str]) -> None:
        changing = graph.reads.changing
        with changing:
            happened.append("call has the reads")
    return call


def _background_takes_the_reads(graph: Graph):
    def other(happened: list[str]) -> None:
        reads = graph.reads
        changing = reads.changing
        with reads.in_background(), changing:
            happened.append("other background read has the reads")
    return other


def _refreshed_until_stopped(graph: Graph, file: Path) -> tuple[str, str]:
    """Refresh file in a worker that the server's stop ends, the graph saved while the worker reads; answer the content
    hash the save kept for file, and the name of the failure the refresh passed on."""
    saved: list[str] = []

    def stopped_while_saved(_task, _state=None) -> None:
        graph.reads.save_whole()
        manifest = GraphManifest.from_record(json.loads(graph.saved_file.path.read_text(encoding="utf-8"))["manifest"])
        saved.append(manifest.file_key.state_of(_TILL).content_hash)
        raise WorkerStopped("harness.graph.graph_worker")

    with patch.object(graph.build, "run", stopped_while_saved):
        try:
            graph.reads.refresh([str(file)], apart=True, checks=False)
        except WorkerStopped as stopped:
            return saved[0], type(stopped).__name__
    return saved[0], "nothing"


with description("a read of a graph run in the background, such as a catch-up after a restart"):

    with before.each:
        self.graph = _graph()

    with context("that a call waits for the graph's reads"):

        with it("should let the reads go until the call has taken them"):
            expect(_given_way_while(self.graph, _call_takes_the_reads(self.graph))).to(equal(["call has the reads", "background read has the reads"]))

    with context("while only another read run in the background waits for the reads"):

        with it("should keep the reads, since two of them giving way to each other would take turns for ever"):
            expect(_given_way_while(self.graph, _background_takes_the_reads(self.graph))).to(equal(["background read has the reads", "other background read has the reads"]))

    with context("on a thread not run in the background"):

        with it("should never have to give way"):
            changing = self.graph.reads.changing
            holder = threading.Thread(target=lambda: changing.__enter__() and time.sleep(_SETTLE_SECONDS) or changing.__exit__(None, None, None))
            with changing:
                holder.start()
                time.sleep(_SETTLE_SECONDS / 5)
                must = self.graph.reads.must_give_way
            holder.join()
            expect(must).to(equal(False))


with description("a graph caught up after a restart, saved once the catch-up is read"):

    with before.all:
        self.folder = _saved_shop()
        _class_file(self.folder, _CHANGED, total=3)
        self.graph = _graph()
        self.graph.reads.open_saved(self.folder)
        self.graph.reads.refresh([str(self.folder / _CHANGED)], apart=False, checks=False)
        self.saved = self.folder / ".context" / "graph.json"
        self.before = self.saved.stat().st_mtime_ns

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("saved while a refresh's worker reads a file changed since"):

        with before.all:
            self.read_before = self.graph.manifest.file_key.state_of(_TILL).content_hash
            _class_file(self.folder, _TILL, total=5)
            self.saved_while_reading, self.stopped = _refreshed_until_stopped(self.graph, self.folder / _TILL)

        with it("should save the file as the manifest kept it before, since the graph does not hold it yet"):
            expect(self.saved_while_reading).to(equal(self.read_before))

        with context("whose worker the server's stop ended"):

            with it("should pass on that the stop ended it"):
                expect(self.stopped).to(equal("WorkerStopped"))

            with it("should leave the graph not stale, since it took nothing from the worker"):
                expect(self.graph.reads.stale_because).to(equal(None))

            with it("should keep the file in its manifest as before, so the next check reads it again"):
                expect(self.graph.manifest.file_key.state_of(_TILL).content_hash).to(equal(self.read_before))

    # Card 239bd14224e3: a worker's order write failed with 'OSError: [Errno 28] No space left on device'.
    with context("whose refresh could not write its worker's order for lack of space"):

        with before.all:
            self.read_before = self.graph.manifest.file_key.state_of(_TILL).content_hash
            self.refused = _refreshed_with_no_space(self.graph, self.folder / _TILL)

        with it("should pass on that the order was not written"):
            expect(self.refused).to(equal("BuildOrderNotWritten"))

        with it("should leave the graph not stale, since its worker ran nothing"):
            expect(self.graph.reads.stale_because).to(equal(None))

        with it("should keep the file in its manifest as before, so the next refresh reads it again"):
            expect(self.graph.manifest.file_key.state_of(_TILL).content_hash).to(equal(self.read_before))

    # Card 7e9689727958: a worker that ran out of space writing its answer raised GraphBuildFailed and marked the graph
    # stale.
    with context("whose refresh's worker could not write its answer for lack of space"):

        with before.all:
            self.read_before = self.graph.manifest.file_key.state_of(_TILL).content_hash
            self.refused = _refreshed_by_a_worker_out_of_space(self.graph, self.folder / _TILL)

        with it("should pass on that the worker's answer was not written"):
            expect(self.refused).to(equal("WorkerAnswerNotWritten"))

        with it("should leave the graph not stale, since it took nothing from the worker"):
            expect(self.graph.reads.stale_because).to(equal(None))

        with it("should keep the file in its manifest as before, so the next refresh reads it again"):
            expect(self.graph.manifest.file_key.state_of(_TILL).content_hash).to(equal(self.read_before))

    with context("whose reads in the background the disk refused for lack of space"):

        with it("should tell the graph's chat the file it could not write and when it tries again"):
            told = _Told()
            self.graph.failures_told = told
            self.graph.reads.tell_no_space(OSError(errno.ENOSPC, "No space left on device", "graph.json"), 60.0)
            expect(told.said).to(equal(["The graph's reads in the background could not write graph.json: No space left on device. What they read is kept, and they try again every 60 seconds: free space on that drive."]))


class _Told(WriteFailuresLogged):
    """A graph's failures told, noting what each lack of space said."""

    def __init__(self) -> None:
        self.said: list[str] = []

    def no_space(self, said: str) -> None:
        self.said.append(said)


def _refreshed_with_no_space(graph: Graph, file: Path) -> str:
    """Refresh file in a worker whose order the disk refuses for lack of space; the name of the failure passed on."""

    def order_refused(_task, _state=None) -> None:
        raise BuildOrderNotWritten(errno.ENOSPC, "No space left on device", "order.json")

    with patch.object(graph.build, "run", order_refused):
        try:
            graph.reads.refresh([str(file)], apart=True, checks=False)
        except BuildOrderNotWritten as refused:
            return type(refused).__name__
    return "nothing"


class _WorkerOutOfSpace:
    """A kept worker that runs out of space writing every answer, as a full disk refuses it, and says so by its exit."""

    is_alive = True
    generation = 0

    def run(self, _files: list[str]) -> int:
        return NO_SPACE_EXIT


def _refreshed_by_a_worker_out_of_space(graph: Graph, file: Path) -> str:
    """Refresh file, running the rules, in a worker that cannot write its answer for lack of space; the name of the
    failure passed on."""
    with patch.object(graph.build, "_worker", _WorkerOutOfSpace()):
        try:
            graph.reads.refresh([str(file)], apart=True, checks=True)
        except Exception as failed:  # noqa: BLE001 - the example names whichever failure the refresh passed on.
            return type(failed).__name__
    return "nothing"


def _counted_builds(graph: Graph) -> list[object]:
    """Run the rules graph has not yet run, in this process, noting each build it ran."""
    builds: list[object] = []
    with patch.object(graph.build, "run", lambda task, state=None: builds.append(task)):
        graph.reads.run_rules_batch_not_yet_run(apart=False)
    return builds


def _run_in_batches(graph: Graph) -> int:
    """Run every rule graph has not yet run, a batch at a time in this process, as a catch-up runs them; how many batches it ran."""
    batches = 0
    while graph.reads.run_rules_batch_not_yet_run(apart=False):
        batches += 1
    return batches


# Card b0242b16771f: the catch-up after a restart reads with no rules, and the first edit after it run every rule not yet run.
with description("a graph that has not yet run its rules, as a catch-up's reads with none leave it"):

    with before.all:
        self.folder = _saved_shop()
        _static_file(self.folder, _CHANGED)
        self.graph = _graph()
        self.graph.reads.open_saved(self.folder)
        self.graph.reads.refresh([str(self.folder / _CHANGED)], apart=False, checks=False)
        self.not_run_before = sorted(_not_run(self.graph).nodes)
        self.checks_not_run_before = sorted(_not_run(self.graph).checks)
        self.batches = _run_in_batches(self.graph)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should have not yet run the rules of the nodes read with none"):
        expect(any("basket" in node_id for node_id in self.not_run_before)).to(equal(True))

    with it("should have not yet run checks over the whole practice"):
        expect(len(self.checks_not_run_before) > 1).to(equal(True))

    # Card c62eddea46ce: run in one refresh, they held the graph's worker a minute on this repository.
    with it("should run them in batches, each check over the whole practice a batch of its own"):
        expect(self.batches).to(equal(len(self.checks_not_run_before) + 1))

    with context("once it run them"):

        with it("should have no rule not yet run"):
            expect((sorted(_not_run(self.graph).nodes), sorted(_not_run(self.graph).checks))).to(equal(([], [])))

        with it("should hold what the rules find in the file read with none"):
            nodes = self.graph.practices.held["clean_engineering"].reading.in_graph.nodes()
            found = {violation.rule for node in nodes if (node.source.file or "").endswith("basket.py") for violation in node.violations}
            expect("prefer-instance-operations" in found).to(equal(True))

        with context("asked to run again"):

            with it("should build nothing"):
                expect(_counted_builds(self.graph)).to(equal([]))

    # Card 8df196c59ccd: a rule not yet run by its name that checks no whole practice ran as a batch of its own that ran nothing,
    # 32 Stories batches at about 0.2 s each.
    with context("and a rule not yet run by its name that checks no whole practice, such as a node rule"):

        with before.all:
            self.node_rule_folder = _saved_shop()
            _static_file(self.node_rule_folder, _CHANGED)
            self.node_rule_graph = _graph()
            self.node_rule_graph.reads.open_saved(self.node_rule_folder)
            self.node_rule_graph.reads.refresh([str(self.node_rule_folder / _CHANGED)], apart=False, checks=False)
            checks = self.node_rule_graph.practices.held["clean_engineering"].reading.checks()
            self.node_rule = next(slug for slug, check in checks.items() if not check.checks_whole_practice)
            _not_run(self.node_rule_graph).add({self.node_rule}, set())
            self.whole_checks_not_run = len(_not_run(self.node_rule_graph).checks) - 1
            self.node_rule_batches = _run_in_batches(self.node_rule_graph)

        with after.all:
            shutil.rmtree(self.node_rule_folder, ignore_errors=True)

        with it("should run it with the practice's next batch, taking no batch of its own"):
            expect(self.node_rule_batches).to(equal(self.whole_checks_not_run + 1))

        with it("should have it not yet run no longer once run"):
            expect(self.node_rule in _not_run(self.node_rule_graph).checks).to(equal(False))


def _found_in(graph: Graph, path: str) -> set[str]:
    """The rules whose violations the graph holds on the nodes read from path."""
    nodes = graph.practices.held["clean_engineering"].reading.in_graph.nodes()
    return {violation.rule for node in nodes if node.source.file == path for violation in node.violations}


# Card 369967716e8d: the first check after an edit after a restart run every rule the catch-up's reads not yet run, the rules of
# 25,339 Clean Engineering nodes and 18 checks over the whole practice on this repository, so an edited_only validate of
# two model files took 92 s. A check after an edit runs only the not yet run rules of the files it reads; the rest stay not yet run for
# the catch-up to run in the background (``GraphReads.run_rules_batch_not_yet_run``).
with description("a graph that has not yet run its rules, checked after an edit"):

    with before.all:
        self.folder = _saved_shop()
        _static_file(self.folder, _CHANGED)
        self.graph = _graph()
        self.graph.reads.open_saved(self.folder)
        self.graph.reads.refresh([str(self.folder / _CHANGED)], apart=False, checks=False)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("of another file"):

        with before.all:
            _static_file(self.folder, _TILL)
            self.graph.reads.refreshed([str(self.folder / _TILL)], self.folder / "till-checked.json", joins=True)

        # Card 9eb5fa46b8a1: the check runs its rules after its read, apart from it, on what the read's change reached,
        # which in this shop takes in the basket the catch-up read with none and every check over the whole practice.
        with it("should have run the rules of the nodes the catch-up read with none that the edit's change reached"):
            expect([node_id for node_id in _not_run(self.graph).nodes if "basket" in node_id]).to(equal([]))

        with it("should have run the checks over the whole practice the catch-up's reads left not run that the edit's change reached"):
            expect(sorted(_not_run(self.graph).checks)).to(equal([]))

        with it("should have not yet run no rule of the edited file's nodes"):
            expect([node_id for node_id in _not_run(self.graph).nodes if "till" in node_id]).to(equal([]))

        with it("should hold what the rules find in the edited file"):
            expect("prefer-instance-operations" in _found_in(self.graph, _TILL)).to(equal(True))

        with context("then of the file the catch-up read with none"):

            with before.all:
                self.graph.reads.refreshed([str(self.folder / _CHANGED)], self.folder / "basket-checked.json", joins=True)

            with it("should have not yet run no rule of that file's nodes"):
                expect([node_id for node_id in _not_run(self.graph).nodes if "basket" in node_id]).to(equal([]))

            with it("should hold what the rules find in it"):
                expect("prefer-instance-operations" in _found_in(self.graph, _CHANGED)).to(equal(True))
