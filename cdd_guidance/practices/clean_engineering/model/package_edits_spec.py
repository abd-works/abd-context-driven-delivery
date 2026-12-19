"""A package, a folder of code with no module card, added, renamed, moved and taken away by a node tool, on a small shop:
its folder, every import, link and setting that names it, and the graph (card 456322f0d755)."""

from typing import Any

from expects import be_empty, contain, end_with, equal, expect, have_keys, start_with
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_CARD = ".context/module-context.md"
_SHOP = {
    "README.md": "# Shop\n\nRead [the parts](shop/parts/parts.md), or look in shop/parts yourself.\n",
    f"shop/{_CARD}": "# shop\n\n- **Purpose:** Sell things.\n- **Dependencies (one-way):** desk\n",
    "shop/__init__.py": "",
    "shop/till.py": "from shop.parts.bolt import Bolt\nfrom .parts import bolt\n\n\nclass Till:\n    bolt: Bolt\n",
    "shop/parts/__init__.py": "",
    "shop/parts/bolt.py": "from ..coin import Coin\nfrom .small.nut import Nut\n\n\nclass Bolt:\n    nut: Nut\n\n    def price(self) -> Coin:\n        return Coin()\n",
    "shop/parts/parts.md": "# Parts\n",
    "shop/parts/small/nut.py": "class Nut:\n    size: int = 0\n",
    "shop/coin.py": "class Coin:\n    value: int = 0\n",
    f"desk/{_CARD}": "# desk\n\n- **Purpose:** Serve people.\n",
    "desk/clerk.py": "class Clerk:\n    name: str = ''\n",
}
_IN_SRC = {f"src/{file}": text for file, text in _SHOP.items() if file != "README.md"}
# A package that nothing is in but the file that opens it and a page of notes.
_SPARE = {"shop/spare/__init__.py": '"""Spare parts."""\n', "shop/spare/notes.md": "# Notes\n", "plan.md": "# Plan\n\nFill shop/spare.\n"}
_SHOP_MODEL, _DESK_MODEL = "shop/.context/shop-model.md", "desk/.context/desk-model.md"
# The shop with a model document for each module, the shop's holding the cards of its package's classes.
_CARDED = {
    **_SHOP,
    "README.md": "# Shop\n\nRead [the bolt](shop/.context/shop-model.md#bolt).\n\nLook in shop/parts.\n",
    _SHOP_MODEL: "# shop\n\n## Bolt\n\nHolds things for a [Till](#till) with a [Nut](#nut).\n\n------\n+ price() -> Coin\n\n## Till\n\nTakes money.\n\n------\n+ bolt: [Bolt](#bolt)\n\n## Nut\n\nTurns.\n",
    _DESK_MODEL: "# desk\n\n## Clerk\n\nServes. Uses [Bolt](../../shop/.context/shop-model.md#bolt).\n\n------\n+ name: str\n",
    "shop/.context/shop-model.drawio": "<mxfile/>\n",
}
_FORMATS = ("markdown", "python")


def _edited(files: dict[str, str], tool: str, folder: str, is_read: bool = True, **arguments: str) -> tuple[EditedProject, dict[str, Any]]:
    """The project of files once tool is called on the module or package in folder, and the answer."""
    project = EditedProject(files, _FORMATS, is_read)
    return project, project.call(tool, file=folder, read_path=folder.removeprefix("src/"), **arguments)


def _refused(files: dict[str, str], tool: str, folder: str = "shop/parts", **arguments: str) -> str:
    """What the call is refused with, and that a file changed when one did."""
    project = EditedProject({**_SHOP, **files}, _FORMATS)
    was = project.texts
    told = project.refusal(tool, file=folder, read_path=folder, **arguments)
    return told if project.texts == was else f"{told}, and a file changed"


def _stopped_at(file: str) -> EditedProject:
    """The shop once the move of its parts was refused as the system would not write file."""
    project = EditedProject(_SHOP, _FORMATS)
    with project.refusing(file):
        project.refusal("package.move_under", file="shop/parts", read_path="shop/parts", parent="desk")
    return project


with description("a package moved"):
    with before.all:
        self.moves = {is_read: _edited(_SHOP, "package.move_under", "shop/parts", is_read, parent="desk") for is_read in (True, False)}
        self.project, self.answer = self.moves[True]
        self.texts, self.difference = self.project.texts, self.project.differences

    with after.all:
        projects_closed()

    with it("takes its whole folder along"):
        expect(self.texts).to(have_keys("desk/parts/__init__.py", "desk/parts/bolt.py", "desk/parts/parts.md", "desk/parts/small/nut.py"))
        expect([file for file in self.texts if file.startswith("shop/parts")]).to(be_empty)

    with it("is answered at the place it went to, with each line that still names the old one"):
        expect((self.answer["file"], self.answer["read_path"], self.answer["mentions_left"])).to(equal(("desk/parts", "desk/parts", ["README.md line 3"])))

    with it("is imported and linked from there, and goes on reading what it read"):
        expect(self.texts["shop/till.py"]).to(start_with("from desk.parts.bolt import Bolt\nfrom desk.parts import bolt\n"))
        expect(self.texts["desk/parts/bolt.py"]).to(start_with("from shop.coin import Coin\nfrom .small.nut import Nut\n"))
        expect(self.texts["README.md"]).to(contain("(desk/parts/parts.md)"))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)

    with it("writes the same files as the first call of a server that read no file"):
        expect(self.moves[False][0].texts).to(equal(self.texts))


