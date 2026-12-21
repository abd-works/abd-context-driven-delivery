"""The calls a refresh links: only the members of the classes it read again, and of the classes whose files name
something those classes now declare a different number of times, so a refresh of one file in a graph of many classes
works out the reach of a handful of members, not of every member the graph holds (#124), and leaves the same calls a
whole read leaves. A file that calls or names a class read again under the same identity keeps its edges to it
(card 2f5349326f11), so it is not linked again for that."""

from unittest.mock import patch

from expects import be_true, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.reading import call_links
from cdd_guidance.practices.clean_engineering.reading.code_file import CodeFile, MemberAnswers
from cdd_guidance.practices.clean_engineering.reading.receiver_causes import UNRESOLVED_CALLS_FACTS
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from harness.graph.graph import Graph
from harness.graph.spec_support import graph_state, state_differences
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

_CART = "class Cart:\n    def total(self) -> int:\n        return 1\n"
_TILL = "from shop.cart import Cart\n\n\nclass Till:\n    def charge(self, cart: Cart) -> int:\n        return cart.total()\n"
# Seed: classes that name nothing of Cart's, each with one member of its own.
_UNRELATED = {f"shop/shelf_{number}.py": f"class Shelf{number}:\n    def stock(self) -> int:\n        return {number}\n" for number in range(8)}


def _invokes(practice) -> list:
    """Each invokes edge the practice holds, by its caller's and callee's names."""
    in_graph = practice.reading.in_graph
    return sorted((edge.parent.name, edge.child.name) for edge in in_graph.edge_index.of("invokes"))


def _invoked_in(practice) -> list:
    """Each invokes edge the practice holds, by its caller's name and its callee's name and file, so a call of first on a
    crate is told from one on a basket."""
    in_graph = practice.reading.in_graph
    return sorted((edge.parent.name, edge.child.name, edge.child.source.file) for edge in in_graph.edge_index.of("invokes"))


def _files_reached(refreshed) -> list[str]:
    """Each file a member of which refreshed, a refresh, works out the reach of, sorted."""
    with patch.object(CodeFile, "reach_of", autospec=True, side_effect=CodeFile.reach_of) as reached:
        refreshed()
    return sorted({call.args[0].relative for call in reached.call_args_list})


def _calls_joined_to_nothing(practice) -> dict[str, int]:
    """How many calls of each class that name an operation of the code the read joined to nothing, by the class's name."""
    return {node.name: sum(node.get_fact(fact) or 0 for fact in UNRESOLVED_CALLS_FACTS.values()) for node in practice.reading.in_graph.nodes("OoadClass")}


with description("the calls a refresh of one file links"):
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/till.py": _TILL, **_UNRELATED})
        self.whole = _invokes(self.fixture.practice)
        self.reached: list[str] = []
        self.original = CodeFile.reach_of
        reached, original = self.reached, self.original

        def counting(code_file, span):
            reached.append(code_file.relative)
            return original(code_file, span)

        CodeFile.reach_of = counting
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
        CodeFile.reach_of = self.original

    with after.all:
        CodeFile.reach_of = self.original

    with context("in a graph of many classes"):
        with it("should work out the reach of the members of the file read again alone, the files that name its class keeping their edges to it"):
            expect(sorted(set(self.reached))).to(equal(["shop/cart.py"]))

        with it("should leave the calls a whole read links"):
            expect(_invokes(self.fixture.practice)).to(equal(self.whole))


# Seed: two classes declaring label, and a class calling label on a value of no known type, which joins no member
# of that name, however many classes declare it.
_LABELS = {
    "shop/tag.py": "class Tag:\n    def label(self) -> str:\n        return 'tag'\n",
    "shop/badge.py": "class Badge:\n    def label(self) -> str:\n        return 'badge'\n",
    "shop/shelf.py": "class Shelf:\n    def show(self, item):\n        return item.label()\n",
}

with description("the calls a refresh links after a file is deleted"):
    with before.all:
        self.fixture = practice_from_files(_LABELS)
        (self.fixture.root / "shop/badge.py").unlink()
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/badge.py")])
        self.fresh = practice_from_files({path: text for path, text in _LABELS.items() if path != "shop/badge.py"})

    with context("whose member's name another file's call named"):
        with it("should link that call as a fresh build of the files left links it"):
            expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))


# Seed: classes that use the word total for a local of their own, and never name Cart.
_COUNTERS = {f"shop/counter_{number}.py": f"class Counter{number}:\n    def count(self) -> int:\n        total = {number}\n        return total\n" for number in range(4)}

