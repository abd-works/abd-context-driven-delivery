"""How Clean Engineering reads code into its graph: each class's properties and operations, and the edges that say which
class a property's value is and which parameters an operation takes."""

import json
import os

from expects import be_true, contain, equal, expect, have_key
from pathlib import Path
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.python.python_class_model import PythonCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.reading.call_links import FIELD_RELATIONSHIPS
from cdd_guidance.practices.clean_engineering.reading.code_file import REACHED_FACT, THROUGH_FACT
from cdd_guidance.practices.clean_engineering.reading.code_read import PUBLIC_SOURCES_NOT_READ, PUBLIC_SOURCES_READ, ClassNodes
from cdd_guidance.practices.clean_engineering.reading.kept_reads import text_digest
from cdd_guidance.practices.clean_engineering.reading.relinked_files import ANSWERING_FACTS
from cdd_guidance.practices.clean_engineering.reading.production_classes import ProductionClasses
from cdd_guidance.practices.source_code.code_reach import KeptCodeFiles
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from cdd_guidance.practices.stories.model.fixtures.round_trip_story_map import round_trip_story_map
from cdd_guidance.practices.stories.model.whiteboard.nodes import WhiteboardStoryMap
from cdd_guidance.practices.clean_engineering.model.whiteboard.whiteboard_class_model import WhiteboardCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel, Module, UnreadableSource
from cdd_guidance.practices.clean_engineering.measures.read_facts import DESCRIBED_FACT
from harness.graph.file_lines import text_at
from harness.graph.files_read_spec_support import files_read
from harness.graph.graph import Graph
from harness.graph.saved_graph import SavedGraph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CART = (
    "class Cart:\n"
    "    def __init__(self) -> None:\n"
    "        self.lines = []\n"
)
# A till whose documentation carries an internal-design heading, and the same file at the same size without it.
_TILL = '"""The till.\n\n## Internal\n\nHow takings are kept."""\n\n\nclass Till:\n    pass\n'
_TILL_UNNOTED = _TILL.replace("## Internal", "## Overview")
# A file that does not parse, and the reason its node keeps.
_BROKEN = "class Broken(:\n    pass\n"
# A model document of the shop describing a ledger no code declares.
_SHOP_LEDGER = "# shop\n\n## Ledger <<Entity>>\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n"
_BROKEN_REASON = {"shop/broken.py": "Python does not parse at line 1: invalid syntax"}


def _not_parsing(practice) -> dict[str, str]:
    """Each file the practice holds as one that does not parse, with the reason."""
    return {node.source.file: node.get_fact("does_not_parse") for node in practice.reading.in_graph.nodes("UnreadableSource")}


def _till_of(type_name: str) -> str:
    """A till whose property's type is the class of type_name, imported from the cart's file."""
    return f"from shop.cart import {type_name}\n\n\nclass Till:\n    def __init__(self) -> None:\n        self.line: {type_name} = {type_name}()\n"


def _parses_while(formats, act) -> list[str]:
    """The names of the files parsed, for their classes or their documentation, while act runs."""
    for_file = type(formats).for_file
    parsed: list[str] = []
    type(formats).for_file = lambda held, path: (parsed.append(path.name), for_file(held, path))[1]
    try:
        act()
    finally:
        type(formats).for_file = for_file
    return parsed


def _refresh_noting_parses(fixture, file: str, refused: set[str] = frozenset()) -> list[str]:
    """The names of the files a refresh of file alone parsed; a file named in refused does not parse, as one whose text
    is broken."""
    formats = fixture.practice.formats
    for_file = type(formats).for_file
    parsed: list[str] = []

    def noted(held, path):
        parsed.append(path.name)
        if path.name in refused:
            raise UnreadableSource(f"{path.name} is refused by the spec")
        return for_file(held, path)

    type(formats).for_file = noted
    try:
        fixture.practice.reading.graph.refresh([str(fixture.root / file)])
    finally:
        type(formats).for_file = for_file
    return parsed


def _whole_path(path) -> str:
    """A path as the operating system compares paths, whole, so the spec tells files apart by path, not by name."""
    return os.path.normcase(os.path.abspath(path))


def _types_of_till(fixture) -> list[tuple[str, str]]:
    """Each class the till's property has as its type, with the file that declares it."""
    reading = fixture.practice.reading
    line = next(node for node in reading.in_graph.nodes("Property") if node.source.file == "shop/till.py")
    return [(edge.child.name, edge.child.source.file) for edge in reading.graph.edges.from_parent("hasType", line)]


def _relationships_of_till(fixture) -> list[tuple[str, str, str]]:
    """Each relationship the till has with a class its fields hold: its kind, and the class's name and file."""
    graph = fixture.practice.reading.graph
    till = next(node for node in fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Till")
    return [(kind, edge.child.name, edge.child.source.file) for kind in FIELD_RELATIONSHIPS for edge in graph.edges.from_parent(kind, till)]


class _WrittenAfterTheRead:
    """A till in pos holding a Line and a Basket, whose association with Line the read finds from its field; then a
    person writes relationships with Line on the till's model, each a member of it, and a refresh of the basket links the till again
    without reading that model. It keeps the till's relationships with Line, each with the read marks it carries, as
    first read, as written, and as a graph saved straight after the model was read (the save a refresh writes, which
    keeps what the refresh left as it was) holds them once read back, and the names of the classes the till is related
    to, in order, as written."""

    _TILL = (
        "from shop.cart import Line\nfrom shop.basket import Basket\n\n\nclass Till:\n"
        "    def __init__(self, line: Line, basket: Basket) -> None:\n        self.line: Line = line\n        self.basket: Basket = basket\n"
    )

    def __init__(self, *members: str) -> None:
        self.fixture = practice_from_files({
            "shop/cart.py": "class Line:\n    pass\n", "shop/basket.py": "class Basket:\n    pass\n", "pos/till.py": self._TILL,
            "shop/.context/module-context.md": "# Shop\n", "pos/.context/module-context.md": "# Pos\n",
        })
        reading = self.fixture.practice.reading
        self.read_first = _relationship_marks_of_till(reading, "Line")
        self.saved = self._written_and_saved(members)
        self.written = _relationship_marks_of_till(reading, "Line")
        self.order = [name for _kind, name, _file in _relationships_of_till(self.fixture)]
        (self.fixture.root / "shop/basket.py").write_text("class Basket:\n    pass  # read again\n", encoding="utf-8")
        reading.graph.refresh([str(self.fixture.root / "shop/basket.py")])

    def _written_and_saved(self, members: tuple[str, ...]) -> list[tuple[str, list[str]]]:
        """Write the till's model with members, such as ``<< composition >> line: Line``, and refresh it, and answer the till's
        relationships with Line as the graph saved after that refresh holds them once read back."""
        graph = self.fixture.practice.reading.graph
        model = self.fixture.root / "pos/.context/pos-model.md"
        lines = "".join(f"+ {member}\n" for member in members)
        model.write_text(f"# pos\n\n## Till <<Entity>>\n\n------\n{lines}----\n", encoding="utf-8")
        graph.refresh([str(model)])
        restored = Graph()
        restored.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(graph).text))
        return _relationship_marks_of_till(restored.practices.named(self.fixture.practice.key).reading, "Line")


def _relationship_marks_of_till(reading, name: str) -> list[tuple[str, list[str]]]:
    """Each relationship the till has with the class of name, in reading's graph: its kind, and each mark it carries of
    having been read from a field (REACHED_FACT, THROUGH_FACT)."""
    till = next(node for node in reading.in_graph.nodes("OoadClass") if node.name == "Till")
    edges = [edge for kind in FIELD_RELATIONSHIPS for edge in reading.graph.edges.from_parent(kind, till) if edge.child.name == name]
    return [(edge.kind, [fact for fact in (REACHED_FACT, THROUGH_FACT) if fact in edge.facts]) for edge in edges]


# A Clean Engineering class model of the shop folder, describing a ledger no code declares yet.
_SHOP_MODEL = (
    "# shop\n"
    "\n"
    "## Ledger <<Entity>>\n"
    "\n"
    "------\n"
    "+ balance: int\n"
    "----\n"
    "+ record(entry: str): str\n"
)

# The ledger's code in the folder the model describes: the class at the card's path, shop/ledger, which joins the two.
_LEDGER_CODE = "class Ledger:\n    def record(self, entry: str) -> str:\n        return entry\n"

# A DDD domain model of the shop folder, which DDD reads in its own format and Clean Engineering leaves to it.
_SHOP_DOMAIN_MODEL = (
    "# Domain Model — Shop\n"
    "\n"
    "## Sales | custom\n"
    "\n"
    "### Cart\n"
    "\n"
    "#### Cart <<Aggregate Root>> <<Entity>>\n"
    "\n"
    "------\n"
    "+ total: int\n"
    "----\n"
    "+ add(item: str): Cart\n"
)


def _classes(fixture) -> list:
    """The classes Clean Engineering's graph holds, by node id."""
    return sorted(fixture.practice.reading.in_graph.nodes("OoadClass"), key=lambda node: node.node_id)


