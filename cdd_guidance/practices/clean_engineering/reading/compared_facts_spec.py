"""The facts that compare a node with the rest of the graph are recorded when the graph is built, saved with it, and
recorded again over the whole practice when a refresh reads only some files."""

from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_false, be_true, equal, expect, have_len
from mamba import before, context, description, it

from harness.graph.graph import Graph
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rule_fixture import SchemaRuleRun
from harness.graph.saved_graph import SavedGraph

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.reading import call_arguments, near_copies, operation_facts, same_bodies, second_registries
from cdd_guidance.practices.clean_engineering.rules import BY_SLUG
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files


# A Clean Engineering class model of the shop folder, describing a ledger no code declares.
_SHOP_MODEL = "# shop\n\n## Ledger <<Entity>>\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n"
_CART = "".join(f"class {name}:\n    def run(self) -> int:\n        return 1\n\n\n" for name in ("Cart", "Line", "Price"))
_EXPOSURE = (
    "subtree_class_count",
    "public_classes",
    "public_class_count",
    "private_class_count",
    "operations_total",
    "operations_public",
    "operations_private",
    "seam_operations",
)


def _shop(*names: str) -> dict[str, str]:
    return {
        "cart/.context/module-context.md": "# cart\n",
        "cart/cart.py": _CART,
        "shop/.context/module-context.md": "# shop\n",
        "shop/checkout.py": f"from cart.cart import {', '.join(names)}\n",
    }


def _module(fixture, name: str):
    return next(node for node in fixture.practice.reading.in_graph.nodes("Module") if node.name == name)


def _exposure(module) -> dict:
    return {key: module.get_fact(key) for key in _EXPOSURE}


def _reads_of_refresh(fixture, file: str, readers: list) -> dict[str, list[str]]:
    """What each reader, a module and the name of a function of it, was given by a refresh of file alone: the arguments
    of each call."""
    read: dict[str, list[tuple]] = {name: [] for _module, name in readers}
    kept = [(module, name, getattr(module, name)) for module, name in readers]
    for module, name, reader in kept:
        setattr(module, name, lambda text, *rest, _name=name, _reader=reader: (read[_name].append((text, *rest)), _reader(text, *rest))[1])
    try:
        fixture.practice.reading.graph.refresh([str(fixture.root / file)])
    finally:
        for module, name, reader in kept:
            setattr(module, name, reader)
    return read


def _unchanged(calls: list[tuple]) -> list[str]:
    """The texts calls were given that the refresh did not change: those without the line it changed."""
    return [text for text, *_rest in calls if "return total + 1" not in text]


def _read_back(graph: Graph):
    """A graph opened from the saved text of graph, as a session opens its saved graph."""
    restored = Graph()
    restored.practices.of(CleanEngineering)
    restored.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(graph).text))
    return restored.practices.of(CleanEngineering).reading.in_graph