with description("the calls a refresh of one file links, when other files use its members' names for things of their own"):
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/till.py": _TILL, **_COUNTERS})
        self.whole = _invokes(self.fixture.practice)
        self.reached: list[str] = []
        self.original = CodeFile.reach_of
        reached, original = self.reached, self.original

        def counting(code_file, span):
            reached.append(code_file.relative)
            return original(code_file, span)

        CodeFile.reach_of = counting
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
        CodeFile.reach_of = self.original

    with after.all:
        CodeFile.reach_of = self.original

    with context("whose member names stay the same"):
        with it("should work out the reach of only the file read again, the files that called into it keeping their edges to it"):
            expect(sorted(set(self.reached))).to(equal(["shop/cart.py"]))

        with it("should leave the calls a whole read links"):
            expect(_invokes(self.fixture.practice)).to(equal(self.whole))


with description("the calls a refresh links after a file is added"):
    with before.all:
        kept = {path: text for path, text in _LABELS.items() if path != "shop/badge.py"}
        self.fixture = practice_from_files(kept)
        (self.fixture.root / "shop/badge.py").write_text(_LABELS["shop/badge.py"], encoding="utf-8")
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/badge.py")])
        self.fresh = practice_from_files(_LABELS)

    with context("that declares a member another file's call names"):
        with it("should link that call as a fresh build of every file links it"):
            expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))


# Seed: a till holding the cart, and shelves each holding a tag, which name nothing of the cart's.
_HOLDERS = {
    "shop/cart.py": _CART,
    "shop/till.py": "from shop.cart import Cart\n\n\nclass Till:\n    def __init__(self) -> None:\n        self.cart = Cart()\n",
    "shop/tag.py": "class Tag:\n    def label(self) -> str:\n        return 'tag'\n",
    **{
        f"shop/rack_{number}.py": f"from shop.tag import Tag\n\n\nclass Rack{number}:\n    def __init__(self) -> None:\n        self.tag = Tag()\n"
        for number in range(4)
    },
}


def _held(practice) -> list:
    """Each relationship of a class to the class a field of its holds, by kind and the two classes' names."""
    in_graph = practice.reading.in_graph
    return sorted((kind, edge.parent.name, edge.child.name) for kind in ("composition", "aggregation", "association") for edge in in_graph.edge_index.of(kind))


with description("the fields a refresh of one file links"):
    with before.all:
        self.fixture = practice_from_files(_HOLDERS)
        self.whole = _held(self.fixture.practice)
        self.holders: list[str] = []
        self.original = call_links.FieldLinks._link_field
        holders, original = self.holders, self.original

        def counting(field_links, holder, name):
            holders.append(holder.source.file)
            return original(field_links, holder, name)

        call_links.FieldLinks._link_field = counting
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
        call_links.FieldLinks._link_field = self.original

    with after.all:
        call_links.FieldLinks._link_field = self.original

    with context("in a graph of many classes holding others"):
        with it("should link no field of a file that names its class, which keeps its edges to the class read again"):
            expect(sorted(set(self.holders))).to(equal([]))

        with it("should leave the relationships a whole read relates"):
            expect(_held(self.fixture.practice)).to(equal(self.whole))


# Card 2f5349326f11: a refresh keeps the edges into a member read again under the same identity, and a member whose
# identity is gone takes its callers' files with it, to be linked again.
_TOTAL_RENAMED = "class Cart:\n    def sum(self) -> int:\n        return 1\n"

with description("the calls a refresh links after a member another file calls is renamed"):
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/till.py": _TILL})
        (self.fixture.root / "shop/cart.py").write_text(_TOTAL_RENAMED, encoding="utf-8")
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
        self.fresh = practice_from_files({"shop/cart.py": _TOTAL_RENAMED, "shop/till.py": _TILL})

    with it("should link the caller's file again"):
        expect(self.fixture.practice.reading.relinked_files.files).to(equal({"shop/cart.py", "shop/till.py"}))

    with it("should leave the calls a fresh build of the files leaves"):
        expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))


# Seed: a store whose items are a basket, then a crate, and a function that calls first on what items returns.
_BASKET = "class Basket:\n    def first(self) -> int:\n        return 1\n"
_CRATE = "class Crate:\n    def first(self) -> int:\n        return 2\n"
_STORE_OF = "from shop.{0} import {1}\n\n\nclass Store:\n    def items(self) -> {1}:\n        return {1}()\n"
_USE = "from shop.store import Store\n\n\ndef use():\n    return Store().items().first()\n"
_STORE_SHOP = {"shop/basket.py": _BASKET, "shop/crate.py": _CRATE, "shop/use.py": _USE}

