"""The imports of a Python file once the package a folder holds is moved to another folder."""

import shutil
from pathlib import Path

from expects import equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.python.package_imports import ImportCannotFollow, PackageImports
from cdd_guidance.practices.source_code import ImportRoots
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _moved(text: str, file: str = "app.py", now: str = "app.py") -> str:
    return PackageImports(file, now, "shop/ledger", "shop/books/ledger").rewritten(text)


with description("the imports of a Python file once a package is moved"):
    with context("naming a module of the package"):
        with it("should name it where it is now"):
            expect(_moved("from shop.ledger.page import Page\nimport shop.ledger.page as page\n")).to(equal("from shop.books.ledger.page import Page\nimport shop.books.ledger.page as page\n"))

        with it("should leave an import of a package whose name only begins alike"):
            expect(_moved("from shop.ledgers import Page\n")).to(equal("from shop.ledgers import Page\n"))

    with context("naming the package beside another module"):
        with it("should import each from where it is"):
            expect(_moved("from shop import ledger, till\n")).to(equal("from shop import till\nfrom shop.books import ledger\n"))

    with context("in a file that moved with the package"):
        with it("should keep a relative import within it, and name in full a module it left behind"):
            expect(_moved("from .page import Page\nfrom ..till import Till\n", "shop/ledger/book.py", "shop/books/ledger/book.py")).to(equal("from .page import Page\nfrom shop.till import Till\n"))

    with context("naming the package by its whole name with no `as`"):
        with it("should be refused, naming the file and the line"):
            expect(lambda: _moved("import shop.ledger.page\n")).to(raise_error(ImportCannotFollow, "app.py line 1 imports shop.ledger.page by its whole name, which its other lines spell out; import the class from it first"))

    with context("directly in the folder its imports are read from"):
        with before.all:
            self.root = Path(SPEC_FOLDERS.made())
            for file in ("src/ledger/page.py", "src/ledger/book.py", "src/till.py", "src/desk.py"):
                (self.root / file).parent.mkdir(parents=True, exist_ok=True)
                (self.root / file).write_text("from ledger.page import Page\n" if file == "src/desk.py" else "", encoding="utf-8")

        with after.all:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should name it as a file beside it and one outside that folder do"):
            written = {file: PackageImports(file, file, "src/ledger", "src/books", ImportRoots(self.root)).rewritten("from ledger.page import Page\nfrom ledger import page\n") for file in ("src/desk.py", "tests/test_desk.py")}
            expect(written).to(equal({file: "from books.page import Page\nfrom books import page\n" for file in written}))

        with it("should have a file that moved name in full, from that folder, a module it left behind"):
            moved = PackageImports("src/ledger/book.py", "src/books/book.py", "src/ledger", "src/books", ImportRoots(self.root))
            expect(moved.rewritten("from ..till import Till\n")).to(equal("from till import Till\n"))
