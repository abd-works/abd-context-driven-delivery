"""Mamba spec for the class cards a step's domain terms open in a story explorer class box, read from the knowledge
graph: each class a step names through a linked term, keyed by the class's node, titled by its name and stereotypes,
its language from the class's description and its members from the members it holds, one section for each concept
they serve, shown as plain text, so a class model written from the Clean Engineering template (a bold class name,
italic terms, bold responsibility names) reads as words, not as markdown marks; and the other classes it depends on,
which open their own boxes."""

from expects import contain, equal, expect
from mamba import before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph reads
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.ux.model.claude_design.class_cards import ClassCards
from harness.graph.rule_fixture import RuleFixture

_CART = "ddd:EntityRoot:.context/domain-model.md:Cart"
_CART_LINE = "ddd:Entity:.context/domain-model.md:CartLine"
_CART_ID = "ddd:Property:.context/domain-model.md:cartId:Cart"
_LINES = "ddd:Property:.context/domain-model.md:lines:Cart"
_ADD = "ddd:Operation:.context/domain-model.md:add:Cart"
_PRICE = "ddd:Property:.context/domain-model.md:price:CartLine"


_DOMAIN_MODEL = """# Domain Model - Shop

## Shop | custom

### Cart

#### **Cart** <<Aggregate Root>> <<Entity>>

The *Cart* is the books a customer means to buy.

- **Lines.** The Cart adds a *CartLine* for each book.

------
// Cart
+ cartId: CartId
\t// identity
// Lines
+ << composition >> lines: CartLine[]
+ add(book: Book): CartLine
\t// stores

#### CartLine <<Entity>>

A book in the cart.

------
+ price: Money
"""

_STORY_MAP = """# (E) Shop

## (S) Customer --> [Fill Cart](../story_tests/fill_cart_story.test.md)
"""

_SCENARIOS = """## Story: Fill Cart

#### Scenario: Add a book

*When* the Customer adds a book to the ++[Cart](../.context/domain-model.md#cart-aggregate-root-entity)++
"""


with description("the class cards of the classes a story's steps name, written from the Clean Engineering template") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {".context/domain-model.md": _DOMAIN_MODEL, ".context/story-map.md": _STORY_MAP,
                                             "story_tests/fill_cart_story.test.md": _SCENARIOS}, beside=(Ddd,))
        graph = self.fixture.practice.reading.graph
        self.cards_read = ClassCards(graph).read(StoryTree.of_graph(graph).every_step())
        self.cards = self.cards_read.shown()

    with it("should hold a card for the class a step names and for each class that class depends on, by its node"):
        expect(sorted(self.cards)).to(equal([_CART_LINE, _CART]))

    with it("should open from a step's linked term the card of the class its link names"):
        step = StoryTree.of_graph(self.fixture.practice.reading.graph).every_step()[0]
        expect(self.cards_read.links_of(step)).to(equal([["Cart", _CART]]))

    with it("should title the card with the class's name and its stereotypes, without the bold marks"):
        expect(self.cards[_CART]["title"]).to(equal("Cart «Aggregate Root» «Entity»"))

    with it("should show a description with no Summary or Language heading as its language, without its italic marks, keeping its bullets and each bullet's bold topic"):
        expect(self.cards[_CART]["language"]).to(equal("The Cart is the books a customer means to buy.\n- **Lines.** The Cart adds a CartLine for each book."))

    with it("should hold no summary for a description with no Summary or Language heading"):
        expect(self.cards[_CART]["summary"]).to(equal(""))

    with it("should hold each concept with its members, each member with the lines set in under it, tabs as spaces"):
        expect(self.cards[_CART]["sections"]).to(equal([
            {"n": "Cart", "m": [{"id": _CART_ID, "x": "+ cartId: CartId", "d": "    // identity"}]},
            {"n": "Lines", "m": [{"id": _LINES, "x": "+ << composition >> lines: CartLine[]", "d": "", "l": [["CartLine", _CART_LINE]]},
                                 {"id": _ADD, "x": "+ add(book: Book): CartLine", "d": "    // stores", "l": [["CartLine", _CART_LINE]]}]},
        ]))

    with it("should hold the members of a class with no concept in one section with no name"):
        expect(self.cards[_CART_LINE]["sections"]).to(equal([{"n": "", "m": [{"id": _PRICE, "x": "+ price: Money", "d": ""}]}]))

    with it("should link a member to the class its own type edge names, by that class's name"):
        expect(self.cards[_CART]["sections"][1]["m"][0]["l"]).to(equal([["CartLine", _CART_LINE]]))

    with it("should link no class a member's line only says, with no edge of the member's own naming it: add takes a Book, which the model declares no class for, and returns a CartLine, which its return type edge names"):
        expect(self.cards[_CART]["sections"][1]["m"][1]["l"]).to(equal([["CartLine", _CART_LINE]]))

    with it("should link nothing in the class's language, which no edge of its own links"):
        expect("links" in self.cards[_CART]).to(equal(False))