with description("the calls a refresh links after a member another file calls changes the class it returns"):
    with before.all:
        self.fixture = practice_from_files({**_STORE_SHOP, "shop/store.py": _STORE_OF.format("basket", "Basket")})
        (self.fixture.root / "shop/store.py").write_text(_STORE_OF.format("crate", "Crate"), encoding="utf-8")
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/store.py")])
        self.fresh = practice_from_files({**_STORE_SHOP, "shop/store.py": _STORE_OF.format("crate", "Crate")})

    with it("should link again the file whose call is chained after it"):
        expect(self.fixture.practice.reading.relinked_files.files).to(contain("shop/use.py"))

    with it("should leave the calls a fresh build of the files leaves, the chained call on the class it returns now"):
        expect(_invoked_in(self.fixture.practice)).to(equal(_invoked_in(self.fresh.practice)))


# Seed: the same store, its items written with no return type, as a property, and in TypeScript (card 155125af8de0).
_BARE_STORE_OF = "from shop.{0} import {1}\n\n\nclass Store:\n    def items(self):\n        return {1}()\n"
_PROPERTY_STORE_OF = "from shop.{0} import {1}\n\n\nclass Store:\n    @property\n    def items(self) -> {1}:\n        return {1}()\n"
_PROPERTY_USE = "from shop.store import Store\n\n\ndef use():\n    return Store().items.first()\n"
_SCRIPT_SHOP = {
    "shop/basket.ts": "export class Basket {\n  first(): number {\n    return 1;\n  }\n}\n",
    "shop/crate.ts": "export class Crate {\n  first(): number {\n    return 2;\n  }\n}\n",
    "shop/use.ts": "import { Store } from './store';\n\nexport function use(): number {\n  return new Store().items().first();\n}\n",
}
_MODULE_STORE_OF = "from shop.{0} import {1}\n\nKEPT = {1}()\n\n\nclass Store:\n    def items(self):\n        return KEPT\n"
_SCRIPT_STORE_OF = "import {{ {1} }} from './{0}';\n\nexport class Store {{\n  items(): {1} {{\n    return new {1}();\n  }}\n}}\n"


