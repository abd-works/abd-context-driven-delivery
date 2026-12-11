"""The graph worker's import of the modules a build order names (#136): an overlay of the project's own guidelines is
imported under the name the cdd server gave it when it started, so an overlay renamed or removed since then is not
found, and the worker says so and what fixes it, instead of failing on a bare missing module."""

import contextlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import description, it, context

from harness.graph.graph import Graph
from harness.graph.graph_build import ANSWER_GONE_EXIT, BuildOrder, BuildStep, BuildTask
from harness.graph.graph_worker import KEPT_WORKER_DONE, KeptGraph, ProjectOverlayGone, _serve_kept, import_registering_module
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


def _kept_worker_files_in_a_removed_folder(build_folder_gone: bool) -> tuple[bool, bool]:
    """Have a kept worker carry out an order whose answers folder, and its build folder when build_folder_gone, were
    removed since the server named its answer file and changes file, as a temp folder clean-up removes them; whether
    each was written."""
    folder = Path(tempfile.mkdtemp())
    graph = Graph([])
    order = folder / "order.json"
    state = folder / "answer-0.json"
    state.write_text(SavedGraph.from_graph(graph).text, encoding="utf-8")
    order.write_text(BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH, checks=False), state).text, encoding="utf-8")
    answer, changes = folder / "answers" / "answer-1.json", folder / ("build" if build_folder_gone else "") / "changes.json"
    KeptGraph().carry_out(str(order), str(answer), str(changes))
    written = answer.is_file(), changes.is_file()
    shutil.rmtree(folder, ignore_errors=True)
    return written


# Card 1e2693a5c20b: validate failed with GraphBuildFailed when the graph's answers folder was gone.
with description("a kept graph worker whose answers folder is gone"):
    with it("should make the folder again and write its answer"):
        expect(_kept_worker_files_in_a_removed_folder(build_folder_gone=False)[0]).to(equal(True))

    # Card dfe7152b635a: the changes file sits in the build's own temp folder, which a clean-up may remove as well.
    with context("and whose build folder is gone too"):
        with it("should make that folder again and write what its build changed"):
            expect(_kept_worker_files_in_a_removed_folder(build_folder_gone=True)[1]).to(equal(True))


def _kept_worker_failing(errors_at: str, folder_in_its_place: bool = False) -> tuple[str, bool]:
    """Have a kept worker serve one order that fails, whose errors file is errors_at in a new folder, with a folder in
    its place when folder_in_its_place, as a write refused for any reason but a missing folder; what the worker printed
    and whether the errors were written."""
    folder = Path(tempfile.mkdtemp())
    errors = folder / errors_at
    if folder_in_its_place:
        errors.mkdir(parents=True)
    order = json.dumps([str(folder / "no-order.json"), str(folder / "answer-1.json"), str(folder / "changes.json"), str(errors)])
    printed, stdin = io.StringIO(), sys.stdin
    sys.stdin = io.StringIO(order + "\n")
    try:
        with contextlib.redirect_stdout(printed):
            _serve_kept()
    finally:
        sys.stdin = stdin
    written = errors.is_file()
    shutil.rmtree(folder, ignore_errors=True)
    return printed.getvalue(), written


with description("a kept graph worker whose order fails after its build folder is gone"):
    with it("should make the folder again and write the failure"):
        expect(_kept_worker_failing("build/errors.txt")[1]).to(equal(True))

    with it("should still say it is done with the order, so the server does not wait on it"):
        expect(_kept_worker_failing("build/errors.txt")[0]).to(contain(f"{KEPT_WORKER_DONE}1"))


# Card 4db3b4efe744: a write of the errors file that fails for any reason, such as permissions, ended the kept worker
# before it said it was done, and the server waited on it for good.
with description("a kept graph worker whose order fails and whose errors file cannot be written"):
    with it("should still say it is done with the order, so the server does not wait on it"):
        expect(_kept_worker_failing("errors.txt", folder_in_its_place=True)[0]).to(contain(f"{KEPT_WORKER_DONE}1"))

    with it("should report that it could not write the failure, and the failure itself"):
        expect(_kept_worker_failing("errors.txt", folder_in_its_place=True)[0]).to(contain("could not write the order's failure", "no-order.json"))


def _kept_worker_serving_an_order_whose_answer_is_gone() -> str:
    """Have a kept worker serve an order that starts from an answer whose folder was removed after the server named it,
    as a temp folder clean-up removes it; what the worker printed."""
    folder = Path(tempfile.mkdtemp())
    graph = Graph([])
    state = folder / "answers" / "answer-11.json"
    order = folder / "order.json"
    order.write_text(BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH, checks=False), state).text, encoding="utf-8")
    line = json.dumps([str(order), str(folder / "answer-12.json"), str(folder / "changes.json"), str(folder / "errors.txt")])
    printed, stdin = io.StringIO(), sys.stdin
    sys.stdin = io.StringIO(line + "\n")
    try:
        with contextlib.redirect_stdout(printed):
            _serve_kept()
    finally:
        sys.stdin = stdin
        shutil.rmtree(folder, ignore_errors=True)
    return printed.getvalue()


# GitHub #192: validate failed with GraphBuildFailed, the worker's FileNotFoundError reading answer-11.json, an answer
# the order started from whose folder had been removed while the cdd server kept running.
with description("a kept graph worker given an order whose answer is gone"):
    with it("should say the answer is gone, so the server sends the order again with its graph written in"):
        expect(_kept_worker_serving_an_order_whose_answer_is_gone()).to(contain(f"{KEPT_WORKER_DONE}{ANSWER_GONE_EXIT}"))
