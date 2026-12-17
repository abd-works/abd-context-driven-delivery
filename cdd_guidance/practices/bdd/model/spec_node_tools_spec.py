"""BDD's node tools over the specs of one small shop (*SpecsOnGraph*): each edit the practice's schema asks for, made
through one file, and the lines each format that holds the block is then written with. A new fact is one more line of a
table here. The graph after each edit is compared with a fresh read of the files."""

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.graph_reading import SpecNotRead
from cdd_guidance.practices.bdd.model.nodes import Context, Description, Observation
from cdd_guidance.practices.bdd.model.spec_files import SpecFileRefused
from cdd_guidance.practices.bdd.model.specs_on_graph import ADD_ONE, BASKET_SPEC, CART_REALIZATION, CART_SPEC, COUPON_REALIZATION, FILES, SHELF_SPEC, SpecsOnGraph
from harness.agent_tools.agent_tools import ToolsetReference
from harness.guidance.node_tools import PracticeNodeTools
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.mcp.mcp_server import ProjectToolsets

_CART, _EMPTY, _FILLED, _TILL = "cart/a-cart", "cart/a-cart/that-is-empty", "cart/a-cart/with-a-book-added", "cart/a-till"
_HOLDS, _HOLDS_NONE = f"{_FILLED}/should-hold-the-book", f"{_EMPTY}/should-hold-no-book"
_BASKET, _COUPON = "basket-spec/a-basket", "coupon/a-coupon"
_COUPON_CLASS = "shop/coupon"
_COUPON_LINK = "[Coupon](#shop/coupon)"
_SHELF = "shelf-spec/a-shelf"

# Each block added: the edit, then the lines each file that holds its spec is written with.
_ADDED = {
    "a context before another": (
        lambda shop: shop.standing(Description, _CART).new_context("that is new", before=_EMPTY),
        {
            CART_SPEC: '        self.cart = Cart()\n\n    with context("that is new"):\n        pass\n\n    with context("that is empty"):\n',
            CART_REALIZATION: "### a cart\n\n#### that is new\n\n#### that is empty\n",
        },
    ),
    "a context after every other": (
        lambda shop: shop.standing(Description, _CART).new_context("that is full"),
        {
            CART_SPEC: '.to(equal(1))\n\n    with context("that is full"):\n        pass\n\n\nwith description("a till"):\n',
            CART_REALIZATION: "it should total one\n```\n\n#### that is full\n\n### a till\n",
        },
    ),
    "a context made through the realization": (
        lambda shop: shop.named_by(Description, _CART, CART_REALIZATION).new_context("that is new", before=_EMPTY),
        {
            CART_SPEC: '    with context("that is new"):\n        pass\n\n    with context("that is empty"):\n',
            CART_REALIZATION: "### a cart\n\n#### that is new\n\n#### that is empty\n",
        },
    ),
    "a context of a TypeScript spec": (
        lambda shop: shop.standing(Description, _BASKET).new_context("that is new", before=f"{_BASKET}/that-is-empty"),
        {BASKET_SPEC: 'describe("a basket", () => {\n  describe("that is new", () => {\n  });\n\n  describe("that is empty", () => {\n'},
    ),
    "a context of a spec only its realization writes": (
        lambda shop: shop.standing(Description, _COUPON).new_context("that is new", before=f"{_COUPON}/that-is-spent"),
        {COUPON_REALIZATION: "it should take one off\n```\n\n#### that is new\n\n#### that is spent\n"},
    ),
    "an it before another": (
        lambda shop: shop.standing(Context, _FILLED).new_observation("should be open", before=f"{_FILLED}/should-total-one"),
        {
            CART_SPEC: '        with it("should be open"):\n            pass  # BDD: SIGNATURE\n\n        with it("should total one"):\n',
            CART_REALIZATION: "it should be open\nit should total one\n",
        },
    ),
    "an it as the first block of a context that holds none": (
        lambda shop: (
            shop.standing(Description, _CART).new_context("that is full"),
            shop.standing(Context, f"{_CART}/that-is-full").new_observation("should refuse"),
        ),
        {
            CART_SPEC: '    with context("that is full"):\n        with it("should refuse"):\n            pass  # BDD: SIGNATURE\n',
            CART_REALIZATION: "#### that is full\n\n```\nit should refuse\n```\n",
        },
    ),
    # The shelf's spec imports no it from mamba, so the it added is imported too, or the spec would not load (card
    # 1bc590186817: description.new_context wrote a context in a spec that did not import context).
    "an it in a spec that does not import it": (
        lambda shop: shop.standing(Context, f"{_SHELF}/that-is-empty").new_observation("should hold no book"),
        {SHELF_SPEC: 'from mamba import context, description, it\n\n\nwith description("a shelf"):\n    with context("that is empty"):\n        with it("should hold no book"):\n            pass  # BDD: SIGNATURE\n'},
    ),
    "a describe before another": (
        lambda shop: shop.standing(BddModel, "cart").new_description("a shop", before=_TILL),
        {
            CART_SPEC: '\n\nwith description("a shop"):\n    pass\n\n\nwith description("a till"):\n',
            CART_REALIZATION: "### a shop\n\n### a till\n",
        },
    ),
}

