"""The folder a project's file reads the module of an import from: the project's own, `src/`, a fixture's, or that of a
package beside its tests (card e8ba6f4fecb3)."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from space.session.spec_support.spec_folders import SPEC_FOLDERS

from cdd_guidance.practices.source_code import ClassReference, ImportRoots

_IMPORTED = "from shop.ledger import Ledger\n"
_SOURCE = {"src/shop/ledger.py": "class Ledger: ...\n", "src/shop/desk.py": _IMPORTED, "tests/test_ledger.py": _IMPORTED}


with description("the folder an import is read from"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="spec-"))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("in a project that keeps its code in src"):
        with before.each:
            self.roots = _roots(self.root, _SOURCE)

        with it("should be src for a file in it"):
            expect(self.roots.root_of("shop/ledger", "src/shop/desk.py")).to(equal("src/"))

        with it("should be src for a test outside it"):
            expect(self.roots.root_of("shop/ledger", "tests/test_ledger.py")).to(equal("src/"))

        with it("should be the project's own for a module that is in no folder"):
            expect(self.roots.root_of("expects", "tests/test_ledger.py")).to(equal(""))

        with it("should put the files a reference may name under src"):
            expect(self.roots.files_of(ClassReference("shop/ledger", "Ledger"), "src/shop/desk.py")[0]).to(equal("src/shop/ledger.py"))

        with it("should be src for the modules beside a file"):
            expect(self.roots.own_root_of("src/shop/ledger.py")).to(equal("src/"))

        with it("should be src for a package whose files import each other by dots alone"):
            by_dots = _roots(self.root, {"lib/src/shop/__init__.py": "from .ledger import Ledger\n", "lib/src/shop/ledger.py": "", "lib/src/shop/till/__init__.py": "from ..ledger import Ledger\n"})
            expect([by_dots.own_root_of(f"lib/src/shop/{file}") for file in ("ledger.py", "till/__init__.py")]).to(equal(["lib/src/"] * 2))

        with it("should name a file by each module that reaches it, its path from the project among them"):
            expect(self.roots.modules_of("src/shop/ledger.py", "tests/test_ledger.py")).to(equal({"src/shop/ledger": "", "shop/ledger": "src/"}))

    with context("in a project that names src itself in its imports"):
        with before.each:
            self.roots = _roots(self.root, {"src/shop/ledger.py": "", "src/shop/desk.py": "from src.shop.ledger import Ledger\n"})

        with it("should be the project's own"):
            expect((self.roots.root_of("src/shop/ledger", "src/shop/desk.py"), self.roots.own_root_of("src/shop/ledger.py"))).to(equal(("", "")))

    with context("in a project whose own package is called as one from outside"):
        with before.each:
            self.roots = _roots(self.root, {"harness/mcp/server.py": "", "harness/mcp/lane.py": "from harness.mcp.server import Lane\n", "scripts/run.py": "from mcp.server import Server\n"})

        with it("should not be the folder of that package, which the project's files import by its name"):
            expect((self.roots.root_of("mcp/server", "harness/mcp/lane.py"), self.roots.root_of("mcp/server", "scripts/run.py"))).to(equal(("", "")))

    with context("in a project that holds several packages, each with its own src"):
        with before.each:
            held = {f"{package}/{file}": text for package in ("a", "b") for file, text in _SOURCE.items()}
            self.roots = _roots(self.root, {**held, "use.py": _IMPORTED})

        with it("should be the src of the package a test is in"):
            expect(self.roots.root_of("shop/ledger", "b/tests/test_ledger.py")).to(equal("b/src/"))

        with it("should be the project's own for a file outside both, which may mean either"):
            expect(self.roots.root_of("shop/ledger", "use.py")).to(equal(""))

    with context("in a project with a module called as one of Python's"):
        with before.each:
            self.roots = _roots(self.root, {"src/shop/queue.py": "", "src/queue.py": "", "src/shop/desk.py": "from queue import Queue\n"})

        with it("should be the project's own, so the import means Python's"):
            expect(self.roots.root_of("queue", "src/shop/desk.py")).to(equal(""))

    with context("for a script that imports a package by its name"):
        with before.each:
            self.roots = _roots(self.root, {"web/react.ts": "", "web/app/view.ts": "import { Node } from 'react';\n"})

        with it("should be the project's own, so a file of that name is not the package"):
            expect(self.roots.root_of("react", "web/app/view.ts")).to(equal(""))


def _roots(root: Path, files: dict[str, str]) -> ImportRoots:
    for file, text in files.items():
        (root / file).parent.mkdir(parents=True, exist_ok=True)
        (root / file).write_text(text, encoding="utf-8")
    return ImportRoots(root)