def _modules_board() -> str:
    """A Clean Engineering modules view saved as a whiteboard: one module, shop, drawn as its card."""
    model = CleanEngineeringModel("shop")
    shop = Module("shop", 1)
    shop.description = "Sell what is in the cart."
    model.modules.append(shop)
    return WhiteboardCleanEngineeringModel().render(model)


def _targets(fixture, kind: str, source_name: str) -> list[str]:
    """The names of the nodes an edge of kind leads to from the node called source_name."""
    return sorted(edge.child.name for edge in fixture.practice.reading.in_graph.edge_index.of(kind) if edge.parent.name == source_name)


# Card 246cdb2eb1ba, after card 89f91d06bdc2: the facts a read changed in meaning are the ones that write the class a
# member answers, named only by a refresh that read again a member answering another class than before.
_STORE_BASKET = "from shop.basket import Basket\n\n\nclass Store:\n    def items(self):\n        return Basket()\n"
_STORE_CRATE = _STORE_BASKET.replace("basket", "crate").replace("Basket", "Crate")
_SHOP_CLASSES = {
    "shop/basket.py": "class Basket:\n    def first(self) -> int:\n        return 1\n",
    "shop/crate.py": "class Crate:\n    def first(self) -> int:\n        return 2\n",
    "shop/store.py": _STORE_BASKET,
    "shop/use.py": "from shop.store import Store\n\n\ndef use():\n    return Store().items().first()\n",
}


