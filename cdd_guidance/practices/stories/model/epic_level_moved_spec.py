"""An epic moved to another level of the story map, a sub-epic to the top or a top epic under another: the graph holds it
as a node of its new level, by the type and id a fresh read of the files gives it, so a page shows it as what it now is
and its menu names its kind (card d0a4d2f67de2: a sub-epic moved to the top was still held as stories:SubEpic:...)."""

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import EPIC, FILES, MAP, Shop
from cdd_guidance.practices.stories.model.fixtures.moved_in_bookshop import Moved
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A second top epic, holding a sub-epic, which the bookshop's other top epic, Sell Books, can be moved before or under.
KEEP = {MAP: f"{FILES[MAP]}\n# (E) Keep Books\n\n## (E) Shelve Books\n\n### (S) Clerk --> Shelve A Book\n"}


def _epics(shop: Shop) -> list[tuple[str, str, str]]:
    """Each epic and sub-epic the graph holds, by its path, its type and its id."""
    shop.said_by_the_graph()
    stories = shop.graph.practices.named("stories").reading.in_graph
    return sorted((node.path, node.type, node.node_id) for node in stories.nodes() if node.type in ("Epic", "SubEpic"))


def _of_moved(moved: Moved) -> list[list[tuple[str, str, str]]]:
    return [_epics(moved.shop), _epics(Shop.read_again_from(moved.shop))]


with description("an epic moved to another level of the story map") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("a sub-epic moved before a top epic"):
        with before.all:
            self.held, self.fresh = _of_moved(Moved(f"{EPIC}/check-out", EPIC, KEEP, "epic.move_before"))

        with it("should be held as a top epic, by the type and id a fresh read gives it"):
            expect(self.held).to(equal(self.fresh))

    with context("a top epic moved under another top epic"):
        with before.all:
            self.held, self.fresh = _of_moved(Moved("keep-books", EPIC, KEEP, "epic.move_under"))

        with it("should be held as a sub-epic, by the type and id a fresh read gives it"):
            expect(self.held).to(equal(self.fresh))

    with context("a top epic moved before a sub-epic"):
        with before.all:
            self.held, self.fresh = _of_moved(Moved("keep-books", f"{EPIC}/check-out", KEEP, "epic.move_before"))

        with it("should be held as a sub-epic, by the type and id a fresh read gives it"):
            expect(self.held).to(equal(self.fresh))
