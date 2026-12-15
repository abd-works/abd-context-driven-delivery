"""SectionsInGraph. An edit of one section of a scenarios file or a thin slice, or of an epic's estimate, taken by the
session's knowledge graph once its lines were written: the section read again, and every node it still writes kept."""

from __future__ import annotations

from itertools import zip_longest
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.moved_in_graph import StoryMovedInGraph
from cdd_guidance.practices.stories.model.story_recording import StoryRecording

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.guidance.guidance import PracticeGuidance

    from cdd_guidance.practices.stories.model.story_map import Background, Example, Scenario, Story

# The relations a step and an example write as links, each with the one the node it leads to records it by.
_TERM_RELATIONS = {"names": "namedBy"}
_EXAMPLE_RELATIONS = {"demonstrates": "demonstratedThrough", "refersTo": ""}


class SectionsInGraph(StoryMovedInGraph):
    """*SectionsInGraph* is the *StoryMovedInGraph* that also takes an edit of a section: what a story or a scenario says
    of itself, its backgrounds, its steps' words and its examples, each as the file now reads, on the nodes the graph
    holds, so every link to one is kept."""

    def estimated(self, path: str, estimate: str) -> bool:
        """Give the epic at path, read from this file, its estimate, none when empty; whether the graph held it."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import ESTIMATE_FACT

        node = self._read_here(path)
        if node is None:
            return False
        self._fact_or_none(node, ESTIMATE_FACT, estimate)
        self._read_sections_of(self._file)
        return True

    def section_read_again(self, path: str, practice: PracticeGuidance) -> bool:
        """Take the story or scenario at path as its section of the file now reads; whether the graph held it and the
        file writes it, and so took the edit."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario

        read = self._as_read.story_map()
        found = self._as_read.part_at(read, path)
        node = self._read_here(path) or next(iter(self._held(path)), None)
        if found is None or node is None:
            return False
        recording = StoryRecording(read, practice, None)
        recording.held_as(found, node)
        with read.batch_schema_sync():
            changed = self._scenario_taken(node, found, recording) if isinstance(found, Scenario) else self._story_taken(node, found, recording)
        self._links_read_again(changed, practice)
        return self._took(node)

    def _scenario_taken(self, node: Node, found: Scenario, recording: StoryRecording) -> list[Node]:
        """Take found, the scenario as its section now reads, on node; the steps and examples whose links it may have
        changed."""
        self.fact_given(node, "is_outline", bool(found.is_outline))
        if hasattr(node, "is_outline"):
            node.is_outline = bool(found.is_outline)
        self._fact_or_none(node, "note", found.note)
        self._describe(node, found.description_text)
        given = self._backgrounds_taken(node, found.own_backgrounds(), recording, f"{found.parent.name}/{found.name}")
        steps = self._steps_taken(node, found, recording)
        return [*given, *steps, *self._examples_taken(node, list(found.examples.values()), recording, recording.span_of(found, self._file), found.parent)]

    def _story_taken(self, node: Node, found: Story, recording: StoryRecording) -> list[Node]:
        """Take found, the story as its section now reads, on node and on each other node at its path."""
        for each in self._held(node.path):
            self.fact_given(each, "front_matter", found.front_matter)
        self.given_notes(node.path, found.notes)
        backgrounds, held_in = found.backgrounds_recorded()
        given = self._backgrounds_taken(node, [background for background in backgrounds if background.steps], recording, node.name)
        examples = [example for background in backgrounds for example in background.examples.values()]
        lines = recording.background_span(backgrounds[0], held_in) if backgrounds else None
        taken = self._examples_taken(node, examples, recording, lines, found)
        for scenario in found.scenarios:
            self._uses_examples(scenario, recording, lines)
        return [*given, *taken]

    def _uses_examples(self, scenario: Scenario, recording: StoryRecording, lines) -> None:
        """Relate the graph's node of scenario to each example its story's table holds that it does not yet use."""
        node = self._read_here(self._as_read.path_of(scenario))
        if node is None:
            return
        used = {edge.child.name for edge in self._nodes.edge_index.from_parent("examples", node)}
        for background in scenario.backgrounds:
            for example in background.examples.values():
                if example.name not in used:
                    example.record_used_by(recording, node, lines, scenario.parent)

    def _backgrounds_taken(self, node: Node, backgrounds: list[Background], recording: StoryRecording, owned: str) -> list[Node]:
        """Record backgrounds, those the file now writes under node, in place of those the graph holds read from it, each
        given kept where a story test writes it; none changed when they say what the graph holds."""
        index = self._nodes.edge_index
        held = [edge.child for edge in index.from_parent("background", node) if edge.child.source is not None and edge.child.source.file == self._file]
        if [self._said_by(each) for each in held] == [(each.recorded_name, [step.recorded_name for top in each.steps for step in (top, *top.ands)]) for each in backgrounds]:
            return []
        written = {each.name: (self._written_elsewhere([each])[0], self._written_elsewhere(self._givens_of(each))) for each in held}
        self._drop([under for each in held for under in self._read_here_under(each)])
        taken = []
        for background in backgrounds:
            background.record(recording, self._file, node, owned)
            made = recording.node_of(background)
            steps = [recording.node_of(step) for top in background.steps for step in (top, *top.ands)]
            own, theirs = written.get(background.recorded_name, (None, []))
            self._keep_written_elsewhere([own, *theirs], [made, *steps])
            taken.extend(step for step in steps if step is not None)
            for step in background.steps:
                given = recording.node_of(step)
                if given is not None and given.type == "Given":
                    self._nodes.graph.edges.relate("given", made, given)
        return taken

    def _givens_of(self, background: Node) -> list[Node]:
        tops = [edge.child for edge in self._nodes.edge_index.from_parent("steps", background)]
        return [each for top in tops for each in (top, *self._chained_onto(top))]

    def _said_by(self, background: Node) -> tuple[str, list[str]]:
        return background.name, [step.name for step in self._givens_of(background)]

    def _steps_taken(self, node: Node, found: Scenario, recording: StoryRecording) -> list[Node]:
        """Record the steps of found again when one says other words than the graph holds, each in its place and written
        where it was (``steps_read_in_order``)."""
        tops = [edge.child for edge in self._nodes.edge_index.from_parent("steps", node)]
        held = [each.get_fact("written_text") or each.get_fact("text") for top in tops for each in (top, *self._chained_onto(top))]
        if held == [step.written_text for top in found.steps for step in (top, *top.ands)]:
            return []
        self.steps_read_in_order(node.path, [top.path for top in tops], recording.practice)
        return [each for edge in self._nodes.edge_index.from_parent("steps", node) for each in (edge.child, *self._chained_onto(edge.child))]

    def _examples_taken(self, node: Node, examples: list[Example], recording: StoryRecording, lines, story: Story) -> list[Node]:
        """Give each example the graph holds under node the row at its place among examples, those the file now writes,
        record each past them, and drop each the file writes no more; the nodes of those it writes."""
        index = self._nodes.edge_index
        held = [edge.child for edge in index.from_parent("examples", node) if index.direct_parent(edge.child) is node and edge.child.source is not None and edge.child.source.file == self._file]
        taken, left = [], []
        for each, example in zip_longest(held, examples):
            if example is None:
                left.append(each)
            elif each is None:
                example.record(recording, node, lines, story)
                taken.append(recording.node_of(example))
            else:
                self._example_given(each, example)
                taken.append(each)
        if left:
            self._drop(left)
        return [each for each in taken if each is not None]

    def _example_given(self, node: Node, example: Example) -> None:
        if example.recorded_name != node.name and not self._names.taken(node, example.recorded_name):
            self._names.call(node, example.recorded_name)
        self._row_given(node, example)
        # An example read from its table in this process works its links out from the row it was read from.
        if hasattr(node, "read_row"):
            node.read, node.read_row = example.read, dict(example.read_row)
            return
        for fact in ("heading_links", "example_links"):
            self._fact_or_none(node, fact, getattr(example, fact))

    def _links_read_again(self, nodes: list[Node], practice: PracticeGuidance) -> None:
        """Lead each of nodes, steps and examples whose lines the edit wrote, to the classes and examples they now
        link."""
        for node in nodes:
            for relation, back in (_EXAMPLE_RELATIONS if node.type == "Example" else _TERM_RELATIONS).items():
                self.links_given(node, relation, [], back)
        if nodes:
            practice.reading.linked_again(nodes)

    def related_stories(self, increment: Node, relation: str, paths: list[str]) -> bool:
        """Lead increment by relation to the stories at paths, in their order, and to no other; whether the graph held
        each."""
        stories = [self._nodes.node_at_path(path) for path in paths]
        if any(story is None for story in stories):
            return False
        self.links_given(increment, relation, stories)
        self._tree_placed_again()
        return True

    def delivers(self, increment: Node, paths: list[str]) -> bool:
        """Have increment deliver the stories at paths, in their order, and no other increment deliver one of them."""
        stories = {id(node) for node in (self._nodes.node_at_path(path) for path in paths) if node is not None}
        self._nodes.edge_index.drop(lambda edge: edge.kind == "stories" and edge.parent is not increment and id(edge.child) in stories)
        return self.related_stories(increment, "stories", paths)

    def _fact_or_none(self, node: Node, fact: str, value) -> None:
        """Give node value as fact, and no such fact when value is empty, as a read records it."""
        if value:
            self.fact_given(node, fact, value)
        elif fact in node.graph_facts:
            self.fact_given(node, fact, value)
        else:
            node.data.pop(fact, None)
            node.forget_rules()