with description("Clean Engineering reading code into its graph"):
    with context("with a getter whose return type is another class"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/cart.py": _CART,
                    "shop/checkout.py": (
                        "from shop.cart import Cart\n\n\n"
                        "class Checkout:\n"
                        "    @property\n"
                        "    def basket(self) -> Cart:\n"
                        "        return Cart()\n"
                    ),
                }
            )

        with it("should give the getter's property node a hasType edge to the class it returns"):
            expect(_targets(self.fixture, "hasType", "basket")).to(equal(["Cart"]))

        with it("should make the owning class depend on the class the getter returns"):
            expect(_targets(self.fixture, "dependsOn", "Checkout")).to(equal(["Cart"]))

    with context("with a getter named like a class that returns text"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/cart.py": _CART,
                    "shop/label.py": (
                        "class Label:\n"
                        "    @property\n"
                        "    def cart(self) -> str:\n"
                        "        return 'cart'\n"
                    ),
                }
            )

        with it("should give the getter's property node no hasType edge"):
            expect(_targets(self.fixture, "hasType", "cart")).to(equal([]))

    with context("with a script property whose type writes a name that holds a class's name inside it"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "app/store.ts": "export class Store {\n  count(): number { return 1 }\n}\n",
                    "app/shelf.ts": "import { $Store } from './outside'\n\nexport class Shelf {\n  constructor(public kept: $Store) {}\n}\n",
                }
            )

        with it("should give the property no hasType edge to the class whose name is only part of the name written"):
            expect(_targets(self.fixture, "hasType", "kept")).to(equal([]))

    with context("with an operation that takes parameters"):
        with before.all:
            self.fixture = practice_from_files(
                {"shop/till.py": "class Till:\n    def charge(self, amount: int, note: str) -> None:\n        pass\n"}
            )
            self.charge = next(node for node in self.fixture.practice.reading.in_graph.nodes("Operation") if node.name == "charge")

        with it("should link each parameter through hasParameter, in the order the operation declares them"):
            expect([edge.child.name for edge in self.fixture.practice.reading.graph.edges.from_parent("hasParameter", self.charge)]).to(
                equal(["amount", "note"])
            )

        with it("should hold each parameter at its operation's path, then its own name"):
            taken = [edge.child for edge in self.fixture.practice.reading.graph.edges.from_parent("hasParameter", self.charge)]
            expect([parameter.path for parameter in taken]).to(equal([f"{self.charge.path}/amount", f"{self.charge.path}/note"]))

        with it("should keep no copy of the parameters as a fact beside the parameter nodes"):
            expect(self.charge.facts).not_to(have_key("parameters"))

    with context("with a getter parsed and not yet read into a graph"):
        with before.all:
            parsed = PythonCleanEngineeringModel().parse("class Till:\n    @property\n    def total(self) -> int:\n        return 0\n")
            self.getter = parsed.file_module().classes[0].operations[0]

        with it("should already say it is read as a property"):
            expect(self.getter.type).to(equal("Property"))

        with it("should still be an operation that is a property"):
            expect(self.getter.is_property).to(be_true)

    with context("with a module whose public file documents its internal design under a heading"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/module-context.md": "# Shop\n",
                    "shop/cart.py": '"""The cart.\n\n## Internal\n\nHow lines are kept."""\n\n\nclass Cart:\n    pass\n',
                    "shop/_helpers.py": "# _ holds nothing public\n",
                }
            )
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should read the documentation from the module the file was parsed into"):
            expect(self.shop.get_fact("public_source_internal")).to(equal("heading"))

        with it("should count only its public files"):
            expect(self.shop.get_fact("public_source_files")).to(equal(1))

    with context("with a module whose other public file does not parse, read by a load of one edited file"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/module-context.md": "# Shop\n",
                    "shop/cart.py": _CART,
                    "shop/broken.py": "class Broken(:\n    pass\n",
                }
            )
            self.fixture.read_only(["shop/cart.py"])
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should keep the file that does not parse, as a load of the whole folder does"):
            expect(list(_not_parsing(self.fixture.practice))).to(equal(["shop/broken.py"]))

    with context("with a Python file that starts with a byte-order mark"):
        with before.all:
            self.fixture = practice_from_files(
                {"shop/.context/module-context.md": "# Shop\n", "shop/bom.py": "﻿class BomOnly:\n    pass\n"}
            )

        with it("should read the byte-order mark as the file's start, and the class the file declares"):
            expect([node.name for node in self.fixture.practice.reading.in_graph.nodes("OoadClass")]).to(equal(["BomOnly"]))

    with context("with a Stories story-map board among the edited files"):
        with before.all:
            board = WhiteboardStoryMap().copy_of(round_trip_story_map()).save()
            self.fixture = practice_from_files(
                {
                    ".context/story-map.whiteboard": board,
                    "shop/.context/module-context.md": "# Shop\n",
                    "shop/story-map.whiteboard": board,
                    "shop/cart.py": _CART,
                }
            )
            self.fixture.read_only([".context/story-map.whiteboard", "shop/story-map.whiteboard", "shop/cart.py"])
            self.in_graph = self.fixture.practice.reading.in_graph
            self.shop = next(node for node in self.in_graph.nodes("Module") if node.name == "shop")

        with it("should read the code, and no class from the board"):
            expect([node.name for node in self.in_graph.nodes("OoadClass")]).to(equal(["Cart"]))

        with it("should not keep the board as a source that does not parse"):
            expect(_not_parsing(self.fixture.practice)).to(equal({}))

    with context("with a Clean Engineering modules board beside the code"):
        with before.all:
            board = _modules_board()
            self.fixture = practice_from_files(
                {
                    ".context/modules.whiteboard": board,
                    "shop/.context/module-context.md": "# Shop\n",
                    "shop/modules.whiteboard": board,
                    "shop/cart.py": _CART,
                }
            )
            self.fixture.read_only([".context/modules.whiteboard", "shop/cart.py"])
            self.in_graph = self.fixture.practice.reading.in_graph
            self.shop = next(node for node in self.in_graph.nodes("Module") if node.name == "shop")

        with it("should read the code, and no class from the board, as the board draws the design and is not source"):
            expect([node.name for node in self.in_graph.nodes("OoadClass")]).to(equal(["Cart"]))

        with it("should not keep the board as a source that does not parse"):
            expect(_not_parsing(self.fixture.practice)).to(equal({}))

    with context("with a whiteboard file that is not a saved board"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/module-context.md": "# Shop\n",
                    "shop/cart.py": _CART,
                    "shop/broken.whiteboard": "{not a board",
                }
            )
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should keep the file as a source that does not parse"):
            expect(list(_not_parsing(self.fixture.practice))).to(equal(["shop/broken.whiteboard"]))

    with context("with a class read again by a refresh"):
        with before.all:
            self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/till.py": "class Till:\n    pass\n"})
            self.index = self.fixture.practice.reading.code_index
            self.index.classes_named("Cart")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
            self.cart = next(node for node in self.fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Cart")

        with it("should name the class the refresh read, not the one it replaced"):
            expect(self.index.classes_named("Cart")).to(equal([self.cart]))

        with it("should be the index the class rules ask"):
            expect([each.node for each in ProductionClasses(self.fixture.practice.reading).named("Till")]).to(equal(self.index.classes_named("Till")))

    # Hardening regression run (graph_incremental_heavy_spec): a refresh kept a folder's node as the build before left
    # it, so a file added or deleted was not counted among its public files and a deleted file's imports stayed on it.
    with context("with a file of its folder deleted and refreshed"):
        with before.all:
            self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/till.py": "from pathlib import Path\n\n\nclass Till:\n    pass\n"})
            (self.fixture.root / "shop/till.py").unlink()
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/till.py")])
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Package") if node.name == "shop")

        with it("should count only the public files still in the folder"):
            expect(self.shop.get_fact("public_source_files")).to(equal(1))

        with it("should keep no import of the file deleted"):
            expect(sorted(self.shop.get_fact("imported_classes_by_file") or {})).to(equal(["shop/cart.py"]))

    # Card 3010252d6928 (#187): a folder counts the documentation of each of its public files, so a refresh of one file
    # parsed every other file of its folder again; a file that has not changed since a read parsed it keeps what it wrote.
    with context("with one file of its folder refreshed, the others unchanged"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/till.py": _TILL})
            (self.fixture.root / "shop/cart.py").write_text(_CART + "\n", encoding="utf-8")
            # A parse of the till now would find it broken, so what the folder says of it can only be what was kept.
            self.parsed = _refresh_noting_parses(self.fixture, "shop/cart.py", refused={"till.py"})
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should parse none of the unchanged files again"):
            expect("till.py" in self.parsed).to(equal(False))

        with it("should keep what the unchanged files document, as a read parsed it"):
            expect(self.shop.get_fact("public_source_internal")).to(equal("heading"))

    # Card 4cf85933af2c: what a read kept of each file's documentation was not saved with the graph, so the first
    # refresh after a start parsed every file of the folder again, 0.6 s of it for harness/graph's 98 files.
    with context("with one file of its folder refreshed, in a graph held from its saved file as a start holds it"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/till.py": _TILL})
            graph = self.fixture.practice.reading.graph
            graph.practices.hold(SavedGraph.from_document(json.loads(json.dumps(SavedGraph.from_graph(graph).document))))
            (self.fixture.root / "shop/cart.py").write_text(_CART + "\n", encoding="utf-8")
            self.parsed = _refresh_noting_parses(self.fixture, "shop/cart.py", refused={"till.py"})
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should parse none of the unchanged files again"):
            expect("till.py" in self.parsed).to(equal(False))

        with it("should keep what the unchanged files document"):
            expect(self.shop.get_fact("public_source_internal")).to(equal("heading"))

    # Card baf9af6cecfc (the Graph robot): opening one code file of a graph opened by names parsed every public sibling
    # of its folder for its documentation, 1.0 s for harness/graph, and read every model document of its folder,
    # adding 1,311 nodes of classes whose code nobody opened.
    with context("with one file of its folder opened, in a graph opened by names"):
        with before.all:
            self.made = SPEC_FOLDERS.temporary()
            root = Path(self.made.name).resolve()
            files = {"shop/.context/module-context.md": "# Shop\n", "shop/.context/shop-model.md": _SHOP_LEDGER, "shop/cart.py": _CART, "shop/till.py": _TILL}
            for path, text in files.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            self.graph = Graph(PRACTICE_CATALOGUE.create_all())
            self.graph.reads.open_names(root)
            self.reading = self.graph.practices.named("clean_engineering").reading
            self.parsed = _parses_while(self.reading.practice.formats, lambda: self.graph.reads.open_files([root / "shop/cart.py"]))
            self.shop = next(node for node in self.reading.in_graph.nodes("Module") if node.name == "shop")

        with after.all:
            self.made.cleanup()

        with it("should parse no sibling the graph has not read"):
            expect(self.parsed).to(equal(["cart.py"]))

        with it("should say how many of the folder's public files are not read yet"):
            expect(self.shop.get_fact(PUBLIC_SOURCES_NOT_READ)).to(equal(1))

        with it("should read no model document of the folder"):
            expect([node.name for node in self.reading.in_graph.nodes("OoadClass")]).not_to(contain("Ledger"))

        with context("then the folder opened"):
            with before.all:
                self.graph.reads.open_node("clean_engineering", self.shop)
                self.shop = next(node for node in self.reading.in_graph.nodes("Module") if node.name == "shop")

            with it("should read what every public file documents"):
                expect(self.shop.get_fact("public_source_internal")).to(equal("heading"))

            with it("should read the folder's model documents"):
                expect([node.name for node in self.reading.in_graph.nodes("OoadClass")]).to(contain("Ledger"))

    # Card c7d3910ee1df (Panel, card 7b577c6c43cc): holding the names of a code file in a folder the graph did not hold
    # handed the new folder's files to LoadScope as text, so every edit told the chat "'str' object has no attribute
    # 'is_file'" and the class was never held.
    with context("with the names of a code file held, in a folder of a graph opened by names that it does not hold yet"):
        with before.all:
            self.made = SPEC_FOLDERS.temporary()
            root = Path(self.made.name).resolve()
            files = {"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART}
            for path, text in files.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            self.graph = Graph(PRACTICE_CATALOGUE.create_all())
            self.graph.reads.open_names(root)
            self.reading = self.graph.practices.named("clean_engineering").reading
            (root / "shop/checkout").mkdir()
            (root / "shop/checkout/till.py").write_text(_TILL, encoding="utf-8")
            self.reading.hold_names([root / "shop/checkout/till.py"])

        with after.all:
            self.made.cleanup()

        with it("should hold the class under the folder added for it"):
            till = next(node for node in self.reading.in_graph.named_only("OoadClass") if node.name == "Till")
            expect(till.parent.name).to(equal("checkout"))

    # Card 4ce06e39d4e0: what a sibling documents is kept only while it is unchanged, and a sibling that does not parse
    # stays on its folder with the reason while it is kept.
    with context("with one file of its folder refreshed and a sibling changed"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/till.py": _TILL})
            (self.fixture.root / "shop/till.py").write_text(_TILL_UNNOTED, encoding="utf-8")
            (self.fixture.root / "shop/cart.py").write_text(_CART + "\n", encoding="utf-8")
            self.parsed = _refresh_noting_parses(self.fixture, "shop/cart.py")
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should parse the changed sibling again"):
            expect("till.py" in self.parsed).to(equal(True))

        with it("should read what the changed sibling documents now"):
            expect(self.shop.get_fact("public_source_internal")).to(equal(""))

    with context("with one file of its folder refreshed beside a sibling that does not parse"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/broken.py": _BROKEN})
            (self.fixture.root / "shop/cart.py").write_text(_CART + "\n", encoding="utf-8")
            self.parsed = _refresh_noting_parses(self.fixture, "shop/cart.py")
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should not parse the sibling again"):
            expect("broken.py" in self.parsed).to(equal(False))

        with it("should keep the sibling with the reason it does not parse"):
            expect(_not_parsing(self.fixture.practice)).to(equal(_BROKEN_REASON))

    # Card 29abf656bc6d: a file that does not parse is kept as this read decides it, so a file fixed since is no
    # longer kept, however the refresh reached it.
    with context("with a sibling that did not parse fixed since, and another file of its folder refreshed"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/broken.py": _BROKEN})
            (self.fixture.root / "shop/broken.py").write_text("class Broken:\n    pass\n", encoding="utf-8")
            (self.fixture.root / "shop/cart.py").write_text(_CART + "\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should no longer keep the sibling as a file that does not parse"):
            expect(_not_parsing(self.fixture.practice)).to(equal({}))

    with context("with a file that did not parse fixed and refreshed"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/broken.py": _BROKEN})
            (self.fixture.root / "shop/broken.py").write_text("class Broken:\n    pass\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/broken.py")])
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should no longer keep the file as one that does not parse"):
            expect(_not_parsing(self.fixture.practice)).to(equal({}))

    # Card 73e32fe5b805: a file deleted since is no file a read decides, so it is dropped because it is gone.
    with context("with a file that did not parse deleted and refreshed"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/broken.py": _BROKEN})
            (self.fixture.root / "shop/broken.py").unlink()
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/broken.py")])
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should no longer keep the file deleted as one that does not parse"):
            expect(_not_parsing(self.fixture.practice)).to(equal({}))

    # Card 7628576f6be6: a graph saved to JSON and read back keeps each file that does not parse with its reason, so the source-parses rule reports it from the graph read back as from the graph read.
    with context("with a folder holding a file that does not parse, its graph saved and read back"):
        with before.all:
            from harness.graph.rule_context import RuleCheckContext
            from harness.graph.rule_fixture import SchemaRuleRun
            from cdd_guidance.practices.clean_engineering.rules.rule_examples import BY_SLUG

            fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/broken.py": _BROKEN})
            fixture.practice.reading.in_graph.rule_run.check()
            graph = Graph()
            graph.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(fixture.practice.reading.graph).text))
            self.restored = graph.practices.named(fixture.practice.key)
            broken = self.restored.reading.in_graph.nodes("UnreadableSource")[0]
            self.reported = SchemaRuleRun(BY_SLUG["source-parses"], RuleCheckContext(self.restored)).node_hits(broken)

        with it("should keep the file with the same reason"):
            expect(_not_parsing(self.restored)).to(equal(_BROKEN_REASON))

        with it("should report the file with its path and reason"):
            expect(self.reported).to(equal([
                "Source file shop/broken.py: Python does not parse at line 1: invalid syntax; fix it so its classes can be checked."
            ]))

    # Card 6f0dc3a37b1d: the documentation a sibling wrote is kept only while the file is as the read that parsed it
    # found it, so an edit the kept time and size cannot tell apart, or one made while a read parsed the file, is read.
    with context("with a sibling edited while a read parses it"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/till.py": _TILL})
            till = self.fixture.root / "shop/till.py"
            till.write_text(_TILL + "\n", encoding="utf-8")
            formats = self.fixture.practice.formats
            for_file = type(formats).for_file
            edit = lambda path: till.write_text(_TILL_UNNOTED + "\n\n# edited while parsed\n", encoding="utf-8") if path.name == "till.py" else None
            type(formats).for_file = lambda held, path: (edit(path), for_file(held, path))[1]
            try:
                self.fixture.practice.reading.graph.refresh([str(till)])
            finally:
                type(formats).for_file = for_file
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should read what the sibling documents now at the next refresh"):
            expect(self.shop.get_fact("public_source_internal")).to(equal(""))

    with context("with a sibling rewritten at the same size and modification time"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/till.py": _TILL})
            till = self.fixture.root / "shop/till.py"
            stamp = till.stat()
            till.write_text(_TILL_UNNOTED, encoding="utf-8")
            os.utime(till, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
            (self.fixture.root / "shop/cart.py").write_text(_CART + "\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should read what the sibling documents now"):
            expect(self.shop.get_fact("public_source_internal")).to(equal(""))

    with context("with a sibling deleted and refreshed"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/cart.py": _CART, "shop/till.py": _TILL})
            till = self.fixture.root / "shop/till.py"
            till.unlink()
            self.fixture.practice.reading.graph.refresh([str(till)])
            self.shop = next(node for node in self.fixture.practice.reading.in_graph.nodes("Module") if node.name == "shop")

        with it("should keep no documentation of the file deleted"):
            expect(list(self.shop.get_fact(PUBLIC_SOURCES_READ))).to(equal(["cart.py"]))

    # Card 3010252d6928 (#187): a refresh linked the type of every property, operation and parameter the practice holds
    # again, about 2 s of each one-file refresh of this repository; it links again only those of the files it links
    # (*RelinkedFiles*), and every other member keeps the edges to the classes its type names.
    with context("with one file refreshed whose names no other file writes"):
        with before.all:
            self.fixture = practice_from_files({
                "shop/cart.py": "class Line:\n    pass\n\n\nclass Cart:\n    def __init__(self) -> None:\n        self.line: Line = Line()\n",
                "shop/till.py": "class Coin:\n    pass\n\n\nclass Till:\n    def __init__(self) -> None:\n        self.coin: Coin = Coin()\n",
            })
            (self.fixture.root / "shop/cart.py").write_text("class Line:\n    pass\n\n\nclass Cart:\n    def __init__(self) -> None:\n        self.line: Line = Line()  # one line\n", encoding="utf-8")
            linked: list[str] = []
            link_property = ClassNodes._link_property
            ClassNodes._link_property = lambda nodes, cls, prop: (linked.append(prop.name), link_property(nodes, cls, prop))[1]
            try:
                self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
            finally:
                ClassNodes._link_property = link_property
            self.linked = linked
            in_graph = self.fixture.practice.reading.in_graph
            self.till = next(node for node in in_graph.nodes("OoadClass") if node.name == "Till")

        with it("should link again only the members of the file it read"):
            expect(self.linked).to(equal(["line"]))

        with it("should keep the edges of the members it did not link again"):
            expect([edge.child.name for edge in self.fixture.practice.reading.graph.edges.from_parent("relative", self.till)]).to(equal(["coin"]))

    # Card 4ce06e39d4e0: a member of a file the refresh did not read is linked again when its type names a class the
    # refresh dropped, added or read again, so a refresh that linked too few files would leave it linked to the wrong
    # class or to none.
    # Two files beside the till declare Line, so the till's Line, which it does not import, names neither; once the
    # refresh drops one, it names the other.
    with context("with a refresh that drops one of two classes of the name a member of another file names"):
        with before.all:
            till = "class Till:\n    def __init__(self) -> None:\n        self.line: Line = Line()\n"
            self.fixture = practice_from_files(
                {"shop/cart.py": "class Line:\n    pass\n\n\nclass Cart:\n    pass\n", "shop/line.py": "class Line:\n    pass\n", "shop/till.py": till}
            )
            (self.fixture.root / "shop/cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])

        with it("should link the member to the class of the name left"):
            expect(_types_of_till(self.fixture)).to(equal([("Line", "shop/line.py")]))

    # Card 01719d6c86bb: a class renamed in the file a refresh reads can take the name a member of an unchanged file
    # names. Here the till's Line, which it does not import, names the one Line until the cart's Item is renamed Line;
    # then two files declare Line, so it names neither, and only a refresh that links the till again drops the edge.
    with context("with a refresh that renames a class to the name a member of another file names"):
        with before.all:
            till = "class Till:\n    def __init__(self) -> None:\n        self.line: Line = Line()\n"
            self.fixture = practice_from_files(
                {"shop/cart.py": "class Item:\n    pass\n", "shop/line.py": "class Line:\n    pass\n", "shop/till.py": till}
            )
            self.before = _types_of_till(self.fixture)
            (self.fixture.root / "shop/cart.py").write_text("class Line:\n    pass\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])

        with it("should have linked the member to the one class of the name before the rename"):
            expect(self.before).to(equal([("Line", "shop/line.py")]))

        with it("should link the member to neither class of the name once two declare it"):
            expect(_types_of_till(self.fixture)).to(equal([]))

        with it("should leave the member's class depending on neither class of the name"):
            reading = self.fixture.practice.reading
            till = next(node for node in reading.in_graph.nodes("OoadClass") if node.name == "Till")
            expect([edge.child.name for edge in reading.graph.edges.from_parent("dependsOn", till)]).to(equal([]))

        # Card 1f9a67ec31b2: the till builds its Line, which the read keeps as a composition.
        with it("should leave the member's class in no relationship with either class of the name"):
            expect(_relationships_of_till(self.fixture)).to(equal([]))

    # Cards 1f9a67ec31b2 and bea349e7e47c: a refresh makes again only the relationships the read found from a class's
    # fields; one a person wrote on the class's model stays as they wrote it. The till and its model sit in pos, apart
    # from the basket the refresh reads, so the refresh links the till again, since it names Basket, without reading
    # pos's model again. Two things keep the written aggregation as it is: it carries no read mark, so the refresh does
    # not drop it (ClassNodes.link_types), and the fields read again make no relationship for a pair that already has
    # one of any kind (FieldLinks), so no association is read back beside it.
    with context("with a relationship a person wrote on a class a refresh links again without reading its model"):
        with before.all:
            model = "# pos\n\n## Till <<Entity>>\n\n------\n+ << aggregation >> line: Line\n----\n"
            till = (
                "from shop.cart import Line\nfrom shop.basket import Basket, Purse\n\n\nclass Till:\n"
                "    def __init__(self, line: Line, basket: Basket) -> None:\n        self.line: Line = line\n        self.basket: Basket = basket\n"
            )
            self.fixture = practice_from_files({
                "shop/cart.py": "class Line:\n    pass\n", "shop/basket.py": "class Basket:\n    pass\n", "pos/till.py": till,
                "shop/.context/module-context.md": "# Shop\n", "pos/.context/module-context.md": "# Pos\n", "pos/.context/pos-model.md": model,
            })
            # The basket's file now declares the purse the till's file imports, so the till's file links again.
            (self.fixture.root / "shop/basket.py").write_text("class Basket:\n    pass\n\n\nclass Purse:\n    pass\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/basket.py")])

        with it("should link the till's file again"):
            expect(self.fixture.practice.reading.relinked_files.files).to(contain("pos/till.py"))

        # Card 30f81e1f461f: exactly the written aggregation, so a relationship read again beside it fails the example.
        with it("should keep only the relationship the person wrote with Line"):
            expect(_relationship_marks_of_till(self.fixture.practice.reading, "Line")).to(equal([("aggregation", [])]))

        with it("should read again the relationship the till's other field gives it"):
            expect(_relationship_marks_of_till(self.fixture.practice.reading, "Basket")).to(equal([("association", [REACHED_FACT, THROUGH_FACT])]))

    # Card 2d981fb8cda1: the read found the till's association with Line first, then a person wrote that same
    # relationship on the till's model. The written relationship is one edge with the read one, and keeps no read mark,
    # so a refresh that links the till again without reading its model never drops it.
    with context("with a relationship a person writes on a class after the read found the same one"):
        with before.all:
            self.written = _WrittenAfterTheRead("<< association >> line: Line")

        with it("should have read the association from the till's field first"):
            expect(self.written.read_first).to(equal([("association", [REACHED_FACT, THROUGH_FACT])]))

        # Card 062b6de15bc1: neither mark of the read stays on the written relationship, nor comes back in its save.
        with it("should keep the association the person wrote with no read mark"):
            expect(self.written.written).to(equal([("association", [])]))

        with it("should save the association the person wrote with no read mark"):
            expect(self.written.saved).to(equal([("association", [])]))

        with it("should keep the association the person wrote through a refresh that links the till again"):
            expect(_relationship_marks_of_till(self.written.fixture.practice.reading, "Line")).to(equal([("association", [])]))

        # Card f8de84d0a6bc: the written association takes the read one's place, so the till's relationships keep
        # their order in the explorer.
        with it("should keep the association with Line before the one with Basket"):
            expect(self.written.order).to(equal(["Line", "Basket"]))

    # Card eb658b554046: the read found the till's association with Line, then a person wrote a composition between the
    # same two classes. The written one stands for the pair, so the read association goes as soon as the model is read.
    with context("with a relationship of another kind a person writes on a class after the read found one"):
        with before.all:
            self.written = _WrittenAfterTheRead("<< composition >> line: Line")

        with it("should have read the association from the till's field first"):
            expect(self.written.read_first).to(equal([("association", [REACHED_FACT, THROUGH_FACT])]))

        with it("should keep only the composition the person wrote"):
            expect(self.written.written).to(equal([("composition", [])]))

        with it("should save only the composition the person wrote"):
            expect(self.written.saved).to(equal([("composition", [])]))

        # Card 30f81e1f461f: not ClassNodes._forget_read_of, which acts when the model is read. The refresh of the basket
        # links the till again: it drops the till's relationships read from its fields, reads the fields again, and makes
        # none for a pair a person wrote a relationship on, whatever its kind (FieldLinks), so no association comes back
        # beside the composition.
        with it("should keep only the composition the person wrote through a refresh that links the till again"):
            expect(_relationship_marks_of_till(self.written.fixture.practice.reading, "Line")).to(equal([("composition", [])]))

    # Card af27ad3fcfee: a person wrote two relationships of different kinds between the till and Line, the association
    # the read found first among them. Each written kind stands, so the read association keeps its place before Basket.
    with context("with two relationships of different kinds a person writes between the same two classes"):
        with before.all:
            self.written = _WrittenAfterTheRead("<< association >> line: Line", "<< composition >> spare: Line")

        with it("should keep both relationships the person wrote with no read mark"):
            expect(self.written.written).to(equal([("composition", []), ("association", [])]))

        with it("should keep the association with Line before the one with Basket"):
            expect(self.written.order).to(equal(["Line", "Line", "Basket"]))

    with context("with a refresh that adds a class a member of another file names"):
        with before.all:
            self.fixture = practice_from_files({"shop/cart.py": "class Item:\n    pass\n", "shop/till.py": _till_of("Line")})
            (self.fixture.root / "shop/cart.py").write_text("class Item:\n    pass\n\n\nclass Line:\n    pass\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])

        with it("should link the member to the class added"):
            expect(_types_of_till(self.fixture)).to(equal([("Line", "shop/cart.py")]))

    with context("with a refresh of the file of a class a member of another file names, the class kept"):
        with before.all:
            self.fixture = practice_from_files({"shop/cart.py": "class Line:\n    pass\n", "shop/till.py": _till_of("Line")})
            (self.fixture.root / "shop/cart.py").write_text("class Line:\n    pass  # read again\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
            self.line = next(node for node in self.fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Line")
            self.till_line = next(node for node in self.fixture.practice.reading.in_graph.nodes("Property") if node.source.file == "shop/till.py")

        with it("should link the member to the class as read again"):
            expect([edge.child is self.line for edge in self.fixture.practice.reading.graph.edges.from_parent("hasType", self.till_line)]).to(equal([True]))

    # Card df1f8e4d6e28: the till calls the cart's operation through what a factory answers, so its text names no class
    # of the cart's file; only the edge it lost when the refresh read the cart's file again says to link it again.
    with context("with a refresh of the file of an operation a member of another file calls without naming its class"):
        with before.all:
            self.fixture = practice_from_files({
                "shop/cart.py": "class Cart:\n    def total(self) -> int:\n        return 1\n",
                "shop/factory.py": "from shop.cart import Cart\n\n\ndef make() -> Cart:\n    return Cart()\n",
                "shop/till.py": "from shop.factory import make\n\n\nclass Till:\n    def pay(self) -> int:\n        return make().total()\n",
            })
            (self.fixture.root / "shop/cart.py").write_text("class Cart:\n    def total(self) -> int:\n        return 1  # read again\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
            in_graph = self.fixture.practice.reading.in_graph
            self.total = next(node for node in in_graph.nodes("Operation") if node.name == "total")
            self.pay = next(node for node in in_graph.nodes("Operation") if node.name == "pay")

        with it("should link the member to the operation as read again"):
            invoked = [edge.child for edge in self.fixture.practice.reading.graph.edges.from_parent("invokes", self.pay)]
            expect([node is self.total for node in invoked if node.name == "total"]).to(equal([True]))


    # Card 9a4a99728aad: each refresh read the text of every code file the graph holds again from disk, to ask whether
    # it names what the refresh changed, and each spec's text again for the classes it imports, about 1 s of a check of
    # one file; a file is read again only when it changed since. A file in the folder of the file refreshed is still
    # read, for the text its documentation was kept from (``PUBLIC_SOURCES_READ``), so the file left is in another folder.
    with context("with a refresh of one file, beside a file of another folder and a spec it leaves as they were"):
        with before.all:
            from pathlib import Path

            from cdd_guidance.practices.source_code import script_imports

            self.fixture = practice_from_files({
                "shop/cart.py": "class Line:\n    pass\n",
                "till/till.py": _till_of("Line"),
                "till/till_spec.py": "from till.till import Till\n\n\nclass FakeTill(Till):\n    pass\n",
            })
            (self.fixture.root / "shop/cart.py").write_text("class Line:\n    pass\n\n\nclass Tray:\n    pass\n", encoding="utf-8")
            self.imports_read: list[str] = []
            kept_imports = script_imports.ScriptImports.class_references
            script_imports.ScriptImports.class_references = lambda imports, file, *args, **kwargs: (self.imports_read.append(_whole_path(file)), kept_imports(imports, file, *args, **kwargs))[1]
            try:
                with files_read() as self.read:
                    self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
            finally:
                script_imports.ScriptImports.class_references = kept_imports

        with it("should not read the file it left again"):
            expect([(self.fixture.root / file).resolve() in self.read for file in ("shop/cart.py", "till/till.py")]).to(equal([True, False]))

        with it("should not read the classes the spec imports again"):
            expect(_whole_path(self.fixture.root / "till/till_spec.py") in self.imports_read).to(equal(False))

        with it("should keep the files' texts with the files every reader of its graph shares"):
            reading = self.fixture.practice.reading
            expect(reading.code_index.kept_files is KeptCodeFiles.of(reading.graph)).to(equal(True))

    # Card 055a899e26f5: what the code index keeps of a file between refreshes follows the file: its text as it is now
    # once it changed, and nothing once a refresh names it deleted or renamed.
    with context("with a file kept between refreshes"):
        with before.each:
            self.fixture = practice_from_files({"shop/cart.py": "class Line:\n    pass\n", "till/till.py": _till_of("Line")})
            self.till = self.fixture.root / "till/till.py"
            self.reading = self.fixture.practice.reading
            # A refresh that changes a class name asks every file the graph holds whether it names it, so it keeps them.
            (self.fixture.root / "shop/cart.py").write_text("class Line:\n    pass\n\n\nclass Tray:\n    pass\n", encoding="utf-8")
            self.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])

        with it("should keep it"):
            expect(self.till in self.reading.code_index.kept_files).to(equal(True))

        with context("that then changes"):
            with it("should give its text as it is now"):
                self.till.write_text(_till_of("Line") + "\n# read again\n", encoding="utf-8")
                self.reading.graph.refresh([str(self.till)])
                expect(self.reading.code_index.answers.text_of("till/till.py")).to(equal(_till_of("Line") + "\n# read again\n"))

        with context("that a refresh then names deleted"):
            with it("should keep it no longer"):
                self.till.unlink()
                self.reading.graph.refresh([str(self.till)])
                expect(self.till in self.reading.code_index.kept_files).to(equal(False))

        with context("that a refresh then names renamed"):
            with before.each:
                self.register = self.till.with_name("register.py")
                self.till.rename(self.register)
                self.reading.graph.refresh([str(self.till), str(self.register)])

            with it("should keep its old path no longer"):
                expect(self.till in self.reading.code_index.kept_files).to(equal(False))

            with it("should give its text under its new path"):
                expect(self.reading.code_index.answers.text_of("till/register.py")).to(equal(_till_of("Line")))


    # Card 055a899e26f5: the classes a spec's own text imports are kept by its text, and a script's imports also mean
    # what the path aliases of its nearest tsconfig say; a tsconfig changed since leads its imports to the folder it names
    # now.
    with context("with a script spec importing through a tsconfig alias the tsconfig then changes"):
        with before.all:
            import json

            def tsconfig(target: str) -> str:
                return json.dumps({"compilerOptions": {"baseUrl": ".", "paths": {"@shop/*": [f"../{target}/*"]}}})

            self.fixture = practice_from_files({
                "shop/line.ts": "export class Line {}\n",
                "other/line.ts": "export class Line {}\n",
                "web/tsconfig.json": tsconfig("shop"),
                "web/till.spec.ts": "import { Line } from '@shop/line';\n\nclass FakeLine extends Line {}\n",
            })
            index = self.fixture.practice.reading.code_index
            self.before = index.file("web/till.spec.ts").class_named("Line").source.file
            (self.fixture.root / "web/tsconfig.json").write_text(tsconfig("other"), encoding="utf-8")
            index.forget()
            self.after = index.file("web/till.spec.ts").class_named("Line").source.file

        with it("should name the class of the folder the alias named first"):
            expect(self.before).to(equal("shop/line.ts"))

        with it("should name the class of the folder the alias names now"):
            expect(self.after).to(equal("other/line.ts"))


    # Hardening regression run (graph_build_heavy_spec): OoadClass's property named properties took the place of the
    # group its class's properties sit under, so it was its own parent and a save walking up from it never ended.
    with context("with a class whose property is named as the group its properties sit under"):
        with before.all:
            ledger = "from shop.entry import Entry\n\n\nclass Ledger:\n    def __init__(self) -> None:\n        self.properties: list[Entry] = []\n        self.total: int = 0\n\n    def add(self, entry: Entry) -> None:\n        self.properties.append(entry)\n        self.total += 1\n"
            self.fixture = practice_from_files({"shop/entry.py": "class Entry:\n    pass\n", "shop/ledger.py": ledger})
            self.members = [node for node in self.fixture.practice.reading.in_graph.nodes("Property") if node.name in ("properties", "total")]

        with it("should hang no property under a property, itself included"):
            expect([(member.name, member.parent is not None and member.parent.type == "Property") for member in sorted(self.members, key=lambda member: member.name)]).to(equal([("properties", False), ("total", False)]))

    with context("with members that call and read another object's members"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "app/board.ts": (
                        "export class Board {\n"
                        "  get shown(): string[] { return [] }\n"
                        "  select(name: string): void { this.picked = name }\n"
                        "}\n\n"
                        "export class BoardClient {\n"
                        "  constructor(private board: Board) {}\n"
                        "  select(): void {\n"
                        "    this.board.select('x')\n"
                        "  }\n"
                        "  opensLeft(): boolean {\n"
                        "    return this.board.shown.length > 2\n"
                        "  }\n"
                        "}\n"
                    ),
                }
            )

        # `private board: Board` in the constructor is a field the client holds, so each operation also reads it.
        with it("should record that an operation invokes the member of its name it calls on another object"):
            expect(_targets(self.fixture, "invokes", "select")).to(equal(["board", "select"]))

        with it("should record that an operation invokes the property it reads"):
            expect(_targets(self.fixture, "invokes", "opensLeft")).to(equal(["board", "shown"]))

    with context("with a class whose heritage clause holds braced type arguments"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "app/page.tsx": (
                        "export class PageFailureView extends Component<{ children: ReactNode }, { failure: string }> {\n"
                        "  render() {\n"
                        "    return this.props.children\n"
                        "  }\n"
                        "}\n"
                    ),
                }
            )

        with it("should read the members of the class body, not of the type arguments"):
            expect(_targets(self.fixture, "owns", "PageFailureView")).to(equal(["render"]))

    with context("with members declared with no body"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "ts/shape.ts": "export abstract class Shape {\n  abstract area(width: number): number;\n}\n",
                    "ts/drawable.ts": "export interface Drawable {\n  draw(scale: number): void;\n}\n",
                }
            )

        def _exempt(self, name: str) -> list:
            member = next(node for node in self.fixture.practice.reading.in_graph.nodes("Operation") if node.name == name)
            return member.get_fact("exempt_relationships") or []

        with it("should not hold a TypeScript abstract member to invokes"):
            expect(self._exempt("area")).to(equal(["invokes"]))

        with it("should read no TypeScript interface's method, so none is held to invokes"):
            names = [node.name for node in self.fixture.practice.reading.in_graph.nodes("Operation")]
            expect(names).not_to(contain("draw"))

    with context("with a spec beside the code"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/cart.py": _CART,
                    "shop/cart_spec.py": "class CartSpec:\n    def check(self, cart) -> None:\n        assert cart\n",
                }
            )

        with it("should hold none of the spec's members to the relationships the schema requires"):
            in_graph = self.fixture.practice.reading.in_graph
            check = next(node for node in in_graph.nodes("Operation") if node.name == "check")
            required = {requirement.field for requirement in in_graph.rule_run.schema.requirements if "Operation" in requirement.owner.node_types}
            expect(required - set(check.get_fact("exempt_relationships") or [])).to(equal(set()))

    with context("with a folder holding only story tests"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/cart.py": _CART,
                    "shop/pay/pay_story.test.py": "with story('Pay'):\n    pass\n",
                }
            )

        with it("should not hold the folder's package to the participants a package of production code needs"):
            package = next(node for node in self.fixture.practice.reading.in_graph.nodes("Package") if node.name == "pay")
            expect(package.get_fact("exempt_relationships")).to(equal(["participants"]))

    # Card 246cdb2eb1ba: the facts a read changed in meaning are named only by a refresh that read again a member answering
    # another class than before.
    with context("the facts a read changed in meaning"):
        with context("of a whole read"):
            with it("should be none"):
                fixture = practice_from_files(_SHOP_CLASSES)
                expect(fixture.practice.reading.facts_changed_in_meaning()).to(equal(frozenset()))

        with context("of a refresh that reads again a member that answers another class, its facts written as before"):
            with it("should be the facts that write the class a member answers"):
                fixture = practice_from_files(_SHOP_CLASSES)
                (fixture.root / "shop/store.py").write_text(_STORE_CRATE, encoding="utf-8")
                fixture.practice.reading.graph.refresh([str(fixture.root / "shop/store.py")])
                expect(fixture.practice.reading.facts_changed_in_meaning()).to(equal(ANSWERING_FACTS))

        with context("of a refresh that reads again a member answering the class it did"):
            with it("should be none"):
                fixture = practice_from_files(_SHOP_CLASSES)
                (fixture.root / "shop/store.py").write_text(_STORE_BASKET + "\n# kept\n", encoding="utf-8")
                fixture.practice.reading.graph.refresh([str(fixture.root / "shop/store.py")])
                expect(fixture.practice.reading.facts_changed_in_meaning()).to(equal(frozenset()))


with description("Clean Engineering reading the classes its model documents describe"):
    with context("with a folder whose only file is a class model describing a class"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/.context/shop-model.md": _SHOP_MODEL})
            self.ledger = next(iter(_classes(self.fixture)), None)
            self.graph = self.fixture.practice.reading.graph

        with it("should hold the class the document describes"):
            expect([node.name for node in _classes(self.fixture)]).to(equal(["Ledger"]))

        with it("should hold the operation the document gives the class"):
            expect(_targets(self.fixture, "owns", "Ledger")).to(equal(["record"]))

        with it("should keep the stereotypes the document gives the class"):
            expect(self.ledger and self.ledger.get_fact("stereotypes")).to(equal(["Entity"]))

        with it("should place the class at the document's line that names it"):
            expect(self.ledger and (self.ledger.source.file, self.ledger.source.start_line)).to(equal(("shop/.context/shop-model.md", 3)))

        with it("should place the operation at the document's line that declares it"):
            lines = [node.source.start_line for node in self.fixture.practice.reading.in_graph.nodes("Operation") if node.name == "record"]
            expect(lines).to(equal([8]))

        with it("should have the class owned by the folder the document describes"):
            expect(self.ledger and self.graph.edges.direct_parent(self.ledger).name).to(equal("shop"))

        with it("should mark the class as one a model document describes, not one code declares"):
            expect(self.ledger and self.ledger.get_fact(DESCRIBED_FACT)).to(be_true)

    # Card 7a4bfdc236ea: a graph opened by names reads a model document before the code its cards describe, so the
    # document's File node held the classes until the code joined them, and stayed, holding nothing, where a read of the
    # two together holds none: every edit of the document's cards then left the graph unlike a fresh read.
    with context("with the model document read before the code that declares its class and every member of its card"):
        with before.all:
            card = "# shop\n\n## Ledger <<Entity>>\n\n------\n----\n+ record(entry: str): str\n"
            self.fixture = practice_from_files({"shop/.context/module-context.md": "# Shop\n", "shop/.context/shop-model.md": card})
            (self.fixture.root / "shop" / "ledger.py").write_text(_LEDGER_CODE, encoding="utf-8")
            checked = Path(SPEC_FOLDERS.made(prefix="checked-")) / "checked.json"
            self.fixture.practice.reading.graph.reads.refreshed([str(self.fixture.root / "shop" / "ledger.py")], checked)

        with it("should hold the class once, at its code"):
            expect([node.source.file for node in _classes(self.fixture)]).to(equal(["shop/ledger.py"]))

        with it("should hold no File node of the document, as a read of the document and the code together holds none"):
            files = [node.source.file for node in self.fixture.practice.reading.in_graph.nodes("UnreadableSource")]
            expect(files).not_to(contain("shop/.context/shop-model.md"))

    with context("with code that declares a class of the card's name in a folder its own model document describes"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/shop-model.md": _SHOP_MODEL,
                    "shop/old/.context/old-model.md": "# old\n\n## Journal <<Entity>>\n",
                    "shop/old/ledger.py": _LEDGER_CODE,
                }
            )

        with it("should keep the document's class a node of its own, since the code's class is at another path"):
            expect(sorted(node.source.file for node in _classes(self.fixture) if node.name == "Ledger")).to(equal(["shop/.context/shop-model.md", "shop/old/ledger.py"]))

    with context("with code that declares the class at the model document's card's path"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/shop-model.md": _SHOP_MODEL + "+ close(): None\n",
                    "shop/ledger.py": _LEDGER_CODE,
                }
            )
            self.ledger = next(iter(_classes(self.fixture)), None)

        with it("should hold one node for the class, read from the code"):
            expect([(node.name, node.source.file) for node in _classes(self.fixture)]).to(equal([("Ledger", "shop/ledger.py")]))

        with it("should keep the document's place on the class, beside the code's"):
            places = {name: (place.file, place.line) for name, place in self.ledger.places.items()} if self.ledger else {}
            expect(places).to(equal({"python": ("shop/ledger.py", 1), "markdown": ("shop/.context/shop-model.md", 3)}))

        with it("should keep the code's measures and the document's stereotypes on the one class"):
            expect(self.ledger and (self.ledger.has_fact("method_count"), self.ledger.get_fact("stereotypes"))).to(equal((True, ["Entity"])))

        with it("should keep the document's place on an operation the code declares too"):
            record = next(node for node in self.fixture.practice.reading.in_graph.nodes("Operation") if node.name == "record")
            expect(sorted(record.places)).to(equal(["markdown", "python"]))

        with it("should hold an operation only the document declares under the code's class, at the document's line"):
            expect(sorted((node.name, node.source.file) for node in _members_of(self.fixture, self.ledger))).to(
                equal([("balance", "shop/.context/shop-model.md"), ("close", "shop/.context/shop-model.md"), ("record", "shop/ledger.py")])
            )

        with it("should read an operation only the document declares at the model fidelity"):
            close = next(node for node in self.fixture.practice.reading.in_graph.nodes("Operation") if node.name == "close")
            expect(close.fidelity_read_at).to(equal("model"))

        with it("should join no format to another with an edge"):
            expect(list(self.fixture.practice.reading.in_graph.edge_index.of("implements"))).to(equal([]))

        with it("should take the class as a production class the compared facts measure, once"):
            expect([each.file for each in ProductionClasses(self.fixture.practice.reading)]).to(equal(["shop/ledger.py"]))

    # Hardening regression run (graph_incremental_heavy_spec): a refresh of another file of the folder read the document
    # again and gave each member only the document writes its own file as a second place, which a fresh build never does.
    with context("with code that declares the class at the model document's card's path, refreshed with another file of its folder"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/shop-model.md": _SHOP_MODEL + "+ close(): None\n",
                    "shop/ledger.py": _LEDGER_CODE,
                    "shop/till.py": "class Till:\n    pass\n",
                }
            )
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/till.py")])

        with it("should keep no second place on an operation only the document declares"):
            close = next(node for node in self.fixture.practice.reading.in_graph.nodes("Operation") if node.name == "close")
            expect(close.has_fact("written_in")).to(equal(False))

    # Hardening regression run (graph_incremental_heavy_spec): a document that no longer describes a class left the
    # class its code declares holding the document's place and stereotypes until a full load.
    with context("with code that declares the class at the model document's card's path, whose document is changed to describe another class"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/shop-model.md": _SHOP_MODEL,
                    "shop/ledger.py": _LEDGER_CODE,
                }
            )
            document = self.fixture.root / "shop/.context/shop-model.md"
            document.write_text(_SHOP_MODEL.replace("## Ledger", "## Journal"), encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(document)])
            self.ledger = next(node for node in _classes(self.fixture) if node.name == "Ledger")

        with it("should keep only the code's place on the class the code declares"):
            expect(sorted(self.ledger.places)).to(equal(["python"]))

        with it("should keep none of the document's stereotypes on it"):
            expect(self.ledger.get_fact("stereotypes") or []).to(equal([]))

    with context("with code that declares the class in two files of the module the document describes"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/shop-model.md": _SHOP_MODEL,
                    "shop/ledger.py": "class Ledger:\n    def record(self, entry: str) -> str:\n        return entry\n",
                    "shop/old/ledger.py": "class Ledger:\n    def record(self, entry: str) -> str:\n        return entry\n",
                }
            )

        with it("should keep the document's class a node of its own, since two classes at one path name neither"):
            expect(sorted(node.source.file for node in _classes(self.fixture))).to(
                equal(["shop/.context/shop-model.md", "shop/ledger.py", "shop/old/ledger.py"])
            )

    with context("with only a spec's support in the module declaring the class the document describes"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/shop-model.md": _SHOP_MODEL,
                    "shop/ledger_fixture.py": _LEDGER_CODE,
                }
            )

        with it("should hold the class once, read from the code that declares it"):
            expect([node.source.file for node in _classes(self.fixture)]).to(equal(["shop/ledger_fixture.py"]))

    with context("with a document of another module describing the class the code declares"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "till/.context/till-model.md": _SHOP_MODEL.replace("# shop", "# till"),
                    "shop/ledger.py": "class Ledger:\n    def record(self, entry: str) -> str:\n        return entry\n",
                }
            )

        with it("should keep the two classes apart, since the card is at another path than the code's class"):
            expect(sorted(node.source.file for node in _classes(self.fixture))).to(equal(["shop/ledger.py", "till/.context/till-model.md"]))

    with context("with a folder whose only file is a DDD domain model"):
        with before.all:
            self.fixture = practice_from_files({"shop/.context/domain-model.md": _SHOP_DOMAIN_MODEL})

        with it("should leave the domain model to DDD and read no class from it"):
            expect([node.name for node in _classes(self.fixture)]).to(equal([]))