# Each block added or taken out where its holder spaces its blocks apart unevenly, and the whole spec then: every other
# block keeps the blank lines it was read with, which a spec laid out by place moved onto the block after it (card
# 99d89c16ccf8).
_SHELF_HEAD = 'from mamba import context, description\n\n\nwith description("a shelf"):\n'
_SHELF_TIDY = '\n\n    # A shelf is tidy once every book stands upright.\n    with context("that is tidy"):\n        pass\n'
_SPACED = {
    "a context added before one": (
        lambda shop: shop.standing(Description, _SHELF).new_context("that is half full", before=f"{_SHELF}/that-is-full"),
        {SHELF_SPEC: _SHELF_HEAD + '    with context("that is empty"):\n        pass\n\n    with context("that is half full"):\n        pass\n\n    with context("that is full"):\n        pass\n' + _SHELF_TIDY},
    ),
    "a context added before the first": (
        lambda shop: shop.standing(Description, _SHELF).new_context("that is new", before=f"{_SHELF}/that-is-empty"),
        {SHELF_SPEC: _SHELF_HEAD + '    with context("that is new"):\n        pass\n\n    with context("that is empty"):\n        pass\n\n    with context("that is full"):\n        pass\n' + _SHELF_TIDY},
    ),
    "a context taken out between two": (
        lambda shop: shop.standing(Context, f"{_SHELF}/that-is-full").remove(),
        {SHELF_SPEC: _SHELF_HEAD + '    with context("that is empty"):\n        pass\n' + _SHELF_TIDY},
    ),
    "the first context taken out": (
        lambda shop: shop.standing(Context, f"{_SHELF}/that-is-empty").remove(),
        {SHELF_SPEC: _SHELF_HEAD + '    with context("that is full"):\n        pass\n' + _SHELF_TIDY},
    ),
}

