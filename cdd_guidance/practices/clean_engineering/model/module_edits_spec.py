"""A module moved under another, added, and taken away by a node tool, on a small shop: its folder, every import, link and
setting that names it, its card and its drawings (card 92a30153e17a)."""

import json
import re
from typing import Any

from expects import be_empty, contain, end_with, equal, expect, have_keys, start_with
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from cdd_guidance.practices.clean_engineering.model.module_boxes import BoxesOnDrawing
from harness.graph.persistent_node import DRAWN_FORMATS
from harness.markdown.format import Format
from harness.whiteboard import Box

_CARD = ".context/module-context.md"
_SHOP = {
    "README.md": "# Shop\n\nRead [the ledger](shop/ledger/.context/module-context.md), or look in shop/ledger yourself.\n",
    "pyproject.toml": '[tool.x]\npackages = ["shop.ledger", "shop.till"]\ntestpaths = ["shop/ledger"]\n',
    f"shop/{_CARD}": "# shop\n\n- **Purpose:** Sell things.\n",
    "shop/__init__.py": "",
    "shop/ledger/__init__.py": "",
    f"shop/ledger/{_CARD}": "# shop/ledger\n\n- **Purpose:** Keep the books.\n- **Seam (terms):** Book\n- **Dependencies (one-way):** `shop/till`\n",
    "shop/ledger/.context/ledger-model.md": "# shop/ledger\n\n## Book\n\nKeeps sales.\n\n------\n+ name: str\n",
    "shop/ledger/book.py": '"""Books."""\nfrom shop.till.drawer import Drawer\nfrom .page import Page\nfrom ..till import drawer\n\n\nclass Book:\n    name: str = ""\n\n    def page(self) -> Page:\n        return Page()\n',
    "shop/ledger/page.py": "class Page:\n    number: int = 0\n",
    "shop/ledger/rates.json": "[1, 2]\n",
    f"shop/ledger/audit/{_CARD}": "# shop/ledger/audit\n\n- **Purpose:** Check the books.\n- **Dependencies (one-way):** shop/ledger\n",
    "shop/ledger/audit/check.py": "from shop.ledger.book import Book\n\n\nclass Check:\n    book: Book\n",
    f"shop/till/{_CARD}": "# shop/till\n\n- **Purpose:** Take money.\n",
    "shop/till/drawer.py": "class Drawer:\n    cash: int = 0\n",
    f"desk/{_CARD}": "# desk\n\n- **Purpose:** Serve people.\n- **Dependencies (one-way):** shop/ledger (the books)\n",
    "desk/clerk.py": 'import importlib\n\nfrom shop.ledger.book import Book\n\n\nclass Clerk:\n    """Reads shop/ledger."""\n\n    book: Book\n\n    def page(self) -> object:\n        return importlib.import_module("shop.ledger.page")\n',
    "notes.md": "# Notes\n\nNothing is kept here.\n",
}
_IN_SRC = {
    **{f"src/{file}": text for file, text in _SHOP.items() if file.startswith(("shop/", "desk/")) and not file.endswith(".md")},
    **{f"src/{file}": text.replace("shop/", "src/shop/") for file, text in _SHOP.items() if file.endswith(_CARD)},
    "tests/test_book.py": "from shop.ledger.book import Book\n\n\ndef test_it() -> None:\n    assert Book().page()\n",
}
# A package in src whose files import each other by dots alone, so no import says which folder the project reads from.
_BY_DOTS = {
    **{file: "" for file in ("src/shop/ledger/__init__.py", "src/shop/till/__init__.py")},
    **{file: text for file, text in _IN_SRC.items() if file.endswith(_CARD) and "/shop" in file},
    "src/shop/__init__.py": "from .ledger.book import Book\n",
    "src/shop/ledger/book.py": "from ..till.drawer import Drawer\n\n\nclass Book:\n    drawer: Drawer\n",
    "src/shop/till/drawer.py": "class Drawer:\n    cash: int = 0\n",
    "src/shop/till/report.py": "from ..ledger.book import Book\nfrom .. import ledger\n\n\nclass Report:\n    book: Book\n",
}
_SCRIPTS = {
    "tsconfig.json": '{"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["./app/*"]}}}',
    f"app/shop/{_CARD}": "# app/shop\n\n- **Purpose:** Sell things.\n",
    f"app/shop/ledger/{_CARD}": "# app/shop/ledger\n\n- **Purpose:** Keep the books.\n",
    "app/shop/ledger/book.ts": "import { Till } from '../till';\n\nexport class Book {\n  till: Till | null = null;\n}\n",
    "app/shop/till.ts": "export class Till {}\n",
    f"app/desk/{_CARD}": "# app/desk\n\n- **Purpose:** Serve people.\n",
    "app/desk/clerk.ts": "import { Book } from '@/shop/ledger/book';\n\nexport class Clerk {\n  book: Book | null = null;\n}\n",
}


