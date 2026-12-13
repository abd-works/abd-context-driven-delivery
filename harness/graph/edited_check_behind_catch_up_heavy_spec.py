"""The check after an edit on a real-size graph that owes its rules, as a restart's catch-up leaves it: this repository's
working copy read whole for the spec in a worker, every rule run on it, then made to owe the node rules of every node
and, by name, each check over the whole of each practice (*RulesOwed*), as a refresh owes them, saved in a folder of
the spec's own, and opened from there as a start opens a session's saved graph, then checked in a real kept worker, as
``validate`` with ``edited_only`` checks two files.

A catch-up after a restart reads with no rules and saves the graph before it pays them, so a restart before it pays keeps
them owed in the saved graph: on 2026-12-13 the main session's saved graph owed the rules of 25,339 Clean Engineering
nodes, its 18 checks over the whole practice, 9,269 BDD nodes and 1,257 Stories nodes. Every refresh that ran the rules
paid all of it, so the start's warm of the graph's worker paid it, and the first edited_only validate of two model files
after the restart waited 92 s behind it; on a copy of that saved graph the first check took 60.7 s, and 10.6 s once the
graph owed nothing (card 369967716e8d). A check after an edit pays only the owed rules of the files it reads, and the rest
stay owed for the catch-up to pay in the background (``GraphReads.pay_owed_batch``).

The catch-up then pays them, as a restart's catch-up does once its files are read (*PutOffReads*), and a third check of
two files arrives while it pays: paid in one refresh, the payment held the graph's worker about a minute, and a check
arriving meanwhile waited it out; paid a batch at a time, the check waits out one batch (card c62eddea46ce)."""

import os
import shutil
import stat
import threading
import time
from pathlib import Path

from expects import be_above, be_below, be_true, equal, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
from harness.graph.rules_owed import RulesOwed
from harness.graph.saved_graph import GRAPH_FILE_NAME
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
# Two model files checked first after the start, then the two the edited_only validate that waited 92 s named, timed. A
# check of the graph's own model, much larger, took 2.4 s on a graph that owed nothing.
_FIRST_CHECKED = ["harness/graph/.context/graph-model.md", "harness/graph/.context/graph-model.drawio"]
_THEN_CHECKED = ["space/session/spec_support/.context/spec_support-model.md", "space/session/spec_support/.context/spec_support-model.drawio"]
# The warm after a start, which runs in the background: on a copy of this repository it took 24 s in the worker with
# nothing owed (check_one_file_heavy_spec). A warm that pays every rule owed again fails here.
_WARM_BUDGET_SECONDS = 60.0
# The first check after a start, the worker warmed: about a warm check's time, as check_one_file_heavy_spec's first check
# budget, with a margin for a loaded machine. Paying every rule owed took 60.7 s.
_FIRST_CHECK_BUDGET_SECONDS = 5.0
# The check after it, validate's budget of 2 s for the check after an edit (card 3f1a7a65122c), paying only the owed
# rules of its own two files: a check that pays the rules owed elsewhere again takes a minute and fails here. It took
# 2.4 s on 2026-12-13, as the model's drawing named beside it worked out every compared fact again (card c62eddea46ce).
_CHECK_BUDGET_SECONDS = 2.0
# Two more files, checked while the catch-up pays the rules owed: validate's budget for the check after an edit, which a
# check waiting out the whole payment, about a minute, fails.
_CHECKED_DURING_PAYMENT = ["harness/graph/.context/graph-populate-model.md", "harness/graph/.context/graph-populate-model.drawio"]
_DURING_PAYMENT_BUDGET_SECONDS = 2.0
# How long the whole payment may take in the background before the spec stops waiting for it.
_PAYMENT_WAIT_SECONDS = 600.0
# Fewer nodes than this repository's graph holds by far (about 94,000): a graph holding fewer was not read whole.
_NODES_OF_THE_REPOSITORY = 50_000


def _removed(folder: Path) -> None:
    """Remove a run's folder whole: a file Windows marks read-only is made writable and removed again, since rmtree
    alone leaves it, and with it the folder."""
    def writable_then_removed(remove, path, _error) -> None:
        os.chmod(path, stat.S_IWRITE)
        remove(path)
    shutil.rmtree(folder, onerror=writable_then_removed)


def _owed_nodes(graph: Graph) -> int:
    """How many nodes' rules every practice of graph owes."""
    return sum(len(RulesOwed(practice.reading.in_graph.root).nodes) for practice in graph.practices.opened.values())


def _owed_checks(graph: Graph) -> int:
    """How many checks over a whole practice every practice of graph owes."""
    return sum(len(RulesOwed(practice.reading.in_graph.root).checks) for practice in graph.practices.opened.values())


