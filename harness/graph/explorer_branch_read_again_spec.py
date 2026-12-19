"""A node the explorer opens by its id, whose files the opening reads again: the read takes the node out and holds the
one now at its place, so the branch answers that node, found by the path the opened node had (path identity, never its
name), or none when no node is there now. Answering the node the read took out drew it at a path of its name alone with
no children, so the pane showed it empty (lead, 2026-12-19, card c03d9fe96bb4)."""


from expects import be_none, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, SCENARIOS, STORY, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

SCENARIO = f"{STORY}/add-one-book"


def _opened_after_rename(shop: Shop, renamed: str):
    """The paths of the entries the scenario Add one book's branch drew, then that scenario renamed renamed in its
    scenarios file, outside the graph, and its branch opened again by the id it was drawn by, as a pane that drew it
    asks: the opening reads the scenarios file again, as a refresh reads it."""
    graph = shop.graph
    in_graph = graph.practices.named("stories").reading.in_graph
    graph.explorer_branch(in_graph.node_at_path(STORY).node_id)
    held = in_graph.node_at_path(SCENARIO)
    drawn = [child.node.path for child in graph.explorer_branch(held.node_id).children]
    scenarios = shop.root / SCENARIOS
    scenarios.write_text(scenarios.read_text(encoding="utf-8").replace("Add one book", renamed), encoding="utf-8")
    graph.reads.open_viewed = lambda node: graph.reads.refresh([str(scenarios)], checks=False)
    return drawn, graph.explorer_branch(held.node_id)


def _shop() -> Shop:
    """The bookshop of only its story map and scenarios markdown, so the scenario is held from one file."""
    return Shop({MAP: FILES[MAP], SCENARIOS: FILES[SCENARIOS]}, chosen=())


with description("a node the explorer opens by its id, whose files the opening reads again") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with description("that holds it again at its place under another id"):
        with before.all:
            self.drawn, self.branch = _opened_after_rename(_shop(), "Add One Book")

        with it("should answer the node held at its path now"):
            expect((self.branch.node.path, self.branch.node.name)).to(equal((SCENARIO, "Add One Book")))

        with it("should answer the entries under it it was drawn with"):
            expect([child.node.path for child in self.branch.children]).to(equal(self.drawn))

    with description("that holds nothing at its place"):
        with before.all:
            _, self.branch = _opened_after_rename(_shop(), "Add a paper")

        with it("should answer none"):
            expect(self.branch).to(be_none)
