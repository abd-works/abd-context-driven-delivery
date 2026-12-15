"""An aggregate added with its root in one call (bounded-context.new_aggregate) and an aggregate moved to another
bounded context (aggregate.move_under) on the bookshop: each edit is made once for its context, so each example only
reads what it wrote, in the domain model, in each bounded context's own file when the contexts have one, in the draw.io
and whiteboard drawings, and on the knowledge graph."""

import difflib
import html
import time

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.persistent_node import EditNotSaved

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, CONTEXT_FILES, DOCUMENT, ORDER_PY, DomainOnGraph
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0
_AUTHOR = ("Author", "An author writes books.", "Author", "authorId: AuthorId")
_ORDERING_FILE = "ordering/.context/bounded-context.md"
_CATALOGUE_FILE = "catalogue/.context/bounded-context.md"
_LINK = "../../.context/domain-model.md"
# Seed: the bookshop whose Catalogue heads an aggregate called Basket as Ordering does, the second heading of that name,
# so its anchor is numbered.
_TWO_BASKETS = BOOKSHOP.replace(
    "## Event Map",
    "### Basket\n\nBooks put aside.\n\n#### Basket <<Aggregate Root>> <<Entity>>\n\n------\n+ shelfId: ShelfId\n\n## Event Map",
)
_TWO_BASKETS_LINKED = {**CONTEXT_FILES, _CATALOGUE_FILE: f"{CONTEXT_FILES[_CATALOGUE_FILE]}- [Basket]({_LINK}#basket-1)\n"}
# Seed: the bookshop whose Basket keeps a value object called Address, and the one whose Order keeps another.
_ADDRESS = "#### Address <<Value Object>>\n\n------\n+ {member}: Text\n\n"
_ONE_ADDRESS = BOOKSHOP.replace("## Catalogue", _ADDRESS.format(member="town") + "## Catalogue")
_TWO_ADDRESSES = _ONE_ADDRESS.replace("### Basket\n", _ADDRESS.format(member="street") + "### Basket\n")


class _EditedShop:
    """The bookshop once one tool edited the node at path, with each bounded context's own file and Order's code beside
    the domain model when with_context_files, the model as text gives it and the contexts' files as context_files gives
    them, how long the edit took, and both drawings drawn again from the model the
    graph then holds unless drawn is off, what the graph holds that a fresh read does not, and what it refused, if it refused."""

    def __init__(self, path: str, tool: str, *arguments: str, with_context_files: bool = False, text: str = BOOKSHOP, context_files: dict[str, str] | None = None, drawn: bool = True) -> None:
        self.shop = DomainOnGraph(code=ORDER_PY if with_context_files else "", text=text, context_files=context_files)
        self._before = self.shop.texts()
        started, self.refusal = time.perf_counter(), ""
        try:
            self.shop.edited(path, tool, *arguments)
        except Exception as refused:  # noqa: BLE001 - every refusal a tool gives, such as OwnLinesNotWritten
            # An example then fails on what is missing, and its refusal is there to read.
            self.refusal = f"{type(refused).__name__}: {refused}"
        self.took = time.perf_counter() - started
        self.unlike_a_fresh_read = self._unlike_a_fresh_read()
        if not drawn:
            return
        self.drawn = GraphDomainMap(self.shop.practice.reading).drawn([self.shop.root / DOCUMENT])
        # A card's label is escaped twice in the drawing's XML; read as its text.
        self.drawio = html.unescape(html.unescape(DrawIOBoundedContextMap().render(self.drawn)))
        self.whiteboard = WhiteboardBoundedContextMap().render(self.drawn)

    def file(self, name: str) -> str:
        return (self.shop.root / name).read_text(encoding="utf-8")

    def changed(self, name: str) -> list[str]:
        """The lines the edit took off the file called name and those it put in, each after its - or +, in order."""
        lines = difflib.ndiff(self._before[name].split("\n"), self.file(name).split("\n"))
        return [f"{line[0]} {line[2:]}" for line in lines if line[0] in "-+"]

    def _unlike_a_fresh_read(self) -> list:
        """What the graph holds that a fresh read of the files does not give, and what it gives that the graph does not
        hold: nodes, their lines, facts and ids, and edges, links among them."""
        held, read = [*self.shop.held, *self.shop.ids], [*self.shop.read_afresh, *self.shop.ids_read_afresh]
        return [each for each in held if each not in read] + [each for each in read if each not in held]

    def section(self, context_name: str) -> str:
        """The domain model's lines under the heading of the context called context_name, up to the next context's."""
        text = self.shop.text
        start = text.index(f"\n## {context_name}") + 1
        end = text.find("\n## ", start + 1)
        return text[start:end if end != -1 else len(text)]

    def held(self, path: str, kind: str) -> bool:
        node = self.shop.node(path)
        return node is not None and node.type == kind

    def drawn_in(self, context_name: str) -> list[str]:
        return [aggregate.name for each in self.drawn.contexts if each.name == context_name for aggregate in each.aggregates]


