"""The links other files write to story files lead to them still once an epic, a sub-epic or a story is renamed or moved:
renaming one epic of this repository left 24 links dead in 11 files, and no answer said so (card 9d08cfbe8d98). Every
markdown file of the project counts, such as another sub-epic's scenarios file or a document no practice reads."""

import os
import re
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import EPIC, FILES, MAP, ONE_BOOK, SCENARIOS, STORY, Shop
from harness.graph.file_lines import long_path
from harness.graph.refused_writes_spec_support import files_held_open
from harness.markdown.markdown import MarkdownText
from harness.markdown.relative_links import RELATIVE_LINK
from space.session.spec_support.spec_folders import SPEC_FOLDERS

FILL_CART, CHECK_OUT = f"{EPIC}/fill-cart", f"{EPIC}/check-out"
PAYING = f"story_tests/{CHECK_OUT}/pay-for-cart/pay_for_cart_story.test.md"
DOCUMENT = ".context/cart-realization.md"
_FILL_CART = f"../story_tests/{FILL_CART}/fill_cart_story.test.md"
LINKED = {
    **FILES,
    MAP: FILES[MAP].replace("Add Book To Cart", f"[Add Book To Cart]({_FILL_CART}#story-add-book-to-cart)").replace("Change Quantity", f"[Change Quantity]({_FILL_CART}#story-change-quantity)"),
    SCENARIOS: FILES[SCENARIOS].replace("| title | price | gift |", "| [title](../../../.context/domain-model.md#book) | price | gift |"),
    PAYING: f"""# Sub-epic: Check Out

An epic beside [Fill Cart](../../../../.context/story-map.md#e-fill-cart).

## Story: Pay For Cart

Follows [Add Book To Cart](../../fill-cart/fill_cart_story.test.md#story-add-book-to-cart).

### Behaviors

#### Scenario: Pay

*Given* a [Cart with a book](../../fill-cart/fill_cart_story.test.md#scenario-add-one-book)
*When* the Customer pays
""",
    DOCUMENT: f"The [file]({_FILL_CART}), its [scenario]({_FILL_CART}#scenario-add-one-book), [quantity]({_FILL_CART}#story-change-quantity) and [site](https://shop.example/fill-cart/).\n",
}


def _at(read_path: str, file: str = MAP) -> dict[str, str]:
    return {"file": file, "read_path": read_path}


def _dead(shop: Shop) -> list[str]:
    """Each relative link a markdown file of shop writes that leads to no file, or to no heading of one."""
    dead = []
    for file in (path for folder in ("story_tests", ".context") for path in (shop.root / folder).rglob("*.md")):
        for link in RELATIVE_LINK.finditer(long_path(file).read_text(encoding="utf-8")):
            reached = long_path(Path(os.path.normpath(file.parent / link["target"])))
            if not reached.is_file() or link["anchor"] and link["anchor"][1:] not in {section.anchor for section in MarkdownText(reached.read_text(encoding="utf-8")).sections()}:
                dead.append(f"{file.name}: {link.group(0)}")
    return dead


class Edited:
    """The linked Bookshop after tool edited the node at read_path: the links dead then, the files that differ from what
    the edit should leave of them, and what the graph says beside a fresh read of the files."""

    def __init__(self, tool: str, node: dict[str, str], **arguments) -> None:
        self.shop = Shop(LINKED)
        self.shop.call("story-map.show", file=PAYING)
        self.answer = self.shop.answer(tool, **node, **arguments)
        self.dead = _dead(self.shop)
        self.said, self.read_again = self.shop.said_by_the_graph(), Shop.read_again_from(self.shop).said_by_the_graph()


