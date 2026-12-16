"""A format of the story tests chosen later than the first edits of a Bookshop's change log: its files are today's, so it
starts where the log stands and is owed each edit from then on, and one left out is owed what it misses until it is
chosen again (GitHub #249: TypeScript, chosen for the scenarios of a project worked on for weeks, was written all 4,184
changes of its log from the first, and one of them, a move made long before, was written into the story map)."""

import sys
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import CHOSEN, EPIC, FILES, JAVASCRIPT, MAP, ONE_BOOK, OPENED, PYTHON, SCENARIOS, STORY, TYPESCRIPT, Shop
from harness.graph.change_log import FidelityFormat

_FIDELITIES = ("scenarios", "acceptance_tests")
_PYTHON_ALONE = tuple(each for each in CHOSEN if each[0] != "acceptance_tests" or each[1] == "python")
_LATER = [FidelityFormat("stories", fidelity, "typescript") for fidelity in _FIDELITIES]
_WITH_TYPESCRIPT = {file: text for file, text in FILES.items() if file != JAVASCRIPT}
_CART_MOVED = f"{EPIC}/check-out/fill-basket"


class LaterShop(Shop):
    """The Bookshop with TypeScript story tests beside its Python ones, TypeScript not chosen yet, whose change log holds
    a scenario renamed, a story added and then taken out of the story map by hand, and a story removed."""

    def __init__(self, files: dict = _WITH_TYPESCRIPT) -> None:
        super().__init__(files, chosen=tuple(each for each in CHOSEN if each[1] == "python"))
        self.call("scenario.rename", file=SCENARIOS, read_path=ONE_BOOK, name="Add a single Book")
        self.call("epic.new_story", file=MAP, read_path=f"{EPIC}/fill-cart", name="Wrap Book")
        self.edited_by_hand(MAP, "### (S) --> Wrap Book\n", "")
        self.call("story.remove", file=MAP, read_path=f"{EPIC}/fill-cart/empty-cart")

    def edited_by_hand(self, file: str, old: str, new: str) -> None:
        text = self.text(file)
        assert old in text, text
        (self.root / file).write_text(text.replace(old, new), encoding="utf-8")
        self.call("graph.refresh", paths=[file])

    def choose_typescript(self, is_chosen: bool = True) -> None:
        """Choose TypeScript for the scenarios and the story tests, or leave it out, and synch as the pages then do,
        keeping what the synch answered and the files it wrote."""
        for fidelity in _FIDELITIES:
            self.choose(fidelity, "typescript", is_chosen)
        self.waited = [self.graph.changes.behind(each) for each in _LATER]
        before = {file: self.text(file) for file in self.files}
        self.synched = self.call("graph.synch")
        self.written = [file for file in self.files if self.text(file) != before.get(file)]


with description("TypeScript chosen for the story tests of a Bookshop edited before"):
    with before.all:
        self.shop = LaterShop()
        self.shop.choose_typescript()
        self.shop.call("scenario.rename", file=SCENARIOS, read_path=OPENED, name="Open the Basket")

    with it("should hold no change waiting for it"):
        expect(self.shop.waited).to(equal([0, 0]))

    with it("should write no file"):
        expect((self.shop.written, self.shop.synched["waiting"])).to(equal(([], [])))

    with it("should write an edit made from then on in both languages"):
        expect(["Open the Basket" in self.shop.text(file) for file in (SCENARIOS, PYTHON, TYPESCRIPT)]).to(equal([True, True, True]))

    with it("should leave its tests as they were but for that edit"):
        expect(self.shop.text(TYPESCRIPT).replace("'Open the Basket'", '"Open the Cart"')).to(equal(FILES[TYPESCRIPT]))


