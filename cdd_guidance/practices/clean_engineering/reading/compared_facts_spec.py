"""The facts that compare a node with the rest of the graph are recorded when the graph is built, saved with it, and
recorded again over the whole practice when a refresh reads only some files, each by the part that works it out only when
the refresh changed what that part reads."""

import json
from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_empty, be_false, be_true, contain, equal, expect, have_len
from mamba import before, context, description, it

from harness.graph.graph import Graph
from harness.graph.graph_build import GraphBuild
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rule_fixture import SchemaRuleRun
from harness.graph.saved_graph import SavedGraph

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.reading import call_arguments, compared_facts, near_copies, operation_facts, same_bodies, second_registries
from cdd_guidance.practices.clean_engineering.reading.card_drift import SEAM_TERM_MISSING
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


def _reads_of_refresh(fixture, file: str, kept: dict) -> dict[str, list[tuple]]:
    """What the read of each of kept, the reads kept by name, was itself given by a refresh of file alone: the
    arguments of each read that nothing kept answered."""
    read: dict[str, list[tuple]] = {name: [] for name in kept}
    readers = {name: reads.read for name, reads in kept.items()}
    for name, reads in kept.items():
        reads.read = lambda *given, _name=name: (read[_name].append(given), readers[_name](*given))[1]
    try:
        fixture.practice.reading.graph.refresh([str(fixture.root / file)])
    finally:
        for name, reads in kept.items():
            reads.read = readers[name]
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
                {
                    "runs": near_copies._KEPT_RUNS,
                    "shares": near_copies._KEPT_SHARES,
                    "configurations": operation_facts._KEPT_CONFIGURATIONS,
                    "shapes": same_bodies._KEPT_SHAPES,
                    "collections": second_registries._KEPT_COLLECTIONS,
                    "calls": call_arguments._KEPT_CALLS,
                },
            )

        with it("should read into runs only the body that changed"):
            expect(_unchanged(self.read["runs"])).to(equal([]))

        with it("should compare for a near copy only the pairs of bodies one of which changed"):
            operations = self.fixture.practice.reading.in_graph.nodes("Operation")
            changed = near_copies.runs_of(next(node for node in operations if node.source.file == "shop/cart.py" and node.name == "run").get_fact("body_text"))
            expect([pair for pair in self.read["shares"] if changed not in {frozenset(runs) for runs in pair}]).to(equal([]))

        with it("should read only the body that changed for whether it only configures its class"):
            expect(_unchanged(self.read["configurations"])).to(equal([]))

        with it("should read only the body that changed for its shape"):
            expect(_unchanged(self.read["shapes"])).to(equal([]))

        with it("should read only the file that changed for the collections it assigns"):
            expect(_unchanged(self.read["collections"])).to(equal([]))

        with it("should read only the body that changed for the calls it makes"):
            expect(_unchanged(self.read["calls"])).to(equal([]))


def _parts_run_by_refresh(fixture, file: str, warming: bool = False, beside: tuple[str, ...] = (), checks: bool = True) -> list[str]:
    """The names of the parts of the compared facts a refresh of file ran, in the order it ran them, with the files
    beside named to it too; one that warms the caches a later check reads with when warming, as a start's warm of the
    kept worker does, and one that runs no rules when checks is false, as a body changed by hand does."""
    run: list[str] = []
    held_warming = GraphBuild.warming
    if warming:
        GraphBuild.warming = property(lambda self: True)
    parts = [getattr(compared_facts, name) for name in dir(compared_facts) if isinstance(getattr(compared_facts, name), type)]
    recorders = {part: part.record for part in parts if hasattr(part, "reads")}
    for part, record in recorders.items():
        part.record = lambda self, _record=record: (run.append(type(self).__name__), _record(self))[1]
    try:
        fixture.practice.reading.graph.reads.refresh([str(fixture.root / named) for named in (file, *beside)], apart=False, checks=checks)
    finally:
        GraphBuild.warming = held_warming
        for part, record in recorders.items():
            part.record = record
    return run


