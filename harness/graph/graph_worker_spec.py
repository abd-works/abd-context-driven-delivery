"""The graph worker's import of the modules a build order names (#136): an overlay of the project's own guidelines is
imported under the name the cdd server gave it when it started, so an overlay renamed or removed since then is not
found, and the worker says so and what fixes it, instead of failing on a bare missing module."""

import shutil
import tempfile
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import description, it, context

from harness.graph.graph import Graph
from harness.graph.graph_build import BuildOrder, BuildStep, BuildTask
from harness.graph.graph_worker import KeptGraph, ProjectOverlayGone, import_registering_module
from harness.graph.saved_graph import SavedGraph
from harness.installation.project_guidelines import PACKAGE_PREFIX

GONE_OVERLAY = f"{PACKAGE_PREFIX}74bbc24bd904.pml_lern_domain_driven"


with description("a build order's module that the graph worker imports"):
    with context("that is a project overlay renamed or removed since the cdd server started"):
        with it("should say the overlay was renamed or removed and that the cdd server needs a restart"):
            expect(lambda: import_registering_module(GONE_OVERLAY)).to(raise_error(ProjectOverlayGone, contain("pml_lern_domain_driven was renamed or removed", "restart the cdd server")))

    with context("that is a module of CDD's own that is missing"):
        with it("should fail as the import does, naming the module"):
            expect(lambda: import_registering_module("harness.graph.no_such_module")).to(raise_error(ModuleNotFoundError, contain("no_such_module")))


def _kept_worker_answer_in_a_removed_folder() -> bool:
    """Have a kept worker carry out an order whose answers folder was removed since the server named its answer file,
    as a temp folder clean-up removes it; whether the answer was written."""
    folder = Path(tempfile.mkdtemp())
    graph = Graph([])
    order = folder / "order.json"
    order.write_text(BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH, checks=False), SavedGraph.from_graph(graph)).text, encoding="utf-8")
    answer = folder / "answers" / "answer-1.json"
    KeptGraph().carry_out(str(order), str(answer), str(folder / "changes.json"))
    written = answer.is_file()
    shutil.rmtree(folder, ignore_errors=True)
    return written


# Card 1e2693a5c20b: validate failed with GraphBuildFailed when the graph's answers folder was gone.
with description("a kept graph worker whose answers folder is gone"):
    with it("should make the folder again and write its answer"):
        expect(_kept_worker_answer_in_a_removed_folder()).to(equal(True))