def _moved(files: dict[str, str], module: str, parent: str, is_read: bool = True, formats: tuple[str, ...] = ("markdown", "python")) -> tuple[EditedProject, dict[str, Any]]:
    """The project of files once the module in the folder module is moved under parent, and the answer."""
    project = EditedProject(files, formats, is_read)
    return project, project.call("module.move_under", file=module, read_path=_path_of(module), parent=parent)


def _path_of(folder: str) -> str:
    """The path the graph gives the module in folder, which leaves the source root out."""
    return folder.split("/", 1)[1] if folder.startswith(("src/", "app/")) else folder


def _refused_move(parent: str, module: str = "shop/ledger", files: dict[str, str] = {}) -> tuple[str, bool]:
    """What the move is refused with, and whether every file is as it was."""
    project = EditedProject({**_SHOP, **files})
    was = project.texts
    return project.refusal("module.move_under", file=module, read_path=module, parent=parent), project.texts == was


def _renamed(files: dict[str, str], module: str, name: str, is_read: bool = True) -> tuple[EditedProject, dict[str, Any]]:
    """The project of files once the module in the folder module is called name, and the answer."""
    project = EditedProject(files, is_read=is_read)
    return project, project.call("module.rename", file=module, read_path=_path_of(module), name=name)


def _refused_name(name: str) -> tuple[str, bool]:
    """What calling shop/ledger name is refused with, and whether every file is as it was."""
    project = EditedProject({**_SHOP, "shop/stock.py": "count = 1\n"})
    was = project.texts
    return project.refusal("module.rename", file="shop/ledger", read_path="shop/ledger", name=name), project.texts == was


def _stopped_at(project: EditedProject, file: str) -> str:
    """What the move is refused with when the system refuses to write file."""
    with project.refusing(file):
        return project.refusal("module.move_under", file="shop/ledger", read_path="shop/ledger", parent="desk")


with description("a module moved under another one"):
    with before.all:
        self.moves = {is_read: _moved(_SHOP, "shop/ledger", "desk", is_read) for is_read in (True, False)}
        self.project, self.answer = self.moves[True]
        self.texts = self.project.texts
        self.difference = {is_read: project.differences for is_read, (project, _) in self.moves.items()}

    with after.all:
        projects_closed()

    with it("takes its whole folder along, what is no code too"):
        expect(self.texts).to(have_keys("desk/ledger/book.py", "desk/ledger/rates.json", f"desk/ledger/audit/{_CARD}"))
        expect([file for file in self.texts if file.startswith("shop/ledger")]).to(be_empty)

    with it("is answered at the place it went to"):
        expect((self.answer["file"], self.answer["read_path"])).to(equal(("desk/ledger", "desk/ledger")))

    with it("is imported from there by each file that reads it"):
        expect(self.texts["desk/clerk.py"]).to(contain("from desk.ledger.book import Book"))
        expect(self.texts["desk/ledger/audit/check.py"]).to(start_with("from desk.ledger.book import Book"))

    with it("goes on reading the modules it read"):
        expect(self.texts["desk/ledger/book.py"]).to(contain("from shop.till.drawer import Drawer\nfrom .page import Page\nfrom shop.till import drawer\n"))

    with it("is named there by a string that names its module, and by the project's settings"):
        expect(self.texts["desk/clerk.py"]).to(contain('import_module("desk.ledger.page")'))
        expect(self.texts["pyproject.toml"]).to(contain('["desk.ledger", "shop.till"]\ntestpaths = ["desk/ledger"]'))

    with it("is the dependency the other cards name, and its own heading"):
        expect(self.texts[f"desk/{_CARD}"]).to(contain("desk/ledger (the books)"))
        expect(self.texts[f"desk/ledger/{_CARD}"]).to(start_with("# desk/ledger\n"))

    with it("is where a link leads"):
        expect(self.texts["README.md"]).to(contain("(desk/ledger/.context/module-context.md)"))

    with it("is told of each line that names its old place in plain words, which stays"):
        expect(self.answer["mentions_left"]).to(contain("README.md line 3", "desk/clerk.py line 7"))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference[True]).to(be_empty)

    with it("writes the same files as the first call of a server that read no file"):
        expect(self.moves[False][0].texts).to(equal(self.texts))


