"""A class is written in every format the class model is rendered in (code, JSON, a draw.io diagram, a whiteboard and a
markdown model document) by its name alone, and read back from each by that name: its path is its module and its name,
so no format carries an identity mark for it."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel, Module, OoadClass
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.json.json_class_model import JsonCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.python.python_class_model import PythonCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.typescript.typescript_class_model import TypeScriptCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.whiteboard.whiteboard_class_model import WhiteboardCleanEngineeringModel


def _ledger_model() -> CleanEngineeringModel:
    """One module holding Ledger and Entry."""
    ledger = OoadClass(name="Ledger", sequential_order=1)
    ledger.properties = [Property(name="balance", type_hint="int")]
    ledger.operations = [Operation.from_signature("record(entry: str): str")]
    entry = OoadClass(name="Entry", sequential_order=2)
    entry.properties = [Property(name="amount", type_hint="int")]
    module = Module(name="ledger", sequential_order=1)
    module.classes = [ledger, entry]
    model = CleanEngineeringModel(name="Shop", sequential_order=1)
    model.modules = [module]
    return model


def _names(model) -> list:
    return [oclass.name for module in model.modules for oclass in module.classes]


_NAMES = ["Ledger", "Entry"]


with description("a class written in each format of the class model"):
    with context("that is written as JSON"):
        with before.all:
            self.text = JsonCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should write no identity for the class"):
            expect(self.text).not_to(contain('"identity"'))

        with it("should read back each class by its name"):
            expect(_names(JsonCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_NAMES))

    with context("that is written as Python"):
        with before.all:
            self.text = PythonCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should write the class's declaration with no identity comment"):
            expect(self.text).to(contain("class Ledger:\n"))

        with it("should read back each class by its name"):
            expect(_names(PythonCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_NAMES))

    with context("that is written as TypeScript"):
        with before.all:
            self.text = TypeScriptCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should write the class's declaration with no identity comment"):
            expect(self.text).to(contain("class Ledger {\n"))

        with it("should read back each class by its name"):
            expect(_names(TypeScriptCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_NAMES))

    with context("that is drawn in draw.io"):
        with before.all:
            self.text = DrawIOCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should draw no identity on the class's card"):
            expect(self.text).not_to(contain("cdd_id"))

        with it("should read back each class by its name"):
            expect(_names(DrawIOCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_NAMES))

    with context("that is drawn on a whiteboard"):
        with before.all:
            self.text = WhiteboardCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should read back each class by its name"):
            expect(_names(WhiteboardCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_NAMES))

    with context("that is written as a markdown model document from another format"):
        with it("should write the class's heading with no identity mark"):
            written = MarkdownCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())
            expect(written).not_to(contain("<!-- id:"))
