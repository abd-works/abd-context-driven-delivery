"""The person's budget for a method body changed by hand: its file refreshed under 300 ms with no rules run, and the
first time after a start under 3 s, since the person takes slowness only after a restart as Backlog (2026-12-19, card
bb1570d6fada closed; it was 300 ms from card 4cf85933af2c). Held on a slice of this repository: the graph's code and
the markdown helpers it uses, with their module cards, read by Clean Engineering alone, saved, and opened again from
the saved graph as a start opens it.

On that slice (98 files of harness/graph, 2,200 operations) the first body changed after a start refreshed in 2.6 s
before the card, with lizard and radon measuring every file of the module and every sibling parsed again for its
documentation; 0.62 s once only the changed file was measured and what each file documents was saved with the graph
(e6e3814de); 0.31 s once a refresh that runs no rules left to the next check the facts only a rule reads, and compared
with the protocols only the classes of the files it links (bb7000ef6, card 5dcbb392c0a9). Of that, about 0.09 s is a
full garbage collection. Each refresh after the first took 0.14 s. From 78adac17b the first took 2.1 to 2.6 s again. checked_measures, compared_facts_spec and
graph_reading_spec hold which files are measured, which parts run and which files are parsed, on a few files."""

import shutil
import time
from pathlib import Path

from expects import be_true, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.file_lines import long_path
from harness.graph.graph import Graph
from harness.graph.spec_support import saved_by_names
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact_log import FactAlreadyRecorded
from harness.metrics.measurements import Measurements
from harness.metrics.target import Target
from space.session.spec_support.folder_reaper import remove_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[4]
_COPIED = (
    "harness/graph/*.py",
    "harness/graph/.context/module-context.md",
    "harness/markdown/*.py",
    "harness/markdown/.context/module-context.md",
    ".context/config.json",
)
_PRACTICES = ("clean_engineering",)
_CODE = "harness/graph/file_lines.py"
# A statement added before the first return of the file, and taken out again, as a person's editor saves a body.
_BODY, _CHANGED_BODY = "    return ", "    _changed = 1\n    return "
_CELL = "clean_engineering/code/change-a-method-body-by-hand/editor/first-after-a-start"
_DATASET = "cdd-harness-graph-slice"
_BUDGET_SECONDS = 0.3
# The first change after an open: slowness only just after a restart is Backlog, the person said.
_FIRST_BUDGET_SECONDS = 3.0
_RAISED_BY = "the person, 2026-12-19: slowness only after a restart is Backlog (card bb1570d6fada)"


class _GraphCodeCopied:
    """A throwaway copy of the slice, opened by names with every file opened and saved (``saved_by_names``), then
    opened from the saved graph in a graph of its own (``load_json``)."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="ce-"))
        for source in (found for copied in _COPIED for found in _REPOSITORY.glob(copied)):
            target = long_path(self.root / source.relative_to(_REPOSITORY))
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(long_path(source), target)
        (self.root / ".git").mkdir()
        saved_by_names(self.root, rules=False, practices=list(_PRACTICES))
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in _PRACTICES])
        self.graph.load_json(self.root)

    def refreshed_after_changing_a_body(self) -> float:
        """The seconds a refresh of the code file took, running no rules, once one of its bodies was changed by hand."""
        path = long_path(self.root / _CODE)
        text = path.read_text(encoding="utf-8")
        changed = text.replace(_BODY, _CHANGED_BODY, 1) if _CHANGED_BODY not in text else text.replace(_CHANGED_BODY, _BODY, 1)
        path.write_text(changed, encoding="utf-8", newline="\n")
        started = time.perf_counter()
        self.graph.reads.refresh([str(self.root / _CODE)], checks=False)
        return time.perf_counter() - started


def _meets(took: float) -> bool:
    """Whether took, recorded as the measured fact of the cell on the commit checked out, keeps to the budget. One figure
    for each commit is kept, so a second run on a commit is only judged."""
    target = Target(_CELL, SPEED, _FIRST_BUDGET_SECONDS, _DATASET)
    try:
        Measurements(_REPOSITORY).record(target, took, raised_by=_RAISED_BY)
    except FactAlreadyRecorded:
        pass
    return target.met_by(took)


with description("a graph of the graph's own code, opened from its saved file as a start opens it") as self:
    with before.all:
        self.copied = _GraphCodeCopied()

    with after.all:
        remove_folder(self.copied.root)

    with context("with a method body changed by hand, the first change since it was opened"):
        with before.all:
            self.took = self.copied.refreshed_after_changing_a_body()

        with it("should refresh the file within the budget of a first change after a start"):
            expect(_meets(self.took)).to(be_true)

    with context("with the same body changed back by hand"):
        with before.all:
            self.took = self.copied.refreshed_after_changing_a_body()

        with it("should refresh the file within its budget"):
            expect(self.took < _BUDGET_SECONDS).to(be_true)
