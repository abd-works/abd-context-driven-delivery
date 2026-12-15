import shutil
from pathlib import Path
from unittest.mock import patch

from mamba import description, context, it, before, after
from expects import expect, contain, equal

from cdd_guidance.practices.clean_engineering.reading import receiver_causes
from cdd_guidance.practices.clean_engineering.reading.receiver_causes import OutsideImports
from cdd_guidance.practices.source_code import ImportRoots
from space.session.spec_support.spec_folders import SPEC_FOLDERS

IMPORTS_THE_TILL = "import shop.till\n"


with description("the imports of the code read"):
    with context("with two files that import one module from outside the code"):
        with before.each:
            self.root = Path(SPEC_FOLDERS.made(prefix="receiver-causes-"))
            self.roots = ImportRoots(self.root)
            self.imports = OutsideImports(lambda: self.roots)
            self.imports.names_of("cart.py", IMPORTS_THE_TILL, False)
            # The module is written under the root after the first file asked, as a file the read has not named yet:
            # only a second look at the folder would find it.
            self.till = self.root / "shop" / "till.py"
            self.till.parent.mkdir()
            self.till.write_text("", encoding="utf-8")

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should ask the file system about the module once"):
            expect(self.imports.names_of("order.py", IMPORTS_THE_TILL, False)).to(contain("shop"))

        with context("that a read names a file the module may be"):
            with before.each:
                self.roots = ImportRoots(self.root)
                self.imports.forget_reaching([self.till])

            with it("should ask the file system about the module again"):
                expect(self.imports.names_of("order.py", IMPORTS_THE_TILL, False)).not_to(contain("shop"))

    with context("that a read names a changed file of, while a read on another thread works out another file's"):
        with before.each:
            self.root = Path(SPEC_FOLDERS.made(prefix="receiver-causes-"))
            self.till = self.root / "shop" / "till.py"
            self.till.parent.mkdir()
            self.imports = OutsideImports(lambda: ImportRoots(self.root))
            reaches = receiver_causes._reaches

            def reached_as_another_reads(module: str, named: str) -> bool:
                self.imports.names_of("order.py", "import lamp.shade\n", False)
                return reaches(module, named)

            self.forget = lambda: self.imports.forget_reaching([self.till])
            self.read_meanwhile = patch.object(receiver_causes, "_reaches", reached_as_another_reads)

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should forget the names of a file that imports it from outside the code"):
            self.imports.names_of("cart.py", IMPORTS_THE_TILL, False)
            with self.read_meanwhile:
                self.forget()
            self.till.write_text("", encoding="utf-8")
            expect(self.imports.names_of("cart.py", IMPORTS_THE_TILL, False)).to(equal(frozenset()))

        with it("should ask the file system again about the module it was"):
            self.till.write_text("", encoding="utf-8")
            self.imports.names_of("cart.py", IMPORTS_THE_TILL, False)
            with self.read_meanwhile:
                self.forget()
            self.till.unlink()
            expect(self.imports.names_of("shelf.py", IMPORTS_THE_TILL, False)).to(contain("shop"))