with description("the calls a refresh links after a member another file calls changes the class it answers"):
    with context("written with no return type"):
        with before.all:
            self.fixture, self.fresh = _refreshed({**_STORE_SHOP, "shop/store.py": _BARE_STORE_OF.format("basket", "Basket")}, "shop/store.py", _BARE_STORE_OF.format("crate", "Crate"))

        with it("should leave the calls a fresh build of the files leaves, the chained call on the class it returns now"):
            expect(_invoked_in(self.fixture.practice)).to(equal(_invoked_in(self.fresh.practice)))

    with context("whose return type names an import the file now takes from another class"):
        with before.all:
            aliased = "from shop.{0} import {1} as Box\n\n\nclass Store:\n    def items(self) -> Box:\n        return Box()\n"
            self.fixture, self.fresh = _refreshed({**_STORE_SHOP, "shop/store.py": aliased.format("basket", "Basket")}, "shop/store.py", aliased.format("crate", "Crate"))

        with it("should leave the calls a fresh build of the files leaves, the chained call on the class it returns now"):
            expect(_invoked_in(self.fixture.practice)).to(equal(_invoked_in(self.fresh.practice)))

    with context("read as a property"):
        with before.all:
            shop = {**_STORE_SHOP, "shop/use.py": _PROPERTY_USE}
            self.fixture, self.fresh = _refreshed({**shop, "shop/store.py": _PROPERTY_STORE_OF.format("basket", "Basket")}, "shop/store.py", _PROPERTY_STORE_OF.format("crate", "Crate"))

        with it("should leave the calls a fresh build of the files leaves, the chained call on the class it holds now"):
            expect(_invoked_in(self.fixture.practice)).to(equal(_invoked_in(self.fresh.practice)))

    with context("in TypeScript"):
        with before.all:
            self.fixture, self.fresh = _refreshed({**_SCRIPT_SHOP, "shop/store.ts": _SCRIPT_STORE_OF.format("basket", "Basket")}, "shop/store.ts", _SCRIPT_STORE_OF.format("crate", "Crate"))

        with it("should leave the calls a fresh build of the files leaves, the chained call on the class it returns now"):
            expect(_invoked_in(self.fixture.practice)).to(equal(_invoked_in(self.fresh.practice)))

    # Card a3160cd96bba: what a member answered before a refresh was worked out from the file as it is on disk now, and a
    # member's own lines are read from the file when first asked, so on a graph opened from its save, whose files no
    # read kept, the store answered a crate before as after, and the call chained after it kept the basket's first.
    with context("in a graph opened from its save"):
        with context("written with no return type"):
            with before.all:
                self.opened, self.fresh = _refreshed_after_save({**_STORE_SHOP, "shop/store.py": _BARE_STORE_OF.format("basket", "Basket")}, "shop/store.py", _BARE_STORE_OF.format("crate", "Crate"))

            with it("should leave the calls a fresh build of the files leaves, the chained call on the class it returns now"):
                expect(_invoked_in(self.opened)).to(equal(_invoked_in(self.fresh.practice)))

        with context("returning what a module variable holds"):
            with before.all:
                self.opened, self.fresh = _refreshed_after_save({**_STORE_SHOP, "shop/store.py": _MODULE_STORE_OF.format("basket", "Basket")}, "shop/store.py", _MODULE_STORE_OF.format("crate", "Crate"))

            with it("should leave the calls a fresh build of the files leaves, the chained call on the class it returns now"):
                expect(_invoked_in(self.opened)).to(equal(_invoked_in(self.fresh.practice)))

    # Card a3160cd96bba: the store's module variable is read from the text the store was parsed from, though the file
    # holds the crate by the time the refresh begins and a refresh of another file since let go of what was worked out.
    with context("returning what a module variable holds, after a refresh of another file"):
        with before.all:
            shop = {**_STORE_SHOP, "shop/store.py": _MODULE_STORE_OF.format("basket", "Basket")}
            self.fixture = practice_from_files(shop)
            (self.fixture.root / "shop/basket.py").write_text(_BASKET + "\n", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/basket.py")])
            (self.fixture.root / "shop/store.py").write_text(_MODULE_STORE_OF.format("crate", "Crate"), encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/store.py")])
            self.fresh = practice_from_files({**shop, "shop/basket.py": _BASKET + "\n", "shop/store.py": _MODULE_STORE_OF.format("crate", "Crate")})

        with it("should leave the calls a fresh build of the files leaves, the chained call on the class it returns now"):
            expect(_invoked_in(self.fixture.practice)).to(equal(_invoked_in(self.fresh.practice)))


with description("the edges into a class a refresh reads again under the same identity"):
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/till.py": _TILL})
        in_graph = self.fixture.practice.reading.in_graph
        self.before = sorted((edge.kind, edge.parent.node_id, edge.child.node_id) for edge in in_graph.edge_index.of() if edge.parent.source.file == "shop/till.py" and edge.child.source.file == "shop/cart.py")
        (self.fixture.root / "shop/cart.py").write_text(_CART + "\n# priced in cents\n", encoding="utf-8")
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
        self.after = sorted((edge.kind, edge.parent.node_id, edge.child.node_id) for edge in in_graph.edge_index.of() if edge.parent.source.file == "shop/till.py" and edge.child.source.file == "shop/cart.py")
        self.cart_nodes = {id(node) for node in in_graph.nodes() if node.source.file == "shop/cart.py"}
        self.ends = [id(edge.child) for edge in in_graph.edge_index.of() if edge.parent.source.file == "shop/till.py" and edge.child.source.file == "shop/cart.py"]

    with it("should keep each edge from the other file to it"):
        expect(self.after).to(equal(self.before))

    with it("should lead each kept edge to the node read again"):
        expect([end for end in self.ends if end not in self.cart_nodes]).to(equal([]))


with description("the files a refresh of a file that calls into another links"):
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/till.py": _TILL})
        self.whole = _invokes(self.fixture.practice)
        (self.fixture.root / "shop/till.py").write_text(_TILL + "\n# charged at the till\n", encoding="utf-8")
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/till.py")])

    with it("should link the caller's file alone, the file it calls into holding no edge to link again"):
        expect(self.fixture.practice.reading.relinked_files.files).to(equal({"shop/till.py"}))

    with it("should leave the calls a whole read links"):
        expect(_invokes(self.fixture.practice)).to(equal(self.whole))


# Card 2f5349326f11: a comment added to a file of the DDD reading linked again the fifteen files whose classes its classes
# extend, hold or belong to, since each lost the edge the refreshed class held to it; the refreshed class's own file
# makes those edges again.
_VEHICLE = "class Vehicle:\n    def drive(self) -> None:\n        pass\n"
_ENGINE = "class Engine:\n    def start(self) -> None:\n        pass\n"
_CAR = (
    "from shop.engine import Engine\nfrom shop.vehicle import Vehicle\n\n\nclass Car(Vehicle):\n"
    "    def __init__(self) -> None:\n        self.engine = Engine()\n"
)


def _related(practice) -> list:
    """Each edge by which a class extends, holds or belongs to another node, by its kind and its ends' names."""
    kinds = ("baseClass", "composition", "aggregation", "association", "belongsTo")
    return sorted((edge.kind, edge.parent.name, edge.child.name) for edge in practice.reading.in_graph.edge_index.of() if edge.kind in kinds)


with description("the files a refresh of a class that extends, holds and belongs to nodes of other files links"):
    with before.all:
        self.fixture = practice_from_files({"shop/vehicle.py": _VEHICLE, "shop/engine.py": _ENGINE, "shop/car.py": _CAR})
        self.whole = _related(self.fixture.practice)
        (self.fixture.root / "shop/car.py").write_text(_CAR + "\n# parked\n", encoding="utf-8")
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/car.py")])

    with it("should link the class's file alone, the files of what it extends and holds holding no edge to link again"):
        expect(self.fixture.practice.reading.relinked_files.files).to(equal({"shop/car.py"}))

    with it("should leave the relationships a whole read relates"):
        expect(_related(self.fixture.practice)).to(equal(self.whole))


# Card 2f5349326f11: a class added that declares a member name many other classes declare, as `__init__` or `label`, is
# reached only by code that looks that member up on it or on a class related to it; every other file that writes the
# name, for a member of its own or a call on an unrelated class, keeps its edges.
_TAGGED = {
    "shop/tag.py": "class Tag:\n    def __init__(self) -> None:\n        self.text = 'tag'\n\n    def label(self) -> str:\n        return self.text\n",
    **{
        f"shop/rack_{number}.py": (
            f"from shop.tag import Tag\n\n\nclass Rack{number}:\n    def __init__(self) -> None:\n        self.tag = Tag()\n\n"
            f"    def show(self, tag: Tag) -> str:\n        return tag.label()\n"
        )
        for number in range(4)
    },
    "shop/box.py": "class Box:\n    def size(self) -> int:\n        return 1\n",
    "shop/shelf.py": "from shop.box import Box\n\n\nclass Shelf:\n    def show(self, box: Box) -> str:\n        return box.label()\n",
}
_BADGE = "class Badge:\n    def __init__(self) -> None:\n        self.text = 'badge'\n\n    def label(self) -> str:\n        return self.text\n"
_BOX_LABELLED = "class Box:\n    def size(self) -> int:\n        return 1\n\n    def label(self) -> str:\n        return 'box'\n"


def _refreshed(files: dict, changed: str, text: str):
    """A practice read from files, then refreshed after changed is written with text; with a practice read anew."""
    fixture = practice_from_files(files)
    (fixture.root / changed).write_text(text, encoding="utf-8")
    fixture.practice.reading.graph.refresh([str(fixture.root / changed)])
    return fixture, practice_from_files({**files, changed: text})


def _refreshed_after_save(files: dict, changed: str, text: str):
    """Clean Engineering of files opened by names, every file opened and saved, as a server saves it before it restarts,
    then opened again from that save, as the restarted server opens it, and refreshed after changed is written with text;
    with a practice read anew."""
    fixture = practice_from_files(files)
    saved = _clean_engineering()
    saved.load_json(fixture.root)
    saved.reads.open_files([fixture.root / path for path in files])
    saved.save_json()
    opened = _clean_engineering()
    opened.load_json(fixture.root)
    opened.reads.open_files([fixture.root / path for path in files])
    (fixture.root / changed).write_text(text, encoding="utf-8")
    opened.refresh([str(fixture.root / changed)])
    opened.fixture = fixture
    return opened.practices.named(fixture.practice.key), practice_from_files({**files, changed: text})


def _clean_engineering() -> Graph:
    return Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])


