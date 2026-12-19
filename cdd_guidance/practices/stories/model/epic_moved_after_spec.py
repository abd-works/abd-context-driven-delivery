"""An epic moved after another through its tool, as a pane's drop after the last epic sends it: the node it moves after
is named by its file and path, and loaded as the epic it names (issue 302)."""

from expects import be_below, contain, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A second top epic above Sell Books, which the move puts last.
TWO_EPICS = FILES[MAP].replace("# (E) Sell Books", "# (E) Sell Gifts\n\n## (E) Wrap Gifts\n\n# (E) Sell Books")


with description("a top epic moved after the last top epic of its story map") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop({**FILES, MAP: TWO_EPICS})
        self.answered = self.shop.answer("epic.move_after", file=MAP, read_path="sell-gifts", other={"file": MAP, "read_path": "sell-books"})

    with after.all:
        self.made.remove()

    with it("should write it after that epic on the story map"):
        expect(self.shop.text(MAP).index("# (E) Sell Books")).to(be_below(self.shop.text(MAP).index("# (E) Sell Gifts")))

    with it("should keep its sub-epics under it"):
        expect(self.shop.text(MAP).split("# (E) Sell Gifts")[1]).to(contain("## (E) Wrap Gifts"))
