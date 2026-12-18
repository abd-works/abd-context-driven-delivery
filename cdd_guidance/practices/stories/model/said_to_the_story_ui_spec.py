"""What a node of the story map sends a page beside its own facts, so the Story UI draws Python's decision and keeps no
copy of the rule: the keywords a step's line may open with, and which cells of an example's row take no new text
(card 1fdf43015170, P1 and P2 of the refactor's sorting)."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap

# Seed: one scenario whose second step has a step chained onto it.
SCENARIOS = """## Story: Add Book To Cart

### Behaviors

#### Scenario: One book

*Given* the cart is empty
*When* the Customer adds Tiny Tales
*And* the Customer adds it again
*Then* the cart holds Tiny Tales
"""

# Seed: an outline whose first table names each row in a column, and whose second names none, so each row is named
# by its place.
OUTLINE = """## Story: Add Book To Cart

### Behaviors

#### Scenario: Books added

*Given* the cart holds <held>
*When* the Customer adds <book>
*Then* the cart holds <count> books

##### Examples

| name | held | book | count |
| --- | --- | --- | --- |
| one more | Tiny Tales | Big Tales | 2 |

#### Scenario: Books counted

*Given* the cart holds <held>
*Then* the cart holds <count> books

##### Examples

| held | count |
| --- | --- |
| Tiny Tales | 1 |
"""


with description("a node of the story map as a page reads it"):
    with context("that is a step of its scenario"):
        with before.all:
            self.steps = MarkdownStoryMap().parse(SCENARIOS).descendants.stories()[0].scenarios[0].steps

        with it("should send Given, When and Then as the keywords its line may open with"):
            expect(self.steps[0].keywords_allowed).to(equal(["Given", "When", "Then"]))

        with context("and a step chained onto it"):
            with it("should send And and But as the keywords its line may open with"):
                expect(self.steps[1].ands[0].keywords_allowed).to(equal(["And", "But"]))

    with context("that is an example"):
        with before.all:
            self.scenarios = MarkdownStoryMap().parse(OUTLINE).descendants.stories()[0].scenarios

        with context("named by a cell of its row"):
            with it("should send no cell as read only"):
                expect(next(iter(self.scenarios[0].examples.values())).read_only_cells).to(equal([]))

        with context("named by its place in its table"):
            with it("should send the example cell its name is shown in as read only"):
                expect(next(iter(self.scenarios[1].examples.values())).read_only_cells).to(equal(["example"]))