with description("a package moved whose classes have their cards in the model document of the module it leaves"):
    with before.all:
        self.moves = {is_read: _edited(_CARDED, "package.move_under", "shop/parts", is_read, parent="desk") for is_read in (True, False)}
        self.project, self.answer = self.moves[True]
        self.texts, self.difference = self.project.texts, self.project.differences
        self.renamed = _edited(_CARDED, "package.rename", "shop/parts", name="pieces")[0].texts
        undescribed = {file: text for file, text in _CARDED.items() if file != _DESK_MODEL}
        self.refused = _refused(undescribed, "package.move_under", parent="desk")

    with after.all:
        projects_closed()

    with it("has each card in the model document of the module it goes under, and no other"):
        expect(self.texts[_SHOP_MODEL]).to(equal("# shop\n\n## Till\n\nTakes money.\n\n------\n+ bolt: [Bolt](../../desk/.context/desk-model.md#bolt)\n"))
        expect(self.texts[_DESK_MODEL]).to(end_with("+ name: str\n\n## Bolt\n\nHolds things for a [Till](../../shop/.context/shop-model.md#till) with a [Nut](#nut).\n\n------\n+ price() -> Coin\n\n## Nut\n\nTurns.\n"))

    with it("has each link to a card lead to it"):
        expect(self.texts[_DESK_MODEL]).to(contain("Uses [Bolt](#bolt)."))
        expect(self.texts["README.md"]).to(contain("[the bolt](desk/.context/desk-model.md#bolt)"))

    with it("tells each drawing that still shows one"):
        expect(self.answer["mentions_left"]).to(equal(["shop/.context/shop-model.drawio shows a card that moved; draw it again", "README.md line 5"]))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)

    with it("writes the same files as the first call of a server that read no file"):
        expect(self.moves[False][0].texts).to(equal(self.texts))

    with it("keeps its cards where they are when it stays in the module"):
        expect({file: self.renamed[file] for file in (_SHOP_MODEL, _DESK_MODEL)}).to(equal({file: _CARDED[file] for file in (_SHOP_MODEL, _DESK_MODEL)}))

    with it("is refused when no model document describes where it goes"):
        expect(self.refused).to(contain("no model document describes desk/parts; write one there first"))


with description("a package renamed"):
    with before.all:
        self.project, self.answer = _edited(_SHOP, "package.rename", "shop/parts", name="pieces")
        self.texts, self.difference = self.project.texts, self.project.differences
        self.in_src = _edited(_IN_SRC, "package.rename", "src/shop/parts", name="pieces")[0].texts

    with after.all:
        projects_closed()

    with it("is imported and linked by its new name, beside where it was"):
        expect((self.answer["file"], self.answer["read_path"])).to(equal(("shop/pieces", "shop/pieces")))
        expect(self.texts["shop/till.py"]).to(start_with("from shop.pieces.bolt import Bolt\nfrom shop.pieces import bolt\n"))
        expect(self.texts["README.md"]).to(contain("(shop/pieces/parts.md)"))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)

    with it("is imported as its project names it where the code is in src"):
        expect(self.in_src["src/shop/till.py"]).to(start_with("from shop.pieces.bolt import Bolt\nfrom shop.pieces import bolt\n"))


with description("a package added"):
    with before.all:
        self.project, self.answer = _edited(_SHOP, "module.new_package", "shop", name="stock", description='Counts what is "there"')
        self.texts = self.project.texts
        self.inside = self.project.call("package.new_package", file="shop/stock", read_path="shop/stock", name="shelf")
        self.difference = self.project.differences
        scripts = {f"app/{_CARD}": "# app\n\n- **Purpose:** Show it.\n", "app/shown.ts": "export class Shown {}\n"}
        self.script = EditedProject(scripts, ("markdown", "typescript"))
        self.script.call("module.new_package", file="app", read_path="app", name="parts-shown", description="Shows parts.")

    with after.all:
        projects_closed()

    with it("is a folder with the one file that opens it, which says what it is for"):
        expect({file: text for file, text in self.texts.items() if file not in _SHOP}).to(equal({"shop/stock/__init__.py": '"""Counts what is "there\\""""\n'}))

    with it("is answered at its folder, and one added in it at its own"):
        expect([(each["file"], each["read_path"]) for each in (self.answer, self.inside)]).to(equal([("shop/stock", "shop/stock"), ("shop/stock/shelf", "shop/stock/shelf")]))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)

    with it("is opened by a script among scripts"):
        expect(self.script.texts["app/parts-shown/index.ts"]).to(equal("/** Shows parts. */\nexport {};\n"))


