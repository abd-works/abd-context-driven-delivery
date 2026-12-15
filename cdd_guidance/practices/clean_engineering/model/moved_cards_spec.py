"""The cards of classes whose code goes to another module, taken to the model document that describes them there, and the
links that name them (cards fd950eebb615 and 456322f0d755)."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from cdd_guidance.practices.clean_engineering.model.moved_cards import CardAt, MovedCards

_SHOP, _DESK = "shop/.context/shop-model.md", "desk/.context/desk-model.md"


def _moved(texts: dict[str, str], *lines: int, linking: tuple[str, ...] = ()) -> dict[str, str]:
    """The documents that change once the cards at lines of the shop's are taken to the desk's."""
    return MovedCards({CardAt(_SHOP, line): _DESK for line in lines}, texts.__getitem__).texts(linking)


with description("cards taken to another model document"):
    with context("with what is written under their headings"):
        with it("should go to its end, the rest of both documents as it was"):
            texts = {_SHOP: "# shop\n\n## Bolt\n\nHolds.\n\n### Invariants\n\n- Tight.\n\n## Till\n\nTakes.\n", _DESK: "# desk\n"}
            expect(_moved(texts, 3)).to(equal({_SHOP: "# shop\n\n## Till\n\nTakes.\n", _DESK: "# desk\n\n## Bolt\n\nHolds.\n\n### Invariants\n\n- Tight.\n"}))

        with it("should keep how each document ends its lines"):
            texts = {_SHOP: "# shop\r\n\r\n## Bolt\r\n", _DESK: "# desk\n"}
            expect(_moved(texts, 3)).to(equal({_SHOP: "# shop\r\n", _DESK: "# desk\n\n## Bolt\n"}))

    with context("with links in them"):
        with it("should have each lead where it led"):
            texts = {_SHOP: "# shop\n\n## Bolt\n\n[Till](#till) [Nut](#nut) [notes](notes.md) [web](https://a.b/c#d)\n\n## Nut\n\n## Till\n", _DESK: "# desk\n"}
            expect(_moved(texts, 3, 7)[_DESK]).to(contain("[Till](../../shop/.context/shop-model.md#till) [Nut](#nut) [notes](../../shop/.context/notes.md) [web](https://a.b/c#d)\n"))

    with context("of a name the other document has a card of already"):
        with it("should be linked by the number its heading has there, and the one that stays by its own"):
            texts = {_SHOP: "# shop\n\n## Bolt\n\n## Bolt\n\n[one](#bolt) [two](#bolt-1)\n", _DESK: "# desk\n\n## Bolt\n", "README.md": "[one](shop/.context/shop-model.md#bolt)\n"}
            moved = _moved(texts, 3, linking=("README.md",))
            expect(moved[_SHOP]).to(contain("[one](../../desk/.context/desk-model.md#bolt-1) [two](#bolt)\n"))
            expect(moved["README.md"]).to(equal("[one](desk/.context/desk-model.md#bolt-1)\n"))


with description("a class moved to another module, whose card others link to"):
    with before.all:
        cards = {_SHOP: "# shop\n\n## Till\n\n------\n+ bolt: [Bolt](#bolt)\n\n## Bolt\n\nFor a [Till](#till).\n", _DESK: "# desk\n"}
        self.project = EditedProject({**cards, "plan.md": "[Bolt](shop/.context/shop-model.md#bolt)\n", "shop/till.py": "class Till:\n    pass\n", "shop/bolt.py": "class Bolt:\n    pass\n", "desk/clerk.py": ""})
        self.project.call("ooad-class.move_to", file="shop/bolt.py", read_path="shop/bolt", to="desk")
        self.texts, self.difference = self.project.texts, self.project.differences

    with after.all:
        projects_closed()

    with it("should have each link to its card and in it lead where it led"):
        expect(self.texts[_SHOP]).to(contain("[Bolt](../../desk/.context/desk-model.md#bolt)"))
        expect(self.texts[_DESK]).to(contain("For a [Till](../../shop/.context/shop-model.md#till)."))
        expect(self.texts["plan.md"]).to(equal("[Bolt](desk/.context/desk-model.md#bolt)\n"))

    with it("should leave the graph as a fresh read of the files gives it"):
        expect(self.difference).to(be_empty)
