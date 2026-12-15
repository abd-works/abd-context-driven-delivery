"""The 5 s budget of a node edit (mcp-fail-loud), held by bounded-context.rename and aggregate.move_before on a shop whose
domain model and bounded-context map both head ten contexts of ten aggregates (``shop_of``): each edit checks both
documents take it, then writes both and has the graph take it (card 6bdae159d925). The edit is timed in process on the
node's tool, the read of the two documents into a graph of their own left out, as the cdd server holds them read; each
figure is recorded as a measured fact of the commit checked out. A heavy spec, since it records facts in the
repository's measured-fact log; section_in_both_documents_spec holds what each edit writes, on the bookshop."""

import time
from pathlib import Path

from expects import be_true, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ddd.model.both_documents_spec_support import BothDocuments, shop_of
from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext
from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact_log import FactAlreadyRecorded
from harness.metrics.measurements import Measurements
from harness.metrics.target import Target

_REPOSITORY = Path(__file__).resolve().parents[4]
_CONTEXTS, _AGGREGATES = 10, 10
_DATASET = "cdd-ddd-ten-contexts-of-ten-aggregates-in-both-documents"
_BUDGET_SECONDS = 5.0
_RENAME_CELL = "cdd_guidance/practices/ddd/model/bounded-context/rename/in-domain-model-and-map"
_MOVE_CELL = "cdd_guidance/practices/ddd/model/aggregate/move-before/in-domain-model-and-map"


def _meets(cell: str, took: float) -> bool:
    """Whether took, recorded as the measured fact of cell on the commit checked out, keeps to the budget. One figure
    for each commit is kept, so a second run on a commit is only judged."""
    target = Target(cell, SPEED, _BUDGET_SECONDS, _DATASET)
    try:
        Measurements(_REPOSITORY).record(target, took)
    except FactAlreadyRecorded:
        pass
    return target.met_by(took)


def _timed(edit) -> float:
    """The seconds edit, one call of a node tool, took."""
    started = time.perf_counter()
    edit()
    return time.perf_counter() - started


with description("a domain model and its bounded-context map heading ten contexts of ten aggregates") as self:
    with before.all:
        self.texts = shop_of(_CONTEXTS, _AGGREGATES)

    with context("with the middle context renamed"):
        with before.all:
            self.shop = BothDocuments(*self.texts)
            self.took = _timed(lambda: self.shop.section(BoundedContext, "context-5").rename("Renamed Context"))

        with after.all:
            self.shop.removed()

        with it("should rename it in both documents within its budget"):
            expect(_meets(_RENAME_CELL, self.took)).to(be_true)

    with context("with the last aggregate of the middle context moved before its first"):
        with before.all:
            self.shop = BothDocuments(*self.texts)
            moved, before_it = (self.shop.section(Aggregate, f"context-5/aggregate5x{each}") for each in (_AGGREGATES, 1))
            self.took = _timed(lambda: moved.move_before(before_it))

        with after.all:
            self.shop.removed()

        with it("should move it in both documents within its budget"):
            expect(_meets(_MOVE_CELL, self.took)).to(be_true)
