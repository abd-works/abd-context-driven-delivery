"""BDD spec — the toolsets a cdd server serves on a project, each made only once every toolset's module is imported, so one
that needs what another's module registers as it is imported is served on the server's own checkout as on any other
project (card 37ec4aa6804e: graph.batch was not served on the checkout, the Graph being made before any practice's
module had registered the practices)."""
import shutil
import sys
from pathlib import Path

from expects import be_empty, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.mcp._examples.made_after_imports.shelf import BOOKS_ON_SHELF
from harness.mcp.mcp_server import ProjectToolsets
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_EXAMPLES = "harness.mcp._examples.made_after_imports"
# The shelf first: it needs the book the till's module puts there as it is imported.
_TOOLSETS = (f"{_EXAMPLES}.shelf:Shelf", f"{_EXAMPLES}.till:Till")


def _served(repo: Path, project: Path) -> ProjectToolsets:
    """The toolsets served on project by a server running from repo, in a process that has imported neither module."""
    sys.modules.pop(f"{_EXAMPLES}.till", None)
    BOOKS_ON_SHELF.clear()
    server = ProjectToolsets(repo=repo, project=project)
    server.start([ToolsetReference.parsed(each) for each in _TOOLSETS])
    return server


with description("toolsets a cdd server serves"):
    with before.all:
        self.checkout = Path(SPEC_FOLDERS.made(prefix="checkout-")).resolve()
        self.other = Path(SPEC_FOLDERS.made(prefix="other-project-")).resolve()

    with after.all:
        shutil.rmtree(self.checkout, ignore_errors=True)
        shutil.rmtree(self.other, ignore_errors=True)

    with context("with one listed before the module it needs is imported"):
        with context("that work on the server's own checkout"):
            with before.all:
                self.server = _served(self.checkout, self.checkout)

            with it("should serve it"):
                expect(self.server.enrolled("shelf.count") is not None).to(equal(True))

            with it("should skip none"):
                expect(self.server.skipped.as_data).to(be_empty)

        with context("that work on another project"):
            with before.all:
                self.server = _served(self.checkout, self.other)

            with it("should serve it"):
                expect(self.server.enrolled("shelf.count") is not None).to(equal(True))
