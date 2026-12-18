"""The names an edit of a Python class's members has the class read, which its file imports (card e8ba6f4fecb3), and
those it never imports (card 3558b4728417)."""

from mamba import description, context, it
from expects import be_empty, equal, expect

from cdd_guidance.practices.clean_engineering.model.python.python_types import PythonTypes

_APPENDING = ["class ChangeLog:", "    def append(self, change: int, before: int = 0) -> int:", "        return change if before >= 0 else 0"]


with description("the names a member edit has a Python class read"):
    with context("that takes off a parameter its body still reads"):
        with it("should import no name of that parameter"):
            after = ["class ChangeLog:", "    def append(self, change: int) -> int:", "        return change if before >= 0 else 0"]
            types = PythonTypes(_APPENDING, after, ["", "", *_APPENDING], "harness/graph/change_log.py")
            expect(types.names_to_import).to(be_empty)

        with it("should tell no name of it run as the file loads"):
            after = ["class ChangeLog:", "    def append(self, change: int) -> int:", "        return change if before >= 0 else 0"]
            expect(PythonTypes(_APPENDING, after, ["", "", *_APPENDING], "harness/graph/change_log.py").names_run).to(be_empty)

    with context("that gives a parameter a type the file does not import"):
        with it("should import that type"):
            after = ["class ChangeLog:", "    def append(self, change: NodeChange, before: int = 0) -> int:", "        return change if before >= 0 else 0"]
            types = PythonTypes(_APPENDING, after, ["", "", *_APPENDING], "harness/graph/change_log.py")
            expect(types.names_to_import).to(equal(["NodeChange"]))

    # Card 09de17709a21: a name another operation sets for itself hid the import this one needs.
    with context("that has an operation read a name another operation sets as its own"):
        with it("should tell that name run as the file loads"):
            before = ["class ChangeLog:", "    def append(self, change: int) -> int:", "        return change", "", "    def kept(self) -> int:", "        before = 0", "        return before"]
            after = ["class ChangeLog:", "    def append(self, change: int) -> int:", "        return change if before(change) else 0", "", "    def kept(self) -> int:", "        before = 0", "        return before"]
            expect(PythonTypes(before, after, ["", "", *before], "harness/graph/change_log.py").names_run).to(equal({"before"}))

    # Card 09de17709a21: ooad-class.new_member wrote the import of a name its annotations alone read as a block of its own,
    # in a file that imports such names under `if TYPE_CHECKING:`.
    with context("in a file that imports names for its type checks alone"):
        with it("should say the file keeps its type checks"):
            held = ["from typing import TYPE_CHECKING", "", "if TYPE_CHECKING:", "    from shop.ledger import Ledger", "", "", *_APPENDING]
            expect(PythonTypes(_APPENDING, _APPENDING, held, "harness/graph/change_log.py").keeps_type_checks).to(equal(True))