with description("compared facts"):
    with context("with a module two of whose classes another module imports"):
        with before.all:
            self.fixture = practice_from_files(_shop("Cart", "Line"))
            self.cart = _module(self.fixture, "cart")
            self.restored = next(node for node in _read_back(self.fixture.practice.reading.graph).nodes("Module") if node.name == "cart")

        with it("should record on the module its classes, its public classes with the modules that name them, and its counts"):
            expect(_exposure(self.cart)).to(
                equal(
                    {
                        "subtree_class_count": 3,
                        "public_classes": {"cart/cart.py:Cart": {"named": ["shop"]}, "cart/cart.py:Line": {"named": ["shop"]}},
                        "public_class_count": 2,
                        "private_class_count": 1,
                        "operations_total": 3,
                        "operations_public": 3,
                        "operations_private": 0,
                        "seam_operations": 2,
                    }
                )
            )

        with it("should keep the facts in a graph read back from its saved file"):
            expect(_exposure(self.restored)).to(equal(_exposure(self.cart)))

    with context("with a refresh of the importing file alone"):
        with before.all:
            self.fixture = practice_from_files(_shop("Cart", "Line"))
            (self.fixture.root / "shop/checkout.py").write_text("from cart.cart import Cart\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/checkout.py")])
            self.cart = _module(self.fixture, "cart")

        with it("should record again the facts of the module the refresh did not read"):
            expect(self.cart.get_fact("public_classes")).to(equal({"cart/cart.py:Cart": {"named": ["shop"]}}))

    with context("with a class whose operations only forward to another class"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/cart.py": "class Cart:\n    def total(self) -> int:\n        return 1\n",
                    "shop/till.py": "class Till:\n    def total(self, cart) -> int:\n        return cart.total()\n",
                }
            )
            self.till = next(node for node in self.fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Till")
            restored = _read_back(self.fixture.practice.reading.graph)
            self.restored = next(node for node in restored.nodes("OoadClass") if node.name == "Till")

        with it("should record on the class the class it forwards to"):
            expect(self.till.get_fact("forwards_to")).to(equal("Cart"))

        with it("should keep it in a graph read back from its saved file"):
            expect(self.restored.get_fact("forwards_to")).to(equal("Cart"))

    # Card 3010252d6928 (#187): a refresh compares every body and every file of the practice again, whatever file
    # changed, and read each again to do it: each body into its three-token runs, its statements and its shape, and the
    # calls it makes, and each file for the collections it assigns. Each is read once, however many refreshes compare it.
    with context("with a refresh of one file, beside another file whose code it compares"):
        with before.all:
            body = "".join(f"        total = total + {step} * rate - {step}\n" for step in range(6))
            run = f"    def run(self, rate: int) -> int:\n        total = 0\n{body}        return total\n"
            cart = f"class Cart:\n{run}\n    def charge(self, rate: int) -> int:\n        return rate\n"
            walk = run.replace("def run", "def walk").replace("return total", "return total * 2")
            till = f"from shop.cart import Cart\n\n\nclass Till:\n{run}\n{walk}\n    def pay(self, cart: Cart, rate: int) -> int:\n        return cart.charge(rate)\n\n\nKINDS = (Cart, Till)\n"
            self.fixture = practice_from_files({"shop/cart.py": cart, "shop/till.py": till})
            (self.fixture.root / "shop/cart.py").write_text(cart.replace("return total", "return total + 1"), encoding="utf-8")
            self.read = _reads_of_refresh(
                self.fixture,
                "shop/cart.py",
                [(near_copies, "runs_of"), (near_copies, "_shared"), (operation_facts, "_sole_call"), (same_bodies, "_shape_of"), (second_registries, "_collections_in"), (call_arguments, "_calls_in")],
            )

        with it("should read into runs only the body that changed"):
            expect(_unchanged(self.read["runs_of"])).to(equal([]))

        with it("should compare for a near copy only the pairs of bodies one of which changed"):
            operations = self.fixture.practice.reading.in_graph.nodes("Operation")
            changed = near_copies.runs_of(next(node for node in operations if node.source.file == "shop/cart.py" and node.name == "run").get_fact("body_text"))
            expect([pair for pair in self.read["_shared"] if changed not in pair]).to(equal([]))

        with it("should read only the body that changed for whether it only configures its class"):
            expect(_unchanged(self.read["_sole_call"])).to(equal([]))

        with it("should read only the body that changed for its shape"):
            expect(_unchanged(self.read["_shape_of"])).to(equal([]))

        with it("should read only the file that changed for the collections it assigns"):
            expect(_unchanged(self.read["_collections_in"])).to(equal([]))

        with it("should read only the body that changed for the calls it makes"):
            expect(_unchanged(self.read["_calls_in"])).to(equal([]))


with description("a graph read back from its saved file"):
    with context("with a class read from code that swaps an object's class, and a class its model document describes"):
        with before.all:
            self.fixture = practice_from_files(
                {
                    "shop/.context/shop-model.md": _SHOP_MODEL,
                    "shop/loader.py": "class Loader:\n    def load(self, made) -> None:\n        made.__class__ = Loader\n",
                }
            )
            restored = Graph()
            restored.practices.of(CleanEngineering)
            restored.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(self.fixture.practice.reading.graph).text))
            self.practice = restored.practices.of(CleanEngineering)
            self.classes = {node.source.file: node for node in self.practice.reading.in_graph.nodes("OoadClass")}

        with it("should keep the measures of code on the class read from code"):
            expect(self.classes["shop/loader.py"].has_fact("method_count")).to(be_true)

        with it("should keep no measure of code on the class the document describes"):
            expect(self.classes["shop/.context/shop-model.md"].has_fact("method_count")).to(be_false)

        with it("should still find the swap with the rule that judges code, without the source"):
            expect(SchemaRuleRun(BY_SLUG["no-prototype-swapping"], RuleCheckContext(self.practice)).hits()).to(have_len(1))
