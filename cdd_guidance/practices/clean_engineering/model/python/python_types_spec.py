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
