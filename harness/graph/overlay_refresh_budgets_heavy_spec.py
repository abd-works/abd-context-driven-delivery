"""The person's budget for a pattern or supplement overlay's read in a refresh of one changed file, held on a small
throwaway project: a few of this repository's code files with their specs, the module cards beside them and the
project's config, read into a graph with the CDD architecture overlay and the TDD supplement's overlay, then one code
file changed and refreshed alone, each overlay's read timed in that refresh.

The plan of card 2f5349326f11 gives an overlay's read after one file changes 100 ms. On a copy of the whole repository
the CDD architecture overlay's read took 9 to 13 ms and the TDD overlay's 95 to 105 ms on 2026-12-12 (71b22d767,
84dc696c7), after each kept what it read of the files a refresh does not name. Here, with a handful of files, the CDD
architecture overlay's read took 1 ms and the TDD overlay's 5 ms on 2026-12-12, so each is held to 50 ms, half the
plan's budget, with a margin for a loaded machine: an overlay that reads more than the changed file again on every
refresh, which is what made them slow, fails here in seconds, without a whole read of this repository on each run."""

import shutil
import time
from pathlib import Path

from expects import be_below, contain, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
# Code files of the graph's module with their specs, its module card, and the project's config and module card.
_COPIED = (
    ".context/config.json",
    ".context/module-context.md",
    "harness/graph/.context/module-context.md",
    "harness/graph/kept_scans.py",
    "harness/graph/kept_scans_spec.py",
    "harness/graph/file_lines.py",
    "harness/graph/file_lines_spec.py",
)
_CHANGED = "harness/graph/file_lines.py"
_PRACTICES = ("clean_engineering", "bdd")
_OVERLAYS = ["cdd_architecture"]
# An overlay's read in a refresh of one changed file: 1 to 5 ms here on 2026-12-12, so 50 ms; the plan's budget on the
# whole repository is 100 ms.
_OVERLAY_BUDGET_SECONDS = 0.05


class _OverlaysTimed:
    """The seconds each overlay a graph applies took to read in the last refresh, by the overlay's name."""

    def __init__(self, graph: Graph) -> None:
        self.took: dict[str, float] = {}
        practices = list(graph.practices.opened.values())
        overlays = [*graph.applied_patterns.graph_overlays, *graph.applied_patterns.supplement_overlays_of(practices)]
        for overlay in overlays:
            overlay.read = self._timed(overlay.name, overlay.read)

    def _timed(self, name: str, read):
        def timed(graph: Graph) -> None:
            started = time.perf_counter()
            try:
                read(graph)
            finally:
                self.took[name] = time.perf_counter() - started
        return timed


with description("an overlaid graph of a few of this repository's code files, one of them changed") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="ov-"))
        for path in _COPIED:
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(_REPOSITORY / path, target)
        (self.root / ".git").mkdir()
        self.graph = Graph()
        self.graph.load_working_copy(str(self.root), {practice: str(self.root) for practice in _PRACTICES}, database=str(self.root), overlays=_OVERLAYS, force=True)
        self.timed = _OverlaysTimed(self.graph)
        changed = self.root / _CHANGED
        changed.write_text(changed.read_text(encoding="utf-8") + "\n# changed for the overlay budget\n", encoding="utf-8")
        # The first refresh warms what each overlay keeps; the second is the one timed, as on a server that has run.
        self.graph.reads.refreshed([str(changed)], self.root / "checked-1.json")
        changed.write_text(changed.read_text(encoding="utf-8") + "# and again\n", encoding="utf-8")
        self.graph.reads.refreshed([str(changed)], self.root / "checked-2.json")

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should read the CDD architecture overlay and the TDD overlay in the refresh"):
        expect(list(self.timed.took)).to(contain("cdd_architecture", "tdd"))

    with it("should read the CDD architecture overlay within its budget"):
        expect(self.timed.took["cdd_architecture"]).to(be_below(_OVERLAY_BUDGET_SECONDS))

    with it("should read the TDD overlay within its budget"):
        expect(self.timed.took["tdd"]).to(be_below(_OVERLAY_BUDGET_SECONDS))
