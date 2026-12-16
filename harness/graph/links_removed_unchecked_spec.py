"""A node at the far end of a link a removed node held counts as changed since the whole check: its file is not written,
and the edge to the removed node is gone, so nothing else tells its rules that what they read changed, and they kept
saying what the check found (card 79d402375658, from the review of card b87917ef2e1a)."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import ToolCall  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_DDD = "cdd_guidance.practices.ddd.model"
_SCENARIOS = "story_tests/sell-books/fill-cart/fill_cart_story.test.md"
_MODEL = ".context/domain-model.md"
_STORY = "sell-books/fill-cart/add-book-to-cart"
_FILES = {
    MAP_FILE: "# (E) Sell Books\n## (E) Fill Cart\n### (S) Customer --> Add Book To Cart\n",
    _MODEL: "# Domain Model\n\n## Ordering | custom\n\n### Cart\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n------\n+ cartId: CartId\n"
            "+ << composition >> lines: CartLine[]\n\n#### CartLine <<Value Object>>\n\n------\n+ quantity: int\n",
    _SCENARIOS: (
        "# Sub-epic: Fill Cart\n\n## Story: Add Book To Cart\n\n### Scenario: Add one book\n\n*Given* an empty cart\n"
        "*When* the Customer adds a book\n*Then* the cart holds one [CartLine](../../../.context/domain-model.md#cartline-value-object)\n"
    ),
}
_TOOLSETS = (f"{_DDD}.building_blocks:DomainClass", f"{_DDD}.nodes:Aggregate", f"{_DDD}.nodes:BoundedContext")


def statuses_of_cart_line(root: Path) -> set[str]:
    """Each status a rule the graph decides has on the CartLine class, as the explorer tree shows it: a rule a judge or a
    person decides only lists candidates, so it is said to prompt whatever a check found."""
    graph = ToolCall({}, root).session.graph
    in_graph = graph.practices.named("ddd").reading.in_graph
    graph.reads.open_path("ddd", "ordering/cart/cart-line")
    cart_line = next(node for node in in_graph.nodes_at_path("ordering/cart/cart-line"))
    return {rule.status for rule in graph.explorer_branch(cart_line.node_id).rules} - {"prompt"}


with description("a DDD class a removed step linked, after a whole check") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
        ToolCall({}, self.project.root).session.graph.reads.refreshed(["."], Path(self.project.root) / "whole.json")
        self.before = statuses_of_cart_line(self.project.root)
        self.project.call_from_chat("step.remove", file=_SCENARIOS, read_path=f"{_STORY}/add-one-book/step-3")
        self.after = statuses_of_cart_line(self.project.root)

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with it("should have been checked by the whole check before the removal"):
        expect((self.before - {"passing", "broken"}, bool(self.before))).to(equal((set(), True)))

    with it("should say its rules are not checked, never what the check found, once the step that linked it is removed"):
        expect(self.after).to(equal({"unchecked"}))