with description("the files a refresh links after a class is added that declares member names other classes declare"):
    with before.all:
        self.fixture, self.fresh = _refreshed(_TAGGED, "shop/badge.py", _BADGE)

    with it("should link the new class's file alone, the files that write those names for other classes keeping their edges"):
        expect(self.fixture.practice.reading.relinked_files.files).to(equal({"shop/badge.py"}))

    with it("should leave the calls a fresh build of the files leaves"):
        expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))


with description("the files a refresh links after a class gains a member a call on it looked up and found nowhere"):
    with before.all:
        self.fixture, self.fresh = _refreshed(_TAGGED, "shop/box.py", _BOX_LABELLED)

    with it("should link the file whose call looked it up on that class, not the files that call it on another class"):
        expect(self.fixture.practice.reading.relinked_files.files).to(equal({"shop/box.py", "shop/shelf.py"}))

    with it("should leave the calls a fresh build of the files leaves"):
        expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))


# Seed: a base class weighing itself, a kit extending it with nothing of its own, a call weighing a kit, which reaches
# the base's operation, and a call sizing a kit, which reaches nothing.
_KITS = {
    "shop/base.py": "class Base:\n    def weight(self) -> int:\n        return 1\n",
    "shop/kit.py": "from shop.base import Base\n\n\nclass Kit(Base):\n    def name(self) -> str:\n        return 'kit'\n",
    "shop/scale.py": "from shop.kit import Kit\n\n\nclass Scale:\n    def weigh(self, kit: Kit) -> int:\n        return kit.weight()\n",
    "shop/ruler.py": "from shop.kit import Kit\n\n\nclass Ruler:\n    def measure(self, kit: Kit) -> int:\n        return kit.size()\n",
    "shop/other.py": "class Other:\n    def weight(self) -> int:\n        return 2\n\n    def size(self) -> int:\n        return 2\n",
}
_BASE_SIZED = "class Base:\n    def weight(self) -> int:\n        return 1\n\n    def size(self) -> int:\n        return 1\n"
_KIT_WEIGHED = "from shop.base import Base\n\n\nclass Kit(Base):\n    def name(self) -> str:\n        return 'kit'\n\n    def weight(self) -> int:\n        return 3\n"

