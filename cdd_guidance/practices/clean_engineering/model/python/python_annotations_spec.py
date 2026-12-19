"""The annotations a Python class and its operations are written with, as the Clean Engineering reading keeps them: each
decorator's name with its arguments, so a pattern reads what an annotation says from the graph rather than parsing the
file again."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.python.python_class_model import PythonCleanEngineeringModel

_SHELF = '''@identity("shelf_file")
@language_adapter(language="typescript")
@agent_toolset
class Shelf:
    @mcp
    @command(name="mark-shelf")
    @tools.agent_tool
    def mark(self, note: str) -> str:
        return note

    def plain(self) -> None:
        pass
'''


def _class(text: str):
    return PythonCleanEngineeringModel().parse(text, "shelf.py").modules[0].classes[0]


with description("a Python class written with annotations") as self:
    with before.all:
        self.shelf = _class(_SHELF)

    with context("that annotates the class with and without arguments"):
        with it("should keep each annotation of the class in the order written"):
            expect([each["name"] for each in self.shelf.annotations]).to(equal(["identity", "language_adapter", "agent_toolset"]))

        with it("should keep an annotation's arguments"):
            expect(self.shelf.annotations[0]["arguments"]).to(equal(["shelf_file"]))

        with it("should keep an annotation's keyword arguments"):
            expect(self.shelf.annotations[1]["keywords"]).to(equal({"language": "typescript"}))

        with it("should still read a bare annotation as a stereotype alone"):
            expect(self.shelf.stereotypes).to(equal(["Agent Toolset"]))

    with context("that annotates an operation"):
        with it("should keep each annotation by its name, without the object it is read from"):
            mark = next(each for each in self.shelf.operations if each.name == "mark")
            expect([each["name"] for each in mark.annotations]).to(equal(["mcp", "command", "agent_tool"]))

        with it("should keep the keyword an operation's annotation names"):
            mark = next(each for each in self.shelf.operations if each.name == "mark")
            expect(mark.annotations[1]["keywords"]).to(equal({"name": "mark-shelf"}))

    with context("that leaves an operation unannotated"):
        with it("should keep no annotation"):
            plain = next(each for each in self.shelf.operations if each.name == "plain")
            expect(plain.annotations).to(equal([]))