def _compared(fixture) -> dict[str, dict]:
    """The facts every part of the compared facts wrote on each node of the fixture's practice, by the node's id."""
    parts = [getattr(compared_facts, name) for name in dir(compared_facts)]
    written = {fact for part in parts if isinstance(part, type) and hasattr(part, "reads") for fact in part.reads.writes}
    return {node.node_id: {fact: node.data[fact] for fact in written if fact in node.data} for node in fixture.practice.reading.in_graph.nodes()}


# A refresh of a code file runs again only the parts of the compared facts that read something it changed; every other
# part gives the nodes read again what it wrote on the nodes they replace (card 2f5349326f11).
_RUN = "    def run(self, rate: int) -> int:\n        total = 0\n" + "".join(f"        total = total + {step} * rate\n" for step in range(6)) + "        return total\n"
_COPIED = {"shop/cart.py": f"class Cart:\n{_RUN}", "shop/till.py": f"class Till:\n{_RUN}\n    def pay(self, cart) -> int:\n        return cart.run(1)\n"}

with description("a refresh of one code file"):
    with context("that changes nothing any compared fact reads, such as a comment"):
        with before.all:
            self.fixture = practice_from_files(_COPIED)
            (self.fixture.root / "shop/till.py").write_text(_COPIED["shop/till.py"] + "\n# paid in cents\n", encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/till.py")
            self.fresh = practice_from_files({**_COPIED, "shop/till.py": _COPIED["shop/till.py"] + "\n# paid in cents\n"})

        with it("should run no part"):
            expect(self.run).to(be_empty)

        with it("should leave every compared fact as a fresh read finds it"):
            expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))

    # Card 3f1a7a65122c: a step reworded in a scenarios file reads its story tests again with it, unchanged, and every
    # part ran, since the refresh named a file that is no code file; the practice reads nothing of a scenarios file.
    with context("that changes nothing any compared fact reads, beside a scenarios file and a module of values alone"):
        with before.all:
            files = {**_COPIED, "shop/prices.py": "RATE = 2\n", "story_tests/pay/pay_story.test.md": "# Pay\n"}
            self.fixture = practice_from_files(files)
            (self.fixture.root / "shop/till.py").write_text(_COPIED["shop/till.py"] + "\n# paid in cents\n", encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/till.py", beside=("shop/prices.py", "story_tests/pay/pay_story.test.md"))

        with it("should run no part"):
            expect(self.run).to(be_empty)

    # Card 3f1a7a65122c (Tools 2, card 7244275cad9b): a class card's description reworded by hand in a model document
    # ran every part over the whole practice before the next node tool's edit, 3.4 s of 9.4 s on this repository.
    with context("that rewords a card's description in a model document beside the code it describes"):
        with before.all:
            model = "# shop\n\n## Till\n\nTakes payment.\n\n------\n----\n+ pay(cart): int\n"
            files = {**_COPIED, "shop/.context/shop-model.md": model}
            self.fixture = practice_from_files(files)
            reworded = model.replace("Takes payment.", "Takes the payment for a cart.")
            (self.fixture.root / "shop/.context/shop-model.md").write_text(reworded, encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/.context/shop-model.md")
            self.fresh = practice_from_files({**files, "shop/.context/shop-model.md": reworded})

        with it("should not run again a part that reads no class's description, such as the one finding copied bodies"):
            expect(self.run).not_to(contain("BodyCopies"))

        with it("should leave every compared fact as a fresh read finds it"):
            expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))

    # Card c62eddea46ce: an edited_only validate names a model document with the drawing beside it, and the drawing,
    # which no reading reads, ran every part over the whole practice, 57% of a 2.4 s check on this repository.
    with context("that rewords a card's description in a model document, named with the drawing beside it"):
        with before.all:
            model = "# shop\n\n## Till\n\nTakes payment.\n\n------\n----\n+ pay(cart): int\n"
            drawing = '<mxfile><diagram name="shop"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/></root></mxGraphModel></diagram></mxfile>\n'
            files = {**_COPIED, "shop/.context/shop-model.md": model, "shop/.context/shop-model.drawio": drawing}
            self.fixture = practice_from_files(files)
            reworded = model.replace("Takes payment.", "Takes the payment for a cart.")
            (self.fixture.root / "shop/.context/shop-model.md").write_text(reworded, encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/.context/shop-model.md", beside=("shop/.context/shop-model.drawio",))
            self.fresh = practice_from_files({**files, "shop/.context/shop-model.md": reworded})

        with it("should run only the parts that read what the document changed, not the one finding copied bodies"):
            expect(self.run).not_to(contain("BodyCopies"))

        with it("should leave every compared fact as a fresh read finds it"):
            expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))

    # Card 5dcbb392c0a9: a module card edited by hand ran every part over the whole practice, 0.2 s for harness/graph
    # alone, though its words are facts of its module that one part reads.
    with context("of a module card, whose seam term it changes"):
        with before.all:
            files = {**_COPIED, "shop/.context/module-context.md": "# shop\n\n- **Seam (terms):** Till\n"}
            changed = files["shop/.context/module-context.md"].replace("Till", "Ledger")
            self.fixture = practice_from_files(files)
            (self.fixture.root / "shop/.context/module-context.md").write_text(changed, encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/.context/module-context.md")
            self.fresh = practice_from_files({**files, "shop/.context/module-context.md": changed})

        with it("should run only the part that reads the card's words"):
            expect(self.run).to(equal(["CardDrift"]))

        with it("should find the term the code does not declare"):
            expect(_module(self.fixture, "shop").get_fact("card_drift")).to(equal([[SEAM_TERM_MISSING, "Ledger"]]))

        with it("should leave every compared fact as a fresh read finds it"):
            expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))

    # Card 5dcbb392c0a9: the first body changed by hand after a start compared it with every body of the practice, though
    # only a rule reads what that finds and the refresh runs none.
    with context("that copies a body into the file and runs no rules"):
        with before.all:
            self.fixture = practice_from_files({**_COPIED, "shop/till.py": "class Till:\n    def pay(self, cart) -> int:\n        return cart.run(1)\n"})
            (self.fixture.root / "shop/till.py").write_text(_COPIED["shop/till.py"], encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/till.py", checks=False)

        with it("should leave each part only a rule reads to the next check"):
            expect([part for part in self.run if part in ("BodyCopies", "SameBodies", "HandedDownParameters", "SecondRegistries")]).to(be_empty)

        with context("in a graph then held from its saved file, whose next refresh runs the rules on another file"):
            with before.all:
                graph = self.fixture.practice.reading.graph
                graph.practices.hold(SavedGraph.from_document(json.loads(json.dumps(SavedGraph.from_graph(graph).document))))
                (self.fixture.root / "shop/cart.py").write_text(_COPIED["shop/cart.py"] + "\n# paid in cents\n", encoding="utf-8")
                self.run = _parts_run_by_refresh(self.fixture, "shop/cart.py")
                self.fresh = practice_from_files({**_COPIED, "shop/cart.py": _COPIED["shop/cart.py"] + "\n# paid in cents\n"})

            with it("should run the parts left, though that refresh changed nothing they read"):
                expect(self.run).to(contain("BodyCopies", "SameBodies", "HandedDownParameters", "SecondRegistries"))

            with it("should leave every compared fact as a fresh read finds it"):
                expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))

            with it("should have nothing left for the check after it"):
                (self.fixture.root / "shop/cart.py").write_text(_COPIED["shop/cart.py"], encoding="utf-8")
                expect(_parts_run_by_refresh(self.fixture, "shop/cart.py")).to(be_empty)

    with context("that assigns a collection of values outside any class"):
        with before.all:
            self.fixture = practice_from_files(_COPIED)
            (self.fixture.root / "shop/till.py").write_text(_COPIED["shop/till.py"] + "\nKINDS = [Cart, Till]\n", encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/till.py")

        with it("should compare the collections of every file again"):
            expect(self.run).to(contain("SecondRegistries"))

    with context("that has one class build another from a string on each call"):
        with before.all:
            built = _COPIED["shop/till.py"].replace("return cart.run(1)", "return Cart('open').run(1)")
            files = {**_COPIED, "shop/till.py": "from shop.cart import Cart\n\n\n" + _COPIED["shop/till.py"]}
            self.fixture = practice_from_files(files)
            (self.fixture.root / "shop/till.py").write_text("from shop.cart import Cart\n\n\n" + built, encoding="utf-8")
            _parts_run_by_refresh(self.fixture, "shop/till.py")
            self.fresh = practice_from_files({**files, "shop/till.py": "from shop.cart import Cart\n\n\n" + built})

        with it("should leave every compared fact as a fresh read finds it"):
            expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))

    with context("that changes nothing any compared fact reads, as a start's warm reads a file again unchanged"):
        with before.all:
            self.fixture = practice_from_files(_COPIED)
            (self.fixture.root / "shop/till.py").write_text(_COPIED["shop/till.py"], encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/till.py", warming=True)

        with it("should run every part, so each keeps its answers for the first check after the start"):
            expect(self.run).to(contain("BodyCopies", "SameBodies", "HandedDownParameters", "DependenciesToOwn"))

    with context("that copies a body into the file"):
        with before.all:
            self.fixture = practice_from_files({**_COPIED, "shop/till.py": "class Till:\n    def pay(self, cart) -> int:\n        return cart.run(1)\n"})
            (self.fixture.root / "shop/till.py").write_text(_COPIED["shop/till.py"], encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/till.py")
            self.fresh = practice_from_files(_COPIED)

        with it("should run again the part that finds copied bodies"):
            expect(self.run).to(contain("BodyCopies"))

        with it("should leave every compared fact as a fresh read finds it"):
            expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))

    with context("that changes a body"):
        with before.all:
            changed = _COPIED["shop/till.py"].replace("total = 0", "total = 1", 1)
            self.fixture = practice_from_files(_COPIED)
            (self.fixture.root / "shop/till.py").write_text(changed, encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/till.py")
            self.fresh = practice_from_files({**_COPIED, "shop/till.py": changed})

        with it("should not run again a part that reads no body, such as the one comparing modules' imports"):
            expect(self.run).not_to(contain("ModuleImports"))

        with it("should leave every compared fact as a fresh read finds it"):
            expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))

    with context("that adds a statement above a call to another class, so the lines its dependency keeps move"):
        with before.all:
            till = "from shop.cart import Cart\n\n\nclass Till:\n    def pay(self) -> int:\n        return Cart().run(1)\n"
            moved = till.replace("        return Cart()", "        paid = 1\n        return Cart()", 1)
            files = {"shop/cart.py": _COPIED["shop/cart.py"], "shop/till.py": till}
            self.fixture = practice_from_files(files)
            (self.fixture.root / "shop/till.py").write_text(moved, encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/till.py")
            self.fresh = practice_from_files({**files, "shop/till.py": moved})

        with it("should not run again a part that follows the dependencies without reading their lines, such as the one finding import cycles"):
            expect(self.run).not_to(contain("FolderImportCycles"))

        with it("should run again the part that reads the lines of each dependency"):
            expect(self.run).to(contain("DependenciesToOwn"))

        with it("should leave every compared fact as a fresh read finds it"):
            expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))

    with context("that adds a call to a class of its own module, so the module imports what it imported before"):
        with before.all:
            files = {"shop/.context/module-context.md": "# shop\n", "shop/cart.py": _COPIED["shop/cart.py"], "shop/till.py": "class Till:\n    def pay(self) -> int:\n        return 1\n"}
            calling = "from shop.cart import Cart\n\n\nclass Till:\n    def pay(self) -> int:\n        return Cart().run(1)\n"
            self.fixture = practice_from_files(files)
            (self.fixture.root / "shop/till.py").write_text(calling, encoding="utf-8")
            self.run = _parts_run_by_refresh(self.fixture, "shop/till.py")
            self.fresh = practice_from_files({**files, "shop/till.py": calling})

        with it("should run again the part that works out each module's imports"):
            expect(self.run).to(contain("ModuleImports"))

        with it("should not run again a part that reads only facts the parts run before it found as they were, such as the one comparing each module's card with its code"):
            expect(self.run).not_to(contain("CardDrift"))

        with it("should leave every compared fact as a fresh read finds it"):
            expect(_compared(self.fixture)).to(equal(_compared(self.fresh)))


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
