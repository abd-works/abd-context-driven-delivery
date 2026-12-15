"""GraphStoryParts. The scenarios, backgrounds, steps and example rows a view of the knowledge graph's Stories nodes
shows, each made from its node's name and own facts in the classes of one story map format, and the node each part was
made from: what the Story UI's map (*GraphStoryMap*) and the design canvas (*StoryCanvasGraph*) both draw."""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Tuple, TypeVar

from cdd_guidance.practices.source_code.call_graph import CallGraph
from cdd_guidance.practices.stories.model.example_links import written_by
from cdd_guidance.practices.stories.model.story_map import FIXTURE_FACT, NOTE_FACT, Background, Example, Scenario, Step, StepType, Story, StoryNode

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_tree import StoryTree

Part = TypeVar("Part", bound=StoryNode)

# The fact a story node keeps of what is written about it under its heading.
_DESCRIPTION_FACT = "description_text"
_NOTES_FACT = "notes"
_FRONT_MATTER_FACT = "front_matter"
_TERM_TARGETS_FACT = "term_targets"


class GraphStoryParts:
    """The parts of the story map the Stories nodes of tree hold, made in the classes story_class, a format's story,
    names for its scenarios and backgrounds and theirs for their steps. Each part says what its own node's facts say,
    never a fact of a node above it, since a description or a row is no node's but its own; and each part made is kept
    with its node (``node_of``), so a view asks this object, never the part, where the part came from."""

    def __init__(self, tree: StoryTree, story_class: type = Story) -> None:
        self.tree = tree
        self._story_class = story_class
        # Each part made, by its id, with the node it was made from; the part is kept so its id stays its own.
        self._nodes: Dict[int, Tuple[StoryNode, Node]] = {}

    def made(self, part: Part, node: Node) -> Part:
        """part, made from node and kept with it, carrying node's id and saying the description node keeps, and a
        story the notes and front matter its node keeps."""
        part.description_text = str(node.facts.get(_DESCRIPTION_FACT) or "")
        # The part is the node in another shape, so it carries the node's id, which a view drawn from the part, such as
        # the story explorer, names the node by.
        part.node_id = node.node_id
        # Where the graph holds the node (``Node.path``), which an edit that renames or moves the part finds it by.
        part.read_path = node.path
        if isinstance(part, Story):
            part.notes = str(node.facts.get(_NOTES_FACT) or "")
            part.term_targets = dict(node.facts.get(_TERM_TARGETS_FACT) or {})
            part.front_matter = str(node.facts.get(_FRONT_MATTER_FACT) or "")
        self._nodes[id(part)] = (part, node)
        return part

    def node_of(self, part: StoryNode) -> Optional[Node]:
        """The node part was made from; none for a part this object did not make."""
        held = self._nodes.get(id(part))
        return held[1] if held is not None and held[0] is part else None

    def scenario(self, node: Node, order: int) -> Scenario:
        """The scenario node is, at order among its story's, with its steps and its outline's own example rows."""
        scenario_class = self._story_class.scenario_class
        scenario = self.made(scenario_class(node.name, order), node)
        scenario.is_outline = bool(node.facts.get("is_outline"))
        scenario.note = str(node.facts.get(NOTE_FACT) or "")
        scenario.backgrounds = self.backgrounds(node)
        scenario.steps = self._steps(scenario_class.step_class, node)
        for edge in self.tree.stories.graph.edges.from_parent("examples", node):
            if edge.child.facts.get("outline_row"):
                scenario.examples[edge.child.name] = self._example(edge.child)
        return scenario

    def shared_examples(self, node: Node) -> List[Example]:
        """The examples the scenarios of the story node is share: the rows of the story's own Examples tables."""
        index = self.tree.stories.graph.edges
        return [self._example(edge.child) for edge in index.from_parent("examples", node) if index.direct_parent(edge.child) is node]

    def backgrounds(self, node: Node) -> List[Background]:
        """The backgrounds the story or scenario node is starts from, in their order."""
        return [self.background(edge.child) for edge in self.tree.stories.graph.edges.from_parent("background", node)]

    def background(self, node: Node) -> Background:
        """The background node is, with its steps."""
        background_class = self._story_class.background_class
        background = self.made(background_class(node.name), node)
        background.steps = self._steps(background_class.step_class, node)
        return background

    def _steps(self, step_class: type, owner: Node) -> List[Step]:
        return [self._step(step_class, node, place) for place, node in enumerate(self.tree.steps(owner), start=1)]

    def _step(self, step_class: type, node: Node, order: int) -> Step:
        phase = self.tree.step_phase(node)
        step = self.made(step_class(_text_as_written(node, self.tree.step_text(node)), StepType(phase) if phase else None, order), node)
        step.keyword = str(node.facts.get("keyword") or "")
        step.call_graph = CallGraph().read(str(node.facts.get("realization") or ""))
        chained = self.tree.stories.graph.edges.from_parent("ands", node)
        step.ands = [self._step(step_class, edge.child, place) for place, edge in enumerate(chained, start=1)]
        return step

    def _example(self, node: Node) -> Example:
        """The example row node is, holding the row it saved, which is the row its table writes (``Example.row``): a
        column of it names the example, so its table writes it again as it was saved. A row its table names by its place
        keeps only the cells its table writes, so the `example` column its row shows is not taken for one of them."""
        row = dict(node.facts.get("row") or {})
        if node.facts.get("named_by_its_place"):
            row.pop("example", None)
        example = self.made(Example(node.name, row), node)
        example.is_fixture = bool(node.facts.get(FIXTURE_FACT))
        return example


def _text_as_written(step: "Node", words: str) -> str:
    """A step's words with the links they carry (``written_by``), as a Step's text holds them; words, the step's own
    words after its keyword, when the step saved no linked text."""
    return written_by(step) if step.get_fact("written_text") else words
