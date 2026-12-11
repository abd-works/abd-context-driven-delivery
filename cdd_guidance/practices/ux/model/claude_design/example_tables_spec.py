"""Mamba spec for the examples a story explorer class box shows, read only from the knowledge graph's edges: each class
holds the rows that demonstrate it, those of a table whose heading links the class as well as those a step writes
beside a linked term, never a table whose heading only says the class's name; and a step group names the rows its
steps observe themselves, not those a Then observes through its Givens."""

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

#### [device](../.context/domain-model.md#device-entity)

| device | example | model |
| --- | --- | --- |
| device | old phone | Pixel 3 |
| device | new phone | Pixel 9 |

#### Device

| device | example | model |
| --- | --- | --- |
| device | spare phone | Pixel 5 |

### Behaviors

#### Scenario: Customer upgrades a device

*Given* the Customer holds a {_DEVICE_TERM} ++[old phone](#upgrade-device/old-phone)++
*When* the Customer upgrades the {_DEVICE_TERM}
*Then* the Customer holds a {_DEVICE_TERM} ++[new phone](#upgrade-device/new-phone)++
"""


with description("the examples of a class whose steps name its table's rows straight after a linked term") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {".context/domain-model.md": _DOMAIN_MODEL, ".context/story-map.md": _STORY_MAP,
                                             "story_tests/upgrade_device_story.test.md": _SCENARIOS}, beside=(Ddd,))
        graph = self.fixture.practice.reading.graph
        self.steps = StoryTree.of_graph(graph).every_step()
        self.tables = ExampleTables(ClassCards(graph).read(self.steps))
        self.rows = self.tables.shown()[_DEVICE]

    with it("should hold every row of the table whose heading links the class, and none of a table whose heading only says its name"):
        expect([row["n"] for row in self.rows]).to(equal(["old phone", "new phone"]))

    with it("should name the row a Then writes straight after the term it links among the rows that Then names"):
        then = [step for step in self.steps if "new phone" in step.name]
        places = self.tables.named_by(then).get(_DEVICE, [])
        expect([self.rows[place]["n"] for place in places]).to(contain("new phone"))

    with it("should name only the rows the Then observes itself, not the Given's row it observes through its Givens"):
        then = [step for step in self.steps if "new phone" in step.name]
        places = self.tables.named_by(then).get(_DEVICE, [])
        expect([self.rows[place]["n"] for place in places]).to(equal(["new phone"]))


_MODEL = "ddd:Property:.context/domain-model.md:model:Device"


with description("the examples of a class whose rows' edges reach its members and whose table's heading links it") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {".context/domain-model.md": _DOMAIN_MODEL, ".context/story-map.md": _STORY_MAP,
                                             "story_tests/upgrade_device_story.test.md": _SCENARIOS}, beside=(Ddd,))
        graph = self.fixture.practice.reading.graph
        old_phone = [edge.child for edge in graph.edges.from_parent("demonstratedThrough", graph.node(_DEVICE)) if edge.child.name == "old phone"][0]
        graph.edges.relate("retrievedUsing", old_phone, graph.node(_MODEL))
        self.rows = ExampleTables(ClassCards(graph).read(StoryTree.of_graph(graph).every_step())).shown()[_DEVICE]

    with it("should give a row the members its example reads, by their node ids, as its retrievedUsing edges name them"):
        expect(self.rows[0]["u"]).to(equal([_MODEL]))

    with it("should give a row whose example reads no member none"):
        expect("u" in self.rows[1]).to(equal(False))

    with it("should give each row of a table whose heading links a class the key of that class's card"):
        expect([row.get("h") for row in self.rows]).to(equal([[_DEVICE], [_DEVICE]]))


# Card 786ec81ea814: a story's table of devices whose rows give their rationale, an outline whose Examples table is the
# outline's own runs (its first column's header links no class, a later one links the device), and an outline whose
# Examples table's first column's header links the device.
_RATIONALE_SCENARIOS = f"""## Story: Upgrade Device

### Examples

#### [device](../.context/domain-model.md#device-entity)

| device | example | rationale | model |
| --- | --- | --- | --- |
| device | old phone | A phone past its upgrade date | Pixel 3 |
| device | new phone |  | Pixel 9 |

### Behaviors

#### Scenario: Customer upgrades a device

*Given* the Customer holds a {_DEVICE_TERM} ++[old phone](#upgrade-device/old-phone)++
*When* the Customer upgrades the {_DEVICE_TERM}
*Then* the Customer holds a {_DEVICE_TERM} ++[new phone](#upgrade-device/new-phone)++

#### Scenario Outline: Customer trades in a device

*Given* the Customer holds a {_DEVICE_TERM} {{model}}
*When* the Customer trades in the {_DEVICE_TERM}
*Then* the Customer is paid {{payout}}

#### Examples

| example | [device](../.context/domain-model.md#device-entity) | model | payout |
| --- | --- | --- | --- |
| cracked phone | device | Pixel 4 | 50 |

#### Scenario Outline: Customer returns a device

*Given* the Customer holds a {_DEVICE_TERM} {{model}}
*When* the Customer returns the {_DEVICE_TERM}
*Then* the Customer holds no {_DEVICE_TERM}

#### Examples

| [device](../.context/domain-model.md#device-entity) | example | rationale | model |
| --- | --- | --- | --- |
| device | unopened phone | A phone still in its box | Pixel 8 |
"""


def _path_of_scenario(graph, name: str) -> str:
    """The path of the scenario called name, as the explorer names it."""
    return next(node.path for node in graph.practices.named("stories").reading.in_graph.nodes() if node.name == name and "Scenario" in node.type)


with description("the examples of a class whose tables give each row's rationale, among outlines of their own") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, {".context/domain-model.md": _DOMAIN_MODEL, ".context/story-map.md": _STORY_MAP,
                                             "story_tests/upgrade_device_story.test.md": _RATIONALE_SCENARIOS}, beside=(Ddd,))
        self.graph = self.fixture.practice.reading.graph
        self.rows = ExampleTables(ClassCards(self.graph).read(StoryTree.of_graph(self.graph).every_step())).shown()[_DEVICE]

    with it("should hold only the rows of the tables that are the device's examples, not an outline's runs"):
        expect([row["n"] for row in self.rows]).to(equal(["old phone", "new phone", "unopened phone"]))

    with it("should label each row by its rationale, else by its name"):
        expect([row["r"] for row in self.rows]).to(equal(["A phone past its upgrade date", "new phone", "A phone still in its box"]))

    with it("should leave the rationale and example columns out of the columns it shows beside the label"):
        expect([row["c"] for row in self.rows]).to(equal([["device", "model"], ["device", "model"], ["device", "model"]]))

    with it("should give each row the path of each scenario that validates it: one whose step links it, or the outline it is a run of"):
        upgrades = _path_of_scenario(self.graph, "Customer upgrades a device")
        returns = _path_of_scenario(self.graph, "Customer returns a device")
        expect([row["s"] for row in self.rows]).to(equal([[upgrades], [upgrades], [returns]]))

    with it("should title each row's table by the story or outline it is written in"):
        expect([row["t"] for row in self.rows]).to(equal(["Upgrade Device", "Upgrade Device", "Customer returns a device"]))
