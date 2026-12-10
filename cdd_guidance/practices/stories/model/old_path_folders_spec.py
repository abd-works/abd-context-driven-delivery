from mamba import description, context, it
from expects import expect, equal

from harness.graph.change_log import NodeChange
from cdd_guidance.practices.stories.model.old_path_folders import RenamedStoryNodes

STORY = "cdd_guidance.practices.stories.model.story_map.Story"
EPIC = "cdd_guidance.practices.stories.model.story_map.Epic"


def _renamed(node_type: str, path: str, name: str, practice: str = "stories") -> NodeChange:
    return NodeChange(node_type, path, ".context/story-map.md", "rename", {"name": name}, practice=practice)


with description("the epics and stories a session's change log renamed"):
    with context("with a story renamed"):
        with it("should give its old path with the path its new name gives it"):
            renamed = RenamedStoryNodes([_renamed(STORY, "sell/fill-cart/add-book", "Add One Book")])
            expect(renamed.paths()).to(equal([("sell/fill-cart/add-book", "sell/fill-cart/add-one-book")]))

    with context("with a story renamed, then the sub-epic above it"):
        with it("should follow the story's old path to where the sub-epic's rename put it"):
            renamed = RenamedStoryNodes([_renamed(STORY, "sell/fill-cart/add-book", "Add One Book"), _renamed(EPIC, "sell/fill-cart", "Fill Basket")])
            expect(renamed.paths()).to(equal([("sell/fill-cart/add-book", "sell/fill-basket/add-one-book"), ("sell/fill-cart", "sell/fill-basket")]))

    with context("with a story renamed twice"):
        with it("should follow its first old path to its last name"):
            renamed = RenamedStoryNodes([_renamed(STORY, "sell/fill-cart/add-book", "Add One Book"), _renamed(STORY, "sell/fill-cart/add-one-book", "Add A Book")])
            expect(renamed.paths()).to(equal([("sell/fill-cart/add-book", "sell/fill-cart/add-a-book"), ("sell/fill-cart/add-one-book", "sell/fill-cart/add-a-book")]))

    with context("with a rename that keeps the node's path, and an edit that is no rename"):
        with it("should give neither"):
            changes = [_renamed(STORY, "sell/fill-cart/add-book", "add book"), NodeChange(STORY, "sell/fill-cart/add-book", ".context/story-map.md", "edit_description", {"text": "x"}, practice="stories")]
            expect(RenamedStoryNodes(changes).paths()).to(equal([]))

    with context("with a node of another practice renamed"):
        with it("should give none of it"):
            expect(RenamedStoryNodes([_renamed("cdd_guidance.practices.ddd.model.Aggregate", "shop/cart", "Basket", practice="ddd")]).paths()).to(equal([]))
