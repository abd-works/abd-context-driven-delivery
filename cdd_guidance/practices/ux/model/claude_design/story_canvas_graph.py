"""StoryCanvasGraph. The story map a design canvas draws, read from the Stories nodes of a knowledge graph, and what the
canvas asks the graph about each part it draws: the node it was drawn from, the screens it is shown on (``shownOn``),
where each story and scenario is written (the node's *Source*), and the class cards and example tables its steps open
(*ClassCards*, *ExampleTables*), so the canvas reads every link it shows from the graph's edges and never from the files
the graph was read from."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from cdd_guidance.practices.source_code.call_graph import CallGraph
from cdd_guidance.practices.stories.model.story_map import Background, Example, Scenario, Step, StepType, Story, StoryMap, StoryNode
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.ux.model.claude_design.class_cards import ClassCards
from cdd_guidance.practices.ux.model.claude_design.example_tables import ExampleTables

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node

    from cdd_guidance.practices.ux.model.nodes import Screen

SHOWN_ON = "shownOn"
"""The edge a story, scenario or step records to each screen or control it is shown on."""
_SCREEN = "Screen"
_ACTORS = "actors"
# The column of an example's row that names it, which the drawn example's row writes again from its name.
_NAMING_COLUMN = "example"


class StoryMapNotOnGraph(LookupError):
    """The knowledge graph holds no Stories practice, or no epic of one, to draw the story canvas from."""


class StoryCanvasGraph:
    """The Stories nodes of graph as a design canvas draws them. ``drawn_on(canvas)`` gives the canvas, a story map of
    the canvas's own format, the graph's epics, sub-epics, stories, backgrounds, scenarios, steps and outline rows, each
    from its node's name and saved facts, and keeps which node each drawn part came from, so the canvas asks this object,
    never the part, which screens show it and which classes its steps name."""

    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.tree = StoryTree.of_graph(graph)
        # Each drawn part, by its id, with the node it was drawn from; the part is kept so its id stays its own.
        self._nodes: Dict[int, Tuple[StoryNode, Node]] = {}

    def drawn_on(self, canvas: StoryMap) -> StoryMap:
        """canvas, holding the graph's story map; stops with *StoryMapNotOnGraph* when the graph holds no epic."""
        epics = self._top_epics()
        if not epics:
            raise StoryMapNotOnGraph("The knowledge graph holds no story map to draw the story canvas from: it reads no Stories "
                                     "practice, or the practice's root holds no story map and no story test.")
        for order, epic in enumerate(epics, start=1):
            canvas.epics.append(self._epic(canvas.epic_class, epic, order))
        return canvas

    def node_of(self, part: StoryNode) -> Optional[Node]:
        """The node part was drawn from; none for a part this object did not draw."""
        held = self._nodes.get(id(part))
        return held[1] if held is not None and held[0] is part else None

    def nodes_of(self, parts: List[StoryNode]) -> List[Node]:
        """The node each of parts was drawn from, leaving out a part this object did not draw."""
        return [node for node in (self.node_of(part) for part in parts) if node is not None]

    def shown_on(self, part: StoryNode, screens: List[Screen]) -> List[Screen]:
        """The screens among screens, the canvas's UX map, that part's node is shown on, through its ``shownOn`` edges:
        a screen it names, or the screen that holds a control it names, matched to the UX map's screen by its name."""
        node = self.node_of(part)
        if node is None:
            return []
        named = [self.graph.edges.nearest_of_type(edge.child, _SCREEN) for edge in self.graph.edges.from_parent(SHOWN_ON, node)]
        names = list(dict.fromkeys(screen.name for screen in named if screen is not None))
        return [screen for name in names for screen in screens if screen.name == name]

    def place_of(self, part: StoryNode) -> str:
        """Where part's node is written, as an absolute ``path:line``; empty for a part with no node or no file."""
        node = self.node_of(part)
        if node is None or node.source is None or not node.source.file:
            return ""
        file = (Path(self.tree.stories.in_graph.source_root) / node.source.file).resolve()
        return f"{file.as_posix()}:{node.source.start_line}"

    @cached_property
    def class_cards(self) -> ClassCards:
        """The class card of every class a step of the graph names or invokes, read once."""
        return ClassCards(self.graph).read(self.tree.every_step() if self.tree is not None else [])

    @cached_property
    def example_tables(self) -> ExampleTables:
        """The examples of every class a card shows, read once."""
        return ExampleTables(self.class_cards)

    def _top_epics(self) -> List[Node]:
        if self.tree is None:
            return []
        epics = self.tree.stories.in_graph.nodes("Epic")
        return [epic for epic in epics if not self._under_an_epic(epic)]

    def _under_an_epic(self, node: Node) -> bool:
        above = self.graph.edges.direct_parent(node)
        return above is not None and self.tree.is_epic(above)

    def _drawn(self, part: StoryNode, node: Node) -> StoryNode:
        self._nodes[id(part)] = (part, node)
        return part

    def _epic(self, epic_class: type, node: Node, order: int):
        epic = self._drawn(epic_class(node.name, order), node)
        for place, sub in enumerate(self.tree.sub_epics(node), start=1):
            epic.epics.append(self._epic(epic_class, sub, place))
        for place, story in enumerate(self.tree.stories_under(node), start=1):
            epic.stories.append(self._story(epic_class.story_class, story, place))
        return epic

    def _story(self, story_class: type, node: Node, order: int) -> Story:
        story = self._drawn(story_class(node.name, order), node)
        story.actors = list(node.get_fact(_ACTORS) or [])
        for background in self._below(node, "background"):
            story.backgrounds.append(self._background(story_class.background_class, background))
        for place, scenario in enumerate(self.tree.scenarios(node), start=1):
            story.scenarios.append(self._scenario(story_class.scenario_class, scenario, place))
        return story

    def _background(self, background_class: type, node: Node) -> Background:
        background = self._drawn(background_class(node.name), node)
        background.steps = self._steps(background_class.step_class, node)
        return background

    def _scenario(self, scenario_class: type, node: Node, order: int) -> Scenario:
        scenario = self._drawn(scenario_class(node.name, order), node)
        scenario.steps = self._steps(scenario_class.step_class, node)
        for example in self._below(node, "examples"):
            if example.get_fact("outline_row"):
                row = dict(example.get_fact("row") or {})
                row.pop(_NAMING_COLUMN, None)
                scenario.examples[example.name] = Example(example.name, row)
        return scenario

    def _steps(self, step_class: type, owner: Node) -> List[Step]:
        return [self._step(step_class, node, place) for place, node in enumerate(self.tree.steps(owner), start=1)]

    def _step(self, step_class: type, node: Node, order: int) -> Step:
        phase = self.tree.step_phase(node)
        step = self._drawn(step_class(self.tree.step_text(node), StepType(phase) if phase else None, order), node)
        step.keyword = str(node.get_fact("keyword") or "")
        step.call_graph = CallGraph().read(str(node.get_fact("realization") or ""))
        step.ands = [self._step(step_class, extra, place) for place, extra in enumerate(self._below(node, "ands"), start=1)]
        return step

    def _below(self, node: Node, kind: str) -> List[Node]:
        return [edge.child for edge in self.graph.edges.from_parent(kind, node)]