def _members_of(fixture, cls) -> list:
    """The operations and properties cls holds, as its edges in the graph say."""
    edges = fixture.practice.reading.graph.edges
    return [edge.child for kind in ("owns", "properties") for edge in edges.from_parent(kind, cls)]


def _exempt(fixture, name: str) -> list[str]:
    """The relationships the member called name is not held to."""
    member = next(node for node in fixture.practice.reading.in_graph.nodes("Operation") if node.name == name)
    return member.get_fact("exempt_relationships") or []


with description("Clean Engineering marking members that call nothing by design"):
    with before.all:
        self.fixture = practice_from_files(
            {
                "app/kinds.py": (
                    "from abc import ABC, abstractmethod\n\n\n"
                    "class Kind(ABC):\n"
                    "    @abstractmethod\n"
                    "    def move_next(self, steps: int) -> None:\n"
                    '        """Move on."""\n\n'
                    "    def limit(self) -> int:\n"
                    "        return 3\n\n"
                    "    def keep(self, value: int) -> None:\n"
                    "        self.value = value\n"
                ),
            }
        )

    with it("should not hold an abstract member to invoking anything"):
        expect(_exempt(self.fixture, "move_next")).to(equal(["invokes"]))

    with it("should not hold a member that takes nothing and answers a value to invoking anything"):
        expect(_exempt(self.fixture, "limit")).to(equal(["invokes"]))

    with it("should still hold a member that takes a value and calls nothing to invoking something"):
        expect(_exempt(self.fixture, "keep")).to(equal([]))