with description("the files a refresh links after a class gains a member that a class extending it inherits"):
    with before.all:
        self.fixture, self.fresh = _refreshed(_KITS, "shop/base.py", _BASE_SIZED)

    with it("should link the file that looked it up on the extending class"):
        expect(self.fixture.practice.reading.relinked_files.files).to(equal({"shop/base.py", "shop/ruler.py"}))

    with it("should leave the calls a fresh build of the files leaves"):
        expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))


with description("the files a refresh links after a class overrides a member it inherited"):
    with before.all:
        self.fixture, self.fresh = _refreshed(_KITS, "shop/kit.py", _KIT_WEIGHED)

    with it("should link the file whose call reached the member it overrides"):
        expect("shop/scale.py" in self.fixture.practice.reading.relinked_files.files).to(equal(True))

    with it("should not link the file declaring a member of that name on an unrelated class"):
        expect("shop/other.py" in self.fixture.practice.reading.relinked_files.files).to(equal(False))

    with it("should leave the calls a fresh build of the files leaves"):
        expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))


# Card 2f5349326f11: a class's dependencies are dropped by the file of the class a refresh links again, so it makes again
# the one a property its model document describes gives it, though the document was not read again: here the ledger is
# linked again for its call of a size the book comes to declare.
_LEDGER_DOCUMENTED = {
    "shop/.context/shop-model.md": "# shop\n\n## Ledger <<Entity>>\n\n------\n+ journal: Journal\n----\n",
    "shop/ledger.py": "from shop.book import Book\n\n\nclass Ledger:\n    def total(self, book: Book) -> int:\n        return book.size()\n",
    "shop/journal.py": "class Journal:\n    def lines(self) -> int:\n        return 1\n",
    "shop/book.py": "class Book:\n    def pages(self) -> int:\n        return 1\n",
}
_BOOK_SIZED = "class Book:\n    def pages(self) -> int:\n        return 1\n\n    def size(self) -> int:\n        return 2\n"


def _depends(practice) -> list:
    """Each dependency between classes the practice holds, by the two classes' names."""
    in_graph = practice.reading.in_graph
    return sorted((edge.parent.name, edge.child.name) for edge in in_graph.edge_index.of("dependsOn") if edge.parent.type == "OoadClass")


with description("the dependencies a refresh makes for a class it links again, whose model document describes a property"):
    with before.all:
        self.fixture, self.fresh = _refreshed(_LEDGER_DOCUMENTED, "shop/book.py", _BOOK_SIZED)

    with it("should link the class's file again, not read its model document"):
        expect(self.fixture.practice.reading.relinked_files.files).to(equal({"shop/book.py", "shop/ledger.py"}))

    with it("should keep the dependency the documented property gives the class, as a fresh build of the files does"):
        expect(_depends(self.fixture.practice)).to(equal(_depends(self.fresh.practice)))


# Card f872a04f3ef5 (graph_incremental_heavy_spec): a member or a class the code no longer declares is the model document's
# alone from then on, a node the refresh adds without reading the document again; its calls were never linked, so it was
# held to a call a fresh build exempts it from.
_JOURNAL_MODEL = (
    "# shop\n\nThe shop.\n\n## Journal\n\nKeeps entries.\n\n------\n----\n"
    "+ record(entry: str, at: int): str\n+ close(on: str): None\n"
)
_JOURNAL = (
    "class Journal:\n    def record(self, entry: str, at: int) -> str:\n        return entry\n\n"
    "    def close(self, on: str) -> None:\n        self.record(on, 1)\n"
)
_JOURNAL_DOCUMENTED = {"shop/.context/shop-model.md": _JOURNAL_MODEL, "shop/journal.py": _JOURNAL}


def _differences(documented: dict[str, str], file: str, text: str) -> dict:
    """Where the graph of documented, refreshed once file holds text, differs from a fresh build of the same files."""
    refreshed, fresh = _refreshed(documented, file, text)
    return state_differences(graph_state(refreshed.practice.reading.graph), graph_state(fresh.practice.reading.graph))


