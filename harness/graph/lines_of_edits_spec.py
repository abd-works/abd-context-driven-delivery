"""An old copy of a file saved over the edits tools made since it was opened: each edit it took out is told, and no other
(card 8821c7a75dd6)."""

import json
import time
from unittest.mock import patch

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from harness.graph.lines_of_edits import LinesOfEdits

_MAP = "# Map\n\n## (E) Cart\n\n### (S) Shopper --> Add Book\n\nAdds one book.\n\n### (S) Shopper --> Empty Cart\n\nTakes every book out.\n\n## (E) Pay\n\n### (S) Shopper --> Pay By Card\n\nPays the order.\n"


class _EditedMap:
    """A map, as tools edit it one after the other and somebody saves it."""

    def __init__(self) -> None:
        self.edits, self.text, self.log = LinesOfEdits(), _MAP, []

    def edit(self, name: str, old: str, new: str, branch: str = "main") -> None:
        before, self.text = self.text, self.text.replace(old, new, 1)
        assert before != self.text, f"{old!r} is not in the map"
        self.log.append(self.edits.wrote(name, "map.md", name, branch, before, self.text))

    def taken_out_by(self, saved: str, branch: str = "main") -> list[str]:
        return [each.said for each in self.edits.taken_out("map.md", saved, branch)]


_BASKET = "export class Basket {\n  put(title: string): void {\n    this.titles.push(title);\n  }\n\n  sum(): number {\n    return this.titles.length;\n  }\n}\n"
_CLEAR, _HOLDS = "\n  clear(): void {\n    throw new Error('not written');\n  }\n", "\n  holds(title: string): boolean {\n    throw new Error('not written');\n  }\n"


# The judge of 410fc1ca1 (card 8821c7a75dd6): an exact old copy took out an added method, and nobody was told.
with description("a class of code somebody saves after tools added methods that end in the line the one above ends in") as self:
    with before.each:
        self.edits, self.texts = LinesOfEdits(), [_BASKET, _BASKET[:-2] + _CLEAR + "}\n", _BASKET[:-2] + _CLEAR + _HOLDS + "}\n"]
        self.edits.wrote("clear", "basket.ts", "clear", "main", *self.texts[:2])
        self.edits.wrote("holds", "basket.ts", "holds", "main", *self.texts[1:])
        self.taken_out_by = lambda text: [each.said for each in self.edits.taken_out("basket.ts", text, "main")]

    with it("should have taken out each method the old copy is without"):
        expect([self.taken_out_by(text) for text in self.texts]).to(equal([["clear", "holds"], ["holds"], []]))

    with it("should have taken out each, from an old copy with a change of its own elsewhere"):
        expect(self.taken_out_by(_BASKET.replace("put(title: string)", "put(title: Title)"))).to(equal(["clear", "holds"]))

    with it("should have taken out none whose body somebody wrote, or whose name they changed"):
        expect(self.taken_out_by(self.texts[2].replace("throw new Error('not written');", "return;"))).to(be_empty)
        expect(self.taken_out_by(self.texts[2].replace("clear(): void", "empty(): void").replace("holds(title", "has(title"))).to(be_empty)

    with it("should have taken out none once somebody wrote both again in their own words"):
        expect(self.taken_out_by(_BASKET[:-2] + "\n  empty(): void {\n    this.titles = [];\n  }\n\n  has(title: string): boolean {\n    return this.titles.includes(title);\n  }\n}\n")).to(be_empty)


