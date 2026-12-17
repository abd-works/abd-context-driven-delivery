"""A story map recorded on a graph supplies rule-ready step and scenario fields."""

import sys
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from harness.graph.graph import Graph  # noqa: E402
from harness.graph.graph import Source  # noqa: E402
from cdd_guidance.practices.stories.model.story_recording import imported_modules_of  # noqa: E402
from cdd_guidance.practices.stories.model.story_map import NOT_ON_STORY_MAP, Epic, Scenario, Step, StepType, Story, StoryMap  # noqa: E402
from harness.graph.schema_edges import SchemaField  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402


def _scenario_of_three_steps(name: str) -> Scenario:
    """A scenario named name with a Given, a When and a Then."""
    scenario = Scenario(name)
    scenario.steps = [
        Step("cart has items", step_type=StepType.GIVEN, sequential_order=1),
        Step("customer checks out", step_type=StepType.WHEN, sequential_order=2),
        Step("order is placed", step_type=StepType.THEN, sequential_order=3),
    ]
    return scenario


with description("a story map recorded on a graph"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.tmp = SPEC_FOLDERS.temporary()
        self.root = Path(self.tmp.name)
        story = Story("Submit Order")
        scenario = Scenario("Happy path")
        scenario.steps = [
            Step("cart has items", step_type=StepType.GIVEN, sequential_order=1),
            Step("customer checks out", step_type=StepType.WHEN, sequential_order=2),
            Step("order is placed", step_type=StepType.THEN, sequential_order=3),
        ]
        scenario.steps[1].concepts = ["Cart"]
        story.scenarios = [scenario]
        model = StoryMap()
        epic = Epic("Place Orders", 1)
        epic.stories.append(story)
        model.epics.append(epic)
        graph = Graph()
        graph.reads.open(Path(str(self.root)))
        practice = graph.practices.named("stories")
        model.record(practice)
        self.practice = practice

    with it("should emit Given, When, and Then node types"):
        expect(self.practice.reading.in_graph.node_types).to(contain("Given", "When", "Then"))

    with it("should attach step payload with phase and concepts"):
        when_nodes = self.practice.reading.in_graph.nodes("When")
        expect(len(when_nodes)).to(equal(1))
        expect(when_nodes[0].get_fact("phase")).to(equal("when"))
        expect(when_nodes[0].get_fact("concepts")).to(contain("Cart"))

    with it("should wire scenario steps edges"):
        scenario = self.practice.reading.in_graph.nodes("Scenario")[0]
        steps = [
            edge.child
            for edge in self.practice.reading.in_graph.edge_index.of("steps")
            if edge.parent is scenario
        ]
        expect(len(steps)).to(equal(3))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()


class _FieldsAsked:
    """Each schema field asked whether a node records it while a story map is recorded, with the node it was asked of."""

    def __init__(self) -> None:
        self.asked: list[tuple[SchemaField, object]] = []
        self._links_from = SchemaField.links_from

    def __enter__(self) -> "_FieldsAsked":
        asked, links_from = self.asked, self._links_from

        def counted(field: SchemaField, owner: object) -> bool:
            asked.append((field, owner))
            return links_from(field, owner)

        SchemaField.links_from = counted
        return self

    def __exit__(self, *_: object) -> None:
        SchemaField.links_from = self._links_from


with description("a story map whose story holds many scenarios, recorded on a graph"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.tmp = SPEC_FOLDERS.temporary()
        story = Story("Submit Order")
        story.scenarios = [_scenario_of_three_steps(f"Order {number}") for number in range(40)]
        epic = Epic("Place Orders", 1)
        epic.stories.append(story)
        model = StoryMap()
        model.epics.append(epic)
        graph = Graph()
        graph.reads.open(Path(self.tmp.name))
        self.practice = graph.practices.named("stories")
        self.fields = graph.schema_edges.fields.fields
        with _FieldsAsked() as fields_asked:
            model.record(self.practice)
        self.asked = fields_asked.asked

    with after.each:
        self.tmp.cleanup()
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with it("should ask each schema field about each node at most once"):
        nodes = len(self.practice.reading.in_graph.nodes())
        expect(len(self.asked) <= nodes * len(self.fields)).to(equal(True))

    with it("should ask about a node only the schema fields its own type has"):
        expect(sum(1 for field, owner in self.asked if field.owner != owner.semantic_type())).to(equal(0))


with description("a merged story map whose two maps each hold a story a story test specifies"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.tmp = SPEC_FOLDERS.temporary()
        model = StoryMap()
        for order, file in enumerate(["story-map.md", "story-map.drawio"], start=1):
            story = Story("Submit Order")
            story.source = Source(file, 1, 1)
            # The markdown and the drawio of one map each hold the epic, so the story sits at one path in both.
            epic = Epic("Place Orders", order)
            epic.stories.append(story)
            model.epics.append(epic)
        read = Story("Submit Order")
        read.scenarios = [Scenario("Happy path")]
        model.test_scenarios.take([read], "tests/story_tests/place-orders/submit_order_story.test.ts")
        graph = Graph()
        graph.reads.open(Path(self.tmp.name))
        self.practice = graph.practices.named("stories")
        model.record(self.practice)

    with after.each:
        self.tmp.cleanup()
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with it("should record the story test's scenario under both stories"):
        scenario = self.practice.reading.in_graph.nodes("Scenario")[0]
        stories = [edge.parent for edge in self.practice.reading.in_graph.edge_index.of("scenarios") if edge.child is scenario]
        expect(len(stories)).to(equal(2))


with description("a sub-epic a story map writes, holding only a story its story test alone holds"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.tmp = SPEC_FOLDERS.temporary()
        root = Path(self.tmp.name)
        (root / ".context").mkdir()
        (root / ".context" / "story-map.md").write_text("# (E) Check Out\n\n## (E) Confirm Order\n", encoding="utf-8")
        epic = Epic("Check Out", 1)
        epic.source = Source(".context/story-map.md", 1, 1)
        sub_epic = Epic("Confirm Order", 1)
        sub_epic.source = Source(".context/story-map.md", 3, 3)
        epic.epics.append(sub_epic)
        story = Story("Cancel Order")
        story.source = Source("story_tests/check-out/confirm-order/confirm-order.story.ui.spec.ts", 1, 1)
        story.set_fact(NOT_ON_STORY_MAP, True)
        sub_epic.stories.append(story)
        model = StoryMap()
        model.epics.append(epic)
        graph = Graph()
        graph.reads.open(root)
        self.practice = graph.practices.named("stories")
        model.record(self.practice)

    with after.each:
        self.tmp.cleanup()
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with it("should record the sub-epic on the story map's heading"):
        sub_epic = self.practice.reading.in_graph.nodes("SubEpic")[0]
        expect((sub_epic.node_id, sub_epic.source.file, sub_epic.source.start_line)).to(equal(("stories:SubEpic:.context/check-out:Confirm Order", ".context/story-map.md", 3)))


def _imports_of(root: Path, file: str, text: str) -> dict:
    """The imported modules the Story node records for a story read from file, a story test holding text."""
    story = Story("Onboard Customer")
    story.source = Source(file, 1, 1)
    epic = Epic("Onboard", 1)
    epic.stories.append(story)
    model = StoryMap()
    model.epics.append(epic)
    model.sources.add(file, text)
    graph = Graph()
    graph.reads.open(Path(str(root)))
    practice = graph.practices.named("stories")
    model.record(practice)
    return practice.reading.in_graph.nodes("Story")[0].get_fact("imported_modules")


with description("a story read from a story test that imports its examples"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.tmp = SPEC_FOLDERS.temporary()
        self.root = Path(self.tmp.name)

    with after.each:
        self.tmp.cleanup()
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with context("that is TypeScript"):
        with it("should map each imported name to the module the import names"):
            text = 'import { validCustomer, lapsed as lapsedCustomer } from "./examples/customers.examples";\n'
            expect(_imports_of(self.root, "tests/onboard.story.shared.ts", text)).to(equal(
                {"validCustomer": "./examples/customers.examples", "lapsedCustomer": "./examples/customers.examples"}
            ))

    with context("that is Python"):
        with it("should map each imported name to its module as a folder path"):
            text = "from .examples.customers_examples import (\n    valid_customer,\n    lapsed as lapsed_customer,\n)\n"
            expect(_imports_of(self.root, "tests/onboard_story_test.py", text)).to(equal(
                {"valid_customer": "./examples/customers_examples", "lapsed_customer": "./examples/customers_examples"}
            ))



class _HeldFacts:
    """A node of the graph as a step reads its facts: each fact by its name, its own or the nearest ancestor's."""

    def __init__(self, **facts: object) -> None:
        self._facts = facts

    def get_fact(self, key: str, default: object = None) -> object:
        return self._facts.get(key, default)


with description("the modules a story test step imports"):
    with it("should be the names its story test imports each module as"):
        expect(imported_modules_of(_HeldFacts(imported_modules={"seed_cart": "sell_books.examples"}))).to(equal({"seed_cart": "sell_books.examples"}))

    with context("that the nearest node keeping imported modules is a Clean Engineering module above the story test"):
        with it("should be none, the module's list of import paths read as no names"):
            expect(imported_modules_of(_HeldFacts(imported_modules=["harness/graph", "space/session"]))).to(equal({}))


def _epic_holding_empty(name: str, line: int, sub_epic: str) -> Epic:
    """The epic called name, headed at line of the story map, holding an empty sub-epic called sub_epic on the next
    heading but one."""
    epic = Epic(name, 1)
    epic.source = Source(".context/story-map.md", line, line)
    held = Epic(sub_epic, 1)
    held.source = Source(".context/story-map.md", line + 2, line + 2)
    epic.epics.append(held)
    return epic


# Card d14c73431a2e: an empty sub-epic added under Deliver Work, named as one under Work In Session, was taken for it.
with description("two epics each holding an empty sub-epic of one name"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.tmp = SPEC_FOLDERS.temporary()
        root = Path(self.tmp.name)
        (root / ".context").mkdir()
        (root / ".context" / "story-map.md").write_text("# (E) Work In Session\n\n## (E) Test\n\n# (E) Deliver Work\n\n## (E) Test\n", encoding="utf-8")
        model = StoryMap()
        model.epics.extend([_epic_holding_empty("Work In Session", 1, "Test"), _epic_holding_empty("Deliver Work", 5, "Test")])
        graph = Graph()
        graph.reads.open(root)
        self.practice = graph.practices.named("stories")
        model.record(self.practice)

    with after.each:
        self.tmp.cleanup()
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with it("should record each sub-epic as a node of its own, under its own epic, on its own heading"):
        in_graph = self.practice.reading.in_graph
        held = sorted((in_graph.edge_index.direct_parent(node).name, node.source.start_line) for node in in_graph.nodes("SubEpic"))
        expect(held).to(equal([("Deliver Work", 7), ("Work In Session", 3)]))
