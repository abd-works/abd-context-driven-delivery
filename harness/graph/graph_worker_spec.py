"""The graph worker's import of the modules a build order names (#136): an overlay of the project's own guidelines is
imported under the name the cdd server gave it when it started, so an overlay renamed or removed since then is not
found, and the worker says so and what fixes it, instead of failing on a bare missing module."""

from expects import contain, expect, raise_error
from mamba import description, it, context

from harness.graph.graph_worker import ProjectOverlayGone, import_registering_module
from harness.installation.project_guidelines import PACKAGE_PREFIX

GONE_OVERLAY = f"{PACKAGE_PREFIX}74bbc24bd904.pml_lern_domain_driven"


with description("a build order's module that the graph worker imports"):
    with context("that is a project overlay renamed or removed since the cdd server started"):
        with it("should say the overlay was renamed or removed and that the cdd server needs a restart"):
            expect(lambda: import_registering_module(GONE_OVERLAY)).to(raise_error(ProjectOverlayGone, contain("pml_lern_domain_driven was renamed or removed", "restart the cdd server")))

    with context("that is a module of CDD's own that is missing"):
        with it("should fail as the import does, naming the module"):
            expect(lambda: import_registering_module("harness.graph.no_such_module")).to(raise_error(ModuleNotFoundError, contain("no_such_module")))
