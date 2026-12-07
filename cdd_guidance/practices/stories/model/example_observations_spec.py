"""Mamba spec for the examples each step of a story map observes, as a graph refresh links them (defect #123): every
refresh links every step of the Stories graph, so finding the examples a step names must not test each step against
every example on the map. A step observes an example only through a link: the example named straight after a domain
term the step links to the model (pike-03), never by words of its text that happen to spell the example's name."""

import time
from tempfile import mkdtemp
from types import SimpleNamespace

from expects import be_below, be_empty, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.modelled_areas import ExampleObservations

# A refresh links every step of the map whatever files it read, so linking a map this size has to stay well inside
# the time one unit example may take.
STEPS_ON_THE_MAP = 300
EXAMPLES_ON_THE_MAP = 300
LINKING_SECONDS = 0.05
_ORDER_LINK = "[Order](../../.context/domain-model.md#order-aggregate-root-entity)"


class _Node(SimpleNamespace):
    """A node of the map: a step saves the words it writes, links and all, as its ``written_text``."""

    def get_fact(self, key: str):
        return self.written if key == "written_text" else None


def _node(name: str, file: str, line: int = 1, written: str = "") -> _Node:
    return _Node(name=name, node_id=f"stories:Example:{file}:{name}", written=written, source=SimpleNamespace(file=file, start_line=line, root=None))


class _Edges:
    def __init__(self) -> None:
        self.observed: list[tuple[str, str]] = []

    def relate(self, kind: str, step, example, facts) -> None:
        self.observed.append((step.name, example.name))

    def from_parent(self, kind: str, node) -> list:
        return []


class _StoryMap:
    """A story map of story files whose steps each name one example of their own file: step n of a file says
    ``a paid order n``, after a link to the Order when linked, and its file holds the example ``paid_order_n`` beside
    every other file's examples."""

    def __init__(self, steps: int, examples: int, linked: bool) -> None:
        said = (lambda n: f"{_ORDER_LINK} paid order {n}") if linked else (lambda n: f"a paid order {n}")
        self._steps = [_node(f"step {n}", f"story_{n % 10}_story.test.py", n, f"the customer pays {said(n)}") for n in range(steps)]
        self._examples = [_node(f"paid_order_{n}", f"story_{n % 10}_story.test.py") for n in range(examples)]
        self.stories = SimpleNamespace(graph=SimpleNamespace(edges=_Edges()), in_graph=SimpleNamespace(source_root=mkdtemp()))

    def every_step(self) -> list:
        return self._steps

    def step_phase(self, step) -> str:
        return "when"

    def examples_by_file(self) -> dict:
        by_file: dict = {}
        for example in self._examples:
            by_file.setdefault(example.source.file, []).append(example)
        return by_file

    def scenario_of(self, step):
        return None


with description("the examples the steps of a story map observe") as self:
    with context("whose steps link the Order and name its example after the link, linked again by a graph refresh"):
        with before.each:
            self.story_map = _StoryMap(STEPS_ON_THE_MAP, EXAMPLES_ON_THE_MAP, linked=True)
            started = time.perf_counter()
            ExampleObservations(self.story_map).link()
            self.seconds = time.perf_counter() - started

        with it("should have each step observe the example named after its link"):
            observed = sorted(self.story_map.stories.graph.edges.observed)
            expect(observed).to(equal(sorted((f"step {n}", f"paid_order_{n}") for n in range(STEPS_ON_THE_MAP))))

        with it("should link the whole map without testing each step against every example"):
            expect(self.seconds).to(be_below(LINKING_SECONDS))

    with context("whose steps spell each example's name in their words, with no link"):
        with before.each:
            self.story_map = _StoryMap(STEPS_ON_THE_MAP, EXAMPLES_ON_THE_MAP, linked=False)
            ExampleObservations(self.story_map).link()

        with it("should have no step observe an example"):
            expect(self.story_map.stories.graph.edges.observed).to(be_empty)
