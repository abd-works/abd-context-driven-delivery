"""A sub-epic added on the story map keeps the id its add answered once a story and its first scenario are added under it, and two sub-epics of
one name under two epics stay two nodes once each holds a story (card e7d17b341253): the page draws the added sub-epic
by the id the add answered, so an id the graph gives it again once it holds a story left the story and its scenarios
drawn under a node the graph no longer held, and gone from the Knowledge Graph."""

from expects import contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, Shop
from harness.agent_tools.tool_call import ToolCall
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A second top epic after Sell Books, whose sub-epic takes a name a sub-epic of Sell Books takes too.
TWO_EPICS = FILES[MAP] + "\n# (E) Sell Gifts\n\n## (E) Wrap Gifts\n"


def _made(answer: dict) -> dict:
    return answer["edits"][0]["made"][0]


def _added(shop: Shop, tool: str, read_path: str, name: str) -> dict:
    return shop.answer("graph.batch", edits=[{"tool": tool, "arguments": {"file": MAP, "read_path": read_path, "name": name}}])


def _sub_epics_named(shop: Shop, name: str) -> list:
    in_graph = shop.graph.practices.named("stories").reading.in_graph
    return sorted((node.path, node.node_id) for node in in_graph.nodes("SubEpic") if node.name == name)


with description("a sub-epic added on the story map, then a story under it and a scenario under that") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop({MAP: TWO_EPICS}, chosen=())
        self.sub_epic = _made(_added(self.shop, "epic.new_epic", "sell-books", "Gift Wrap"))
        self.story = _made(_added(self.shop, "epic.new_story", "sell-books/gift-wrap", "Choose Paper"))
        _added(self.shop, "story.new_scenario", "sell-books/gift-wrap/choose-paper", "Choose red paper")
        # The Knowledge Graph opens the sub-epic by the id the add answered, which reads the files below it.
        self.branch = ToolCall({}, self.shop.project).session.graph_branch(self.sub_epic["node"]["node_id"])

    with after.all:
        self.made.remove()

    with it("should hold the sub-epic under the id its add answered"):
        expect(_sub_epics_named(self.shop, "Gift Wrap")).to(equal([("sell-books/gift-wrap", self.sub_epic["node"]["node_id"])]))

    with it("should answer the story under that id"):
        expect(self.story["under"]).to(equal(self.sub_epic["node"]["node_id"]))

    with it("should open the sub-epic by that id at its place, its story under it"):
        expect((self.branch.node.path, [child.node.path for child in self.branch.children])).to(equal(("sell-books/gift-wrap", ["sell-books/gift-wrap/choose-paper"])))

    with it("should hold the sub-epic under that id once it is opened"):
        expect(_sub_epics_named(self.shop, "Gift Wrap")).to(equal([("sell-books/gift-wrap", self.sub_epic["node"]["node_id"])]))


with description("two sub-epics of one name added under two epics, each given a story") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop({MAP: TWO_EPICS}, chosen=())
        _added(self.shop, "epic.new_epic", "sell-books", "test")
        _added(self.shop, "epic.new_epic", "sell-gifts", "test")
        _added(self.shop, "epic.new_story", "sell-books/test", "Pick Book")
        _added(self.shop, "epic.new_story", "sell-gifts/test", "Pick Gift")

    with after.all:
        self.made.remove()

    with it("should hold two sub-epics, each under its own epic"):
        expect([path for path, _ in _sub_epics_named(self.shop, "test")]).to(equal(["sell-books/test", "sell-gifts/test"]))

    with it("should write each story under its own sub-epic on the story map"):
        expect(self.shop.text(MAP).split("# (E) Sell Gifts")[1]).to(contain("### (S) --> Pick Gift"))
