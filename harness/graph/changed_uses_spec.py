"""ChangedUses: which of the files changed since a graph read them bear on the files a check names, in both directions."""

from pathlib import Path
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph import changed_uses
from harness.graph.changed_uses import ChangedUses, UsesInText
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

FILES = {
    "shop/cart.py": "class Cart:\n    def total(self) -> int:\n        return 1\n",
    "shop/desk.py": "from shop.till import Till\n\n\nclass Desk:\n    def __init__(self, till: Till) -> None:\n        self.till = till\n\n    def pay(self) -> int:\n        return self.till.due()\n",
    "shop/till.py": "class Till:\n    def due(self) -> int:\n        return 2\n",
    "shop/shelf.py": "class Shelf:\n    def put(self) -> int:\n        return 3\n",
    "web/cart.ts": "export class WebCart {\n  total(): number {\n    return 1;\n  }\n}\n",
    "web/page.ts": "export class Page {\n  draw(): number {\n    return 2;\n  }\n}\n",
}


class ChangedShop:
    """A shop whose whole graph is read, its files then changed by hand, git holding each as the graph read it."""

    def __init__(self) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        for file, text in FILES.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key == "clean_engineering"])
        self.graph.load_working_copy(str(self.root), {"clean_engineering": "."})
        self.graph.manifest.git_key.commit = "read"

    def bearing_on(self, named: str, committed: bool = True, **changes: str) -> list[str]:
        """Which files changed, each given as its name with its text after the change, a check of named reads first."""
        texts = {name.replace("__", "/").replace("_dot_", "."): text for name, text in changes.items()}
        for file, text in texts.items():
            (self.root / file).write_text(text, encoding="utf-8")
        kept = {name: FILES[name] for name in texts if name in FILES} if committed else {}
        try:
            with patch.object(changed_uses, "_texts_at", lambda _project, _commit, names: {name: kept[name] for name in names if name in kept}):
                return sorted(ChangedUses(self.graph, [self.root / named]).bearing_on_named(list(texts)))
        finally:
            for file in texts:
                (self.root / file).write_text(FILES[file], encoding="utf-8") if file in FILES else (self.root / file).unlink()

    def removed(self) -> None:
        self.graph.reads.let_go()
        self._folder.cleanup()


with description("the files changed since a graph read them, seen from a file a check names") as self:
    with before.all:
        self.shop = ChangedShop()

    with after.all:
        self.shop.removed()

    with context("that now use what the named file declares"):
        with it("should be read first when their change names its class"):
            shelf = "from shop.cart import Cart\n\n\n" + FILES["shop/shelf.py"].replace("return 3", "return Cart().total()")
            expect(self.shop.bearing_on("shop/cart.py", shop__shelf_dot_py=shelf)).to(equal(["shop/shelf.py"]))

        with it("should be read first when their change asks for a member of what holds its class"):
            desk = FILES["shop/desk.py"].replace("self.till.due()", "3")
            expect(self.shop.bearing_on("shop/till.py", shop__desk_dot_py=desk)).to(equal(["shop/desk.py"]))

        with it("should be read first in TypeScript too"):
            page = FILES["web/page.ts"].replace("return 2", "return new WebCart().total()")
            expect(self.shop.bearing_on("web/cart.ts", web__page_dot_ts=page)).to(equal(["web/page.ts"]))

    with context("that declare what the named file uses"):
        with it("should be read first when the named file holds their class"):
            till = FILES["shop/till.py"].replace("def due(self)", "def due(self, at: int)")
            expect(self.shop.bearing_on("shop/desk.py", shop__till_dot_py=till)).to(equal(["shop/till.py"]))

        with it("should be read first when they are new and it names their class now"):
            desk = FILES["shop/desk.py"].replace("Till", "Drawer").replace("shop.till", "shop.drawer")
            drawer = FILES["shop/till.py"].replace("Till", "Drawer")
            expect(self.shop.bearing_on("shop/desk.py", shop__desk_dot_py=desk, shop__drawer_dot_py=drawer)).to(equal(["shop/desk.py", "shop/drawer.py"]))

        with it("should be left when only the code under their declarations changed"):
            till = FILES["shop/till.py"].replace("return 2", "return 4")
            expect(self.shop.bearing_on("shop/desk.py", shop__till_dot_py=till)).to(be_empty)

    with context("that have nothing to do with it"):
        with it("should be left for after the answer"):
            shelf = FILES["shop/shelf.py"].replace("return 3", "return 4")
            expect(self.shop.bearing_on("shop/cart.py", shop__shelf_dot_py=shelf)).to(be_empty)

        with it("should be left though a method of theirs has the name of one of its methods"):
            shelf = FILES["shop/shelf.py"].replace("put", "total")
            expect(self.shop.bearing_on("shop/cart.py", shop__shelf_dot_py=shelf)).to(be_empty)

        with it("should be left though they ask a list called as what holds an object of its class for a member of one of its names"):
            lines = "class Lines:\n    def __init__(self, items: Cart) -> None:\n        self.items = items\n"
            cart = FILES["shop/cart.py"] + "\n\n" + lines
            shelf = FILES["shop/shelf.py"].replace("return 3", "items = {}\n        return items.total()")
            expect(self.shop.bearing_on("shop/cart.py", shop__cart_dot_py=cart, shop__shelf_dot_py=shelf)).to(equal(["shop/cart.py"]))

        with it("should be left though their comments and variables hold the name of what it declares"):
            shelf = FILES["shop/shelf.py"].replace("return 3", "Cart = 3  # as a Cart\n        return Cart")
            expect(self.shop.bearing_on("shop/cart.py", shop__shelf_dot_py=shelf)).to(be_empty)

    with context("whose text as it was read nobody knows"):
        with it("should have every line count as changed, so a use they held before is found"):
            desk = FILES["shop/desk.py"] + "\n"
            expect(self.shop.bearing_on("shop/till.py", committed=False, shop__desk_dot_py=desk)).to(equal(["shop/desk.py"]))


with description("the members a text asks for") as self:
    with it("should follow a variable of a Python module to what it was given"):
        expect(UsesInText("held = session.graph\nfor node in held.nodes:\n    node.rules()\n", is_code=True).asked).to(contain(("graph", "nodes"), ("nodes", "rules")))

    with it("should read a call of a TypeScript file through its variable"):
        expect(UsesInText("const held = session.graph;\nheld.nodes();\n", is_code=True).asked).to(contain(("graph", "nodes")))

    with it("should be none of a document"):
        expect(UsesInText("The session.graph holds it.", is_code=False).asked).to(be_empty)
