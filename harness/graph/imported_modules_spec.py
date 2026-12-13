"""The modules a graph build imports: every source file of the project's own packages that the graph's code imports,
followed through what each of those imports in turn, so a change to any of them is a change to the code that makes the
graph."""


import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.imported_modules import ImportedModules
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _named(code: Path, files: set[Path]) -> list[str]:
    return sorted(path.relative_to(code).as_posix() for path in files)


with description("the modules a graph build imports"):
    with context("of a project whose graph code imports its shared code"):
        with before.all:
            self.code = Path(SPEC_FOLDERS.made(prefix="imported-modules-"))
            _write(self.code / "pkg" / "__init__.py", "")
            _write(self.code / "pkg" / "graph" / "__init__.py", "")
            self.graph = _write(
                self.code / "pkg" / "graph" / "graph.py",
                "from __future__ import annotations\n"
                "import json\n"
                "from typing import TYPE_CHECKING\n"
                "import pkg.shared.names\n"
                "from pkg.shared import helper\n"
                "from ..shared.reader import read\n"
                "from .near import NEAR\n"
                "if TYPE_CHECKING:\n"
                "    from pkg.only_typed import Typed\n"
                "def later():\n"
                "    from pkg.lazy import LAZY\n"
                "    return LAZY\n",
            )
            _write(self.code / "pkg" / "graph" / "near.py", "NEAR = 1\n")
            _write(self.code / "pkg" / "shared" / "__init__.py", "")
            _write(self.code / "pkg" / "shared" / "names.py", "from pkg.deep.leaf import LEAF\n")
            _write(self.code / "pkg" / "shared" / "helper.py", "HELP = 1\n")
            _write(self.code / "pkg" / "shared" / "reader.py", "def read():\n    pass\n")
            _write(self.code / "pkg" / "deep" / "__init__.py", "")
            _write(self.code / "pkg" / "deep" / "leaf.py", "LEAF = 1\n")
            _write(self.code / "pkg" / "lazy.py", "LAZY = 1\n")
            _write(self.code / "pkg" / "only_typed.py", "class Typed:\n    pass\n")
            _write(self.code / "pkg" / "unused.py", "UNUSED = 1\n")
            self.imported = _named(self.code, ImportedModules(self.code).of_files([self.graph]))

        with after.all:
            shutil.rmtree(self.code, ignore_errors=True)

        with it("should hold a module imported by its dotted name"):
            expect(self.imported).to(contain("pkg/shared/names.py"))

        with it("should hold a module imported from its package by name"):
            expect(self.imported).to(contain("pkg/shared/helper.py"))

        with it("should hold a module imported relative to the importing one"):
            expect(self.imported).to(contain("pkg/shared/reader.py"))

        with it("should hold a module beside the importing one"):
            expect(self.imported).to(contain("pkg/graph/near.py"))

        with it("should hold a module imported only inside a function, which a build may still run"):
            expect(self.imported).to(contain("pkg/lazy.py"))

        with it("should hold what an imported module imports in turn"):
            expect(self.imported).to(contain("pkg/deep/leaf.py"))

        with it("should hold the package of each module imported"):
            expect(self.imported).to(contain("pkg/shared/__init__.py"))

        with it("should hold the files it started from"):
            expect(self.imported).to(contain("pkg/graph/graph.py"))

        with it("should leave out a module imported only for type checking, which never runs"):
            expect(self.imported).not_to(contain("pkg/only_typed.py"))

        with it("should leave out a module nothing imports"):
            expect(self.imported).not_to(contain("pkg/unused.py"))

        with it("should leave out the standard library and installed packages"):
            expect([name for name in self.imported if not name.startswith("pkg/")]).to(equal([]))

    with context("of a module that does not parse"):
        with before.all:
            self.code = Path(SPEC_FOLDERS.made(prefix="imported-modules-"))
            self.broken = _write(self.code / "pkg" / "broken.py", "def broken(:\n")

        with after.all:
            shutil.rmtree(self.code, ignore_errors=True)

        with it("should still hold the module, whose change is a change to the code"):
            expect(_named(self.code, ImportedModules(self.code).of_files([self.broken]))).to(equal(["pkg/broken.py"]))
