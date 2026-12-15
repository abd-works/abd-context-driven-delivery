"""BDD spec - an instruction runs from the source its server loaded, whatever is written to its file afterwards.

Seen 2026-12-15: a robot edited cdd_guidance/actions/validate/validate.py while the cdd server ran. The server read the
recipe at the old line numbers of the new file, walked ``__init__`` instead of ``validate``, and answered every
validate with its docstring and no step, as if it had checked."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import AgentInstructions
from harness.agent_tools.recipe import RECIPE_FILES, RecipeLineFailed, RecipeSource, RecipeSourceNotRead
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

_MODULE = "recipe_source_spec_check"
_CHECK = '''\
from harness.agent_tools.agent_tools import agent_instructions, agent_toolset, instructions


@agent_toolset
class Check:
    """Checks the work."""

    def __init__(self) -> None:
        super().__init__()
        self.checked = []

    @agent_instructions
    def check(self, paths: list[str] | None = None) -> str:
        """Check the work."""
        instructions("Read every rule.")
        return "Report each violation."

    @agent_instructions
    def check_again(self) -> str:
        """Check the work again."""
        return self.missing  # noqa: names-exist
'''
# Four lines more above the class, so the line the server has for check is now the one __init__ starts on.
_EDITED_ABOVE = _CHECK.replace("\n\n@agent_toolset", "\n\nFIRST = 1\nSECOND = 2\n\n\n@agent_toolset")
_RENAMED = _CHECK.replace("def check(self", "def review(self")


class _LoadedModule:
    """The module of _CHECK, written to a file of its own and imported from it, as a server loads an action."""

    def __init__(self) -> None:
        self.file = Path(SPEC_FOLDERS.made(prefix="recipe-source-")) / f"{_MODULE}.py"
        self.file.write_text(_CHECK, encoding="utf-8")
        self.module = self.load()

    def load(self) -> ModuleType:
        spec = importlib.util.spec_from_file_location(_MODULE, self.file)
        module = importlib.util.module_from_spec(spec)
        sys.modules[_MODULE] = module
        spec.loader.exec_module(module)
        return module

    def told(self, module: ModuleType | None = None) -> str:
        """The instructions a call of check is answered with."""
        check = (module or self.module).Check()
        return AgentInstructions.for_callable(type(check).check, check).expand({}).instructions

    def close(self) -> None:
        sys.modules.pop(_MODULE, None)


with description("an @agent_instructions recipe whose module is loaded") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        ThrowawayProject()
        self.loaded = _LoadedModule()

    with after.each:
        self.loaded.close()
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with context("and whose file is then edited above it"):
        with before.each:
            self.loaded.file.write_text(_EDITED_ABOVE, encoding="utf-8")

        with it("should still give its own steps, as the module was loaded"):
            expect(self.loaded.told()).to(contain("Read every rule.", "Report each violation."))

        with it("should name a failing line where it was when the module was loaded"):
            line = next(number for number, text in enumerate(_CHECK.splitlines(), 1) if "self.missing" in text)
            check = self.loaded.module.Check()
            failing = AgentInstructions.for_callable(type(check).check_again, check)
            expect(lambda: failing.expand({})).to(raise_error(RecipeLineFailed, contain(f"{self.loaded.file}:{line} ")))

    with context("and whose own steps are then edited"):
        with before.each:
            self.loaded.file.write_text(_CHECK.replace("Read every rule.", "Read the first rule."), encoding="utf-8")

        with it("should give the steps it was loaded with, as the rest of the running code is"):
            expect(self.loaded.told()).to(contain("Read every rule."))

        with it("should give the new steps once the module is loaded again, as a server started later does"):
            expect(self.loaded.told(self.loaded.load())).to(contain("Read the first rule."))

    with context("and whose function is then renamed in the file"):
        with it("should still give its own steps"):
            self.loaded.file.write_text(_RENAMED, encoding="utf-8")
            expect(self.loaded.told()).to(contain("Read every rule."))

    with context("and whose file is then gone"):
        with it("should still give its own steps"):
            self.loaded.file.unlink()
            expect(self.loaded.told()).to(contain("Read every rule."))

    with it("should have its file read once, for both recipes it declares"):
        with patch.object(RECIPE_FILES, "_read", wraps=RECIPE_FILES._read) as read:
            self.loaded.file.write_text(_EDITED_ABOVE, encoding="utf-8")
            self.loaded.load()
        expect(read.call_count).to(equal(1))


def _undecorated(module: ModuleType):
    """A function of module no @agent_instructions decorates, so its source is read when it is asked for."""
    return module.Check.__init__


with description("the source of a function read only once its file has changed") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.loaded = _LoadedModule()

    with after.each:
        self.loaded.close()
        self.made.remove()

    with it("should be refused, naming the function and the file, when another function is at its lines"):
        self.loaded.file.write_text(_CHECK.replace("    def __init__(self)", "    def start(self)"), encoding="utf-8")
        expect(lambda: RecipeSource.of(_undecorated(self.loaded.module)).module).to(
            raise_error(RecipeSourceNotRead, contain("Check.__init__", str(self.loaded.file)))
        )

    with it("should be refused, naming the function and the file, when the file is gone"):
        self.loaded.file.unlink()
        expect(lambda: RecipeSource.of(_undecorated(self.loaded.module)).module).to(
            raise_error(RecipeSourceNotRead, contain("Check.__init__", str(self.loaded.file)))
        )