# The shape of the Files app's own example project: Ticket.delete takes a board its annotation names, and ticket.py
# imports no Board, which sits in board.py of the same package.
_KANBAN = {
    "space/kanban/ticket.py": (
        "class Ticket:\n"
        "    def delete(self, board: Board) -> None:\n"
        "        board.reread()\n\n"
        "    def close(self, lane) -> None:\n"
        "        lane.reread()\n\n"
        "    def move(self, lane) -> None:\n"
        "        lane.clear()\n"
    ),
    "space/kanban/board.py": "class Board:\n    def reread(self) -> None:\n        return None\n\n    def clear(self) -> None:\n        return None\n",
    "space/kanban/lane.py": "class Lane:\n    def clear(self) -> None:\n        return None\n",
    "space/archive/board.py": "class Board:\n    def reread(self) -> None:\n        return None\n",
}


def _invoked_by(fixture, operation: str) -> list[str]:
    """What the operation called operation invokes, each as its file and its class's member."""
    graph = fixture.practice.reading.graph
    caller = next(node for node in fixture.practice.reading.in_graph.nodes("Operation") if node.name == operation and node.source.file == "space/kanban/ticket.py")
    return [f"{edge.child.source.file}:{edge.child.get_fact('owner')}.{edge.child.name}" for edge in graph.edges.from_parent("invokes", caller)]


