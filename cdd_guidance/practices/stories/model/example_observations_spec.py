"""Mamba spec for the examples each step of a story map observes, as a graph refresh links them (defect #123): every
refresh links every step of the Stories graph, so finding the examples a step links must not test each step against
every example on the map. A step observes an example only through an explicit link (requirement 8b): in markdown the
example's name is itself a link to the example's path (``[paid order](#shop/pay/pay-order/paid-order-1)``), and in code the step's body
reads the example's identifier, imported from the examples module. Words that spell an example's name, straight after
a domain term's link or anywhere else, link nothing."""

import time
from types import SimpleNamespace

from expects import be_below, be_empty, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.modelled_areas import ExampleObservations
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A refresh links every step of the map whatever files it read, so linking a map this size has to stay well inside
# the time one unit example may take.
STEPS_ON_THE_MAP = 300
EXAMPLES_ON_THE_MAP = 300
LINKING_SECONDS = 0.05
_ORDER_LINK = "[Order](../../.context/domain-model.md#order-aggregate-root-entity)"
_EXAMPLES_MODULE = "src/shop/order_examples"


class _Node(SimpleNamespace):
    """A node of the map, with the facts it saves with the graph: a step its words, links and all (``written_text``),
    the code its story test gives it (``body_text``) and the names its file imports (``imported_modules``)."""

    def get_fact(self, key: str):
        return self.facts.get(key)


def _step(n: int, written: str, body: str = "") -> _Node:
    file = f"story_{n % 10}_story.test.py"
    facts = {"written_text": written, "body_text": body, "imported_modules": {f"paid_order_{n}": _EXAMPLES_MODULE}}
    return _Node(name=f"step {n}", node_id=f"stories:Step:{file}:{n}", type="Step", facts=facts, source=SimpleNamespace(file=file, start_line=n, root=None))


def _example(n: int) -> _Node:
    """Example n, which an examples module declares as ``paid_order_n`` and markdown links at its path ``shop/pay/pay-order/paid-order-n``."""
    return _Node(name=f"paid_order_{n}", node_id=f"stories:Example:{n}", type="Example", identity="", facts={}, source=SimpleNamespace(file=f"{_EXAMPLES_MODULE}.py", start_line=1, root=None))


class _Edges:
    def __init__(self) -> None:
        self.observed: list[tuple[str, str]] = []

    def relate(self, kind: str, step, example, facts) -> None:
        self.observed.append((step.name, example.name))

    def from_parent(self, kind: str, node) -> list:
        return []


class _InGraph:
    def __init__(self, examples: list[_Node]) -> None:
        self.source_root = SPEC_FOLDERS.made()
        self._by_path = {f"shop/pay/pay-order/paid-order-{n}": example for n, example in enumerate(examples)}

    def node_at_path(self, path: str):
        return self._by_path.get(path)


class _StoryMap:
    """A story map whose step n says something of the Order's example n, and whose files each use every example: written
    says how step n writes it, and body what code its story test gives it."""

    def __init__(self, steps: int, examples: int, written, body=lambda n: "") -> None:
        self._steps = [_step(n, f"the customer pays {written(n)}", body(n)) for n in range(steps)]
        self._examples = [_example(n) for n in range(examples)]
        self.stories = SimpleNamespace(graph=SimpleNamespace(edges=_Edges()), in_graph=_InGraph(self._examples))

    def every_step(self) -> list:
        return self._steps

    def step_phase(self, step) -> str:
        return "when"

    def examples_by_file(self) -> dict:
        return {f"story_{n}_story.test.py": self._examples for n in range(10)}

    def scenario_of(self, step):
        return None


class _EveryStep:
    """A whole read, which links every step to the examples it observes."""

    def links_observations_of(self, step) -> bool:
        return True


_EVERY_STEP = _EveryStep()


def _observed(story_map: _StoryMap) -> list:
    return sorted(story_map.stories.graph.edges.observed)


def _each_step_and_its_example() -> list:
    return sorted((f"step {n}", f"paid_order_{n}") for n in range(STEPS_ON_THE_MAP))


with description("the examples the steps of a story map observe") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("whose markdown steps link each example's name to its path, linked again by a graph refresh"):
        with before.each:
            self.story_map = _StoryMap(STEPS_ON_THE_MAP, EXAMPLES_ON_THE_MAP, lambda n: f"{_ORDER_LINK} [paid order {n}](#shop/pay/pay-order/paid-order-{n})")
            started = time.perf_counter()
            ExampleObservations(self.story_map, _EVERY_STEP).link()
            self.seconds = time.perf_counter() - started

        with it("should have each step observe the example its link names"):
            expect(_observed(self.story_map)).to(equal(_each_step_and_its_example()))

        with it("should link the whole map without testing each step against every example"):
            expect(self.seconds).to(be_below(LINKING_SECONDS))

    with context("whose code steps read each example's identifier, imported from the examples module"):
        with before.each:
            self.story_map = _StoryMap(STEPS_ON_THE_MAP, EXAMPLES_ON_THE_MAP, lambda n: "an order", lambda n: f"orders.create(paid_order_{n}())")
            ExampleObservations(self.story_map, _EVERY_STEP).link()

        with it("should have each step observe the example its code reads"):
            expect(_observed(self.story_map)).to(equal(_each_step_and_its_example()))

    with context("whose code steps hold an example's identifier only in a comment or a string"):
        with before.each:
            self.story_map = _StoryMap(STEPS_ON_THE_MAP, EXAMPLES_ON_THE_MAP, lambda n: "an order", lambda n: f'# paid_order_{n}\nprint("paid_order_{n}")')
            ExampleObservations(self.story_map, _EVERY_STEP).link()

        with it("should have no step observe an example"):
            expect(self.story_map.stories.graph.edges.observed).to(be_empty)

    with context("whose steps write each example's name straight after the Order's link, with no link of its own"):
        with before.each:
            self.story_map = _StoryMap(STEPS_ON_THE_MAP, EXAMPLES_ON_THE_MAP, lambda n: f"{_ORDER_LINK} paid order {n}")
            ExampleObservations(self.story_map, _EVERY_STEP).link()

        with it("should have no step observe an example"):
            expect(self.story_map.stories.graph.edges.observed).to(be_empty)

    with context("whose steps spell each example's name in their words, with no link"):
        with before.each:
            self.story_map = _StoryMap(STEPS_ON_THE_MAP, EXAMPLES_ON_THE_MAP, lambda n: f"a paid_order_{n}")
            ExampleObservations(self.story_map, _EVERY_STEP).link()

        with it("should have no step observe an example"):
            expect(self.story_map.stories.graph.edges.observed).to(be_empty)

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
