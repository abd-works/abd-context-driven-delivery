import shutil
import tempfile
from pathlib import Path

from mamba import description, context, it, before, after
from expects import expect, contain

from cdd_guidance.practices.clean_engineering.reading.receiver_causes import OutsideImports

IMPORTS_THE_TILL = "import shop.till\n"


with description("the imports of the code read"):
    with context("with two files that import one module from outside the code"):
        with before.each:
            self.root = Path(tempfile.mkdtemp(prefix="receiver-causes-"))
            self.imports = OutsideImports(lambda: self.root)
            self.imports.names_of("cart.py", IMPORTS_THE_TILL, False)
            # The module is written under the root after the first file asked, as a file the read has not named yet:
            # only a second question to the file system would find it.
            self.till = self.root / "shop" / "till.py"
            self.till.parent.mkdir()
            self.till.write_text("", encoding="utf-8")

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should ask the file system about the module once"):
            expect(self.imports.names_of("order.py", IMPORTS_THE_TILL, False)).to(contain("shop"))

        with context("that a read names a file the module may be"):
            with before.each:
                self.imports.forget_reaching([self.till])

            with it("should ask the file system about the module again"):
                expect(self.imports.names_of("order.py", IMPORTS_THE_TILL, False)).not_to(contain("shop"))