with description("Clean Engineering linking a call on a receiver whose class its file does not import"):
    with before.all:
        self.fixture = practice_from_files(_KANBAN)

    with context("with a parameter whose annotation names a class of the file's own package"):
        with it("should invoke the operation of that package's class, not a class of the same name in another package"):
            expect(_invoked_by(self.fixture, "delete")).to(equal(["space/kanban/board.py:Board.reread"]))

    with context("with a parameter that has no annotation, and one class of the file's package that declares the operation"):
        with it("should invoke no operation, since the name alone does not say the class"):
            expect(_invoked_by(self.fixture, "close")).to(equal([]))

    with context("with a parameter that has no annotation, and two classes of the file's package that declare the operation"):
        with it("should invoke neither"):
            expect(_invoked_by(self.fixture, "move")).to(equal([]))


with description("Clean Engineering naming the class a member belongs to"):
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART + "\n\ndef total(lines: list) -> int:\n    return 0\n"})
        self.reading = self.fixture.practice.reading
        self.nodes = {node.name: node for node in self.reading.in_graph.nodes() if node.type == "Operation"}

    with it("should name the class an operation belongs to"):
        expect(self.reading.owner_of(self.nodes["__init__"])).to(equal("Cart"))

    with it("should name none for a module's function"):
        expect(self.reading.owner_of(self.nodes["total"])).to(equal(""))