with description("a module renamed"):
    with before.all:
        self.named = {is_read: _renamed(_SHOP, "shop/ledger", "accounts", is_read) for is_read in (True, False)}
        self.project, self.answer = self.named[True]
        self.texts, self.difference = self.project.texts, self.project.differences

    with after.all:
        projects_closed()

    with it("has its folder called so, with everything in it, beside where it was"):
        expect(self.texts).to(have_keys("shop/accounts/book.py", "shop/accounts/rates.json", f"shop/accounts/audit/{_CARD}"))
        expect([file for file in self.texts if file.startswith("shop/ledger")]).to(be_empty)

    with it("is answered by its new name, in its new folder"):
        expect([self.answer[each] for each in ("file", "read_path", "name")]).to(equal(["shop/accounts", "shop/accounts", "accounts"]))

    with it("is called so by its card, the cards that depend on it and the links to it"):
        expect(self.texts[f"shop/accounts/{_CARD}"]).to(start_with("# shop/accounts\n"))
        expect(self.texts[f"desk/{_CARD}"]).to(contain("shop/accounts (the books)"))
        expect(self.texts["README.md"]).to(contain("(shop/accounts/.context/module-context.md)"))

    with it("is imported by its new name, and goes on reading the modules it read"):
        expect(self.texts["desk/clerk.py"]).to(contain("from shop.accounts.book import Book", 'import_module("shop.accounts.page")'))
        expect(self.texts["shop/accounts/book.py"]).to(equal(_SHOP["shop/ledger/book.py"]))

    with it("is told of each line that names its old folder in plain words"):
        expect(self.answer["mentions_left"]).to(contain("README.md line 3", "desk/clerk.py line 7"))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)

    with it("writes the same files as the first call of a server that read no file"):
        expect(self.named[False][0].texts).to(equal(self.texts))


with description("a module whose card calls it something its folder is not called"):
    with before.all:
        card = {f"shop/ledger/{_CARD}": "# Journal\n\n- **Purpose:** Keep the books.\n"}
        for_path = {"file": "shop/ledger", "read_path": "shop/journal"}
        self.projects = {name: EditedProject({**_SHOP, **card}) for name in ("accounts", "ledger")}
        self.was = self.projects["ledger"].texts
        self.names = {name: project.call("module.rename", **for_path, name=name)["name"] for name, project in self.projects.items()}
        self.texts = {name: project.texts for name, project in self.projects.items()}
        self.differences = [project.differences for project in self.projects.values()]

    with after.all:
        projects_closed()

    with it("is called its new name by its card and its folder"):
        expect(self.texts["accounts"][f"shop/accounts/{_CARD}"]).to(start_with("# accounts\n"))

    with it("has its card alone written when the new name is its folder's"):
        expect({file: text for file, text in self.texts["ledger"].items() if text != self.was.get(file)}).to(equal({f"shop/ledger/{_CARD}": "# ledger\n\n- **Purpose:** Keep the books.\n"}))

    with it("is answered by its new name, the graph as a fresh read gives it"):
        expect((self.names, self.differences)).to(equal(({"accounts": "accounts", "ledger": "ledger"}, [set(), set()])))


with description("a module that cannot be called so"):
    with before.all:
        self.refused = {name: _refused_name(name) for name in ("till", "stock", "led ger", "ledger/old", "build")}

    with after.all:
        projects_closed()

    with it("is refused the name of a folder or a module of code beside it"):
        expect(self.refused["till"][0]).to(contain("its parent already holds shop/till"))
        expect(self.refused["stock"][0]).to(contain("shop/stock.py is there"))

    with it("is refused a name no folder has, or no read looks in"):
        expect([name for name in ("led ger", "ledger/old") if "is not the name of one folder" not in self.refused[name][0]]).to(be_empty)
        expect(self.refused["build"][0]).to(end_with("no read of the project looks in a folder called build"))

    with it("leaves every file as it was"):
        expect([is_as_it_was for _, is_as_it_was in self.refused.values()]).to(equal([True] * 5))


# Card 2e5448a073a0: a module at the top of the code hangs under the practice's root, beside the other top modules, so a
# rename to one of their names is refused as a rename to a sibling's name is.
with description("a module at the top of the code renamed to the name of another module at the top"):
    with before.all:
        project = EditedProject(_SHOP)
        was = project.texts
        self.refused = project.refusal("module.rename", file="shop", read_path="shop", name="desk")
        self.is_as_it_was = project.texts == was

    with after.all:
        projects_closed()

    with it("is refused, naming the module already there"):
        expect(self.refused).to(contain("its parent already holds desk"))

    with it("leaves every file as it was"):
        expect(self.is_as_it_was).to(equal(True))


