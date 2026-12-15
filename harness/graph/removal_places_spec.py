"""Where a removed node was written besides its own file, kept with its removal's change in the log (*RemovalPlaces*,
``NodeChange.written_at``), so a format that writes the removal later finds each kind of place it writes from (card
598d3cd7d4cb), and what each other drawing its practice keeps drew, such as a story map's thin slice (card
778073e66383)."""

import json
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.graph.change_log import NodeChange
from harness.graph.removal_places import RemovalPlaces
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class _Drawn:
    """What a drawing drew before a removal, as a change keeps it."""

    def said(self) -> dict:
        return {"drawing": "shop/.context/shop-model.drawio", "file": "shop/.context/shop-model.md", "ids": ["ledger"]}


with description("the places a removal's change keeps of a node besides its own file"):
    with before.all:
        self.made_all = SPEC_FOLDERS.since()
        root = Path(SPEC_FOLDERS.made())
        self.places = RemovalPlaces.of(root, drawings={"drawio": _Drawn()}, code={"python": [root / "shop/ledger.py"], "typescript": []}, cards={"markdown": root / "shop/.context/shop-model.md"}, other_drawings={"thin slice": {"drawio": _Drawn()}, "nothing drawn": {}})

    with after.all:
        made = getattr(self, "made_all", None)
        if made is not None:
            made.remove()

    with it("should keep each code format's files that declared the node, from the project's root"):
        expect(self.places.code).to(equal({"python": ["shop/ledger.py"]}))

    with it("should keep the card that wrote the node's own lines, by its format"):
        expect(self.places.cards).to(equal({"markdown": "shop/.context/shop-model.md"}))

    with it("should keep what each drawing drew of the node"):
        expect(self.places.drawings["drawio"]["ids"]).to(equal(["ledger"]))

    with it("should keep what each other drawing its practice names drew of the node, by its name and format"):
        expect(self.places.other_drawing("thin slice", "drawio")["ids"]).to(equal(["ledger"]))

    with it("should keep nothing of another drawing that drew nothing"):
        expect(self.places.other_drawing("nothing drawn", "drawio")).to(equal(None))

    with description("kept with its change in the log and read back"):
        with before.all:
            change = NodeChange("OoadClass", "shop/ledger", "shop/ledger.py", "remove", written_at=self.places)
            self.read = NodeChange.from_line(json.loads(change.line))

        with it("should hold the same places"):
            expect(self.read.written_at).to(equal(self.places))

    with description("of a change that removed nothing"):
        with it("should keep nothing in the log"):
            expect("written_at" in json.loads(NodeChange("OoadClass", "shop/ledger", "shop/ledger.py", "rename").line)).to(equal(False))

    with description("of a rename, keeping only what another drawing drew"):
        with it("should be kept with its change in the log"):
            places = RemovalPlaces(other_drawings={"thin slice": {"drawio": _Drawn().said()}})
            change = NodeChange("Story", "shop/buy", ".context/story-map.md", "rename", written_at=places)
            expect(NodeChange.from_line(json.loads(change.line)).written_at.other_drawing("thin slice", "drawio")).to(equal(_Drawn().said()))
