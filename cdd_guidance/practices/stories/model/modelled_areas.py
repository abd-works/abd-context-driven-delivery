"""ExampleObservations and ModelledAreas. The examples each Then of the Stories graph observes, and the areas of the
story map a domain model or a class model is written for, which alone are held to those edges."""

from __future__ import annotations

from functools import cached_property
from typing import TYPE_CHECKING

from harness.graph.schema_conformance import EXEMPT_FACT

from cdd_guidance.practices.stories.model.step_lines import StepLines
from cdd_guidance.practices.stories.model.example_links import ExampleLinks

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.relinked_steps import RelinkedSteps
    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# The relationships the Stories schema requires of an example that lead to a model: what an example is held to only in
# an area a model is written for.
_EXAMPLE_MODEL_RELATIONSHIPS = ["demonstrates", "retrievedUsing"]
MODEL_WRITTEN_FACT = "model_written"
"""The fact on a Then that says a model is written for its area of the story map, which the rule
then-observes-an-example reads: only there must the Then observe an Example."""
# The fact an ``observes`` edge keeps when a Then observes its example through the Givens of its scenario or of its
# story's Background rather than through its own links: the name of each Given that names the example.
THROUGH_GIVENS_FACT = "through_givens"


class ExampleObservations:
    """The ``observes`` edges of the Stories practice: a step observes the examples it links explicitly (*ExampleLinks*):
    in markdown an example's name written as a link to its path (``[paid order](#fulfil-order/pack-orders/pack-order/paid-order)``), in code an
    identifier its body reads from the examples module. A Then also observes those its Givens, of its scenario and of
    its story's Background, link: the state whose outcome it observes. Words that spell an example's name link nothing.
    Each is read from what every step saves with the graph and from the graph's own edges, so it is the same whichever
    other practices the graph reads."""

    def __init__(self, tree: StoryTree, relinked: RelinkedSteps | None = None) -> None:
        """Over tree, relinked the steps a read links again; none for an edit, which names its own (``link_again``)."""
        self.tree = tree
        self.graph = tree.stories.graph
        self.lines = StepLines(tree)
        self._examples = ExampleLinks(tree)
        self._relinked = relinked

    def link(self) -> None:
        """Relate each step the read links again (*RelinkedSteps*) to the examples it observes, and each Then one of
        whose Givens it links again. An example a Then observes through its Givens alone keeps on its edge the name of
        each Given that names it (``through_givens``); one the step's own links name keeps none."""
        relinked = self._relinked
        every = relinked.links_every_observation
        under_givens = set() if every else self._thens_under_givens_kept_apart()
        for step in [step for step in self.tree.every_step() if self.tree.step_phase(step)]:
            if every or relinked.links_observations_of(step) or id(step) in under_givens:
                self._link_step(step)

    def link_again(self, steps: list["Node"]) -> None:
        """Relate each of steps, whose lines an edit just wrote, and each other step of their stories, since a Then
        observes through its Givens, to the examples it observes now, and to no other."""
        tree, index = self.tree, self.tree.stories.in_graph.edge_index
        stories = {id(story): story for story in map(tree.story_of, steps) if story is not None}.values()
        held = [step for story in stories for step in [*tree.background_steps(story), *(step for scenario in tree.scenarios(story) for step in tree.written_steps(scenario))]]
        for step in {id(step): step for step in [*steps, *held]}.values():
            index.drop_edges(index.from_parent("observes", step))
            if tree.step_phase(step):
                self._link_step(step)

    def _thens_under_givens_kept_apart(self) -> set[int]:
        """The Thens one of whose Givens the read links whatever it names: each Then of every scenario of the story of
        such a Given, found from the Givens down, since a Then observes through the Givens of its scenario and of its
        story's Background. Finding the Givens of every Then of every story instead took about 0.04 s of every refresh
        of Stories on this repository (card 6a49c46a2354)."""
        tree = self.tree
        found: set[int] = set()
        for given in self._relinked.kept_apart_nodes():
            if not tree.is_step(given) or tree.step_phase(given) != "given":
                continue
            story = tree.story_of(given)
            scenarios = tree.scenarios(story) if story is not None else [held for held in [tree.scenario_of(given)] if held is not None]
            for scenario in scenarios:
                found.update(id(step) for step in tree.written_steps(scenario) if tree.step_phase(step) == "then")
        return found

    def _link_step(self, step: "Node") -> None:
        own = self._examples.of(step)
        observed: dict[str, tuple["Node", list[str]]] = {example.node_id: (example, []) for example in own}
        for node_id, held in self._through_givens(step, own).items():
            observed.setdefault(node_id, held)
        for example, givens in observed.values():
            facts = {THROUGH_GIVENS_FACT: givens} if givens else {}
            self.graph.edges.relate("observes", step, example, {**self.lines.named_on(step, example), **facts})

    def _through_givens(self, step: "Node", own: list["Node"]) -> dict[str, tuple["Node", list[str]]]:
        """The examples a Then observes through its Givens alone, by id, each with the name of each Given that names it;
        a step that is no Then observes none that way."""
        if self.tree.step_phase(step) != "then":
            return {}
        found: dict[str, tuple["Node", list[str]]] = {}
        for given in self._givens_of(step):
            for example in self._examples.of(given):
                if example not in own:
                    found.setdefault(example.node_id, (example, []))[1].append(given.name)
        return found

    def _givens_of(self, step: "Node") -> list["Node"]:
        """The Given steps of the scenario step sits in and of its story's Background, with the steps chained onto
        them."""
        scenario = self.tree.scenario_of(step)
        if scenario is None:
            return []
        holders = [*self.tree.steps(scenario), *self.tree.background_steps(self.tree.story_of(scenario))]
        givens = [found for found in holders if self.tree.step_phase(found) == "given"]
        return [*givens, *(edge.child for given in givens for edge in self.graph.edges.from_parent("ands", given))]


