"""The check after an edit on a real-size graph that has not yet run its rules, as a restart's catch-up leaves it: this repository's
working copy read whole for the spec in a worker, every rule run on it, then made to have not yet run the node rules of every node
and, by name, each check over the whole of each practice (*RulesNotRun*), as a refresh has not yet run them, saved in a folder of
the spec's own, and opened from there as a start opens a session's saved graph, then checked in a real kept worker, as
``validate`` with ``edited_only`` checks two files.

A catch-up after a restart reads with no rules and saves the graph before it runs them, so a restart before it runs keeps
them not yet run in the saved graph: on 2026-12-13 the main session's saved graph had not yet run the rules of 25,339 Clean Engineering
nodes, its 18 checks over the whole practice, 9,269 BDD nodes and 1,257 Stories nodes. Every refresh that ran the rules
run all of it, so the start's warm of the graph's worker run it, and the first edited_only validate of two model files
after the restart waited 92 s behind it; on a copy of that saved graph the first check took 60.7 s, and 10.6 s once the
graph had no rule not yet run (card 369967716e8d). A check after an edit runs only the not yet run rules of the files it reads, and the rest
stay not yet run for the catch-up to run in the background (``GraphReads.run_rules_batch_not_yet_run``).

The catch-up then runs them, as a restart's catch-up does once its files are read (*PutOffReads*), and a third check of
two files arrives while it runs: run in one refresh, the rules held the graph's worker about a minute, and a check
arriving meanwhile waited it out; run a batch at a time, the check waits out one batch (card c62eddea46ce)."""

import os
import shutil
import stat
import threading
import time
from pathlib import Path

from expects import be_above, be_below, be_true, equal, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
from harness.graph.rules_not_run import RULES_NOT_RUN_FACT, RulesNotRun
from harness.graph.saved_graph import GRAPH_FILE_NAME, SavedGraphRecords
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
# Two model files checked first after the start, then the two the edited_only validate that waited 92 s named, timed. A
# check of the graph's own model, much larger, took 2.4 s on a graph that not yet run nothing.
_FIRST_CHECKED = ["harness/graph/.context/graph-model.md", "harness/graph/.context/graph-model.drawio"]
_THEN_CHECKED = ["space/session/spec_support/.context/spec_support-model.md", "space/session/spec_support/.context/spec_support-model.drawio"]
# The warm after a start, which runs in the background: on a copy of this repository it took 24 s in the worker with
# nothing not yet run (check_one_file_heavy_spec). A warm that runs every rule not yet run again fails here.
_WARM_BUDGET_SECONDS = 60.0
# The first check after a start, the worker warmed: about a warm check's time, as check_one_file_heavy_spec's first check
# budget, with a margin for a loaded machine. Running every rule not yet run took 60.7 s.
_FIRST_CHECK_BUDGET_SECONDS = 5.0
# The check after it, validate's budget of 2 s for the check after an edit (card 3f1a7a65122c), running only the not yet run
# rules of its own two files: a check that runs the rules not yet run elsewhere again takes a minute and fails here. It took
# 2.4 s on 2026-12-13, as the model's drawing named beside it worked out every compared fact again (card c62eddea46ce).
_CHECK_BUDGET_SECONDS = 2.0
# Two more files, checked while the catch-up runs the rules not yet run: validate's budget for the check after an edit, which a
# check waiting out the whole running, about a minute, fails.
_CHECKED_DURING_RULES_RUN = ["harness/graph/.context/graph-populate-model.md", "harness/graph/.context/graph-populate-model.drawio"]
_DURING_RULES_RUN_BUDGET_SECONDS = 2.0
# How long the whole running may take in the background before the spec stops waiting for it.
_RULES_WAIT_SECONDS = 600.0
# Fewer nodes than this repository's graph holds by far (about 94,000): a graph holding fewer was not read whole.
_NODES_OF_THE_REPOSITORY = 50_000


def _removed(folder: Path) -> None:
    """Remove a run's folder whole: a file Windows marks read-only is made writable and removed again, since rmtree
    alone leaves it, and with it the folder."""
    def writable_then_removed(remove, path, _error) -> None:
        os.chmod(path, stat.S_IWRITE)
        remove(path)
    shutil.rmtree(folder, onerror=writable_then_removed)