with description("a module renamed, moved and renamed back in one batch"):
    with before.all:
        self.project = EditedProject(_SHOP, is_read=False)
        calls = [
            ("module.rename", {"file": "shop/ledger", "read_path": "shop/ledger", "name": "accounts"}),
            ("ooad-class.rename", {"file": "shop/accounts/book.py", "read_path": "shop/accounts/book", "name": "Tome"}),
            ("module.move_under", {"file": "shop/accounts", "read_path": "shop/accounts", "parent": "desk"}),
            ("module.rename", {"file": "desk/accounts", "read_path": "desk/accounts", "name": "ledger"}),
            ("module.rename", {"file": "shop", "read_path": "shop", "name": "store"}),
        ]
        self.answer = self.project.call("graph.batch", edits=[{"tool": tool, "arguments": arguments} for tool, arguments in calls])
        self.texts, self.difference = self.project.texts, self.project.differences

    with after.all:
        projects_closed()

    with it("is each time renamed or moved"):
        expect([each["failure"] for each in self.answer["edits"]]).to(equal([""] * 5))

    with it("is where the last edit left it, and named so"):
        expect(self.texts["desk/clerk.py"]).to(contain("from desk.ledger.book import Tome\n"))
        expect(self.texts["desk/ledger/book.py"]).to(contain("from store.till.drawer import Drawer"))


with description("a module moved to the top of the project"):
    with before.all:
        self.project, self.answer = _moved(_SHOP, "shop/ledger", "")
        self.texts = self.project.texts

    with after.all:
        projects_closed()

    with it("is a folder of the project's own"):
        expect(self.texts["desk/clerk.py"]).to(contain("from ledger.book import Book"))
        expect(self.texts).to(have_keys("ledger/page.py"))


with description("modules edited in one batch"):
    with before.all:
        self.project = EditedProject(_SHOP, is_read=False)
        ledger = {"file": "shop/ledger", "read_path": "shop/ledger"}
        calls = [
            ("module.move_under", {**ledger, "parent": "desk"}),
            ("module.new_module", {"file": "shop", "read_path": "shop", "name": "stock", "description": "Count."}),
            ("ooad-class.rename", {"file": "desk/ledger/book.py", "read_path": "desk/ledger/book", "name": "Tome"}),
            ("module.move_under", {"file": "desk/ledger", "read_path": "desk/ledger", "parent": ""}),
            ("module.remove", {"file": "shop/stock", "read_path": "shop/stock"}),
        ]
        self.answer = self.project.call("graph.batch", edits=[{"tool": tool, "arguments": arguments} for tool, arguments in calls])
        self.texts = self.project.texts

    with after.all:
        projects_closed()

    with it("are each made"):
        expect([each["failure"] for each in self.answer["edits"]]).to(equal([""] * 5))

    with it("are where the last edit left them, and named so"):
        expect(self.texts["desk/clerk.py"]).to(contain("from ledger.book import Tome\n"))
        expect([file for file in self.texts if file.startswith(("desk/ledger", "shop/ledger", "shop/stock"))]).to(be_empty)


with description("a module of a project that keeps its code in src"):
    with before.all:
        self.moves = {is_read: _moved(_IN_SRC, "src/shop/ledger", "src/desk", is_read) for is_read in (True, False)}
        self.texts = self.moves[True][0].texts
        self.difference = self.moves[True][0].differences

    with after.all:
        projects_closed()

    with it("is imported from its new place by a test outside src"):
        expect(self.texts["tests/test_book.py"]).to(start_with("from desk.ledger.book import Book"))

    with it("is imported from its new place by the files in src"):
        expect(self.texts["src/desk/clerk.py"]).to(contain("from desk.ledger.book import Book"))

    with it("goes on reading the modules it read, named as its project names them"):
        expect(self.texts["src/desk/ledger/book.py"]).to(contain("from shop.till import drawer"))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)

    with it("writes the same files as the first call of a server that read no file"):
        expect(self.moves[False][0].texts).to(equal(self.texts))