with description("the nodes of a model document a refresh adds once their code is renamed"):
    with it("should be, for an operation, what a fresh build of the files holds"):
        expect(_differences(_JOURNAL_DOCUMENTED, "shop/journal.py", _JOURNAL.replace("close", "shut"))).to(equal({}))

    with it("should be, for a class with its operations, what a fresh build of the files holds"):
        expect(_differences(_JOURNAL_DOCUMENTED, "shop/journal.py", _JOURNAL.replace("Journal", "Daybook"))).to(equal({}))


# A protocol, a class that satisfies it and one that lacks a member of it, and a class extending one of another file.
_WASHERS = {
    "shop/washer.py": "from typing import Protocol\n\n\nclass Washer(Protocol):\n    def soak(self) -> int: ...\n\n    def rinse(self) -> int: ...\n",
    "shop/hose.py": "class Hose:\n    def soak(self) -> int:\n        return 1\n\n    def rinse(self) -> int:\n        return 2\n",
    "shop/mop.py": "class Mop:\n    def soak(self) -> int:\n        return 1\n",
    "shop/reel.py": "from shop.hose import Hose\n\n\nclass Reel(Hose):\n    def wind(self) -> int:\n        return 3\n",
}
_MOP_RINSING = _WASHERS["shop/mop.py"] + "\n    def rinse(self) -> int:\n        return 2\n"


def _class_links(fixture) -> list[tuple[str, str, str]]:
    """Each class the practice joins to one it extends or a protocol it satisfies."""
    edges = fixture.practice.reading.in_graph.edge_index
    return sorted((edge.kind, edge.parent.name, edge.child.name) for kind in ("baseClass", "realizes") for edge in edges.of(kind))


# Each refresh reads the files twice, refreshed and anew, 65-72 ms, so the three are read once here, as the subjects
# above read theirs, and each example compares one.
with description("the classes a class extends and the protocols it satisfies, after a refresh of one file"):
    with before.all:
        self.rinsing = _refreshed(_WASHERS, "shop/mop.py", _MOP_RINSING)
        self.hose_read_again = _refreshed(_WASHERS, "shop/hose.py", _WASHERS["shop/hose.py"].replace("return 1", "return 4"))
        self.member_lost = _refreshed(_WASHERS, "shop/hose.py", _WASHERS["shop/mop.py"].replace("Mop", "Hose"))

    with it("should join a class that now declares every member of a protocol to it, as a fresh read does"):
        fixture, fresh = self.rinsing
        expect(_class_links(fixture)).to(equal(_class_links(fresh)))
        expect(("realizes", "Mop", "Washer") in _class_links(fixture)).to(be_true)

    with it("should join the classes of the files it did not read to the class it read again, as a fresh read does"):
        fixture, fresh = self.hose_read_again
        expect(_class_links(fixture)).to(equal(_class_links(fresh)))
        expect(("baseClass", "Reel", "Hose") in _class_links(fixture)).to(be_true)

    with it("should join no class to a protocol whose member it lost, as a fresh read does"):
        fixture, fresh = self.member_lost
        expect(_class_links(fixture)).to(equal(_class_links(fresh)))


# Seed: files of one folder that call set and copy on values of no known type, and use the names of another folder's
# class and module function for things of their own.
_FLAGS = {
    f"shop/flags_{number}.py": f"class Flags{number}:\n    def raised(self, held):\n        written, Config = held.copy(), {number}\n        return held.set(written, Config)\n"
    for number in range(4)
}
# Seed: another folder's class, the first to declare an operation set or copy, and its module function; a package that
# passes both on, and files that import them from there and from the file itself.
_STORE = {
    "store/config.py": "def written() -> str:\n    return ''\n\n\nclass Config:\n    def set(self, key: str) -> None:\n        self.key = key\n\n    def copy(self) -> str:\n        return self.key\n",
}
_USERS = {
    "store/__init__.py": "from store.config import Config, written\n",
    "desk/till.py": "from store import Config, written\n\n\nclass Till:\n    def opened(self) -> str:\n        Config().set(written())\n",
    "desk/safe.py": "from store.config import Config\n\n\nclass Safe:\n    def opened(self, config: Config) -> str:\n        return config.copy()\n",
    "store/shelf.py": "class Shelf:\n    def filled(self, config: 'Config') -> str:\n        return config.copy()\n",
}


