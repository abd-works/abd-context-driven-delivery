"""An example the scenarios of a story share, and the links an example writes, each edited through the node tools of the
example: its cells and its name, the class its table is the examples of, and the example a cell names.

Heavy: each of its 19 contexts builds the Bookshop on a server of its own, edits it, then reads it again whole, about
2.2 s a context and 43 s for the file. How a step's term is linked runs in the unit tier, in step_terms_spec.py."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import COPIES, FILES, JAVASCRIPT, MODEL, PYTHON, SCENARIOS, TYPESCRIPT, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STORY = COPIES.rpartition("/")[0]
TALES, TWO = f"{STORY}/tiny-tales", f"{COPIES}/two-copies"
TESTS = (PYTHON, TYPESCRIPT, JAVASCRIPT)
CART_CLASS, BOOK_CLASS = "ordering/cart/cart", "ordering/book/book"
CART, BOOK = "../../../.context/domain-model.md#cart-aggregate-root-entity", "../../../.context/domain-model.md#book-aggregate-root-entity"
TABLE = "| example | copies | total |\n| --- | --- | --- |\n| two copies | 2 | 10 |\n"


class Edited:
    """A Bookshop, files in place of its own, after edits of its examples, each a node tool, the example's path and what
    the tool takes."""

    def __init__(self, *edits: tuple, files: dict = {}) -> None:
        self.files = {**FILES, **files}
        self.shop = Shop(self.files)
        self.refused, self.answers = [], []
        for tool, path, arguments in edits:
            try:
                self.answers.append(self.shop.answer(tool, file=SCENARIOS, read_path=path, **arguments))
            except Exception as refused:  # noqa: BLE001 - whatever the tool is refused with is what the example reads
                self.refused.append(str(refused))
        self.changed = [file for file, text in self.files.items() if self.shop.text(file) != text]
        self.failed = [failed for format in ("python", "typescript", "javascript") if (failed := self.shop.graph.changes.failure_of(format))]
        self.held, self.read_anew = self.shop.said_by_the_graph(), Shop.read_again_from(self.shop).said_by_the_graph()

    @property
    def wrong(self) -> list:
        """What was refused, what no story test took, and each fact the graph holds that a read of the files does not."""
        return [*self.refused, *self.failed, *([] if self.held == self.read_anew else ["the graph holds other facts than its files"])]

    def said(self, *changes: tuple, file: str = SCENARIOS) -> bool:
        """Whether file says what it said before with each of changes made, and nothing else."""
        text = self.files[file]
        for old, new in changes:
            assert old in text, old
            text = text.replace(old, new)
        return self.shop.text(file) == text


def _scenarios(*changes: tuple) -> dict:
    text = FILES[SCENARIOS]
    for old, new in changes:
        assert old in text, old
        text = text.replace(old, new, 1)
    return {SCENARIOS: text}


# A step and a cell that link Tiny Tales by its path.
LINKING = (("adds Tiny Tales", f"adds ++[Tiny Tales](#{TALES})++"), (TABLE, f"| example | copies | total | book |\n| --- | --- | --- | --- |\n| two copies | 2 | 10 | ++[Tiny Tales](#{TALES})++ |\n"))

with description("an example the scenarios of a story share") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("with a cell said otherwise"):
        with before.all:
            self.edited = Edited(("example.edit_field", TALES, {"field": "price", "text": "6"}))

        with it("should say it in its table, and each story test should carry it"):
            expect(self.edited.wrong).to(be_empty)
            expect(self.edited.said(("| Tiny Tales | 5 |", "| Tiny Tales | 6 |"))).to(equal(True))
            expect([self.edited.shop.text(file).count('"price": "6"') for file in TESTS]).to(equal([1] * 3))

    with context("renamed, where a step and the cell of another example link it"):
        with before.all:
            self.edited = Edited(("example.rename", TALES, {"name": "Small Tales"}), files=_scenarios(*LINKING))

        with it("should be called so in the column that names it, and each link should lead to it by its new name"):
            expect(self.edited.wrong).to(be_empty)
            expect(self.edited.said(("| Tiny Tales | 5 |", "| Small Tales | 5 |"), (f"[Tiny Tales](#{TALES})", f"[Small Tales](#{STORY}/small-tales)"))).to(equal(True))

        with it("should be called so in each story test: in its row, in the step and in the other example's"):
            for file in TESTS:
                text = self.edited.shop.text(file)
                expect([text.count(said) for said in ('"title": "Small Tales"', "Customer adds Small Tales", '"book": "++Small Tales++"')]).to(equal([1] * 3))

    with context("with the cell that names it said otherwise"):
        with before.all:
            self.edited = Edited(("example.edit_field", TALES, {"field": "title", "text": "Small Tales"}))

        with it("should be renamed"):
            expect(self.edited.wrong).to(be_empty)
            expect([node.name for node in self.edited.shop.graph.practices.named("stories").reading.in_graph.nodes("Example") if node.path.startswith(f"{STORY}/small")]).to(equal(["Small Tales"]))

    with context("given the name of another"):
        with before.all:
            self.edited = Edited(("example.rename", TALES, {"name": "Grand Atlas"}))

        with it("should be refused, with every file as it was"):
            expect(self.edited.refused[0]).to(contain("already has an example called Grand Atlas"))
            expect(self.edited.changed).to(be_empty)

    with context("taken out"):
        with before.all:
            self.edited = Edited(("example.remove", TALES, {}))

        with it("should be gone from its table and from each story test"):
            expect(self.edited.wrong).to(be_empty)
            expect(self.edited.said(("| Tiny Tales | 5 | a card |\n", ""))).to(equal(True))
            expect([self.edited.shop.text(file).count('"Tiny Tales"') for file in TESTS]).to(equal([0] * 3))

with description("the class an example demonstrates") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("linked, where its table stands under a group"):
        with before.all:
            self.edited = Edited(("example.link", TALES, {"relation": "demonstrates", "target": BOOK_CLASS}))

        with it("should be linked by the group's heading"):
            expect(self.edited.wrong).to(be_empty)
            expect(self.edited.said(("#### books\n", f"#### [books]({BOOK})\n"))).to(equal(True))

    with context("linked, where its table stands under no group"):
        with before.all:
            self.edited = Edited(("example.link", TWO, {"relation": "demonstrates", "target": CART_CLASS}))

        with it("should be linked by the header of its first column"):
            expect(self.edited.wrong).to(be_empty)
            expect(self.edited.said(("| example | copies |", f"| [example]({CART}) | copies |"))).to(equal(True))

    with context("led elsewhere"):
        with before.all:
            linked = _scenarios(("#### books\n", f"#### The [books]({BOOK}) sold\n"))
            self.led = Edited(("example.relink", TALES, {"relation": "demonstrates", "old": BOOK_CLASS, "new": CART_CLASS}), files=linked)

        with it("should change that link alone"):
            expect(self.led.wrong).to(be_empty)
            expect(self.led.said((BOOK, CART))).to(equal(True))

    with context("linked no more, in an area a model is written for"):
        with before.all:
            linked = _scenarios(("#### books\n", f"#### The [books]({BOOK}) sold\n"))
            self.gone = Edited(("example.unlink", TALES, {"relation": "demonstrates", "target": BOOK_CLASS}), files=linked)

        with it("should be refused, since each example there shows a class, naming the edit that leads it elsewhere"):
            expect(self.gone.refused[0]).to(contain("example.relink"))
            expect(self.gone.changed).to(be_empty)

    with context("linked no more, in an area no model is written for"):
        with before.all:
            linked = _scenarios(("#### books\n", f"#### The [books]({BOOK}) sold\n"))
            self.gone = Edited(("example.unlink", TALES, {"relation": "demonstrates", "target": BOOK}), files={**linked, MODEL: "# Domain Model\n"})

        with it("should take that link out alone"):
            expect(self.gone.wrong).to(be_empty)
            expect(self.gone.said((f"[books]({BOOK})", "books"))).to(equal(True))

    with context("linked a second time, to another class"):
        with before.all:
            self.edited = Edited(("example.link", TALES, {"relation": "demonstrates", "target": CART_CLASS}), files=_scenarios(("#### books\n", f"#### [books]({BOOK})\n")))

        with it("should be refused, since a table holds the examples of one class, naming the edit that leads it elsewhere"):
            expect(self.edited.refused[0]).to(contain("example.relink"))
            expect(self.edited.changed).to(be_empty)

with description("an example a cell of another names") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("linked, where another cell links an example already"):
        with before.all:
            atlas = f"++[Grand Atlas](#{STORY}/grand-atlas)++"
            self.files = _scenarios((TABLE, f"| example | copies | with | book |\n| --- | --- | --- | --- |\n| two copies | 2 | {atlas} | Tiny Tales, signed |\n"), ("is <total>", "is right"))
            self.edited = Edited(("example.link", TWO, {"relation": "refersTo", "target": TALES}), files=self.files)

        with it("should be underlined and linked where the cell names it, and nothing else changed"):
            expect(self.edited.wrong).to(be_empty)
            expect(self.edited.said(("| Tiny Tales, signed |", f"| ++[Tiny Tales](#{TALES})++, signed |"))).to(equal(True))

    with context("linked no more"):
        with before.all:
            self.edited = Edited(("example.unlink", TWO, {"relation": "refersTo", "target": TALES}), files=_scenarios(*LINKING))

        with it("should keep its words"):
            expect(self.edited.wrong).to(be_empty)
            expect(self.edited.said((f"10 | ++[Tiny Tales](#{TALES})++ |", "10 | Tiny Tales |"))).to(equal(True))

    with context("linked where no cell names it"):
        with before.all:
            self.edited = Edited(("example.link", TWO, {"relation": "refersTo", "target": TALES}))

        with it("should be refused, with every file as it was"):
            expect(self.edited.refused[0]).to(contain("no cell of two copies says Tiny Tales"))
            expect(self.edited.changed).to(be_empty)

    with context("linked by a relation no tool writes"):
        with before.all:
            self.edited = Edited(("example.link", TWO, {"relation": "retrievedUsing", "target": BOOK_CLASS}))

        with it("should be refused, saying what writes it"):
            expect(self.edited.refused[0]).to(contain("no tool edits it: derived"))
            expect(self.edited.changed).to(be_empty)

with description("what the graph leads a step and an example to, once their lines are written again") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.linked = _scenarios(("adds Tiny Tales", f"adds ++[Book]({BOOK})++ ++[Tiny Tales](#{TALES})++"))

    with after.all:
        self.made.remove()

    with context("a step linked to a class"):
        with before.all:
            self.edited = Edited(("step.link", f"{COPIES}/step-1", {"relation": "names", "target": CART_CLASS}))

        with it("should lead to that class"):
            expect(self.edited.wrong).to(be_empty)
            expect([said for said in self.edited.held if f"{COPIES}/step-1 " in said][0]).to(contain(f"'names': ['{CART_CLASS}']"))

    with context("a step that names a class and an example, with the step before it taken out"):
        with before.all:
            self.edited = Edited(("step.remove", f"{STORY}/add-one-book/step-1", {}), files=self.linked)

        with it("should lead to both as a read of the file leads it"):
            expect(self.edited.wrong).to(be_empty)

    with context("an example a step names beside its class, with a cell said otherwise, then the class unlinked"):
        with before.all:
            self.edited = Edited(("example.edit_field", TALES, {"field": "price", "text": "6"}), files=self.linked)
            self.unlinked = Edited(("step.unlink", f"{STORY}/add-one-book/step-2", {"relation": "names", "target": BOOK_CLASS}), files=self.linked)

        with it("should demonstrate the class while the step names it, and no longer"):
            expect([*self.edited.wrong, *self.unlinked.wrong]).to(be_empty)
            demonstrated = [[said for said in edited.held if said.startswith(f"Example {TALES} ")][0].count("'demonstrates'") for edited in (self.edited, self.unlinked)]
            expect(demonstrated).to(equal([1, 0]))

    with context("a row added to an outline, a cell of which links an example"):
        with before.all:
            self.edited = Edited(("scenario.new_example", COPIES, {"cells": {"example": "three", "copies": "3", "total": f"++[Tiny Tales](#{TALES})++"}}), ("example.edit_field", f"{COPIES}/three", {"field": "copies", "text": "4"}))

        with it("should refer to that example, and take an edit of its own"):
            expect(self.edited.wrong).to(be_empty)
            expect(self.edited.shop.text(SCENARIOS)).to(contain("| three | 4 |"))
