"""What a source file documents, read on its own: the folder that holds the file counts its doc strings and comments
(``public_source_internal``), and a refresh after a start read and measured every class of 74 files to learn them, over a
second of the first check (card 2f5349326f11)."""

from expects import equal, expect, raise_error
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import UnreadableSource
from cdd_guidance.practices.clean_engineering.model.python.python_class_model import PythonCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.typescript.typescript_class_model import TypeScriptCleanEngineeringModel

_CART = '''"""The shop's cart."""

TILL = "# no comment"  # the till's number


class Cart:
    """What a buyer takes to the till."""

    def total(self) -> int:
        """The sum of its lines."""
        # each line once
        return 1


async def paid() -> bool:
    """Whether the till took it."""
    return True
'''


with description("what a source file documents, read on its own"):
    with context("in Python"):
        with before.each:
            self.read = PythonCleanEngineeringModel().documentation_in(_CART)

        with it("should be its doc strings, then its comments"):
            expect(self.read.split("\n")).to(equal([
                "The shop's cart.", "What a buyer takes to the till.", "Whether the till took it.", "The sum of its lines.", "# the till's number", "# each line once"]))

        with it("should be what the module read from the file documents"):
            expect(self.read).to(equal(PythonCleanEngineeringModel().parse(_CART).file_module().documentation))

        with it("should say that text which is no Python cannot be read, as a read of its classes does"):
            expect(lambda: PythonCleanEngineeringModel().documentation_in("class Cart(:\n")).to(raise_error(UnreadableSource))

    with context("in a language whose documentation no read takes"):
        with it("should be empty"):
            expect(TypeScriptCleanEngineeringModel().documentation_in("// the cart\nexport class Cart {}\n")).to(equal(""))
