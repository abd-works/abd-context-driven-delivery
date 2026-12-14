"""The person's time limits for an edit, held for every link between a UX map and the story map, and for a rename, a
field edit, a new control, a control moved to another region and a new region of the UX map: one second for one node or up to five, three for up to twenty, five for up to
fifty (2026-12-14), counted from the call until every format but the drawings wrote it. Each combination of kind of node,
edit, way in and number of nodes (*EditCell*) is timed once and its figure recorded for the commit as a measured fact
under the cell's identity, the name ``.context/performance/combinations.md`` lists it by. A link joins two practices, so
the map of forty screens stands beside a story map of eight hundred stories, about the size of this repository's.

Before the slice was drawn once for a batch, fifty link edits of a map kept as the graph's slice took 17.6 s, each edit
drawing the whole slice again (card 11111d3f4095)."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ux.model.json.edit_budget_fixture import LinkedMapProject, edit_cells
from harness.metrics.measured_fact_log import FactAlreadyRecorded
from harness.metrics.measurements import Measurements

_REPOSITORY = Path(__file__).resolve().parents[5]


def _recorded(measurements: Measurements, cell, seconds: float) -> None:
    """Keep seconds as cell's figure on the head commit, unless an earlier run on that commit kept one."""
    try:
        measurements.record(cell.target, round(seconds, 3))
    except FactAlreadyRecorded:
        return


class _Timed:
    """Every cell timed on a map kept as keeping says: each one's seconds, what it was refused by, and the formats that
    failed or wait for a change after them all."""

    def __init__(self, keeping: str) -> None:
        self.over, self.refused = {}, {}
        measurements = Measurements(_REPOSITORY)
        project = LinkedMapProject(sliced=keeping == "sliced")
        for cell in edit_cells(keeping):
            seconds, refused = cell.timed(project)
            if refused:
                self.refused[cell.identity] = refused
                continue
            _recorded(measurements, cell, seconds)
            if not cell.target.met_by(seconds):
                self.over[cell.identity] = f"{seconds:.2f} s, over {cell.target.limit:g} s"
        self.failed, self.behind = project.failures(), project.behind()


with description("a UX map's links to stories, scenarios and steps, and its controls, edited from a chat one node at a time and many in a batch") as self:
    with context("with the map kept nested"):
        with before.all:
            self.timed = _Timed("nested")

        with it("should take every edit"):
            expect(self.timed.refused).to(equal({}))

        with it("should write each within the person's limit for its number of nodes"):
            expect(self.timed.over).to(equal({}))

        with it("should leave every format written"):
            expect((self.timed.failed, self.timed.behind)).to(equal(({}, {})))

    with context("with the map kept as the knowledge graph's slice"):
        with before.all:
            self.timed = _Timed("sliced")

        with it("should take every edit, a step's link included"):
            expect(self.timed.refused).to(equal({}))

        with it("should write each within the person's limit for its number of nodes"):
            expect(self.timed.over).to(equal({}))

        with it("should leave every format written"):
            expect((self.timed.failed, self.timed.behind)).to(equal(({}, {})))
