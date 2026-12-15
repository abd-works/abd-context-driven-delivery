"""A class added to a module or a package by its folder (``module.new_class``): in code, in a file named for it or in one
that declares no class yet, and on the model document that describes the folder (card 1e5640d04bbb)."""

from expects import be_empty, contain, equal, expect, have_keys
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.whiteboard.whiteboard_class_model import WhiteboardCleanEngineeringModel

_CARD, _MODEL = "shop/.context/module-context.md", "shop/.context/shop-model.md"
_LEDGER = '\n\nclass Ledger:\n    """Keeps what was sold."""\n\n    pass\n'
_LEDGER_CARD = "\n## Ledger\n\nKeeps what was sold.\n"
_FILES = {
    _CARD: "# shop\n\n- **Purpose:** Sells.\n",
    _MODEL: "# shop\n\n## Till\n\nTakes money.\n\n------\n+ open: bool\n",
    "shop/till.py": "class Till:\n    open: bool = False\n",
    "shop/rates.py": '"""What each rate is."""\n\nRATE = 2\n',
    "shop/parts/__init__.py": "",
}


class _Added:
    """The project once a class called Ledger is added to the shop, or to the folder at path."""

    def __init__(self, files: dict[str, str | None] | None = None, tool: str = "module.new_class", file: str = _CARD, path: str = "shop", is_read: bool = True, formats: tuple[str, ...] = ("markdown", "python"), **given: object) -> None:
        held = {name: text for name, text in {**_FILES, **(files or {})}.items() if text is not None}
        self.project = EditedProject(held, formats, is_read=is_read)
        self.refusal = ""
        try:
            self.answer = self.project.call(tool, file=file, read_path=path, **{"name": "Ledger", "description": "Keeps what was sold.", **given})
        except Exception as refused:  # noqa: BLE001 - the examples ask what it is refused with
            self.refusal = f"{type(refused).__name__}: {refused}"
        self.texts = self.project.texts
        self.written = {name: text for name, text in self.texts.items() if text != held.get(name)}
        self.differences = self.project.differences if not self.refusal else None


with description("a class added to a module"):
    with before.all:
        self.added = _Added()

    with after.all:
        projects_closed()

    with it("should be declared in a file of the module named for it, its description its doc comment"):
        expect(self.added.texts["shop/ledger.py"]).to(equal(_LEDGER.lstrip()))

    with it("should have a card at the end of the module's model document"):
        expect(self.added.texts[_MODEL]).to(equal(_FILES[_MODEL] + _LEDGER_CARD))

    with it("should be answered at the path its code gives it"):
        expect(self.added.answer).to(have_keys(name="Ledger", read_path="shop/ledger"))

    with it("should be held by the graph as a fresh read of the files holds it, and no other file be written"):
        expect((self.added.differences, sorted(self.added.written))).to(equal((set(), [_MODEL, "shop/ledger.py"])))

    with context("as the first call on a graph that has read only names"):
        with before.all:
            self.another = _Added(is_read=False)

        with it("should be written the same"):
            expect(self.another.written).to(equal(self.added.written))

    with context("whose file is one that declares no class yet"):
        with before.all:
            self.after_rates = _Added(code_file="rates.py")
            self.in_empty = _Added({"shop/ledger.py": ""})

        with it("should go after what the file holds"):
            expect(self.after_rates.texts["shop/rates.py"]).to(equal(_FILES["shop/rates.py"] + _LEDGER))

        with it("should be all an empty file holds"):
            expect(self.in_empty.texts["shop/ledger.py"]).to(equal(_LEDGER.lstrip()))

        with it("should be held by the graph as a fresh read of the files holds it"):
            expect([*self.after_rates.differences, *self.in_empty.differences]).to(be_empty)

    with context("whose card is written already, before its code"):
        with before.all:
            self.another = _Added({_MODEL: _FILES[_MODEL] + _LEDGER_CARD})

        with it("should be declared in code and its card left as it is"):
            expect((sorted(self.another.written), self.another.differences)).to(equal((["shop/ledger.py"], set())))

    with context("of a module no model document describes"):
        with before.all:
            self.another = _Added({_MODEL: None})

        with it("should be declared in code alone"):
            expect((sorted(self.another.written), self.another.differences)).to(equal((["shop/ledger.py"], set())))

    with context("of a module with no code yet"):
        with before.all:
            self.another = _Added({"shop/till.py": None, "shop/rates.py": None, "shop/parts/__init__.py": None})

        with it("should have its card alone"):
            expect((self.another.written, self.another.differences)).to(equal(({_MODEL: _FILES[_MODEL] + _LEDGER_CARD}, set())))

    with context("of a module written in TypeScript"):
        with before.all:
            self.another = _Added({"shop/till.py": None, "shop/rates.py": None, "shop/parts/__init__.py": None, "shop/till.ts": "export class Till {\n}\n"}, formats=("markdown", "typescript"), name="NightLedger")

        with it("should be declared in a file named for it as scripts are named"):
            expect(self.another.texts["shop/night-ledger.ts"]).to(contain("export class NightLedger"))

    with context("of a package"):
        with before.all:
            self.another = _Added(tool="package.new_class", file="shop/parts", path="shop/parts")

        with it("should be in the package's folder, its card on the model document of the module above"):
            expect((sorted(self.another.written), self.another.differences)).to(equal(([_MODEL, "shop/parts/ledger.py"], set())))


with description("a class that cannot be added to a module"):
    with before.all:
        self.taken = _Added(name="Till")
        self.no_name = _Added(name="two words")
        self.elsewhere = _Added(code_file="desk/ledger.py")
        self.no_code = _Added(code_file="ledger.txt")
        self.broken = _Added({"shop/ledger.py": "def sold(:\n"})

    with after.all:
        projects_closed()

    with it("should be refused with every file as it was"):
        expect([each.written for each in (self.taken, self.no_name, self.elsewhere, self.no_code, self.broken)]).to(equal([{}] * 5))

    with it("should say why"):
        expect(self.taken.refusal).to(contain("ClassNotAddable: no class Till can be added to shop: shop/till.py declares it already"))
        expect(self.no_name.refusal).to(contain("two words is no class's name"))
        expect(self.elsewhere.refusal).to(contain("desk/ledger.py is no file of shop"))
        expect(self.no_code.refusal).to(contain("ledger.txt is no code file"))
        expect(self.broken.refusal).to(contain("shop/ledger.py cannot be read"))


with description("a class added to a module whose model document has drawings beside it"):
    with before.all:
        model = MarkdownCleanEngineeringModel().parse(_FILES[_MODEL])
        drawings = {"shop/.context/shop-model.drawio": DrawIOCleanEngineeringModel().render(model), "shop/.context/shop-model.whiteboard": WhiteboardCleanEngineeringModel().render(model)}
        self.added = _Added(drawings, formats=("markdown", "python", "drawio", "whiteboard"))

    with after.all:
        projects_closed()

    with it("should be drawn in each"):
        expect([self.added.texts[f"shop/.context/shop-model.{each}"].count("Ledger") > 0 for each in ("drawio", "whiteboard")]).to(equal([True, True]))