# Session main's TypeScript stood at change 2,145 of 4,184 when it was switched off.
with description("TypeScript chosen again after a cdd server that wrote it old changes from the first stopped part way"):
    with before.all:
        self.shop = LaterShop()
        for each in _LATER:
            self.shop.graph.changes.passed(each, 1)
        self.shop.choose_typescript()

    with it("should hold no change waiting for it"):
        expect(self.shop.waited).to(equal([0, 0]))

    with it("should write no file"):
        expect((self.shop.written, self.shop.synched["waiting"])).to(equal(([], [])))


with description("TypeScript chosen for a Bookshop with no TypeScript story test"):
    with before.all:
        self.shop = LaterShop({file: text for file, text in _WITH_TYPESCRIPT.items() if file != TYPESCRIPT})
        self.shop.choose_typescript()

    with it("should go over each change, as its files may be made from them"):
        expect(self.shop.waited).to(equal([3, 3]))

    with it("should leave none waiting and write no other format's file"):
        expect((self.shop.written, self.shop.synched["waiting"])).to(equal(([], [])))


with description("TypeScript left out while a Bookshop is edited, then chosen again"):
    with before.all:
        self.shop = LaterShop()
        self.shop.choose_typescript()
        self.shop.choose_typescript(False)
        self.shop.call("scenario.rename", file=SCENARIOS, read_path=OPENED, name="Open the Basket")

    with context("once a scenario was renamed"):
        with before.all:
            self.shop.choose_typescript()

        with it("should be owed the rename"):
            expect(self.shop.waited).to(equal([1, 1]))

        with it("should write the rename in its tests alone"):
            expect((self.shop.written, "Open the Basket" in self.shop.text(TYPESCRIPT))).to(equal(([TYPESCRIPT], True)))

    # Change 111 of session main, a sub-epic moved weeks before, was written into the story map as TypeScript caught up.
    with context("once a sub-epic was moved and renamed, and somebody since wrote a link to its old folder on the story map"):
        with before.all:
            self.shop.choose_typescript(False)
            self.shop.call("epic.move_under", file=MAP, read_path=f"{EPIC}/fill-cart", parent={"file": MAP, "read_path": f"{EPIC}/check-out"})
            self.shop.call("epic.rename", file=MAP, read_path=f"{EPIC}/check-out/fill-cart", name="Fill Basket")
            self.shop.edited_by_hand(MAP, "A Customer buys a Book.", f"A Customer buys a Book, as [its tests](../{SCENARIOS}) say.")
            self.map = self.shop.text(MAP)
            self.shop.choose_typescript()

        with it("should be owed the move and the rename"):
            expect(self.shop.waited).to(equal([2, 2]))

        with it("should leave the story map as it is"):
            expect(self.shop.text(MAP)).to(equal(self.map))

        with it("should hold both, its tests in the folder they gave them"):
            expect((self.shop.synched["waiting"], self.shop.text(TYPESCRIPT.replace(f"{EPIC}/fill-cart", _CART_MOVED)) != "")).to(equal(([], True)))


with description("A Bookshop whose story tests are chosen in Python alone, though TypeScript and JavaScript ones hold its scenarios too"):
    with context("with a scenario removed"):
        with before.all:
            self.shop = Shop(chosen=_PYTHON_ALONE)
            self.answer = self.shop.answer("scenario.remove", file=SCENARIOS, read_path=ONE_BOOK)

        with it("should take it out of the scenarios file and the Python story test alone"):
            expect(["Add one book" in self.shop.text(file) for file in (SCENARIOS, PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([False, False, True, True]))

        with it("should say in its answer each story test in a language not chosen that still holds it"):
            expect([file in self.answer.get("code_left", "") for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([False, True, True]))

    with context("with a scenario renamed"):
        with before.all:
            self.shop = Shop(chosen=_PYTHON_ALONE)
            self.answer = self.shop.answer("scenario.rename", file=SCENARIOS, read_path=ONE_BOOK, name="Add a single Book")

        with it("should say in its answer each story test in a language not chosen that still holds its old name"):
            expect([file in self.answer.get("code_left", "") for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([False, True, True]))
