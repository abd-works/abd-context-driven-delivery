"""Mamba spec for an example whose table cell names an example of another table (example-cells-link-the-examples-they-name):
the cell writes that example's name as a link to its path on the knowledge graph, and the graph relates the two
examples by ``refersTo``, so the story explorer can show the example a cell names. Words that spell an example's name,
with no link, refer to nothing."""

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from harness.graph.rule_fixture import RuleFixture

from cdd_guidance.practices.stories.stories import Stories

_MAP = "# (E) Choose Lines\n## (S) Customer --> Apply Family Discount\n## (S) Customer --> View Cart\n"
_DISCOUNT = (
    "# Story: Apply Family Discount\n\n## Examples\n\n| example | from subscriptions |\n| --- | --- |\n"
    "| from three subscriptions | 3 |\n| from four subscriptions | 4 |\n\n"
    "#### Scenario: Earn the family discount\n\n*Given* the cart holds three subscriptions\n"
    "*When* the Customer views the cart\n*Then* the cart shows the family discount\n"
)
_LINKED = "++[from three subscriptions](#choose-lines/apply-family-discount/from-three-subscriptions)++"
_CART = (
    "# Story: View Cart\n\n#### Scenario Outline: See the cart\n\n*Given* the cart holds {cart}\n"
    "*When* the Customer views the cart\n*Then* the cart shows {family discount}\n\n#### Examples\n\n"
    "| example | cart | family discount |\n| --- | --- | --- |\n"
    f"| family of three | three lines | {_LINKED} |\n"
    "| family of four | four lines | ++from four subscriptions++ |\n"
    "| single | one line | no family discount |\n"
)
_FILES = {
    ".context/story-map.md": _MAP,
    "story_tests/choose-lines/apply-family-discount/apply_family_discount_story.test.md": _DISCOUNT,
    "story_tests/choose-lines/view-cart/view_cart_story.test.md": _CART,
}


def _referred(practice, name: str) -> list[str]:
    """The paths of the examples the example called name refers to."""
    example = next(node for node in practice.reading.in_graph.nodes("Example") if node.name == name)
    return [edge.child.path for edge in practice.reading.graph.edges.from_parent("refersTo", example)]


with description("an example whose table cell names an example of another table") as self:
    with before.all:
        self.practice = RuleFixture(Stories, _FILES).practice

    with context("that links the example's path"):
        with it("should refer to the example at that path"):
            expect(_referred(self.practice, "family of three")).to(equal(["choose-lines/apply-family-discount/from-three-subscriptions"]))

    with context("that only underlines the example's name"):
        with it("should refer to no example"):
            expect(_referred(self.practice, "family of four")).to(be_empty)

    with context("that names no example"):
        with it("should refer to no example"):
            expect(_referred(self.practice, "single")).to(be_empty)