# Card 300fb6bcbc31: with harness/graph open, opening the 17 code files of space/repo linked 272 files again, 179 of them
# for writing the word has, since its classes were the first to declare an operation called so.
with description("the files a read of a folder links beside another folder the graph holds"):
    with before.all:
        self.fixture = practice_from_files({**_FLAGS, **_USERS})
        for path, text in _STORE.items():
            (self.fixture.root / path).write_text(text, encoding="utf-8")
        self.linked = _files_reached(lambda: self.fixture.practice.reading.graph.refresh([str(self.fixture.root / path) for path in _STORE]))
        self.fresh = practice_from_files({**_FLAGS, **_USERS, **_STORE})

    with it("should be its own and those whose imports or folder lead to one of them, none that only writes a name it declares"):
        expect(self.linked).to(equal(sorted([*_STORE, *(path for path in _USERS if not path.endswith("__init__.py"))])))

    with it("should leave the calls, and the counts of those joined to nothing, a fresh build of the files leaves"):
        expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))
        expect(_calls_joined_to_nothing(self.fixture.practice)).to(equal(_calls_joined_to_nothing(self.fresh.practice)))
        expect(_calls_joined_to_nothing(self.fresh.practice)["Flags0"]).to(equal(2))

    with context("once that folder is gone again"):
        with before.all:
            for path in _STORE:
                (self.fixture.root / path).unlink()
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / path) for path in _STORE])

        with it("should count none of those calls, since no class declares an operation of their name"):
            expect(_calls_joined_to_nothing(self.fixture.practice)["Flags0"]).to(equal(0))


# Seed: calls on what another file's operation answers, holds, and holds many of, each a class its file declares only
# later, as one no file read so far declares, whose operation it inherits from a class read before.
_DESKS = {
    "store/book.py": "PAGES = 3\n",
    "shop/noted.py": "class Noted:\n    def enter(self) -> None:\n        self.entered = True\n",
    "shop/desk.py": (
        "from store.book import Book\n\n\nclass Desk:\n    def __init__(self, books: list[Book]) -> None:\n        self.books = books\n        self.open = Book()\n\n"
        "    def handed(self) -> Book:\n        return self.open\n"
    ),
    "shop/clerk.py": (
        "from shop.desk import Desk\n\n\nclass Clerk:\n    def handed(self, desk: Desk) -> None:\n        desk.handed().enter()\n\n"
        "    def opened(self, desk: Desk) -> None:\n        desk.open.enter()\n\n    def each(self, desk: Desk) -> None:\n        for book in desk.books:\n            book.enter()\n"
    ),
}
_BOOK = "from shop.noted import Noted\n\n\nclass Book(Noted):\n    pass\n"


with description("the calls on an object of a class no file read so far declares"):
    with before.all:
        self.fixture = practice_from_files(_DESKS)
        before_it = _invokes(self.fixture.practice)
        (self.fixture.root / "store/book.py").write_text(_BOOK, encoding="utf-8")
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "store/book.py")])
        self.joined = [call for call in _invokes(self.fixture.practice) if call not in before_it]
        self.fresh = practice_from_files({**_DESKS, "store/book.py": _BOOK})

    with it("should be joined once one does, in a file that never names the class"):
        expect(self.joined).to(contain(("handed", "enter"), ("opened", "enter"), ("each", "enter")))

    with it("should be those a fresh build of the files joins"):
        expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))


# Seed: a till that calls a module function of a file not written yet, and shelves that never name it.
_PRICING_CALLED = {
    "shop/till.py": "from shop.pricing import price\n\n\nclass Till:\n    def charge(self) -> int:\n        return price()\n",
    **_UNRELATED,
}
_PRICING = "def price() -> int:\n    return 1\n"
_PRICING_WITH_REBATE = f"{_PRICING}\n\ndef rebate() -> int:\n    return 2\n"

# The first refresh of a process searches each code file the graph holds for the names it uses, in the text the code
# index holds; a later one asks the text of only the files using a name it changed.
with description("the files a refresh adding a module function asks the text of, after a refresh before it"):
    with before.all:
        self.fixture = practice_from_files(_PRICING_CALLED)
        pricing = self.fixture.root / "shop/pricing.py"
        pricing.write_text(_PRICING, encoding="utf-8")
        self.fixture.practice.reading.graph.refresh([str(pricing)])
        pricing.write_text(_PRICING_WITH_REBATE, encoding="utf-8")
        self.asked: list[str] = []
        asked, original = self.asked, MemberAnswers.text_of

        def counting(answers, relative):
            asked.append(relative)
            return original(answers, relative)

        with patch.object(MemberAnswers, "text_of", counting):
            self.fixture.practice.reading.graph.refresh([str(pricing)])
        self.fresh = practice_from_files({**_PRICING_CALLED, "shop/pricing.py": _PRICING_WITH_REBATE})

    with context("in a graph of files that never use its name"):
        with it("should ask the text of none of them"):
            expect([file for file in self.asked if file.startswith("shop/shelf_")]).to(equal([]))

        with it("should link the calls as a fresh build of every file links them"):
            expect(_invokes(self.fixture.practice)).to(equal(_invokes(self.fresh.practice)))