with description("a file somebody saves after tools edited it") as self:
    with before.each:
        self.map = _EditedMap()
        self.map.edit("rename", "Add Book", "Add Novel")
        self.map.edit("describe", "Takes every book out.", "Leaves the cart empty.")
        self.map.edit("add", "## (E) Pay\n", "### (S) Shopper --> Count Books\n\nSays how many.\n\n## (E) Pay\n")
        self.map.edit("remove", "\n### (S) Shopper --> Pay By Card\n\nPays the order.\n", "")

    with context("that an edit took away, empty or not, and a later one made again"):
        with it("should have taken out none"):
            for text in ("", "x = 1\n"):
                edits = LinesOfEdits()
                edits.wrote("away", "a/__init__.py", "away", "main", text, None)
                edits.wrote("back", "a/__init__.py", "back", "main", None, text)
                expect(edits.taken_out("a/__init__.py", text, "main")).to(be_empty)

    with context("as the tools left it, with lines of its own"):
        with it("should have taken out none"):
            expect(self.map.taken_out_by(self.map.text)).to(be_empty)
            expect(self.map.taken_out_by(self.map.text.replace("Adds one book.", "Adds a gift.") + "\nA note.\n")).to(be_empty)

        with it("should have taken out none whose words were changed further"):
            expect(self.map.taken_out_by(self.map.text.replace("Add Novel", "Add Novel Today").replace("Leaves the cart empty.", "Leaves the cart empty and clean."))).to(be_empty)

    with context("from a copy opened before every edit"):
        with it("should have taken out each, also with changes of its own beside them"):
            expect(self.map.taken_out_by(_MAP)).to(equal(["rename", "describe", "add", "remove"]))
            expect(self.map.taken_out_by(_MAP.replace("Adds one book.", "Adds a gift."))).to(equal(["rename", "describe", "add", "remove"]))

    with context("from a copy opened after the second edit"):
        with it("should have taken out the later two"):
            expect(self.map.taken_out_by(_MAP.replace("Add Book", "Add Novel").replace("Takes every book out.", "Leaves the cart empty."))).to(equal(["add", "remove"]))

    with context("once a later edit wrote over an earlier one's line"):
        with before.each:
            self.map.edit("rename again", "Add Novel", "Add Story")

        with it("should have taken out both, from a copy older than both"):
            expect(self.map.taken_out_by(_MAP)).to(equal(["rename", "describe", "add", "remove", "rename again"]))

        with it("should have taken out none while the later is there"):
            expect(self.map.taken_out_by(self.map.text + "\nA note.\n")).to(be_empty)
            expect(self.map.taken_out_by(self.map.text.replace("Leaves the cart empty.", "Takes every book out."))).to(equal(["describe"]))

    with context("once a later edit undid an earlier one"):
        with it("should not have taken out either"):
            self.map.edit("rename back", "Add Novel", "Add Book")
            expect(self.map.taken_out_by(self.map.text + "\nA note.\n")).to(be_empty)

    with context("whose story a tool moved"):
        with it("should have taken out the move"):
            self.map.edit("move", "### (S) Shopper --> Add Novel\n\nAdds one book.\n\n### (S) Shopper --> Empty Cart\n\nLeaves the cart empty.\n", "### (S) Shopper --> Empty Cart\n\nLeaves the cart empty.\n\n### (S) Shopper --> Add Novel\n\nAdds one book.\n")
            moved, unmoved = self.map.text, self.map.text.replace("### (S) Shopper --> Empty Cart\n\nLeaves the cart empty.\n\n### (S) Shopper --> Add Novel\n\nAdds one book.\n", "### (S) Shopper --> Add Novel\n\nAdds one book.\n\n### (S) Shopper --> Empty Cart\n\nLeaves the cart empty.\n")
            expect((self.map.taken_out_by(moved), self.map.taken_out_by(unmoved))).to(equal(([], ["move"])))

    # An editor's save of an old copy often holds new words of the person's where the tool added its own: at the end.
    with context("whose last lines a tool added"):
        with before.each:
            self.map = _EditedMap()
            self.map.edit("add last", "Pays the order.\n", "Pays the order.\n\n### (S) Shopper --> Print Receipt\n\nPrints what was paid.\n")

        with it("should have taken them out, from an old copy with other words at its end"):
            expect(self.map.taken_out_by(_MAP + "\nA note.\n")).to(equal(["add last"]))

        with it("should not have taken them out once somebody wrote them again in other words"):
            expect(self.map.taken_out_by(self.map.text.replace("### (S) Shopper --> Print Receipt\n\nPrints what was paid.", "### (S) Clerk --> Print Receipt Twice\n\nPrints it."))).to(be_empty)

    with context("from an old copy, which a tool edited since"):
        with it("should have taken out each edit that copy was without, and not the one made on it"):
            self.map.text = _MAP
            self.map.edit("on the old copy", "Pays the order.", "Pays it.")
            expect(self.map.taken_out_by(self.map.text)).to(equal(["rename", "describe", "add", "remove"]))

    with context("on another branch than the edits were made on"):
        with it("should have taken out none, since the branch holds its own text"):
            expect(self.map.taken_out_by(_MAP, "fix-cart")).to(be_empty)

    with context("a day later"):
        with it("should have taken out none, the lines kept no longer"):
            with patch.object(time, "time", return_value=time.time() + 25 * 60 * 60):
                expect(self.map.taken_out_by(_MAP)).to(be_empty)
                expect(list(self.map.edits.lines)).to(be_empty)

    with context("once the edits it took out are told"):
        with it("should have taken out none the next time it is read"):
            self.map.edits.let_go("map.md", self.map.edits.taken_out("map.md", _MAP, "main"))
            expect(self.map.taken_out_by(_MAP)).to(be_empty)

    with context("at a place a tool took the file away from"):
        with it("should have brought back the old file"):
            self.map.edits.wrote("rename folder", "map.md", "rename folder", "main", self.map.text, None)
            expect(self.map.taken_out_by(self.map.text)).to(equal(["rename folder"]))

    with context("read by the next server from the log"):
        with it("should have taken out the same, from the lines as written and as a trim keeps them"):
            self.map.edit("rename again", "Add Novel", "Add Story")
            for lines in (self.map.log, list(self.map.edits.lines)):
                read = LinesOfEdits()
                for line in lines:
                    read.take(json.loads(line))
                expect([each.said for each in read.taken_out("map.md", _MAP, "main")]).to(equal(self.map.taken_out_by(_MAP)))


_MOVE = '"""Moves."""\n\nfrom typing import Any\n\n\nclass ClassMove:\n    def made(self) -> Any:\n        return None\n'
_ADDED = _MOVE.replace("from typing import Any\n", "from typing import Any\n\nfrom shop.lines import MemberLines\n") + '\n\nclass MemberPlace:\n    def after(self, code: MemberLines) -> None:\n        return None\n'


# Issue 289: a batch added MemberPlace and its import to class_move.py; ooad-class.move_to took the class to a file of its
# own and left the import; a save without the import was told as every change of the batch gone from class_move.py.
with description("a file a tool's later edit took the lines of an earlier edit out of, then saved as it was before both"):
    with before.all:
        self.edits = LinesOfEdits()
        moved = _ADDED.split("\n\nclass MemberPlace")[0] + "\n"
        self.edits.wrote("batch", "class_move.py", "batch", "main", _MOVE, _ADDED)
        self.edits.wrote("move", "class_move.py", "move", "main", _ADDED, moved, moves=True)
        self.taken_out = [each.said for each in self.edits.taken_out("class_move.py", _MOVE, "main")]

    with it("should tell nothing, since the move took the class and what was made on it to another file"):
        expect(self.taken_out).to(be_empty)
