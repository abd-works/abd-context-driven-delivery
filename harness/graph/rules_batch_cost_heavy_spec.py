"""What one small batch of the rules not yet run costs, run as a catch-up after a restart runs
them (``GraphReads.run_rules_batch_not_yet_run``), on a real-size project: a copy of this repository's files at HEAD, its graph opened
by names with every file opened for the spec (``opened_whole``) and every rule standing as run, then the node rules of 20 Stories nodes not yet run and run, round after round.

On 2026-12-13 every such batch on a copy of the main session's saved graph took 0.42 to 0.51 s, though the rules of its
20 nodes took about 0.05 s in this process: each batch read the TDD supplement's and the CDD architecture pattern's
overlays over the whole graph again (0.1 to 0.15 s), counted every object the server held frozen to settle its heap
(``gc.get_freeze_count``, 0.09 s), sorted the tens of thousands of node ids not yet run several times over (0.05 s), and wrote
the order's manifest of half a megabyte a file at a time (0.03 s). With those gone a batch took 0.08 to 0.09 s. The
budget below leaves room for a loaded machine; a fixed cost that comes back fails here (card 0a45fcb26c4c)."""

import os
import shutil
import statistics
import time
from pathlib import Path

from expects import be_above, be_below, equal, expect
from mamba import after, before, description, it

from harness.graph.file_lines import extended_length_form
from harness.graph.graph import Graph
from harness.graph.memory_spec_support import copy_of_repository
from harness.graph.rules_not_run import FEWEST_BATCH_NODES, RulesNotRun
from harness.graph.spec_support import opened_whole
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Fewer nodes than this repository's graph holds by far: a graph holding fewer did not open every file.
_NODES_OF_THE_REPOSITORY = 50_000
# The rounds run before those timed: the first orders after a whole read wait for the walk of everything.
_WARM_ROUNDS = 2
_TIMED_ROUNDS = 8
# A batch of the node rules of 20 nodes: 0.42 to 0.51 s before, 0.08 to 0.09 s after (card 0a45fcb26c4c).
_BATCH_BUDGET_SECONDS = 0.2


class _SmallBatchesOfTheRepository:
    """A copy of this repository's files at HEAD, its graph opened with every file, then the node rules of a few Stories
    nodes not yet run and run, a round at a time, each round's time kept."""

    def __init__(self) -> None:
        self._folder = Path(SPEC_FOLDERS.made(prefix="rules-batch-cost-"))
        self.copy = self._folder / "repository"
        self.graph = Graph()
        try:
            copy_of_repository(self.copy)
            self._opened()
            self.seconds = self._run_rounds()
        except BaseException:
            # before.all failed, so after.all has no run to leave: leave it here, or its folder stays.
            self.leave()
            raise

    def _opened(self) -> None:
        kept = self._folder / "kept"
        kept.mkdir()
        self.graph.kept_in = kept
        opened_whole(self.graph, self.copy)
        self.held = sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values())
        # Opened by names, no rule has run on what it read; running them all takes minutes. Every rule stands as run, as
        # on the saved graph of a server whose catch-up finished, so each round's batch is the 20 nodes it adds alone.
        for practice in self.graph.practices.opened.values():
            RulesNotRun(practice.reading.in_graph.root).all_run()

    def _run_rounds(self) -> list[float]:
        """The seconds each timed round's batch took, each the node rules of FEWEST_BATCH_NODES Stories nodes."""
        stories = self.graph.practices.opened["stories"].reading.in_graph
        ids = sorted(node.node_id for node in stories.nodes())
        seconds: list[float] = []
        self.batches_left: list[bool] = []
        for round in range(_WARM_ROUNDS + _TIMED_ROUNDS):
            batch_ids = ids[round * FEWEST_BATCH_NODES:(round + 1) * FEWEST_BATCH_NODES]
            RulesNotRun(stories.root).add(set(), set(batch_ids))
            started = time.perf_counter()
            self.graph.reads.run_rules_batch_not_yet_run()
            if round >= _WARM_ROUNDS:
                seconds.append(time.perf_counter() - started)
            self.batches_left.append(self.graph.reads.run_rules_batch_not_yet_run())
        return seconds

    def leave(self) -> None:
        shutil.rmtree(extended_length_form(str(self._folder.resolve()), 0) if os.name == "nt" else self._folder, ignore_errors=True)


with description("a small batch of the rules not yet run, run on this repository's graph") as self:
    with before.all:
        self.run = _SmallBatchesOfTheRepository()

    with after.all:
        # A before.all that failed set no run; its own failure is the one to show, not a missing attribute here.
        run = getattr(self, "run", None)
        if run is not None:
            run.leave()

    with it("should hold the repository's whole graph"):
        expect(self.run.held).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should run each round's nodes in one batch"):
        expect(self.run.batches_left).to(equal([False] * (_WARM_ROUNDS + _TIMED_ROUNDS)))

    with it("should cost about what its rules cost, a batch of 20 nodes under 0.2 s"):
        expect(statistics.median(self.run.seconds)).to(be_below(_BATCH_BUDGET_SECONDS))