# Each block moved under another block, its lines indented, or headed, for where it now is.
_MOVED = {
    "a context under the one before it": (
        lambda shop: shop.standing(Context, _FILLED).move_under(_EMPTY),
        {
            CART_SPEC: '        # A book is what a customer reads.\n        with context("with a book added"):\n            with before.each:\n                self.cart.add("Dune")\n',
            CART_REALIZATION: "##### with a book added\n\n```\n-> Cart.add(book)\nit should hold the book\n```\n",
        },
    ),
    "an it out of its context, before a context": (
        lambda shop: shop.standing(Observation, _HOLDS).move_under(_CART, before=_EMPTY),
        {
            CART_SPEC: '    with it("should hold the book"):\n        expect(self.cart.books).to(equal(["""Dune\nby Herbert""", "Dune"][1:]))\n\n    with context("that is empty"):\n',
            CART_REALIZATION: "### a cart\n\n```\n-> Cart.add(book)\nit should hold the book\n```\n\n#### that is empty\n",
        },
    ),
    "an it under another describe": (
        lambda shop: shop.standing(Observation, _HOLDS).move_under(_TILL),
        {
            CART_SPEC: '        pass  # BDD: SIGNATURE\n\n    with it("should hold the book"):\n        expect(self.cart.books).to(equal(["""Dune\nby Herbert""", "Dune"][1:]))\n',
            CART_REALIZATION: "it should start closed\n```\n\n```\n-> Cart.add(book)\nit should hold the book\n```\n",
        },
    ),
    "the only it of a context, which is then empty": (
        lambda shop: shop.standing(Observation, _HOLDS_NONE).move_under(_FILLED, before=_HOLDS),
        {
            CART_SPEC: '    with context("that is empty"):\n        pass\n\n    # A book is what a customer reads.\n',
            CART_REALIZATION: "#### that is empty\n\n#### with a book added\n\n```\nit should hold no book\n```\n",
        },
    ),
    "a context of a TypeScript spec": (
        lambda shop: shop.standing(Context, f"{_BASKET}/with-a-book-added").move_under(f"{_BASKET}/that-is-empty"),
        {BASKET_SPEC: '    describe("with a book added", () => {\n      it("should hold the book", () => {\n        expect(new Basket().books).toEqual([`Dune\nby Herbert`]);\n      });\n    });\n  });\n});\n'},
    ),
    "a context of a spec only its realization writes": (
        lambda shop: shop.standing(Context, f"{_COUPON}/that-is-spent").move_under(f"{_COUPON}/that-is-applied"),
        {COUPON_REALIZATION: "##### that is spent\n\n```\nit should take nothing off\n```\n"},
    ),
}

# Each link written under its block's opening line.
_LINKED = {
    "a describe to the class it describes": (
        lambda shop: shop.standing(Description, _CART).link("alignsWith", _COUPON_CLASS),
        {
            CART_SPEC: f'with description("a cart"):\n    # aligns with: {_COUPON_LINK}\n    with before.each:\n',
            CART_REALIZATION: f"### a cart\n\naligns with: {_COUPON_LINK}\n\n#### that is empty\n",
        },
    ),
    "a describe of a TypeScript spec to its class": (
        lambda shop: shop.standing(Description, _BASKET).link("alignsWith", _COUPON_CLASS),
        {BASKET_SPEC: f'describe("a basket", () => {{\n  // aligns with: {_COUPON_LINK}\n  describe("that is empty", () => {{\n'},
    ),
    "an it to the scenario it makes executable": (
        lambda shop: shop.standing(Observation, _HOLDS).link("specifies", ADD_ONE),
        {
            CART_SPEC: f'        with it("should hold the book"):\n            # specifies: {ADD_ONE}\n            expect(self.cart.books)',
            CART_REALIZATION: f"it should hold the book\n  specifies: {ADD_ONE}\n```\n",
        },
    ),
    "an it only its realization writes to its scenario": (
        lambda shop: shop.standing(Observation, f"{_COUPON}/that-is-applied/should-take-one-off").link("specifies", ADD_ONE),
        {COUPON_REALIZATION: f"it should take one off\n  specifies: {ADD_ONE}\n```\n"},
    ),
}

