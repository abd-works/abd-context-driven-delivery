"""A class carries its identity into every format the class model is rendered in (code, JSON, a draw.io diagram and a
whiteboard) and is read back from each with it, so the class a document describes and the class its code, JSON or
drawing writes are known as one, through a rename."""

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
    """One module holding Ledger, which carries an identity, and Entry, which carries none."""
    ledger = OoadClass(name="Ledger", sequential_order=1)
    ledger.identity = "cl-4k2p9x"
    ledger.properties = [Property(name="balance", type_hint="int")]
    ledger.operations = [Operation.from_signature("record(entry: str): str")]
    entry = OoadClass(name="Entry", sequential_order=2)
    entry.properties = [Property(name="amount", type_hint="int")]
    module = Module(name="ledger", sequential_order=1)
    module.classes = [ledger, entry]
    model = CleanEngineeringModel(name="Shop", sequential_order=1)
    model.modules = [module]
    return model


def _identities(model) -> list:
    return [(oclass.name, oclass.identity) for module in model.modules for oclass in module.classes]


_CARRIED = [("Ledger", "cl-4k2p9x"), ("Entry", "")]


with description("a class that carries its identity"):
    with context("that is cloned"):
        with it("should carry the identity into the clone"):
            expect(_ledger_model().modules[0].classes[0].clone().identity).to(equal("cl-4k2p9x"))

    with context("that is written as JSON"):
        with before.all:
            self.text = JsonCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should write the identity as the class's identity"):
            expect(self.text).to(contain('"identity": "cl-4k2p9x"'))

        with it("should read back each class with the identity it was written with"):
            expect(_identities(JsonCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_CARRIED))

    with context("that is written as Python"):
        with before.all:
            self.text = PythonCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should comment the identity on the class's declaration"):
            expect(self.text).to(contain("class Ledger:  # id:cl-4k2p9x\n"))

        with it("should read back each class with the identity it was written with"):
            expect(_identities(PythonCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_CARRIED))

        with context("and renamed in the code"):
            with it("should read the renamed class with the identity it had"):
                renamed = PythonCleanEngineeringModel(name="", sequential_order=1).parse(self.text.replace("class Ledger:", "class Book:"))
                expect(_identities(renamed)[0]).to(equal(("Book", "cl-4k2p9x")))

    with context("that is written as TypeScript"):
        with before.all:
            self.text = TypeScriptCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should comment the identity on the class's declaration"):
            expect(self.text).to(contain("class Ledger {  // id:cl-4k2p9x\n"))

        with it("should read back each class with the identity it was written with"):
            expect(_identities(TypeScriptCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_CARRIED))

    with context("that is drawn in draw.io"):
        with before.all:
            self.text = DrawIOCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should read back each class with the identity it was drawn with"):
            expect(_identities(DrawIOCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_CARRIED))

    with context("that is drawn on a whiteboard"):
        with before.all:
            self.text = WhiteboardCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())

        with it("should read back each class with the identity it was drawn with"):
            expect(_identities(WhiteboardCleanEngineeringModel(name="", sequential_order=1).parse(self.text))).to(equal(_CARRIED))

    with context("that is written as a markdown model document from another format"):
        with it("should mark the class's heading with its identity"):
            written = MarkdownCleanEngineeringModel(name="", sequential_order=1).render(_ledger_model())
            expect(written).to(contain("Ledger <!-- id:cl-4k2p9x -->"))
