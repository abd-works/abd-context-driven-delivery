"""The work a code read repeats, counted (ryder-05): a first load of this repository asked the owner of every
constructor the code declares for each class it looked up, worked out each property fact twice, and walked a file's
imports again for each member it looked for. Each question below is asked of a code read with many classes, and the
work counted is the work that grows with the code rather than with the question."""

import shutil
from pathlib import Path

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph, Node
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.source_code.script_imports import ClassReference
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CLASSES = 40


def _shop() -> str:
    return "".join(f"class Item{index}:\n    def __init__(self) -> None:\n        self.price = {index}\n\n    def total(self) -> int:\n        return self.price\n\n\n" for index in range(_CLASSES))


_TILL = "from shop.items import Item0, Item1, Item2\n\n\nclass Till:\n    def ring(self, item: Item0) -> int:\n        return item.total()\n"


class Counted:
    """Counts each call of one method of a class while it is in place; put back on leaving."""

    def __init__(self, owner: type, name: str, counts=lambda *arguments: True) -> None:
        self._owner, self._name, self._counts = owner, name, counts
        self._original = owner.__dict__[name]
        self.calls = 0

    def __enter__(self) -> "Counted":
        original, counted = self._original, self
        if isinstance(original, property):
            def read(this):
                counted.calls += 1
                return original.fget(this)
            setattr(self._owner, self._name, property(read))
        else:
            def call(this, *arguments, **named):
                if counted._counts(*arguments):
                    counted.calls += 1
                return original(this, *arguments, **named)
            setattr(self._owner, self._name, call)
        return self

    def __exit__(self, *failure) -> None:
        setattr(self._owner, self._name, self._original)


with description("a code read of many classes") as self:

    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())
        (self.folder / "shop").mkdir()
        (self.folder / "shop" / "items.py").write_text(_shop(), encoding="utf-8")
        (self.folder / "shop" / "till.py").write_text(_TILL, encoding="utf-8")
        graph = Graph()
        graph.load_files(str(self.folder), ["clean_engineering"], ["shop"])
        self.index = graph.practices.named("clean_engineering").reading.code_index
        self.item = self.index.classes_named("Item7")[0]

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("asked for one class's constructor"):

        with before.all:
            with Counted(Node, "get_fact", lambda key, *rest: key == "owner") as owners:
                self.found = self.index.constructors_of(self.item)
            self.owners_read = owners.calls

        with it("should answer the class's own constructor"):
            expect([(member.name, member.get_fact("owner")) for member in self.found]).to(equal([("__init__", "Item7")]))

        with it("should read the owner of the class's own operations alone, not of every constructor the code declares"):
            expect(self.owners_read).to(be_below(3))

    with context("asked an operation's owner as a fact"):

        with it("should work the owner out once"):
            operation = next(member for member in self.index.members_named("total") if member.get_fact("owner") == "Item3")
            with Counted(Operation, "owner") as worked:
                operation.get_fact("owner")
            expect(worked.calls).to(equal(1))

    with context("whose file is asked many times which files it imports"):

        with it("should follow each of the file's imports once"):
            till = self.index.file("shop/till.py")
            with Counted(ClassReference, "files") as followed:
                for _ in range(20):
                    till.imported_files_of()
                    till.imported_files_of("Item1")
            expect(followed.calls).to(be_below(4))