# A spec file added, moved or removed: the edit, then the lines of each file written, and the files no longer there.
_SPEC_FILES = {
    "added in Python": (
        lambda shop: shop.standing(BddModel, "cart").new_spec("shop/till_spec.py", "a till"),
        {"shop/till_spec.py": 'with description("a till"):\n    pass\n'},
        [],
    ),
    "added in TypeScript, in a folder of its own": (
        lambda shop: shop.standing(BddModel, "cart").new_spec("shop/ui/till.spec.ts", "a till"),
        {"shop/ui/till.spec.ts": 'describe("a till", () => {\n});\n'},
        [],
    ),
    "moved, with the realization that draws it": (
        lambda shop: shop.standing(BddModel, "cart").move_to("shop/carts/cart_spec.py"),
        {"shop/carts/cart_spec.py": FILES[CART_SPEC], CART_REALIZATION: "<!-- spec: shop/carts/cart_spec.py -->\n"},
        [CART_SPEC],
    ),
    "moved, with what it imports by a relative path": (
        lambda shop: shop.standing(BddModel, "basket-spec").move_to("shop/ui/bag.spec.ts"),
        {"shop/ui/bag.spec.ts": 'import { Basket } from "../basket";\n'},
        [BASKET_SPEC],
    ),
    "removed, with the realization that draws it": (
        lambda shop: shop.standing(BddModel, "cart").remove(),
        {},
        [CART_SPEC, CART_REALIZATION],
    ),
    "removed, written only in its realization": (
        lambda shop: shop.standing(BddModel, "coupon").remove(),
        {},
        [COUPON_REALIZATION],
    ),
}


def _edits_made(table: dict) -> dict[str, tuple[list[str], list[str]]]:
    """For each edit of table, made on a shop of its own: each file not written as the table says, with its text, and
    each file left that should have gone; then what the graph holds otherwise than a fresh read of the files."""
    return {change: _edit_made(*case) for change, case in table.items()}


def _edit_made(edit, written: dict[str, str], gone: tuple[str, ...] | list[str] = ()) -> tuple[list[str], list[str]]:
    shop = SpecsOnGraph()
    try:
        edit(shop)
        unlike = [f"{file}:\n{shop.text_of(file)}" for file, lines in written.items() if lines not in shop.text_of(file)]
        return unlike + [file for file in gone if (shop.root / file).exists()], shop.behind
    finally:
        shop.removed()


def _made_while_writes_held(shop: SpecsOnGraph, edit):
    """What edit answers, made while the shop's graph holds every write until it ends, as graph.batch holds them."""
    # Mamba reads a `with` whose call is on an attribute as a block of its own, so the holding is named first.
    writes_held = shop.practice.reading.graph.file_texts.held()
    with writes_held:
        return edit()


def _refused_unread(shop: SpecsOnGraph, file: str) -> SpecNotRead:
    """How a new spec at file is refused when the file cannot be read once written, as while another program holds it."""
    reading = shop.practice.reading
    reading._spec_text = lambda _file: None
    try:
        shop.standing(BddModel, "cart").new_spec(file, "a till")
    except SpecNotRead as refused:
        return refused
    finally:
        del reading._spec_text
    raise AssertionError(f"{file} was not refused")


def _unlike(made: dict[str, tuple[list[str], list[str]]], which: int) -> dict[str, list[str]]:
    """The edits of made that left something, each with what: its files unlike the table, or the graph unlike a read."""
    return {change: left[which] for change, left in made.items() if left[which]}


# What each block's move_before and remove tools tell a chat of the blocks that hold it in order, by the toolset's name.
_MOVED_AMONG = {"description": "a description of the same spec", "context": "a context of the same description or context",
                "observation": "an observation of the same description or context"}
_TAKEN_OUT_OF = {"description": "out of its spec", "context": "out of its description or context", "observation": "out of its description or context"}