with description("a module of a package in src whose files import each other by dots alone"):
    with before.all:
        self.moves = {is_read: _moved(_BY_DOTS, "src/shop/ledger", "src/shop/till", is_read) for is_read in (True, False)}
        self.texts = self.moves[True][0].texts
        self.renamed = _renamed(_BY_DOTS, "src/shop/ledger", "accounts")[0].texts
        self.emptied = EditedProject(_BY_DOTS, ("python",))
        self.emptied.call("ooad-class.move_to", file="src/shop/ledger/book.py", read_path="shop/ledger/book", to="src/shop/till/book.py")

    with after.all:
        projects_closed()

    with it("is imported from its new place by its name in the package, src left out"):
        expect(self.texts["src/shop/__init__.py"]).to(equal("from shop.till.ledger.book import Book\n"))
        expect(self.texts["src/shop/till/report.py"]).to(start_with("from shop.till.ledger.book import Book\nfrom shop.till import ledger\n"))

    with it("goes on reading the modules it read, src left out"):
        expect(self.texts["src/shop/till/ledger/book.py"]).to(start_with("from shop.till.drawer import Drawer\n"))

    with it("is imported so by its new name once it is renamed"):
        expect(self.renamed["src/shop/__init__.py"]).to(equal("from shop.accounts.book import Book\n"))
        expect(self.renamed["src/shop/till/report.py"]).to(start_with("from shop.accounts.book import Book\nfrom shop import accounts as ledger\n"))

    with it("has a class of it imported so once that class is moved"):
        expect(self.emptied.texts["src/shop/__init__.py"]).to(equal("from shop.till.book import Book\n"))

    with it("writes the same files as the first call of a server that read no file"):
        expect(self.moves[False][0].texts).to(equal(self.texts))


with description("a module of scripts"):
    with before.all:
        self.project, self.answer = _moved(_SCRIPTS, "app/shop/ledger", "app/desk", formats=("markdown", "typescript"))
        self.texts = self.project.texts

    with after.all:
        projects_closed()

    with it("is imported from its new place by the path alias it was imported by"):
        expect(self.texts["app/desk/clerk.ts"]).to(start_with("import { Book } from '@/desk/ledger/book';"))

    with it("goes on reading the files it read"):
        expect(self.texts["app/desk/ledger/book.ts"]).to(start_with("import { Till } from '../../shop/till';"))


class _DrawnProject(EditedProject):
    """The project with a drawing of its modules, which is drawn with them."""

    first_formats = ("markdown", *DRAWN_FORMATS)


def _drawn_after(drawing: str, tool: str, module: str, files: dict[str, str] = _SHOP, **arguments: str) -> dict[str, Box]:
    """Where drawing, which showed every module of files, has each module's box once tool is called on module, by its
    path, a second box of one path named as drawn again."""
    project = _DrawnProject({**files, **({f"{module}/{_CARD}": f"# {module}\n\n- **Purpose:** Count.\n"} if tool == "module.remove" else {})}, ("markdown", "python", Format.from_extension(drawing[drawing.rindex("."):]).name))
    project.draw(drawing, *(file for file in project.texts if file.endswith(_CARD)))
    project.call(tool, file=module, read_path=_path_of(module), **arguments)
    text = project.root.joinpath(drawing).read_text(encoding="utf-8")
    boxes = BoxesOnDrawing.of(text)
    if drawing.endswith(".drawio"):
        cells = [(each.replace("&gt;", ""), cell) for each, cell in re.findall(r'label="[^"]*?(&gt;[\w/]+)&lt;/b&gt;[^"]*"[^>]* id="([^"]+)"', text)]
    else:
        cells = [(re.findall(r"[\w/]+", element["text"])[0], cell) for cell, element in json.loads(text)["elements"].items() if cell.startswith("module.")]
    return {f"{path} again" if path in [before for before, _ in cells[:at]] else path: boxes.box(cell) for at, (path, cell) in enumerate(cells)}


def _inside(inner: Box, outer: Box) -> bool:
    return outer.x < inner.x and outer.y < inner.y and inner.x + inner.w < outer.x + outer.w and inner.y + inner.h < outer.y + outer.h


_DRAWINGS = (".context/modules.drawio", ".context/modules.whiteboard")
_MODULES = {"desk", "shop", "shop/ledger", "shop/ledger/audit", "shop/till"}


with description("a modules drawing that shows a module moved"):
    with before.all:
        self.drawn = {drawing: _drawn_after(drawing, "module.move_under", "shop/ledger", parent="desk") for drawing in _DRAWINGS}

    with after.all:
        projects_closed()

    with it("shows it at its new path, with the modules in it"):
        expect([set(boxes) for boxes in self.drawn.values()]).to(equal([{"desk", "desk/ledger", "desk/ledger/audit", "shop", "shop/till"}] * 2))

    with it("has its box inside the box of the module it went under"):
        expect([_inside(boxes["desk/ledger"], boxes["desk"]) for boxes in self.drawn.values()]).to(equal([True, True]))

    with it("keeps each module in it inside it"):
        expect([_inside(boxes["desk/ledger/audit"], boxes["desk/ledger"]) for boxes in self.drawn.values()]).to(equal([True, True]))

    with it("stands that module, grown to hold it, clear of the one below"):
        expect([boxes["desk"].overlaps(boxes["shop"]) for boxes in self.drawn.values()]).to(equal([False, False]))