class ModelledAreas:
    """The areas of the story map a model is written for. An area is the stories directly under one sub-epic or
    epic, with their scenarios, steps and examples; a story the map does not hold is an area of its own. A model is
    written for an area when the graph holds an edge from a step or an example of the area to a node of the domain
    model (DDD) or the class model (Clean Engineering): a step names the class a linked domain term leads to, a step
    invokes an operation, or an example demonstrates a class. Only there must a Then observe an Example
    (then-observes-an-example) and an example show a class and what retrieves it (the Stories schema)."""

    def __init__(self, tree: StoryTree) -> None:
        self.tree = tree
        self.stories = tree.stories
        self.graph = tree.stories.graph

    def record(self) -> None:
        """Say on each Then whether a model is written for its area, and on each example outside a modelled area that
        it is not held to the relationships that lead to a model. A fact is written only where it says something
        new, so a graph with no model keeps its Thens as they were read; a node a refresh kept, whose area is no longer
        what it was, lets go of the fact it held, as a node read anew holds none."""
        for node in self.stories.in_graph.nodes():
            if node.type == "Example":
                self._record(node, EXEMPT_FACT, [] if self._is_modelled(node) else _EXAMPLE_MODEL_RELATIONSHIPS)
            elif self.tree.is_step(node) and self.tree.step_phase(node) == "then":
                self._record(node, MODEL_WRITTEN_FACT, self._is_modelled(node))

    def _record(self, node: "Node", fact: str, held: list[str] | bool) -> None:
        if held:
            node.set_fact(fact, held)
        else:
            node.forget_fact(fact)

    def _is_modelled(self, node: "Node") -> bool:
        return self.tree.area_of(node) in self._modelled

    @cached_property
    def _modelled(self) -> set["Node"]:
        """The areas with an edge from one of their steps or examples to a node of a model."""
        models = [reading.practice for reading in (self.stories.domain_model, self.stories.object_model) if reading is not None]
        if not models:
            return set()
        joined = [edge.parent for edge in self.stories.in_graph.edge_index.of() if edge.child.practice in models]
        return {self.tree.area_of(node) for node in joined if node.type == "Example" or self.tree.is_step(node)}