# A toolset with one tool whose signature cannot be read is skipped whole, so every chat loses all of its tools.
with description("BDD's node toolsets, served to a chat"):
    with before.all:
        self.server = ProjectToolsets()
        self.server.start(ToolsetReference.of(kind) for kind in PracticeNodeTools(PRACTICE_CATALOGUE.create("bdd", fidelity=None)).toolset_classes())

    with it("should skip none of them"):
        expect(self.server.skipped.as_data).to(equal([]))

    with it("should serve the tools that add, move, rename and remove a spec file"):
        expect(list(self.server.tools)).to(contain("spec.new_spec", "spec.move_to", "spec.rename", "spec.remove"))

    with it("should describe moving a block before another by the blocks that hold it in order"):
        told = {kind: self.server.tools[f"{kind}.move_before"].description for kind in _MOVED_AMONG}
        expect({kind: among in told[kind] for kind, among in _MOVED_AMONG.items()}).to(equal(dict.fromkeys(_MOVED_AMONG, True)))

    with it("should describe removing a block by the block it is taken out of"):
        told = {kind: self.server.tools[f"{kind}.remove"].description for kind in _TAKEN_OUT_OF}
        expect({kind: out_of in told[kind] for kind, out_of in _TAKEN_OUT_OF.items()}).to(equal(dict.fromkeys(_TAKEN_OUT_OF, True)))