class _CheckBehindCatchUp:
    """The repository's graph read whole, made to owe every rule, saved and opened as a start opens it, its worker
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
        self.owed_at_start = _owed_nodes(self.graph)
        started = time.monotonic()
        self.graph.reads.warm_worker()
        self.warm_seconds = time.monotonic() - started
        started = time.monotonic()
        self.first_checked = self._checked(_FIRST_CHECKED, "first.json")
        self.first_seconds = time.monotonic() - started
        started = time.monotonic()
        self._checked(_THEN_CHECKED, "then.json")
        self.seconds = time.monotonic() - started
        self.owed_nodes_after = _owed_nodes(self.graph)
        self.owed_checks_after = _owed_checks(self.graph)
        self._checked_during_payment()

    def _checked_during_payment(self) -> None:
        """Have the catch-up pay the rules owed in the background, as its reads put off with nothing left to read ask,
        check two more files once it has paid its first batch, then wait for it to pay the rest."""
        started = time.monotonic()
        self.graph.reads.put_off.add([], checks=False, saves=True)
        self._first_batch_paid()
        started_check = time.monotonic()
        self._checked(_CHECKED_DURING_PAYMENT, "during-payment.json")
        self.during_payment_seconds = time.monotonic() - started_check
        self.owed_checks_as_checked = _owed_checks(self.graph)
        waiting = threading.Thread(target=self.graph.reads.put_off.wait_until_read, daemon=True)
        waiting.start()
        waiting.join(_PAYMENT_WAIT_SECONDS)
        self.payment_seconds = time.monotonic() - started
        self.owed_nodes_paid = _owed_nodes(self.graph)
        self.owed_checks_paid = _owed_checks(self.graph)
        self.saved_owing = '"rules_owed"' in (self.kept / GRAPH_FILE_NAME).read_text(encoding="utf-8")

    def _first_batch_paid(self) -> None:
        """Wait until the payment paid its first batch, then a moment for the next to be under way in the worker."""
        deadline = time.monotonic() + _PAYMENT_WAIT_SECONDS
        while _owed_checks(self.graph) >= self.owed_checks_after and time.monotonic() < deadline:
            time.sleep(0.05)
        time.sleep(0.2)

    def _saved_owing(self) -> None:
        """Read the working copy whole in a worker, every rule run on it, have every practice owe the node rules of each
        of its nodes and, by name, each of its checks over the whole practice, as a catch-up's reads cut off before it
        paid them leave a graph, save it in the spec's own folder, then open it from there in a new graph, as a start
        opens the session's saved graph."""
        self.graph.kept_in = self.kept
        self.graph.reads.open_saved(_REPOSITORY)
        self.graph.reads.current(True)
        for practice in self.graph.practices.opened.values():
            nodes = {node.node_id for node in practice.reading.in_graph.nodes()}
            # A refresh owes only the checks over the whole practice by name; a node rule is owed by its nodes.
            whole = {slug for slug, check in practice.reading.checks().items() if check.checks_whole_practice}
            RulesOwed(practice.reading.in_graph.root).add(whole, nodes)
        self.graph.save_json()
        self.graph.build.stop_worker()
        self.graph = Graph()
        self.graph.kept_in = self.kept
        self.graph.reads.open_saved(_REPOSITORY)

    def _checked(self, paths: list[str], name: str) -> Path:
        checked = self.kept / name
        self.graph.reads.refreshed([str(_REPOSITORY / path) for path in paths], checked, apart=True, joins=True)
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

    with it("should owe the rules of the nodes it holds as the check starts"):
        expect(self.run.owed_at_start).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should write the nodes read from the first checked files"):
        expect(Path(_FIRST_CHECKED[0]).name in self.run.first_checked.read_text(encoding="utf-8")).to(be_true)

    with it("should warm the graph's worker after a start under its budget, 60 seconds"):
        expect(self.run.warm_seconds).to(be_below(_WARM_BUDGET_SECONDS))

    with it("should take about a warm check's time over the first check after a start, under 5 seconds"):
        expect(self.run.first_seconds).to(be_below(_FIRST_CHECK_BUDGET_SECONDS))

    with it("should take about validate's budget for the check after an edit over the check after it, under 2 seconds"):
        expect(self.run.seconds).to(be_below(_CHECK_BUDGET_SECONDS))

    with it("should leave the rules of the nodes it did not read owed, for the catch-up to pay"):
        expect(self.run.owed_nodes_after).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should leave the checks over the whole practice owed, for the catch-up to pay"):
        expect(self.run.owed_checks_after > 0).to(equal(True))

    with it("should be paying the checks over the whole practice owed as the check arrives"):
        expect(0 < self.run.owed_checks_as_checked < self.run.owed_checks_after).to(equal(True))

    # Card c62eddea46ce: the payment in one refresh held the worker a minute, and the check waited it out.
    with it("should take validate's budget for the check after an edit over a check arriving while the catch-up pays, under 2 seconds"):
        expect(self.run.during_payment_seconds).to(be_below(_DURING_PAYMENT_BUDGET_SECONDS))

    with it("should owe nothing once the catch-up paid"):
        expect((self.run.owed_nodes_paid, self.run.owed_checks_paid)).to(equal((0, 0)))

    with it("should save the graph owing nothing once the catch-up paid, so a restart pays nothing again"):
        expect(self.run.saved_owing).to(equal(False))