# What an edit of a file that cannot be written ends with: its failure, and every file, node and id as before it.
_AS_IT_WAS = (EditNotSaved, True, True, True)


def _left_by_unsaved(shop: DomainOnGraph, file: str, *edit: str) -> tuple[type, bool, bool, bool]:
    """What edit, made while file cannot be written, failed with, and whether the shop's files, its graph and the ids of
    its nodes are as they were."""
    texts, held, ids = shop.texts(), shop.held, shop.ids
    return type(shop.failure_writing(file, *edit)), shop.texts() == texts, shop.held == held, shop.ids == ids


with description("an aggregate added with its root and moved to another bounded context"):
    with context("with an aggregate added with its root to a bounded context"):
        with before.all:
            self.edited = _EditedShop("catalogue", "new_aggregate", *_AUTHOR)

        with after.all:
            self.edited.shop.removed()

        with it("should write its heading and its root's card under the context"):
            expect(self.edited.section("Catalogue")).to(contain("### Author\n\nAn author writes books.\n\n#### Author <<Aggregate Root>> <<Entity>>\n"))

        with it("should give its root the identity named in the call"):
            expect(self.edited.shop.text).to(contain("#### Author <<Aggregate Root>> <<Entity>>\n\n------\n+ authorId: AuthorId\n"))

        with it("should hold the aggregate and its root on the knowledge graph"):
            expect([self.edited.held("catalogue/author", "Aggregate"), self.edited.held("catalogue/author/author", "EntityRoot")]).to(equal([True, True]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw the aggregate in the draw.io drawing"):
            expect(self.edited.drawio).to(contain("Author"))

        with it("should draw the aggregate on the whiteboard"):
            expect(self.edited.whiteboard).to(contain('"text": "Author"'))

    with context("with an identity given for an aggregate added with no root"):
        with before.all:
            self.edited = _EditedShop("catalogue", "new_aggregate", "Author", "An author writes books.", "", "authorId: AuthorId")

        with after.all:
            self.edited.shop.removed()

        with it("should refuse it, naming the identity that has no root to name"):
            expect(self.edited.refusal).to(contain("AggregateRuleBroken", "authorId: AuthorId"))

    with context("with an aggregate added to a bounded context that has its own file"):
        with before.all:
            self.edited = _EditedShop("catalogue", "new_aggregate", *_AUTHOR, with_context_files=True)

        with after.all:
            self.edited.shop.removed()

        with it("should write its heading and its root's card in the domain model"):
            expect(self.edited.section("Catalogue")).to(contain("### Author\n\nAn author writes books.\n\n#### Author <<Aggregate Root>> <<Entity>>\n"))

        with it("should name it in the context's own file"):
            expect(self.edited.file(_CATALOGUE_FILE)).to(contain("- [Shelf](../../.context/domain-model.md#shelf)\n- [Author](../../.context/domain-model.md#author)\n"))

        with it("should hold the aggregate under the context on the knowledge graph"):
            expect(self.edited.held("catalogue/author", "Aggregate")).to(equal(True))

        with it("should leave the knowledge graph holding what a read of the domain model and both contexts' files gives"):
            expect(self.edited.unlike_a_fresh_read).to(equal([]))

        with it("should change no other line of either context's file"):
            expect([self.edited.changed(_ORDERING_FILE), self.edited.changed(_CATALOGUE_FILE)]).to(equal([[], [f"+ - [Author]({_LINK}#author)"]]))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with an aggregate moved to another bounded context"):
        with before.all:
            self.edited = _EditedShop("ordering/basket", "move_under", "catalogue")

        with after.all:
            self.edited.shop.removed()

        with it("should write its heading under the other context"):
            expect([self.edited.section("Catalogue").count("\n### Basket\n"), self.edited.section("Ordering").count("\n### Basket\n")]).to(equal([1, 0]))

        with it("should hold it under the other context on the knowledge graph"):
            expect([self.edited.held("catalogue/basket", "Aggregate"), self.edited.shop.node("ordering/basket")]).to(equal([True, None]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw it in the other context on the whiteboard"):
            expect([self.edited.drawn_in("Catalogue").count("Basket"), self.edited.whiteboard.count('"text": "Basket"')]).to(equal([1, 1]))

    with context("with an aggregate moved to a bounded context that has its own file"):
        with before.all:
            self.edited = _EditedShop("ordering/basket", "move_under", "catalogue", with_context_files=True)

        with after.all:
            self.edited.shop.removed()

        with it("should write its heading under the other context in the domain model"):
            expect([self.edited.section("Catalogue").count("\n### Basket\n"), self.edited.section("Ordering").count("\n### Basket\n")]).to(equal([1, 0]))

        with it("should take it off the file of the context it left"):
            expect(self.edited.file(_ORDERING_FILE)).not_to(contain("[Basket]"))

        with it("should name it in the file of the context it moved to"):
            expect(self.edited.file(_CATALOGUE_FILE)).to(contain("- [Basket](../../.context/domain-model.md#basket)\n"))

        with it("should change no other line of either context's file"):
            expect([self.edited.changed(_ORDERING_FILE), self.edited.changed(_CATALOGUE_FILE)]).to(
                equal([[f"- - [Basket]({_LINK}#basket)"], [f"+ - [Basket]({_LINK}#basket)"]])
            )

        with it("should hold it under the other context on the knowledge graph"):
            expect([self.edited.held("catalogue/basket", "Aggregate"), self.edited.shop.node("ordering/basket")]).to(equal([True, None]))

        with it("should leave the knowledge graph holding what a read of the domain model and both contexts' files gives"):
            expect(self.edited.unlike_a_fresh_read).to(equal([]))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with a context file that cannot be written"):
        with before.all:
            self.shop = DomainOnGraph(code=ORDER_PY)
            self.unsaved = {
                "added": _left_by_unsaved(self.shop, _CATALOGUE_FILE, "catalogue", "new_aggregate", *_AUTHOR),
                "moved": _left_by_unsaved(self.shop, _CATALOGUE_FILE, "ordering/basket", "move_under", "catalogue"),
                "renamed": _left_by_unsaved(self.shop, _ORDERING_FILE, "ordering/basket", "rename", "Cart"),
                "removed": _left_by_unsaved(self.shop, _ORDERING_FILE, "ordering/basket", "remove"),
                # OrderRepository is renamed after Order: the last write of two changes is the one refused.
                "root renamed with its repository": _left_by_unsaved(self.shop, DOCUMENT, "ordering/order/order", "rename", "Purchase"),
            }

        with after.all:
            self.shop.removed()

        with it("should leave every file and the knowledge graph as they were when an aggregate is added"):
            expect(self.unsaved["added"]).to(equal(_AS_IT_WAS))

        with it("should leave them as they were when an aggregate is moved"):
            expect(self.unsaved["moved"]).to(equal(_AS_IT_WAS))

        with it("should leave them as they were when an aggregate is renamed"):
            expect(self.unsaved["renamed"]).to(equal(_AS_IT_WAS))

        with it("should leave them as they were when an aggregate is removed"):
            expect(self.unsaved["removed"]).to(equal(_AS_IT_WAS))

        with it("should leave them as they were when a root is renamed with its repository"):
            expect(self.unsaved["root renamed with its repository"]).to(equal(_AS_IT_WAS))

    with context("with an aggregate renamed or removed in a bounded context that has its own file"):
        with before.all:
            self.renamed = _EditedShop("ordering/basket", "rename", "Cart", with_context_files=True)
            self.reached = _EditedShop("catalogue/book", "rename", "Novel", with_context_files=True)
            self.taken = _EditedShop("ordering/basket", "remove", with_context_files=True)

        with after.all:
            for edited in (self.renamed, self.reached, self.taken):
                edited.shop.removed()

        with it("should write the new name in the context's own file, its link opening the new heading"):
            expect(self.renamed.changed(_ORDERING_FILE)).to(equal([f"- - [Basket]({_LINK}#basket)", f"+ - [Cart]({_LINK}#cart)"]))

        with it("should have the domain model's links to the old heading open the new one"):
            expect([self.renamed.shop.text.count("consumed by [Cart](#cart)"), self.reached.shop.text.count("→ [Catalogue · Novel](#novel)")]).to(equal([1, 1]))

        with it("should take the removed one's line off the context's own file"):
            expect(self.taken.changed(_ORDERING_FILE)).to(equal([f"- - [Basket]({_LINK}#basket)"]))

        with it("should leave the knowledge graph holding what a read of the domain model and both contexts' files gives"):
            expect([self.renamed.unlike_a_fresh_read, self.reached.unlike_a_fresh_read, self.taken.unlike_a_fresh_read]).to(equal([[], [], []]))

    with context("with two aggregates of one name in contexts that have their own files"):
        with before.all:
            def edited(path: str, tool: str, *arguments: str, **files: object) -> _EditedShop:
                return _EditedShop(path, tool, *arguments, with_context_files=True, drawn=False, **({"text": _TWO_BASKETS, "context_files": _TWO_BASKETS_LINKED} | files))

            self.added = edited("catalogue", "new_aggregate", *_AUTHOR)
            self.refused = edited("ordering/basket", "move_under", "catalogue")
            self.first_renamed = edited("ordering/basket", "rename", "Cart")
            self.second_renamed = edited("catalogue/basket", "rename", "Cart")
            self.first_removed = edited("ordering/basket", "remove")
            self.second_removed = edited("catalogue/basket", "remove")
            self.renamed_alike = edited("catalogue/shelf", "rename", "Basket", text=BOOKSHOP, context_files=CONTEXT_FILES)
            self.added_alike = edited("ordering", "new_aggregate", "Shelf", "Where orders wait.", "Shelf", "shelfId: ShelfId", text=BOOKSHOP, context_files=CONTEXT_FILES)
            self.every = [value for value in vars(self).values() if isinstance(value, _EditedShop)]

        with after.all:
            for each in self.every:
                each.shop.removed()

        with it("should keep each context's link on its own aggregate when another is added"):
            expect([self.added.changed(_ORDERING_FILE), self.added.changed(_CATALOGUE_FILE)]).to(equal([[], [f"+ - [Author]({_LINK}#author)"]]))

        with it("should refuse a move onto a context that holds one of that name, and write nothing"):
            expect(self.refused.refusal).to(contain("NodeNotMovable", "catalogue/basket"))
            expect([self.refused.changed(file) for file in (DOCUMENT, _ORDERING_FILE, _CATALOGUE_FILE)]).to(equal([[], [], []]))

        with it("should open the other's heading without its number once the first is renamed or removed"):
            renumbered = [f"- - [Basket]({_LINK}#basket-1)", f"+ - [Basket]({_LINK}#basket)"]
            expect([self.first_renamed.changed(_CATALOGUE_FILE), self.first_removed.changed(_CATALOGUE_FILE)]).to(equal([renumbered, renumbered]))

        with it("should change only the second's line once the second is renamed or removed"):
            expect([self.second_renamed.changed(_ORDERING_FILE), self.second_removed.changed(_ORDERING_FILE)]).to(equal([[], []]))
            expect(self.second_renamed.changed(_CATALOGUE_FILE)).to(equal([f"- - [Basket]({_LINK}#basket-1)", f"+ - [Cart]({_LINK}#cart)"]))
            expect(self.second_removed.changed(_CATALOGUE_FILE)).to(equal([f"- - [Basket]({_LINK}#basket-1)"]))

        with it("should number the anchor of the second once a rename or an add gives two one name"):
            expect(self.renamed_alike.changed(_CATALOGUE_FILE)).to(equal([f"- - [Shelf]({_LINK}#shelf)", f"+ - [Basket]({_LINK}#basket-1)"]))
            expect(self.added_alike.changed(_ORDERING_FILE)).to(equal([f"+ - [Shelf]({_LINK}#shelf)"]))
            expect(self.added_alike.changed(_CATALOGUE_FILE)).to(equal([f"- - [Shelf]({_LINK}#shelf)", f"+ - [Shelf]({_LINK}#shelf-1)"]))

        with it("should leave the knowledge graph holding what a read of every file gives, each aggregate a node of its own"):
            expect([each.unlike_a_fresh_read for each in self.every]).to(equal([[] for _each in self.every]))
            expect([self.added.held(path, "Aggregate") for path in ("ordering/basket", "catalogue/basket")]).to(equal([True, True]))

    with context("with two value objects of one name under two aggregates"):
        with before.all:
            self.read = DomainOnGraph(text=_TWO_ADDRESSES)
            self.every = [
                _EditedShop("ordering/basket/address", "new_member", "postcode: Text", text=_TWO_ADDRESSES, drawn=False),
                _EditedShop("ordering/order/address", "rename", "Place", text=_TWO_ADDRESSES, drawn=False),
                _EditedShop("ordering/order/address", "remove", text=_TWO_ADDRESSES, drawn=False),
                _EditedShop("ordering/order/payment", "rename", "Address", text=_ONE_ADDRESS, drawn=False),
                _EditedShop("ordering/order", "new_value_object", "Address", "Where it goes.", text=_ONE_ADDRESS, drawn=False),
            ]

        with after.all:
            for shop in (self.read, *(each.shop for each in self.every)):
                shop.removed()

        with it("should hold each under its own aggregate, with its own members"):
            expect([self.read.node(path) is not None for path in ("ordering/order/address/street", "ordering/basket/address/town")]).to(equal([True, True]))
            expect([self.read.node(path) for path in ("ordering/order/address/town", "ordering/basket/address/street")]).to(equal([None, None]))

        with it("should name the aggregate in the id of the shared name alone"):
            ids = dict(self.read.ids)
            expect([ids[path].rsplit(":", 1)[1] for path in ("ordering/order/address", "ordering/basket/address", "ordering/order/payment")]).to(
                equal(["Order/Address", "Basket/Address", "Payment"])
            )

        with it("should leave the knowledge graph holding what a read of the document gives once an edit shares the name or leaves it to one"):
            expect([each.refusal for each in self.every]).to(equal([""] * len(self.every)))
            expect([each.unlike_a_fresh_read for each in self.every]).to(equal([[] for _each in self.every]))