with description("the specs of a shop, edited by BDD's node tools"):
    with context("given a new block"):
        with before.all:
            self.made = _edits_made(_ADDED)

        with it("should write it at its place in each format that holds the spec"):
            expect(_unlike(self.made, 0)).to(equal({}))

        with it("should hold on the graph what a fresh read of the files gives"):
            expect(_unlike(self.made, 1)).to(equal({}))

    with context("given a new block, or one taken out, where blocks stand unevenly apart"):
        with before.all:
            self.made = _edits_made(_SPACED)

        with it("should leave every other block's blank lines as they were"):
            expect(_unlike(self.made, 0)).to(equal({}))

        with it("should hold on the graph what a fresh read of the files gives"):
            expect(_unlike(self.made, 1)).to(equal({}))

    with context("with a block moved under another"):
        with before.all:
            self.made = _edits_made(_MOVED)

        with it("should write it there in each format that holds the spec, indented for its new place"):
            expect(_unlike(self.made, 0)).to(equal({}))

        with it("should hold on the graph what a fresh read of the files gives"):
            expect(_unlike(self.made, 1)).to(equal({}))

    with context("with a block linked to what it is about"):
        with before.all:
            self.made = _edits_made(_LINKED)

        with it("should write the link under the block's opening line in each format that holds the spec"):
            expect(_unlike(self.made, 0)).to(equal({}))

        with it("should hold on the graph what a fresh read of the files gives"):
            expect(_unlike(self.made, 1)).to(equal({}))

    with context("with a spec file added, moved or removed"):
        with before.all:
            self.made = _edits_made(_SPEC_FILES)

        with it("should leave each file as the spec is now written, and none it was written in before"):
            expect(_unlike(self.made, 0)).to(equal({}))

        with it("should hold on the graph what a fresh read of the files gives"):
            expect(_unlike(self.made, 1)).to(equal({}))

    with context("whose describe is linked to a class, then to none"):
        with before.all:
            self.shop = SpecsOnGraph()
            cart = self.shop.standing(Description, _CART)
            self.by_name = self.shop.linked(_CART, "alignsWith")
            cart.link("alignsWith", _COUPON_CLASS)
            self.linked = self.shop.linked(_CART, "alignsWith")
            self.shop.standing(Description, _CART).unlink("alignsWith", _COUPON_CLASS)

        with after.all:
            self.shop.removed()

        with it("should align it with the class it names while the link is written"):
            expect(self.linked).to(equal([_COUPON_CLASS]))

        with it("should align it again with the class its words name"):
            expect(self.shop.linked(_CART, "alignsWith")).to(equal(self.by_name))

        with it("should leave the files as they were"):
            expect([self.shop.text_of(file) for file in (CART_SPEC, CART_REALIZATION)]).to(equal([FILES[CART_SPEC], FILES[CART_REALIZATION]]))

    # graph.batch holds every write until its last edit, so a new spec's file is not yet on disk when the graph reads it
    # (card 000a78a7ea66: spec.new_spec in a batch answered StopIteration and still wrote the file).
    with context("with a spec file added while a batch holds its writes"):
        with before.all:
            self.shop = SpecsOnGraph()
            self.answered = _made_while_writes_held(self.shop, lambda: self.shop.standing(BddModel, "cart").new_spec("shop/till_spec.py", "a till"))

        with after.all:
            self.shop.removed()

        with it("should answer a chat the new spec, by its own file"):
            expect(self.answered._edited.source.file).to(equal("shop/till_spec.py"))

        with it("should hold the new spec and its describe on the graph"):
            expect(self.shop.names_held("till-spec")).to(equal(["a till"]))

        with it("should hold on the graph what a fresh read of the files gives"):
            expect(self.shop.behind).to(equal([]))

    with context("asked for a spec file that cannot be one"):
        with before.all:
            self.shop = SpecsOnGraph()
            self.cart = self.shop.standing(BddModel, "cart")
            self.files = self.shop.files

        with after.all:
            self.shop.removed()

        with it("should refuse a file already there"):
            expect(lambda: self.cart.new_spec(BASKET_SPEC, "a till")).to(raise_error(SpecFileRefused))

        with it("should refuse a name no spec of the project has"):
            expect(lambda: self.cart.new_spec("shop/till.py", "a till")).to(raise_error(SpecFileRefused))

        with it("should refuse a file outside the project"):
            expect(lambda: self.cart.new_spec("../till_spec.py", "a till")).to(raise_error(SpecFileRefused))

        with it("should leave no file of a spec it refused"):
            expect(self.shop.files).to(equal(self.files))

    with context("with a spec file added that cannot be read once written"):
        with before.all:
            self.shop = SpecsOnGraph()
            self.files = self.shop.files
            self.refused = _refused_unread(self.shop, "shop/ui/till.spec.ts")
            self.left = self.shop.files

        with after.all:
            self.shop.removed()

        with it("should be refused naming the new file"):
            expect(self.refused.file).to(equal("shop/ui/till.spec.ts"))

        with it("should leave neither the file nor the folder made for it"):
            expect(self.left).to(equal(self.files))

        with it("should be added at the same place once it can be read"):
            self.shop.standing(BddModel, "cart").new_spec("shop/ui/till.spec.ts", "a till")
            expect(self.shop.behind).to(equal([]))

    with context("with a spec file taken away, then added again at the same place"):
        with before.all:
            self.shop = SpecsOnGraph()
            self.shop.standing(BddModel, "cart").new_spec("shop/till_spec.py", "a till")
            self.shop.standing(BddModel, "till-spec").remove()
            self.shop.standing(BddModel, "cart").new_spec("shop/till_spec.py", "a drawer")

        with after.all:
            self.shop.removed()

        with it("should write the new spec there"):
            expect(self.shop.text_of("shop/till_spec.py")).to(contain('with description("a drawer"):'))

        with it("should hold on the graph what a fresh read of the files gives"):
            expect(self.shop.behind).to(equal([]))


def _texts(shop: SpecsOnGraph) -> dict[str, str]:
    """The text of each file the shop has now, by its path."""
    return {file: shop.text_of(file) for file in shop.files if (shop.root / file).is_file()}


# Card 4f2106e4bc60: a spec hangs under the practice's root beside every other spec, so a rename to another spec's name
# would put two specs at one path.
with description("a spec renamed to the name of another spec"):
    with before.all:
        self.shop = SpecsOnGraph()
        self.files = _texts(self.shop)
        try:
            self.shop.standing(BddModel, "shelf-spec").rename("Cart")
            self.refused = ""
        except Exception as refused:  # noqa: BLE001 - the example reads what the refusal says
            self.refused = str(refused)

    with after.all:
        self.shop.removed()

    with it("should be refused, naming the spec already there"):
        expect(self.refused).to(contain("already holds cart"))

    with it("should leave every file as it was"):
        expect(_texts(self.shop)).to(equal(self.files))
