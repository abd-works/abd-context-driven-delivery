"""Where a removed node was written besides its own file, kept with its removal's change in the log (*RemovalPlaces*,
``NodeChange.written_at``), so a format that writes the removal later finds each kind of place it writes from (card
598d3cd7d4cb)."""

import json
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import before, description, it

from harness.graph.change_log import NodeChange
from harness.graph.removal_places import RemovalPlaces


class _Drawn:
    """What a drawing drew before a removal, as a change keeps it."""

    def said(self) -> dict:
        return {"drawing": "shop/.context/shop-model.drawio", "file": "shop/.context/shop-model.md", "ids": ["ledger"]}


with description("the places a removal's change keeps of a node besides its own file"):
    with before.all:
        root = Path(tempfile.mkdtemp())
        self.places = RemovalPlaces.of(root, drawings={"drawio": _Drawn()}, code={"python": [root / "shop/ledger.py"], "typescript": []}, cards={"markdown": root / "shop/.context/shop-model.md"})

    with it("should keep each code format's files that declared the node, from the project's root"):
        expect(self.places.code).to(equal({"python": ["shop/ledger.py"]}))

    with it("should keep the card that wrote the node's own lines, by its format"):
        expect(self.places.cards).to(equal({"markdown": "shop/.context/shop-model.md"}))

    with it("should keep what each drawing drew of the node"):
        expect(self.places.drawings["drawio"]["ids"]).to(equal(["ledger"]))

    with description("kept with its change in the log and read back"):
        with before.all:
            change = NodeChange("OoadClass", "shop/ledger", "shop/ledger.py", "remove", written_at=self.places)
            self.read = NodeChange.from_line(json.loads(change.line))

        with it("should hold the same places"):
            expect(self.read.written_at).to(equal(self.places))

    with description("of a change that removed nothing"):
        with it("should keep nothing in the log"):
            expect("written_at" in json.loads(NodeChange("OoadClass", "shop/ledger", "shop/ledger.py", "rename").line)).to(equal(False))