# Each module of the shop with a folder of tests that has no card, and the shop with its code in src.
_WITH_TESTS = {**_SHOP, **{f"{module}/tests/test_it.py": "class TestIt:\n    pass\n" for module in ("shop/ledger", "shop/till", "desk")}}
_TESTED_IN_SRC = {**_IN_SRC, "src/shop/ledger/tests/test_it.py": "class TestIt:\n    pass\n"}


with description("a modules drawing that shows modules with a folder of tests that has no card"):
    with before.all:
        self.moved = [set(_drawn_after(drawing, "module.move_under", "shop/till", _WITH_TESTS, parent="desk")) for drawing in _DRAWINGS]
        self.renamed = [set(_drawn_after(drawing, "module.rename", "shop/till", _WITH_TESTS, name="drawer")) for drawing in _DRAWINGS]
        self.added = [set(_drawn_after(drawing, "module.new_module", "desk", _WITH_TESTS, name="bell", description="Ring.")) for drawing in _DRAWINGS]

    with after.all:
        projects_closed()

    with it("goes on showing every other module once one is moved"):
        expect(self.moved).to(equal([{"desk", "desk/till", "shop", "shop/ledger", "shop/ledger/audit"}] * 2))

    with it("goes on showing every other module once one is renamed"):
        expect(self.renamed).to(equal([{"desk", "shop", "shop/drawer", "shop/ledger", "shop/ledger/audit"}] * 2))

    with it("shows a module added once, beside each of the others once"):
        expect(self.added).to(equal([{*_MODULES, "desk/bell"}] * 2))


with description("a modules drawing of a project that keeps its code in src"):
    with before.all:
        self.drawn = {drawing: _drawn_after(drawing, "module.move_under", "src/shop/ledger", _TESTED_IN_SRC, parent="src/desk") for drawing in _DRAWINGS}

    with after.all:
        projects_closed()

    with it("shows a module moved at its new path, with the modules in it inside it"):
        expect([set(boxes) for boxes in self.drawn.values()]).to(equal([{"desk", "src/desk/ledger", "src/desk/ledger/audit", "shop", "src/shop/till"}] * 2))
        expect([_inside(boxes["src/desk/ledger/audit"], boxes["src/desk/ledger"]) for boxes in self.drawn.values()]).to(equal([True, True]))


with description("a modules drawing that shows a module renamed"):
    with before.all:
        self.drawn = {drawing: _drawn_after(drawing, "module.rename", "shop/ledger", name="accounts") for drawing in _DRAWINGS}
        self.stood = {drawing: _drawn_after(drawing, "module.edit_description", "shop/ledger", description="Keep the books.") for drawing in _DRAWINGS}

    with after.all:
        projects_closed()

    with it("shows it by its new name, with the modules in it"):
        expect([set(boxes) for boxes in self.drawn.values()]).to(equal([{"desk", "shop", "shop/accounts", "shop/accounts/audit", "shop/till"}] * 2))

    with it("has each box where it was"):
        expect([{path: (box.x, box.y) for path, box in boxes.items()} for boxes in self.drawn.values()]).to(equal([{path.replace("shop/ledger", "shop/accounts"): (box.x, box.y) for path, box in boxes.items()} for boxes in self.stood.values()]))


with description("a modules drawing once a module is added"):
    with before.all:
        self.drawn = {drawing: _drawn_after(drawing, "module.new_module", "desk", name="bell", description="Ring.") for drawing in _DRAWINGS}

    with after.all:
        projects_closed()

    with it("shows it inside the module it is in"):
        expect([set(boxes) for boxes in self.drawn.values()]).to(equal([{*_MODULES, "desk/bell"}] * 2))
        expect([_inside(boxes["desk/bell"], boxes["desk"]) for boxes in self.drawn.values()]).to(equal([True, True]))

    with it("stands that module, grown to hold it, clear of the one below"):
        expect([boxes["desk"].overlaps(boxes["shop"]) for boxes in self.drawn.values()]).to(equal([False, False]))


def _texts_drawn(drawing: str, cards: list[str], tool: str, module: str, **arguments: str) -> tuple[str, str]:
    """The text of drawing, drawn from the module cards of the folders cards, before and after tool is called on module."""
    project = _DrawnProject(_SHOP, ("markdown", "python", Format.from_extension(drawing[drawing.rindex("."):]).name))
    project.draw(drawing, *(f"{folder}/{_CARD}" for folder in cards))
    was = project.root.joinpath(drawing).read_text(encoding="utf-8")
    project.call(tool, file=module, read_path=module, **arguments)
    return was, project.root.joinpath(drawing).read_text(encoding="utf-8")