with description("a package another tool wrote after the graph read the project"):
    with before.all:
        # Files an overlay's node tools write, as a hand edit does, after every file of the project was read (card
        # f9aae68cb36b): the package is found by its folder, as by the file a show names.
        self.project = EditedProject(_SHOP, _FORMATS)
        written = {"shop/tools/__init__.py": "", "shop/tools/overlay.py": "class Overlay:\n    size: int = 0\n"}
        for file, text in written.items():
            (self.project.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.project.root / file).write_text(text, encoding="utf-8", newline="\n")
        self.shown = self.project.refusal("package.show", file="shop/tools", read_path="shop/tools")
        self.added = self.project.refusal("package.new_class", file="shop/tools", read_path="shop/tools", name="Typing", code_file="overlay.py")
        self.member = self.project.refusal("ooad-class.new_member", file="shop/tools/overlay.py", read_path="shop/tools/typing", declaration="typed(name: str): bool")
        self.texts = self.project.texts

    with after.all:
        projects_closed()

    with it("is found by its folder"):
        expect(self.shown).to(equal(""))

    with it("takes a class in a file of its own, and the class a member"):
        expect((self.added, self.member)).to(equal(("", "")))
        expect(self.texts["shop/tools/overlay.py"]).to(contain("class Typing:", "def typed(self, name: str) -> bool:"))


with description("a package taken away"):
    with before.all:
        self.project, self.answer = _edited({**_SHOP, **_SPARE}, "package.remove", "shop/spare")
        self.texts, self.difference = self.project.texts, self.project.differences

    with after.all:
        projects_closed()

    with it("takes the file that opens it alone, and tells what stays"):
        expect(self.texts).to(equal({file: text for file, text in {**_SHOP, **_SPARE}.items() if file != "shop/spare/__init__.py"}))
        expect((self.answer["files_left"], self.answer["mentions_left"])).to(equal((["shop/spare/notes.md"], ["plan.md line 3"])))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)


with description("a package edit that cannot be made"):
    with after.all:
        projects_closed()

    with context("added"):
        with before.all:
            self.told = {name: _refused({}, "module.new_package", "shop", name=name) for name in ("parts", "a-b", "class", "till", "a/b")}

        with it("is refused where code is, and by a name Python cannot import, with every file as it was"):
            expect(self.told).to(equal({
                "parts": "PackageNotAddable: no package can be added at shop/parts: it is a package already: it holds __init__.py",
                "a-b": "PackageNotAddable: no package can be added at shop/a-b: Python cannot import a package called a-b; give a name of letters, digits and _, no word of Python's own",
                "class": "PackageNotAddable: no package can be added at shop/class: Python cannot import a package called class; give a name of letters, digits and _, no word of Python's own",
                "till": "PackageNotAddable: no package can be added at shop/till: till.py is there, and Python would read the folder in its place",
                "a/b": "PackageNotAddable: no package can be added at shop/a/b: 'a/b' is not the name of one folder; give a name of letters, digits, _ and -",
            }))

    with context("taken away"):
        with before.all:
            self.code = _refused({}, "package.remove")
            self.imported = _refused({**_SPARE, "desk/bell.py": "from shop import spare\n\nprint(spare)\n"}, "package.remove", "shop/spare")

        with it("is refused while it holds code, which is named, and while code imports it"):
            expect(self.code).to(contain("its folder holds code, shop/parts/bolt.py, shop/parts/small/nut.py; move or delete the code first"))
            expect(self.imported).to(equal("PackageNotRemovable: shop/spare cannot be removed: desk/bell.py imports it; take that out first"))

    with context("moved or renamed"):
        with before.all:
            self.within = _refused({}, "package.move_under", parent="shop/parts/small")
            self.taken = _refused({}, "package.rename", name="coin")
            self.holding = _refused({f"shop/parts/small/{_CARD}": "# shop/parts/small\n\n- **Purpose:** Hold nuts.\n"}, "package.move_under", parent="desk")

        with it("is refused within itself, where a file of its name is, and while it holds a module"):
            expect(self.within).to(contain("that is inside itself"))
            expect(self.taken).to(contain("already holds"))
            expect(self.holding).to(contain("it holds shop/parts/small, which drawings show; make shop/parts a module first"))

    with context("whose move the system stops half way"):
        with before.all:
            self.project = _stopped_at("shop/till.py")
            self.texts, self.difference = self.project.texts, self.project.differences

        with it("is put back, on the disk and on the graph"):
            expect(self.texts).to(equal(_SHOP))
            expect(self.difference).to(be_empty)
