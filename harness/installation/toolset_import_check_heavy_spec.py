"""Every toolset of real code imported in a separate Python: this checkout's harness, copied into a throwaway repository,
which takes a Python start and a second or two of imports per example."""
import shutil
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.cdd_code_examples import BROKEN_TOOLSET_MODULE, MISSING_MODULE, cdd_checkout, write_broken_toolset
from harness.installation.toolset_import_check import ToolsetImportCheck, ToolsetsDoNotImport
from harness.process.process import PythonInterpreter
from space.session.spec_support.spec_folders import SPEC_FOLDERS

with description("code a lane is about to serve") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="imports-"))
        self.code = cdd_checkout(self.root / "checkout")
        self.check = ToolsetImportCheck(PythonInterpreter(sys.executable), self.code)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with every toolset importing"):
        with it("should name no failure"):
            expect(self.check.failures()).to(equal([]))

    with context("with a toolset whose module imports one that was never committed"):
        with before.all:
            write_broken_toolset(self.code)

        with it("should name that toolset's module and its error"):
            expect(self.check.failures()).to(equal([f"{BROKEN_TOOLSET_MODULE}:BrokenTools: ModuleNotFoundError: No module named '{MISSING_MODULE}'"]))

        with it("should refuse the code"):
            expect(lambda: self.check.require()).to(raise_error(ToolsetsDoNotImport))

    with context("with the server's own module missing"):
        with before.all:
            (self.code / "harness" / "mcp" / "mcp_server.py").unlink()

        with it("should name the server's module"):
            expect(self.check.failures()[0]).to(contain("harness.mcp.mcp_server: ModuleNotFoundError"))