with description("the links of other files to story files") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("once the sub-epic that holds them is renamed"):
        with before.all:
            self.edited = Edited("epic.rename", _at(FILL_CART), name="Choose Books")
            self.paying, self.document = (self.edited.shop.text(file) for file in (PAYING, DOCUMENT))

        with it("should lead to the files in the folder of its new name, each anchor kept"):
            expect(self.paying).to(contain("(../../choose-books/fill_cart_story.test.md#story-add-book-to-cart)", "(../../choose-books/fill_cart_story.test.md#scenario-add-one-book)"))
            expect(self.document).to(equal(LINKED[DOCUMENT].replace(f"{EPIC}/fill-cart/", f"{EPIC}/choose-books/")))

        with it("should lead to its heading on the story map by its new name"):
            expect(self.paying).to(contain("[Fill Cart](../../../../.context/story-map.md#e-choose-books)"))

        with it("should leave none dead"):
            expect(self.edited.dead).to(be_empty)

        with it("should be on the graph as a fresh read of the files gives them"):
            expect(self.edited.said).to(equal(self.edited.read_again))

    with context("once that sub-epic is moved under another"):
        with before.all:
            self.edited = Edited("epic.move_under", _at(FILL_CART), parent=_at(CHECK_OUT))

        with it("should lead to the files where it stands now"):
            expect(self.edited.shop.text(PAYING)).to(contain("(../fill-cart/fill_cart_story.test.md#story-add-book-to-cart)"))

        with it("should have the heading of an examples table lead to its model from there"):
            expect(self.edited.shop.text(f"story_tests/{CHECK_OUT}/fill-cart/fill_cart_story.test.md")).to(contain("| [title](../../../../.context/domain-model.md#book) | price | gift |"))

        with it("should leave none dead, on the graph as a fresh read of the files gives them"):
            expect(self.edited.dead).to(be_empty)
            expect(self.edited.said).to(equal(self.edited.read_again))

    with context("once a story of a scenarios file is renamed"):
        with before.all:
            self.edited = Edited("story.rename", _at(STORY), name="Put Book In Cart")

        with it("should lead to its heading by its new name, every other link as it was"):
            expect(self.edited.shop.text(PAYING)).to(equal(LINKED[PAYING].replace("#story-add-book-to-cart", "#story-put-book-in-cart")))
            expect(self.edited.shop.text(DOCUMENT)).to(equal(LINKED[DOCUMENT]))
            expect(self.edited.dead).to(be_empty)
            expect(self.edited.said).to(equal(self.edited.read_again))

    with context("once a story's section leaves a scenarios file it shared, moved under another sub-epic"):
        with before.all:
            self.edited = Edited("story.move_under", _at(STORY), parent=_at(CHECK_OUT))
            self.document = self.edited.shop.text(DOCUMENT)

        with it("should lead to the story and its scenarios in its own file, also the story map's"):
            own = f"../story_tests/{CHECK_OUT}/add-book-to-cart/add_book_to_cart_story.test.md"
            expect(self.edited.shop.text(MAP)).to(contain(f"[Add Book To Cart]({own}#story-add-book-to-cart)"))
            expect(self.document).to(contain(f"[scenario]({own}#scenario-add-one-book)"))
            expect(self.edited.dead).to(be_empty)

        with it("should lead to the file it left where they name that file or another story of it"):
            expect(self.document).to(contain(f"The [file]({_FILL_CART})", f"[quantity]({_FILL_CART}#story-change-quantity)"))

        with it("should be on the graph as a fresh read of the files gives them"):
            expect(self.edited.said).to(equal(self.edited.read_again))

    with context("once a story's scenarios are moved to a file of its own"):
        with before.all:
            self.edited = Edited("story.move_scenarios_to", _at(STORY), into=f"story_tests/{STORY}/add_book_to_cart_story.test.md")

        with it("should lead to the story there"):
            expect(self.edited.dead).to(be_empty)
            expect(self.edited.said).to(equal(self.edited.read_again))

    with context("once a scenario is renamed"):
        with before.all:
            self.edited = Edited("scenario.rename", _at(ONE_BOOK, SCENARIOS), name="Add a book")

        with it("should lead to its heading by its new name"):
            expect(self.edited.shop.text(PAYING)).to(contain("fill_cart_story.test.md#scenario-add-a-book)"))
            expect(self.edited.dead).to(be_empty)
            expect(self.edited.said).to(equal(self.edited.read_again))

    with context("in a file another program holds open as the sub-epic is renamed"):
        with before.all:
            self.shop = Shop(LINKED)
            self.shop.call("story-map.show", file=PAYING)
            with files_held_open(self.shop.root / PAYING):
                self.answer = self.shop.answer("epic.rename", **_at(FILL_CART), name="Choose Books")
            self.waiting = {str(file).replace("\\", "/") for file in self.shop.graph.changes.files_waiting}

        with it("should wait to be written, with the rename made"):
            expect([file for file in self.waiting if file.endswith(PAYING)]).to(equal([PAYING]))
            expect((self.shop.root / f"story_tests/{EPIC}/choose-books").is_dir()).to(equal(True))

        with it("should be written by the next synch"):
            self.shop.call("graph.synch")
            expect(_dead(self.shop)).to(be_empty)

    with context("in a file a person saved just before the sub-epic is renamed"):
        with before.all:
            shop = self.shop = Shop(LINKED)
            shop.call("story-map.show", file=PAYING)
            by_hand = f"{LINKED[PAYING]}\n> Pays by card.\n"
            (shop.root / PAYING).write_text(by_hand, encoding="utf-8", newline="\n")
            shop.answer("epic.rename", **_at(FILL_CART), name="Choose Books")

        with it("should be led there in what the person saved"):
            expect(self.shop.text(PAYING)).to(contain("> Pays by card.", "choose-books/fill_cart_story.test.md#story-add-book-to-cart"))
            expect(_dead(self.shop)).to(be_empty)
