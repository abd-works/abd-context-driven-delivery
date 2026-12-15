"""WhiteboardBoundedContextMap — the bounded-context map and the aggregate view drawn by Clean Engineering's whiteboard,
as the drawio channel draws them: contexts as sections holding their aggregates, building blocks as class cards."""

from pathlib import Path

from expects import be_above, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.whiteboard.whiteboard import Arrow, Section, Shape, Whiteboard
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_EXAMPLES = Path(__file__).resolve().parent.parent / "_examples" / "expected"
_MAP = (_EXAMPLES / "bounded-context-map.md").read_text(encoding="utf-8")
_MODEL = (_EXAMPLES / "domain-model.md").read_text(encoding="utf-8")


def _map_summary(drawn):
    return [
        (context_.module_path, [(aggregate.name, aggregate.drawn_members,
                                 [(drawn.aggregate_reached_by(item).module_path, item.pattern) for item in aggregate.integrations])
                                for aggregate in context_.aggregates])
        for context_ in drawn.every_context
    ]


with description("WhiteboardBoundedContextMap"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("that draws a bounded context map"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.source = MarkdownBoundedContextMap().parse(_MAP)
            self.text = WhiteboardBoundedContextMap().render(self.source)
            self.board = Whiteboard.from_text(self.text)
            self.contexts = {element.text: element for element in self.board.elements if isinstance(element, Section) and element.role == "context"}
            self.aggregates = {element.text.split("**")[1]: element for element in self.board.elements
                               if isinstance(element, Shape) and element.role == "aggregate"}

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should draw each context as a section"):
            expect(sorted(self.contexts)).to(equal(["Catalog | bespoke", "Sales | custom"]))

        with it("should draw each aggregate inside its context's section"):
            expect(self.contexts["Sales | custom"].holds(self.aggregates["Sales | custom/ShoppingCart"])).to(be_true)

        with it("should list the aggregate's members as its bullets"):
            lines = self.aggregates["Sales | custom/ShoppingCart"].text.splitlines()
            expect("- CartItem" in lines and "- Discount" in lines).to(be_true)

        with it("should draw each integration as a dependency arrow named by its pattern"):
            ends = [(arrow.from_id, arrow.to_id, arrow.label) for arrow in self.board.elements if isinstance(arrow, Arrow)]
            expect(ends).to(equal([(self.aggregates["Sales | custom/ShoppingCart"].id,
                                    self.aggregates["Catalog | bespoke/Product"].id, "Customer/Supplier")]))

        with it("should read back every context, aggregate, member and integration"):
            expect(_map_summary(WhiteboardBoundedContextMap().parse(self.text))).to(equal(_map_summary(self.source)))

    with context("that draws an aggregate reaching two members of one other aggregate"):
        with before.all:
            twice = _MAP.replace("    integration: synchronous call to Catalog.Product.unit_price at add_item\n",
                                 "    integration: synchronous call to Catalog.Product.unit_price at add_item\n"
                                 "  - Product (by Sku)\n    pattern: Conformist\n    direction: downstream\n")
            self.board = Whiteboard.from_text(WhiteboardBoundedContextMap().render(MarkdownBoundedContextMap().parse(twice)))

        with it("should draw one arrow to that aggregate, named by the first integration's pattern"):
            labels = [arrow.label for arrow in self.board.elements if isinstance(arrow, Arrow)]
            expect(labels).to(equal(["Customer/Supplier"]))

    with context("that draws a domain model"):
        with before.all:
            self.source = MarkdownBoundedContextMap().parse(_MODEL)
            self.text = WhiteboardBoundedContextMap().render(self.source)
            self.board = Whiteboard.from_text(self.text)

        with it("should draw each building block as a class card with its stereotypes"):
            cards = [element.text for element in self.board.elements if isinstance(element, Shape) and element.role == "class"]
            expect(any("*«Aggregate Root» «Entity»*" in card and "**CustomerProfile**" in card for card in cards)).to(be_true)

        with it("should draw no «from:» copy of a class another aggregate owns"):
            copies = [element.text for element in self.board.elements if isinstance(element, Shape) and "«from:" in element.text]
            expect(copies).to(equal([]))

        with it("should draw a call into another aggregate's repository as one arrow to the root's card the repository is drawn in"):
            ids = {element.text.split("**")[1]: element.id for element in self.board.elements if isinstance(element, Shape) and element.role == "class"}
            calls = [(arrow.from_id, arrow.to_id) for arrow in self.board.elements if isinstance(arrow, Arrow) and arrow.label == "«sendSupportRequest»"]
            expect(calls).to(equal([(ids["CustomerProfile"], ids["KycInquiry"])]))

        with it("should draw each integration from the root as one arrow to the root it reaches, named by its pattern"):
            ids = {element.text.split("**")[1]: element.id for element in self.board.elements if isinstance(element, Shape) and element.role == "class"}
            reached = [(arrow.from_id, arrow.to_id) for arrow in self.board.elements if isinstance(arrow, Arrow) and arrow.label == "«Customer/Supplier»"]
            expect(reached).to(equal([(ids["Subscription"], ids["CustomerProfile"])]))

        with it("should read back each aggregate's classes"):
            def classes(drawn):
                return sorted((aggregate.name, sorted(oclass.name for oclass in aggregate.classes)) for aggregate in drawn.every_aggregate)
            expect(classes(WhiteboardBoundedContextMap().parse(self.text))).to(equal(classes(self.source)))

    with context("that draws a domain model whose repository is written inside its root's card"):
        with before.all:
            folded = _MODEL.replace("#### KycInquiryRepository <<Repository>>", "**KycInquiryRepository** «Repository»")
            self.text = WhiteboardBoundedContextMap().render(MarkdownBoundedContextMap().parse(folded))
            cards = [element.text for element in Whiteboard.from_text(self.text).elements if isinstance(element, Shape) and element.role == "class"]
            self.root = next(card for card in cards if "**KycInquiry**" in card and "«from:" not in card)
            self.cards = cards

        with it("should draw the repository inside its root's card, not as a card of its own"):
            expect([card for card in self.cards if "**KycInquiryRepository**" in card]).to(equal([self.root]))

        with it("should head the repository's part of the card with its «Repository» stereotype, below the root's operations"):
            expect(self.root.index("*«Repository»*\n**KycInquiryRepository**")).to(be_above(self.root.index("+ verify()")))

        with it("should read the repository back as the aggregate's repository, with its operations"):
            kyc = next(item for item in WhiteboardBoundedContextMap().parse(self.text).every_aggregate if item.name == "KYC")
            expect((kyc.repository.name, [item.name for item in kyc.repository.operations])).to(
                equal(("KycInquiryRepository", ["create", "load", "update"])))

    with context("that draws a domain model of two contexts, one holding two aggregates"):
        with before.all:
            self.board = Whiteboard.from_text(WhiteboardBoundedContextMap().render(MarkdownBoundedContextMap().parse(_TWO_CONTEXTS)))
            self.sections = [element for element in self.board.whole_elements if isinstance(element, Section)]
            self.by_text = {element.text: element for element in self.sections}
            self.cards = [element for element in self.board.whole_elements if isinstance(element, Shape) and element.role in ("class", "imported")]

        with it("should label each aggregate's container with the aggregate's name and each context's with the context's name"):
            expect(sorted(self.by_text)).to(equal(["Cart", "Inventory", "Plans", "Revenue", "Subscription"]))

        with it("should draw each aggregate's container inside its context's container, with room for its title"):
            for context_name, aggregate_names in (("Revenue", ("Cart", "Subscription")), ("Inventory", ("Plans",))):
                for aggregate_name in aggregate_names:
                    expect(_encloses(self.by_text[context_name], self.by_text[aggregate_name], _TITLE_ROOM)).to(be_true)

        with it("should draw no class card across the edge of its aggregate's container"):
            aggregates = [self.by_text[name] for name in ("Cart", "Subscription", "Plans")]
            for card in self.cards:
                holder = next(section for section in aggregates if section.holds(card))
                expect(_encloses(holder, card, 0)).to(be_true)

        with it("should put the context containers first in the order, then the aggregate containers"):
            sections = [element_id for element_id in self.board.order if element_id in {section.id for section in self.sections}]
            texts = [self.board.element(element_id).text for element_id in sections]
            expect(texts[:2]).to(equal(["Revenue", "Inventory"]))
            expect(sorted(texts[2:])).to(equal(["Cart", "Plans", "Subscription"]))

        with it("should lay the contexts out left to right"):
            expect(self.by_text["Revenue"].box.x + self.by_text["Revenue"].box.w < self.by_text["Inventory"].box.x).to(be_true)

    with context("that draws a domain model two of whose aggregates hold blocks of the same names"):
        with before.all:
            # Basket in each context, the root of each holding an Address of its own.
            basket = "### Basket\n\n#### Basket <<Aggregate Root>> <<Entity>>\n\n------\n+ << composition >> address: Address\n\n#### Address <<Value Object>>\n\n------\n+ {member}: Text\n\n"
            self.source = MarkdownBoundedContextMap().parse(
                "# Shop\n\n## Ordering | custom\n\n" + basket.format(member="street") + "## Catalogue | custom\n\n" + basket.format(member="shelf")
            )
            self.text = WhiteboardBoundedContextMap().render(self.source)
            self.elements = Whiteboard.from_text(self.text).elements
            self.cards = {element.id: element for element in self.elements if isinstance(element, Shape) and element.role == "class"}

        with it("should draw each block on a card of its own, with its own members"):
            said = sorted(next(line for line in element.text.splitlines() if line.startswith("+ ")) for element in self.cards.values() if "**Address**" in element.text)
            expect((len(self.cards), said)).to(equal((4, ["+ shelf: Text", "+ street: Text"])))

        with it("should draw each root's arrow to the block of its own aggregate"):
            pages = [element for element in self.elements if isinstance(element, Section) and element.text == "Basket"]
            arrows = [element for element in self.elements if isinstance(element, Arrow)]
            within = [[page.holds(self.cards[arrow.from_id]) and page.holds(self.cards[arrow.to_id]) for page in pages] for arrow in arrows]
            expect(sorted(within)).to(equal([[False, True], [True, False]]))

        with it("should read back both, each in its own aggregate"):
            read = WhiteboardBoundedContextMap().parse(self.text)
            expect([[(card.name, [member.name for member in card.properties]) for card in aggregate.classes] for aggregate in read.every_aggregate]).to(
                equal([[("Basket", ["address"]), ("Address", ["street"])], [("Basket", ["address"]), ("Address", ["shelf"])]])
            )

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


_INSET = 24
_TITLE_ROOM = 28


def _encloses(outer, inner, title_room):
    """Whether inner sits inside outer, _INSET in from each edge, with title_room above it for its title."""
    return (outer.box.x + _INSET <= inner.box.x and inner.box.x + inner.box.w <= outer.box.x + outer.box.w - _INSET
            and outer.box.y + _INSET + title_room <= inner.box.y and inner.box.y + inner.box.h <= outer.box.y + outer.box.h - _INSET)


_TWO_CONTEXTS = """# Domain Model

## Revenue | custom

### Cart

#### Cart <<Aggregate Root>> <<Entity>>

------
+ id: string
+ << composition >> items: CartItem
----
+ addItem(sku: string): void

#### CartItem <<Value Object>>

------
+ sku: string
+ quantity: number
----

### Subscription

#### Subscription <<Aggregate Root>> <<Entity>>

------
+ id: string
+ << association >> cart: Cart
----
+ renew(): void

## Inventory | custom

### Plans

#### Plan <<Aggregate Root>> <<Entity>>

------
+ planId: string
+ price: number
----
"""


def _saved_as(name: str, text: str) -> Whiteboard:
    """text saved by a render as the whiteboard file called name, read back."""
    from cdd_guidance.actions.render.rendered_file import RenderedFile
    from harness.guidance.practice_formats import Rendered
    from harness.markdown.format import Format

    file = Path(SPEC_FOLDERS.made(prefix="board-title-")) / name
    RenderedFile(file, Format("claude_artifact")).save(Rendered(Format("claude_artifact"), text))
    return Whiteboard.from_text(file.read_text(encoding="utf-8"))


with description("a DDD board saved as its file"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with it("should title the bounded context map with its file's name, bounded-context-map"):
        text = WhiteboardBoundedContextMap().render(MarkdownBoundedContextMap().parse(_MAP))
        expect(_saved_as("bounded-context-map.whiteboard", text).title).to(equal("bounded-context-map"))

    with it("should title the domain model with its file's name, domain-model"):
        text = WhiteboardBoundedContextMap().render(MarkdownBoundedContextMap().parse(_MODEL))
        expect(_saved_as("domain-model.whiteboard", text).title).to(equal("domain-model"))

    with it("should still read the map's own name back from the title drawn over it"):
        source = MarkdownBoundedContextMap().parse(_MAP)
        saved = _saved_as("bounded-context-map.whiteboard", WhiteboardBoundedContextMap().render(source))
        expect(WhiteboardBoundedContextMap().parse(saved.save()).title).to(equal(source.title))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


with description("an aggregate view drawn from the knowledge graph on a Claude whiteboard in a folder of a git checkout that holds its domain model"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        import subprocess

        from cdd_guidance.practices.ddd.ddd import Ddd
        from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap
        from harness.graph.rule_fixture import RuleFixture
        from harness.guidance.practice_formats import Written

        fixture = RuleFixture(Ddd, {".context/domain-model.md": _MODEL})
        root = fixture.root
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "remote", "add", "origin", "https://github.com/org/shop.git"], check=True)
        drawn = GraphDomainMap(fixture.practice.reading).drawn([root / ".context/domain-model.md"])
        board = Whiteboard.from_text(WhiteboardBoundedContextMap().render(drawn, Written(folder=root / ".context")))
        self.cards = {element.text.split("**")[1]: element.text for element in board.elements if isinstance(element, Shape) and element.role == "class"}

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with it("should end each class card with a link to its class's heading in the domain model, where the checkout's origin shows it"):
        expect(self.cards["CustomerProfile"].splitlines()[-1]).to(equal(
            "[domain-model.md](https://github.com/org/shop/blob/main/.context/domain-model.md#customerprofile-aggregate-root-entity)"))


with description("an aggregate view drawn again over the board as it is"):
    with context("with a class moved into an aggregate that has a small frame"):
        with before.all:
            from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP
            from harness.guidance.practice_formats import Written

            start, end = BOOKSHOP.index("#### OrderLine"), BOOKSHOP.index("#### Payment")
            basket = BOOKSHOP.index("#### Basket ")
            moved = BOOKSHOP[:start] + BOOKSHOP[end:basket] + BOOKSHOP[start:end] + BOOKSHOP[basket:]
            drawn = WhiteboardBoundedContextMap().render(MarkdownBoundedContextMap().parse(BOOKSHOP))
            board = Whiteboard.from_text(WhiteboardBoundedContextMap().render(MarkdownBoundedContextMap().parse(moved), Written(drawn)))
            self.frame = next(element for element in board.elements if isinstance(element, Section) and element.text == "Basket")
            self.card = next(element for element in board.elements if isinstance(element, Shape) and "**OrderLine**" in element.text)

        with it("should stand its card inside that frame, made taller for it"):
            expect((self.frame.holds(self.card), self.card.box.y + self.card.box.h < self.frame.box.y + self.frame.box.h)).to(equal((True, True)))
