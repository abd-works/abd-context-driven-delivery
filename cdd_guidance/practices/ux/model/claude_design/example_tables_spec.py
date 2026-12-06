"""Mamba spec for the examples a story explorer class box shows, read from the knowledge graph: each class holds the
rows of its story's examples table, the table whose heading names the class, whether a step writes an example beside a
linked term or names it elsewhere, and a step group names the rows its steps observe."""

from expects import contain, equal, expect
from mamba import before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph reads
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.ux.model.claude_design.class_cards import ClassCards
from cdd_guidance.practices.ux.model.claude_design.example_tables import ExampleTables
from harness.graph.rule_fixture import RuleFixture

_DEVICE = "ddd:Entity:.context/domain-model.md:Device"

_DOMAIN_MODEL = """# Domain Model - Phones

## Phones | custom

### Device

#### Device <<Entity>>

A phone a customer holds.

------
+ model: Text
"""

_STORY_MAP = """# (E) Phones

## (S) Customer --> [Upgrade Device](../story_tests/upgrade_device_story.test.md)
"""

_DEVICE_TERM = "++[device](../.context/domain-model.md#device-entity)++"

_SCENARIOS = f"""## Story: Upgrade Device

### Examples

#### device

| device | example | model |
| --- | --- | --- |
| device | old phone | Pixel 3 |
| device | new phone | Pixel 9 |

### Behaviors

#### Scenario: Customer upgrades a device

*Given* the Customer holds a {_DEVICE_TERM} ++old phone++
*When* the Customer upgrades the {_DEVICE_TERM}
*Then* the {_DEVICE_TERM} is a ++new phone++
"""


with description("the examples of a class whose story names one of its table's rows away from a linked term") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {".context/domain-model.md": _DOMAIN_MODEL, ".context/story-map.md": _STORY_MAP,
                                             "story_tests/upgrade_device_story.test.md": _SCENARIOS}, beside=(Ddd,))
        graph = self.fixture.practice.reading.graph
        self.steps = StoryTree.of_graph(graph).every_step()
        self.tables = ExampleTables(ClassCards(graph).read(self.steps))
        self.rows = self.tables.shown()[_DEVICE]

    with it("should hold every row of the class's own table, the one written beside its term and the one written apart"):
        expect([row["n"] for row in self.rows]).to(equal(["old phone", "new phone"]))

    with it("should name the row a Then writes away from its term among the rows that Then names"):
        then = [step for step in self.steps if "new phone" in step.name]
        places = self.tables.named_by(then).get(_DEVICE, [])
        expect([self.rows[place]["n"] for place in places]).to(contain("new phone"))

    with it("should name only the rows the Then's own words say, not the Given's row it observes"):
        then = [step for step in self.steps if "new phone" in step.name]
        places = self.tables.named_by(then).get(_DEVICE, [])
        expect([self.rows[place]["n"] for place in places]).to(equal(["new phone"]))
