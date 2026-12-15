"""The imports of a Python file once the package a folder holds is moved to another folder."""
from expects import equal, expect, raise_error
from mamba import context, description, it

from cdd_guidance.practices.clean_engineering.model.python.package_imports import ImportCannotFollow, PackageImports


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

        with it("should import it under both names a statement gives it"):
            expect(_moved("from shop import ledger, till, ledger as books\n")).to(equal("from shop import till\nfrom shop.books import ledger, ledger as books\n"))

        with it("should keep the comment a person wrote after it"):
            expect(_moved("from shop import ledger, till  # mine\n")).to(equal("from shop import till\nfrom shop.books import ledger  # mine\n"))

    with context("in a file that moved with the package"):
        with it("should keep a relative import within it, and name in full a module it left behind"):
            expect(_moved("from .page import Page\nfrom ..till import Till\n", "shop/ledger/book.py", "shop/books/ledger/book.py")).to(equal("from .page import Page\nfrom shop.till import Till\n"))

    with context("in a file of a package that gets another name where it is"):
        with it("should keep each relative import that reaches what it did, and name the package by its new name"):
            text = "from .page import Page\nfrom ..till import Till\nfrom .. import till\nfrom ..ledger.page import Page as Leaf\n"
            renamed = PackageImports("shop/ledger/book.py", "shop/accounts/book.py", "shop/ledger", "shop/accounts").rewritten(text)
            expect(renamed).to(equal(text.replace("..ledger.page", "shop.accounts.page")))

    with context("naming the package by its whole name with no `as`"):
        with it("should be refused, naming the file and the line"):
            expect(lambda: _moved("import shop.ledger.page\n")).to(raise_error(ImportCannotFollow, "app.py line 1 imports shop.ledger.page by its whole name, which its other lines spell out; import the class from it first"))

    with context("that its project reads from a folder such as src"):
        with it("should name it as the project does, the folder left out"):
            rewritten = PackageImports("src/shop/ledger/book.py", "src/desk/ledger/book.py", "src/shop/ledger", "src/desk/ledger", ("src",)).rewritten("from shop.ledger.page import Page\nfrom ..till import Till\n")
            expect(rewritten).to(equal("from desk.ledger.page import Page\nfrom shop.till import Till\n"))

        with it("should leave an import read from a folder inside the package as it is"):
            inside = PackageImports("tools/ledger/src/book.py", "tools/books/src/book.py", "tools/ledger", "tools/books", ("tools/ledger/src",))
            expect(inside.rewritten("from shop.page import Page\nfrom .till import Till\n")).to(equal("from shop.page import Page\nfrom .till import Till\n"))

        with it("should be refused when the package leaves that folder"):
            leaving = PackageImports("src/app.py", "src/app.py", "src/shop/ledger", "tools/ledger", ("src",))
            expect(lambda: leaving.rewritten("from shop.ledger.page import Page\n")).to(raise_error(ImportCannotFollow, "src/app.py imports shop.ledger.page by its name under src, which it would leave, so the import would name nothing"))

    with context("read through an import of a package above it"):
        with it("should be refused, naming the line that reads it"):
            expect(lambda: _moved("import shop\n\nprint(shop.ledger)\n")).to(raise_error(ImportCannotFollow, "app.py line 3 reads shop.ledger through its import of shop; import what it reads from the module it is in first"))