# Card 92a30153e17a, 2026-12-15: module.edit_field of harness/markdown drew harness/markdown into the repository's
# modules drawing, which shows only harness and cdd_guidance, in a box "harness, nested modules" over the box of harness.
with description("a modules drawing once a module's card is edited"):
    with before.all:
        edit = {"tool": "module.edit_field", "module": "shop/ledger", "field": "seam", "text": "Book, Ledger"}
        self.top = [_texts_drawn(drawing, ["shop", "desk"], **edit) for drawing in _DRAWINGS]
        self.whole = [_texts_drawn(drawing, ["shop", "shop/ledger", "shop/ledger/audit", "shop/till", "desk"], **edit) for drawing in _DRAWINGS]

    with after.all:
        projects_closed()

    with it("is left as it was when it does not show the module"):
        expect([after == before for before, after in self.top]).to(equal([True, True]))

    with it("draws no second box of a module it shows already"):
        expect([after.count("nested modules") for _, after in self.whole]).to(equal([0, 0]))

    with it("shows what the card now says"):
        expect(["Ledger" in after for _, after in self.whole]).to(equal([True, True]))


with description("a modules drawing once a module is taken away"):
    with before.all:
        self.drawn = {drawing: _drawn_after(drawing, "module.remove", "shop/stock") for drawing in _DRAWINGS}

    with after.all:
        projects_closed()

    with it("shows it no more, and every other module"):
        expect([set(boxes) for boxes in self.drawn.values()]).to(equal([_MODULES] * 2))


with description("a module that cannot be moved"):
    with before.all:
        self.refused = {
            "where it is": _refused_move("shop"),
            "under itself": _refused_move("shop/ledger"),
            "under a module in it": _refused_move("shop/ledger/audit"),
            "onto a folder": _refused_move("desk", files={"desk/ledger/old.py": "x = 1\n"}),
            "under no module": _refused_move("shop/nothing"),
            "named by its whole name": _refused_move("desk", files={"tool.py": "import shop.ledger.book\n"}),
        }

    with after.all:
        projects_closed()

    with it("is refused at the place it has"):
        expect(self.refused["where it is"][0]).to(end_with("that is the place it has"))

    with it("is refused under itself"):
        expect(self.refused["under itself"][0]).to(end_with("that is inside itself"))

    with it("is refused under a module it holds"):
        expect(self.refused["under a module in it"][0]).to(end_with("that is inside itself"))

    with it("is refused where a folder of its name is"):
        expect(self.refused["onto a folder"][0]).to(end_with("desk/ledger is there already"))

    with it("is refused under a module that is not there"):
        expect(self.refused["under no module"][0]).to(contain("there is no such module and no such folder"))

    with it("is refused when an import cannot follow it, naming the file and the line"):
        expect(self.refused["named by its whole name"][0]).to(contain("tool.py line 1"))

    with it("leaves every file as it was"):
        expect({case: is_as_it_was for case, (_, is_as_it_was) in self.refused.items() if not is_as_it_was}).to(be_empty)


with description("a module whose move the system stops half way"):
    with before.all:
        self.project = EditedProject(_SHOP)
        self.was = self.project.texts
        self.refusal = _stopped_at(self.project, "pyproject.toml")
        self.texts, self.difference = self.project.texts, self.project.differences

    with after.all:
        projects_closed()

    with it("is put back where it was, with every file as it was"):
        expect(self.refusal).to(contain("pyproject.toml"))
        expect(self.texts).to(equal(self.was))

    with it("is on the graph where it was"):
        expect(self.difference).to(be_empty)


with description("a module whose move stops at a code file that imports it, which is written last"):
    with before.all:
        self.project = EditedProject(_SHOP)
        self.was = self.project.texts
        self.refusal = _stopped_at(self.project, "desk/clerk.py")
        self.texts, self.difference = self.project.texts, self.project.differences

    with after.all:
        projects_closed()

    with it("is put back where it was, with every file as it was"):
        expect(self.refusal).to(contain("clerk.py"))
        expect(self.texts).to(equal(self.was))

    with it("is on the graph where it was, with its classes"):
        expect(self.difference).to(be_empty)


with description("a module one of whose files a person changed"):
    with before.all:
        self.project = EditedProject(_SHOP)
        self.project.root.joinpath("shop/ledger/page.py").write_text("class Page:\n    number: int = 1\n", encoding="utf-8")
        self.was = self.project.texts
        self.refusal = self.project.refusal("module.move_under", file="shop/ledger", read_path="shop/ledger", parent="desk")

    with after.all:
        projects_closed()

    with it("is refused, naming the file"):
        expect(self.refusal).to(contain("shop/ledger/page.py changed since the graph read it"))

    with it("stays where it was"):
        expect(self.project.texts).to(equal(self.was))