# Card 9b2cfd0d65ad: the TDD overlay walks a test file again only when its text is not the text Clean Engineering's
# nodes of it were parsed from, so it asks the digest of that text for every code file, test code included.
_PARSED_CART = "class Cart:\n    def total(self) -> int:\n        return 1\n"
# A test file an editor saved with a byte-order mark, which the parse reads as the file's start.
_PARSED_SPEC = "﻿from shop.cart import Cart\n\n\ndef test_total():\n    Cart().total()\n"
_PARSED = {"shop/cart.py": _PARSED_CART, "shop/cart_spec.py": _PARSED_SPEC}


def _parsed_from(text: str) -> str:
    """The digest of text as a parse reads it, its byte-order mark left out."""
    return text_digest(text.removeprefix("﻿")).hex()


def _clean_engineering() -> Graph:
    return Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])


with description("the text Clean Engineering parsed each code file from"):
    with context("of a test file a read parsed"):
        with it("should be the digest of the text the parse read"):
            reading = practice_from_files(_PARSED).practice.reading
            expect(reading.parsed_digest("shop/cart_spec.py")).to(equal(_parsed_from(_PARSED_SPEC)))

    with context("of a file no read parsed"):
        with it("should be none"):
            reading = practice_from_files(_PARSED).practice.reading
            expect(reading.parsed_digest("shop/basket.py")).to(equal(None))

    with context("after a refresh of another file of its folder"):
        with it("should be the digest of the text the first read parsed"):
            fixture = practice_from_files(_PARSED)
            (fixture.root / "shop/cart.py").write_text(_PARSED_CART.replace("return 1", "return 2"), encoding="utf-8")
            fixture.practice.reading.graph.refresh([str(fixture.root / "shop/cart.py")])
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(_parsed_from(_PARSED_SPEC)))

    with context("after a refresh of another file that runs no rules"):
        with it("should be the digest of the text the first read parsed"):
            fixture = practice_from_files(_PARSED)
            (fixture.root / "shop/cart.py").write_text(_PARSED_CART.replace("return 1", "return 2"), encoding="utf-8")
            fixture.practice.reading.graph.reads.refresh([str(fixture.root / "shop/cart.py")], checks=False)
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(_parsed_from(_PARSED_SPEC)))

    with context("after a refresh of the file itself"):
        with it("should be the digest of the text the refresh parsed"):
            fixture = practice_from_files(_PARSED)
            edited = _PARSED_SPEC + "    Cart().total()\n"
            (fixture.root / "shop/cart_spec.py").write_text(edited, encoding="utf-8")
            fixture.practice.reading.graph.refresh([str(fixture.root / "shop/cart_spec.py")])
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(_parsed_from(edited)))

    with context("in a graph opened from its save"):
        with it("should be the digest of the text the saved graph parsed"):
            fixture = practice_from_files(_PARSED)
            named = _clean_engineering()
            named.load_json(fixture.root)
            named.reads.open_files([fixture.root / path for path in _PARSED])
            named.save_json()
            opened = _clean_engineering()
            opened.load_json(fixture.root)
            expect(opened.practices.named("clean_engineering").reading.parsed_digest("shop/cart_spec.py")).to(equal(_parsed_from(_PARSED_SPEC)))

    with context("in a graph of files loaded by name"):
        with it("should be the digest of the text the load parsed"):
            fixture = practice_from_files(_PARSED)
            graph = Graph()
            graph.load_files(str(fixture.root), ["clean_engineering"], ["shop"])
            expect(graph.practices.named("clean_engineering").reading.parsed_digest("shop/cart_spec.py")).to(equal(_parsed_from(_PARSED_SPEC)))

    # Card aa3627b6db2e: a digest says the file's nodes were read from that text, so a file that does not parse has none,
    # and the TDD walk reads it whole.
    with context("of a file edited into a syntax error, then refreshed"):
        with it("should be none"):
            fixture = practice_from_files(_PARSED)
            (fixture.root / "shop/cart_spec.py").write_text(_PARSED_SPEC + "\ndef broken(:\n    pass\n", encoding="utf-8")
            fixture.practice.reading.graph.refresh([str(fixture.root / "shop/cart_spec.py")])
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(None))

    # Card a3160cd96bba, from the review of aa3627b6db2e: a file that lost its digest takes one again once it parses, so
    # the TDD walk goes back to reading only what changed in it.
    with context("of a file edited into a syntax error, refreshed, then repaired and refreshed"):
        with it("should be the digest of the repaired text"):
            fixture = practice_from_files(_PARSED)
            spec = fixture.root / "shop/cart_spec.py"
            spec.write_text(_PARSED_SPEC + "\ndef broken(:\n    pass\n", encoding="utf-8")
            fixture.practice.reading.graph.refresh([str(spec)])
            repaired = _PARSED_SPEC + "\ndef mended():\n    pass\n"
            spec.write_text(repaired, encoding="utf-8")
            fixture.practice.reading.graph.refresh([str(spec)])
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(_parsed_from(repaired)))

    with context("of a script with a bracket that has no other"):
        with it("should be none"):
            reading = practice_from_files({"shop/till.ts": "export class Till {\n  charge(): number {\n    return (1;\n  }\n}\n"}).practice.reading
            expect(reading.parsed_digest("shop/till.ts")).to(equal(None))

    with context("of a file that never parsed"):
        with it("should be none"):
            reading = practice_from_files({**_PARSED, "shop/broken.py": _BROKEN}).practice.reading
            expect(reading.parsed_digest("shop/broken.py")).to(equal(None))

    with context("of a file deleted, after a refresh of its folder"):
        with it("should be none"):
            fixture = practice_from_files(_PARSED)
            (fixture.root / "shop/cart_spec.py").unlink()
            fixture.practice.reading.graph.refresh([str(fixture.root / "shop")])
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(None))

    with context("of a file deleted, after a refresh of another file of its folder"):
        with it("should be none"):
            fixture = practice_from_files(_PARSED)
            (fixture.root / "shop/cart_spec.py").unlink()
            (fixture.root / "shop/cart.py").write_text(_PARSED_CART.replace("return 1", "return 2"), encoding="utf-8")
            fixture.practice.reading.graph.refresh([str(fixture.root / "shop/cart.py")])
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(None))

    with context("of a file renamed, after a refresh of the file under its new name"):
        with it("should be none under its old name"):
            fixture = practice_from_files(_PARSED)
            (fixture.root / "shop/cart_spec.py").rename(fixture.root / "shop/basket_spec.py")
            fixture.practice.reading.graph.refresh([str(fixture.root / "shop/basket_spec.py")])
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(None))

    with context("of a file renamed, after a refresh of the whole working copy"):
        with it("should be none under its old name"):
            fixture = practice_from_files(_PARSED)
            (fixture.root / "shop/cart_spec.py").rename(fixture.root / "shop/basket_spec.py")
            fixture.practice.reading.graph.refresh([str(fixture.root)])
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(None))

    with context("of a test file saved with Windows line endings"):
        with it("should be the digest of the text the TDD walk reads"):
            fixture = practice_from_files({"shop/cart.py": _PARSED_CART})
            spec = fixture.root / "shop/cart_spec.py"
            spec.write_bytes(_PARSED_SPEC.replace("\n", "\r\n").encode("utf-8"))
            fixture.practice.reading.graph.refresh([str(spec)])
            expect(fixture.practice.reading.parsed_digest("shop/cart_spec.py")).to(equal(_parsed_from(text_at(spec))))

