"""Mamba spec for the examples each step of a story map observes, as a graph refresh links them (defect #123): every
refresh links every step of the Stories graph, so finding the examples a step names must not test each step against
every example on the map."""

import time
from pathlib import Path
from tempfile import mkdtemp
from types import SimpleNamespace

from expects import be_below, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.modelled_areas import ExampleObservations

# A refresh links every step of the map whatever files it read, so linking a map this size has to stay well inside
# the time one unit example may take.
STEPS_ON_THE_MAP = 300
EXAMPLES_ON_THE_MAP = 300
LINKING_SECONDS = 0.05


def _node(name: str, file: str, line: int = 1, node_id: str = "") -> SimpleNamespace:
    return SimpleNamespace(name=name, node_id=node_id or f"stories:Example:{file}:{name}", source=SimpleNamespace(file=file, start_line=line, root=None))


class _Edges:
    def __init__(self) -> None:
        self.observed: list[tuple[str, str]] = []

    def relate(self, kind: str, step, example, facts) -> None:
        self.observed.append((step.name, example.name))

    def from_parent(self, kind: str, node) -> list:
        return []


class _StoryMap:
    """A story map of story files whose steps each name one example of their own file: step n of a file says
    ``a paid order n`` and its file holds the example ``paid_order_n`` beside every other file's examples."""

    def __init__(self, steps: int, examples: int) -> None:
        self._steps = [_node(f"step {n}", f"story_{n % 10}_story.test.py", n) for n in range(steps)]
        self._examples = [_node(f"paid_order_{n}", f"story_{n % 10}_story.test.py") for n in range(examples)]
        self.stories = SimpleNamespace(graph=SimpleNamespace(edges=_Edges()), in_graph=SimpleNamespace(source_root=mkdtemp()))

    def every_step(self) -> list:
        return self._steps

    def step_phase(self, step) -> str:
        return "when"

    def step_body(self, step) -> str:
        return f"When the customer pays a paid order {step.source.start_line}"

    def examples(self) -> list:
        return self._examples

    def scenario_of(self, step):
        return None


with description("the examples the steps of a story map observe") as self:
    with context("that is linked again by a graph refresh"):
        with before.each:
            self.story_map = _StoryMap(STEPS_ON_THE_MAP, EXAMPLES_ON_THE_MAP)
            started = time.perf_counter()
            ExampleObservations(self.story_map).link()
            self.seconds = time.perf_counter() - started

        with it("should have each step observe the example its own words name"):
            observed = sorted(self.story_map.stories.graph.edges.observed)
            expect(observed).to(equal(sorted((f"step {n}", f"paid_order_{n}") for n in range(STEPS_ON_THE_MAP))))

        with it("should link the whole map without testing each step against every example"):
            expect(self.seconds).to(be_below(LINKING_SECONDS))