with description("a module added"):
    with before.all:
        self.project = EditedProject({**_SHOP, "shop/stock/count.py": "class Count:\n    pass\n"})
        self.answer = self.project.call("module.new_module", file="shop", read_path="shop", name="stock", description="Count what is there.")
        self.texts, self.difference = self.project.texts, self.project.differences
        self.refused = {name: self.project.refusal("module.new_module", file="shop", read_path="shop", name=name, description="Keep it.") for name in ("ledger", "a/b", "__init__.py")}
        self.after_refused = self.project.texts

    with after.all:
        projects_closed()

    with it("is a card with its purpose, and nothing else"):
        added = {file: text for file, text in self.texts.items() if file not in _SHOP and file != "shop/stock/count.py"}
        expect(added).to(equal({f"shop/stock/{_CARD}": "# shop/stock\n\n- **Purpose:** Count what is there.\n"}))

    with it("is answered at its folder"):
        expect((self.answer["file"], self.answer["read_path"])).to(equal(("shop/stock", "shop/stock")))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)

    with it("is refused where a module is"):
        expect(self.refused["ledger"]).to(contain("it is a module already"))

    with it("is refused by a name that is no folder's"):
        expect(self.refused["a/b"]).to(contain("is not the name of one folder"))
        expect(self.refused["__init__.py"]).to(contain("is not the name of one folder"))

    with it("leaves every file as it was when it is refused"):
        expect(self.after_refused).to(equal(self.texts))


with description("a module taken away"):
    with before.all:
        self.project = EditedProject({**_SHOP, f"shop/stock/{_CARD}": "# shop/stock\n\n- **Purpose:** Count.\n", "shop/stock/notes.txt": "kept\n", "shop/stock/list.md": "# List\n", "notes.md": f"See [stock](shop/stock/{_CARD}).\n"})
        self.refused = {folder: self.project.refusal("module.remove", file=folder, read_path=folder) for folder in ("shop/till", "shop/ledger", "desk")}
        self.was = self.project.texts
        self.answer = self.project.call("module.remove", file="shop/stock", read_path="shop/stock")
        self.texts, self.difference = self.project.texts, self.project.differences

    with after.all:
        projects_closed()

    with it("takes its card alone"):
        expect(self.texts).to(equal({file: text for file, text in self.was.items() if file != f"shop/stock/{_CARD}"}))

    with it("names each file that stays"):
        expect(self.answer["files_left"]).to(equal(["shop/stock/list.md", "shop/stock/notes.txt"]))

    with it("names each line that points at the card"):
        expect(self.answer["mentions_left"]).to(equal(["notes.md line 1"]))

    with it("leaves the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)

    with it("is refused while its folder holds code, which is named"):
        expect(self.refused["desk"]).to(contain("desk/clerk.py"))

    with it("is refused while it holds another module"):
        expect(self.refused["shop/ledger"]).to(contain("it holds shop/ledger/audit"))


# Card 171c6d1d8bae: module.edit_field on the '# space/session/fix_sending' section of guidance-panel-model.md answered only
# that the graph reads no Module there. A module's section in a model document is prose, not the Module: the graph reads a
# Module from its module card alone, so the refusal says so and names the card to edit.
_LEDGER_MODEL = "shop/ledger/.context/ledger-model.md"


with description("a module named by its section in a model document"):
    with before.all:
        project = EditedProject({**_SHOP, _LEDGER_MODEL: _SHOP[_LEDGER_MODEL] + "\n# shop/till/drawer\n\nThe drawer the ledger reads.\n"})
        self.refused = {path: project.refusal("module.edit_field", file=_LEDGER_MODEL, read_path=path, field="seam", text="Book") for path in ("shop/ledger", "shop/till/drawer")}

    with after.all:
        projects_closed()

    with context("that has a module card of its own"):
        with it("is refused, saying the section is prose and naming the module's card"):
            expect(self.refused["shop/ledger"]).to(contain(f"a module's section in a model document is prose, not the Module: the graph reads the Module shop/ledger from its module card alone, shop/ledger/{_CARD}"))

    with context("that names code of another module, with no module card of its own"):
        with it("is refused, saying no module is there and naming the card of the module whose code it is"):
            expect(self.refused["shop/till/drawer"]).to(contain(f"no folder at shop/till/drawer has a module card, so no module is there; its code is the module shop/till's, whose card is shop/till/{_CARD}"))