def _not_run_nodes(graph: Graph) -> int:
    """How many nodes' rules every practice of graph has not yet run."""
    return sum(len(RulesNotRun(practice.reading.in_graph.root).nodes) for practice in graph.practices.opened.values())


def _not_run_checks(graph: Graph) -> int:
    """How many checks over a whole practice every practice of graph has not yet run."""
    return sum(len(RulesNotRun(practice.reading.in_graph.root).checks) for practice in graph.practices.opened.values())


class _RootFactsSaved:
    """The facts each practice of a saved graph keeps on its root, read past its records: whether any practice owes rules
    not yet run is a fact on its root, never the words "rules_not_run" anywhere in the file, which the repository's own
    code read into the graph holds too (card e4ac104994da)."""

    def __init__(self, file: Path) -> None:
        self.root_facts: dict[str, dict] = {}
        SavedGraphRecords(file).restored_into(self)

    @property
    def owes(self) -> bool:
        return any(RULES_NOT_RUN_FACT in facts for facts in self.root_facts.values())

    def overlays(self, overlays: list[str]) -> None:
        pass

    def practice(self, key: str, source_root: str, root_facts: dict) -> bool:
        self.root_facts[key] = root_facts
        return False

    def node(self, record: dict) -> None:
        pass

    def edge(self, record: dict) -> None:
        pass

    def violation(self, record: dict) -> None:
        pass


class _CheckBehindCatchUp:
    """The repository's graph read whole, made to have not yet run every rule, saved and opened as a start opens it, its worker
    warmed, then two edited_only checks of two files each, and how long each took."""

    def __init__(self) -> None:
        self.kept = Path(SPEC_FOLDERS.made(prefix="edited-check-behind-catch-up-"))
        self.graph = Graph()
        try:
            self._timed()
        except BaseException:
            # before.all failed, so after.all has no run to leave: leave it here, or its folder stays.
            self.leave()
            raise

    def _timed(self) -> None:
        self._saved_owing()
        self.held = sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values())
        self.not_run_at_start = _not_run_nodes(self.graph)
        started = time.monotonic()
        self.graph.reads.warm_worker()
        self.warm_seconds = time.monotonic() - started
        started = time.monotonic()
        self.first_checked = self._checked(_FIRST_CHECKED, "first.json")
        self.first_seconds = time.monotonic() - started
        started = time.monotonic()
        self._checked(_THEN_CHECKED, "then.json")
        self.seconds = time.monotonic() - started
        self.not_run_nodes_after = _not_run_nodes(self.graph)
        self.not_run_checks_after = _not_run_checks(self.graph)
        self._checked_during_rules_run()

    def _checked_during_rules_run(self) -> None:
        """Have the catch-up run the rules not yet run in the background, as its reads put off with nothing left to read ask,
        check two more files once it has run its first batch, then wait for it to run the rest."""
        started = time.monotonic()
        self.graph.reads.put_off.add([], checks=False, saves=True)
        self._first_batch_run()
        started_check = time.monotonic()
        self._checked(_CHECKED_DURING_RULES_RUN, "during-running.json")
        self.during_rules_run_seconds = time.monotonic() - started_check
        self.not_run_checks_as_checked = _not_run_checks(self.graph)
        waiting = threading.Thread(target=self.graph.reads.put_off.wait_until_read, daemon=True)
        waiting.start()
        waiting.join(_RULES_WAIT_SECONDS)
        self.rules_run_seconds = time.monotonic() - started
        self.not_run_nodes_run = _not_run_nodes(self.graph)
        self.not_run_checks_run = _not_run_checks(self.graph)
        self.saved_owing = _RootFactsSaved(self.kept / GRAPH_FILE_NAME).owes

    def _first_batch_run(self) -> None:
        """Wait until the running run its first batch, then a moment for the next to be under way in the worker."""
        deadline = time.monotonic() + _RULES_WAIT_SECONDS
        while _not_run_checks(self.graph) >= self.not_run_checks_after and time.monotonic() < deadline:
            time.sleep(0.05)
        time.sleep(0.2)

    def _saved_owing(self) -> None:
        """Read the working copy whole in a worker, every rule run on it, have every practice have not yet run the node rules of each
        of its nodes and, by name, each of its checks over the whole practice, as a catch-up's reads cut off before it
        run them leave a graph, save it in the spec's own folder, then open it from there in a new graph, as a start
        opens the session's saved graph."""
        self.graph.kept_in = self.kept
        self.graph.reads.open_saved(_REPOSITORY)
        self.graph.reads.current(True)
        for practice in self.graph.practices.opened.values():
            nodes = {node.node_id for node in practice.reading.in_graph.nodes()}
            # A refresh has not yet run only the checks over the whole practice by name; a node rule is not yet run by its nodes.
            whole = {slug for slug, check in practice.reading.checks().items() if check.checks_whole_practice}
            RulesNotRun(practice.reading.in_graph.root).add(whole, nodes)
        self.graph.save_json()
        self.graph.build.stop_worker()
        self.graph = Graph()
        self.graph.kept_in = self.kept
        self.graph.reads.open_saved(_REPOSITORY)

    def _checked(self, paths: list[str], name: str) -> Path:
        """Check paths as the check after an edit names them, each from the root (``ChangedArtifact._read_as_edited``):
        the checked file keeps the nodes read from the files it names as their nodes name them, so a whole path names
        none of them (card 7c0f6f8571de)."""
        checked = self.kept / name
        self.graph.reads.refreshed(paths, checked, apart=True, joins=True)
        return checked

    def leave(self) -> None:
        try:
            self.graph.build.stop_worker()
        finally:
            _removed(self.kept)