with description("the class cards of a model file written over since the graph read it") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {".context/domain-model.md": _DOMAIN_MODEL, ".context/story-map.md": _STORY_MAP,
                                             "story_tests/fill_cart_story.test.md": _SCENARIOS}, beside=(Ddd,))
        graph = self.fixture.practice.reading.graph
        written = self.fixture.root / ".context" / "domain-model.md"
        written.write_text(_DOMAIN_MODEL.replace("+ cartId: CartId", "+ basketId: BasketId"), encoding="utf-8")
        self.cards = ClassCards(graph).read(StoryTree.of_graph(graph).every_step()).shown()
        self.member = graph.node("ddd:Property:.context/domain-model.md:cartId:Cart")

    with it("should show each member as the graph read it, reading no file"):
        expect(self.cards[_CART]["sections"][0]).to(equal({"n": "Cart", "m": [{"id": _CART_ID, "x": "+ cartId: CartId", "d": "    // identity"}]}))

    with it("should keep on the member's node the line its class card writes for it and the lines set in under it"):
        expect((self.member.get_fact("card_line"), self.member.get_fact("card_notes"))).to(equal(("+ cartId: CartId", ["\t// identity"])))


_CHAIN_MODEL = """# Domain Model - Shop

## Shop | custom

### Cart

#### Cart <<Aggregate Root>> <<Entity>>

------
+ << association >> line: CartLine

#### CartLine <<Entity>>

------
+ << association >> book: Book

#### Book <<Entity>>

------
+ << association >> author: Author

#### Author <<Entity>>

------
+ name: Name
"""

_BOOK = "ddd:Entity:.context/domain-model.md:Book"
_AUTHOR = "ddd:Entity:.context/domain-model.md:Author"


with description("the class cards of a chain of classes, each associating the next, whose first a step names") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {".context/domain-model.md": _CHAIN_MODEL, ".context/story-map.md": _STORY_MAP,
                                             "story_tests/fill_cart_story.test.md": _SCENARIOS}, beside=(Ddd,))
        graph = self.fixture.practice.reading.graph
        self.cards = ClassCards(graph).read(StoryTree.of_graph(graph).every_step()).shown()

    with it("should hold a card for every class along the chain, however many associations from the step"):
        expect(sorted(self.cards)).to(equal(sorted([_CART, _CART_LINE, _BOOK, _AUTHOR])))

    with it("should link each class's card to the next class along the chain, so a box opens the next box"):
        expect([[card for section in self.cards[key]["sections"] for member in section["m"] for _, card in member.get("l", [])]
                 for key in (_CART, _CART_LINE, _BOOK, _AUTHOR)]).to(equal([[_CART_LINE], [_BOOK], [_AUTHOR], []]))


_LINKED_TO_LINE = """## Story: Fill Cart

#### Scenario: Add a book

*When* the Customer adds a book to the ++[Cart](../.context/domain-model.md#cart-aggregate-root-entity)++
*And* the ++[Cart](../.context/domain-model.md#cart-aggregate-root-entity)++ shows the book
*Then* the ++[cart](../.context/domain-model.md#cartline-entity)++ holds the book's price
*And* the cart is not empty
"""


with description("the class cards of a word two steps link to Cart and a third step links to Line") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {".context/domain-model.md": _DOMAIN_MODEL, ".context/story-map.md": _STORY_MAP,
                                             "story_tests/fill_cart_story.test.md": _LINKED_TO_LINE}, beside=(Ddd,))
        graph = self.fixture.practice.reading.graph
        self.steps = list(StoryTree.of_graph(graph).every_step())
        self.cards = ClassCards(graph).read(self.steps)

    with it("should open from the step that links cart to Line the card of Line, though more steps link the word to Cart"):
        expect(self.cards.links_of(self.steps[2])).to(equal([["cart", _CART_LINE]]))

    with it("should open no card from a step that says the word without a link"):
        expect(self.cards.links_of(self.steps[3])).to(equal([]))


_SUMMARISED_MODEL = """# Domain Model - Shop

## Shop | custom

### Cart

#### Cart <<Aggregate Root>> <<Entity>>

The *Cart* is the books a customer means to buy. It starts as a draft.

It is placed once the customer pays.

**Summary**
- Holds the books
- Prices the order

Works with *CartLine*.

**Language**
- **Lines.** The Cart adds a *CartLine* for each book.
- **Draft.** A Cart is a draft until it is placed.

------
+ cartId: CartId
"""


with description("the class card of a class whose description is written with a Summary and a Language heading") as self:
    with before.all:
        fixture = RuleFixture(Stories, {".context/domain-model.md": _SUMMARISED_MODEL, ".context/story-map.md": _STORY_MAP,
                                        "story_tests/fill_cart_story.test.md": _SCENARIOS}, beside=(Ddd,))
        graph = fixture.practice.reading.graph
        self.card = ClassCards(graph).read(StoryTree.of_graph(graph).every_step()).shown()[_CART]

    with it("should hold as its summary every line above the Language heading, a paragraph or bullet to a line, without the Summary heading"):
        expect(self.card["summary"]).to(equal(
            "The Cart is the books a customer means to buy. It starts as a draft.\nIt is placed once the customer pays.\n"
            "- Holds the books\n- Prices the order\nWorks with CartLine."))

    with it("should hold as its language the bullets below the Language heading, each with its bold topic"):
        expect(self.card["language"]).to(equal(
            "- **Lines.** The Cart adds a CartLine for each book.\n- **Draft.** A Cart is a draft until it is placed."))