with description("the check after an edit, on this repository's graph owing every rule after a restart") as self:
    with before.all:
        self.run = _CheckBehindCatchUp()

    with after.all:
        # A before.all that failed set no run; its own failure is the one to show, not a missing attribute here.
        run = getattr(self, "run", None)
        if run is not None:
            run.leave()

    with it("should hold the repository's whole graph as the check starts"):
        expect(self.run.held).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should have not yet run the rules of the nodes it holds as the check starts"):
        expect(self.run.not_run_at_start).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should write the nodes read from the first checked files"):
        expect(Path(_FIRST_CHECKED[0]).name in self.run.first_checked.read_text(encoding="utf-8")).to(be_true)

    with it("should warm the graph's worker after a start under its budget, 60 seconds"):
        expect(self.run.warm_seconds).to(be_below(_WARM_BUDGET_SECONDS))

    with it("should take about a warm check's time over the first check after a start, under 5 seconds"):
        expect(self.run.first_seconds).to(be_below(_FIRST_CHECK_BUDGET_SECONDS))

    with it("should take about validate's budget for the check after an edit over the check after it, under 2 seconds"):
        expect(self.run.seconds).to(be_below(_CHECK_BUDGET_SECONDS))

    with it("should leave the rules of the nodes it did not read not yet run, for the catch-up to run"):
        expect(self.run.not_run_nodes_after).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should leave the checks over the whole practice not yet run, for the catch-up to run"):
        expect(self.run.not_run_checks_after > 0).to(equal(True))

    with it("should be running the checks over the whole practice not yet run as the check arrives"):
        expect(0 < self.run.not_run_checks_as_checked < self.run.not_run_checks_after).to(equal(True))

    # Card c62eddea46ce: the running in one refresh held the worker a minute, and the check waited it out.
    with it("should take validate's budget for the check after an edit over a check arriving while the catch-up runs, under 2 seconds"):
        expect(self.run.during_rules_run_seconds).to(be_below(_DURING_RULES_RUN_BUDGET_SECONDS))

    with it("should have no rule not yet run once the catch-up ran"):
        expect((self.run.not_run_nodes_run, self.run.not_run_checks_run)).to(equal((0, 0)))

    with it("should save the graph owing nothing once the catch-up run, so a restart runs nothing again"):
        expect(self.run.saved_owing).to(equal(False))
