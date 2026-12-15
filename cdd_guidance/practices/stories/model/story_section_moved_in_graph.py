"""StorySectionMovedInGraph: a story's section moved out of the scenarios file it shared with its sub-epic's other
stories into its own scenarios file (*StorySectionMoved*), taken into the knowledge graph in place, no file read again
(card c2d6d17c39bf, #183, as #185 asks of every move of story files)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.graph import WRITTEN_IN_FACT

from cdd_guidance.practices.stories.model.moved_in_graph import FileAsItReads, StoryMovedInGraph

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes
    from harness.guidance.guidance import PracticeGuidance

# The fact a story keeps each heading that names it in a file it is not read from, a file and a line.
_HEADED_IN_FACT = "headed_in"


class StorySectionMovedInGraph:
    """*StorySectionMovedInGraph* is the move of the story held at story_path from shared, the scenarios file it shared,
    to own, its own scenarios file headed at own_line, both named from the practice's source root, made on the Stories
    nodes: each scenario of the story read from shared, and each example of a table that left it (``examples``, by
    path), dropped with what is under them; the story headed in own where it was headed in shared, and its epic where
    own writes a heading for it; and each scenario own writes recorded under the story, as a read of own records it."""

    def __init__(self, nodes: PracticeNodes, practice: PracticeGuidance, story_path: str, files: tuple[str, str, int], examples: set[str]) -> None:
        self._nodes = nodes
        self._practice = practice
        self._story_path = story_path
        self._shared, self._own, self._own_line = files
        self._examples = examples

    def made(self) -> bool:
        """Make the move; whether the graph held the story and took every scenario own writes."""
        story = next((node for node in self._nodes.nodes_at_path(self._story_path) if node.type == "Story"), None)
        if story is None:
            return False
        left = StoryMovedInGraph(self._nodes, self._shared)
        gone = {id(node): node for node in [*self._parts_read_from_shared(story), *self._examples_read_from_shared()]}
        elsewhere = self._written_elsewhere(list(gone.values()))
        for node in gone.values():
            if self._held_by_another(node, story):
                self._nodes.edge_index.drop(lambda edge, node=node: edge.parent is story and edge.child is node)
            else:
                left._removed(node)
        self._headed_in_own(story)
        self._epic_headed_in_own()
        recorded = self._recorded_from_own(story)
        self._kept_written_elsewhere(elsewhere)
        return recorded

    def _written_elsewhere(self, parts: list[Node]) -> dict[str, dict]:
        """By its path, where each of parts and each node under them read from shared is written besides shared, such
        as a scenario's block in a story test, as the graph holds it before they are dropped."""
        found: dict[str, dict] = {}
        pending = list(parts)
        while pending:
            node = pending.pop()
            places = {name: place for name, place in (node.data.get(WRITTEN_IN_FACT) or {}).items() if place and place[0] != self._shared}
            # A second story test of a format that writes the node too, beside the one place kept for each format.
            again = [place for place in node.data.get(_HEADED_IN_FACT) or [] if place[0] != self._shared]
            held = found.setdefault(node.path, {}) if places or again else {}
            if places:
                held[WRITTEN_IN_FACT] = {**held.get(WRITTEN_IN_FACT, {}), **places}
            if again:
                held[_HEADED_IN_FACT] = again
            pending.extend(child for child in self._nodes.edge_index.direct_children(node) if child.source is not None and child.source.file == self._shared)
        return found

    def _kept_written_elsewhere(self, elsewhere: dict[str, dict]) -> None:
        """Give each node read from own the places its node read from shared was written at besides shared, at its
        path, so a story test that writes a scenario or step keeps being written there."""
        for path, places in elsewhere.items():
            for node in self._nodes.nodes_at_path(path):
                if node.source is not None and node.source.file == self._own:
                    node.data.update({**places, WRITTEN_IN_FACT: {**(node.data.get(WRITTEN_IN_FACT) or {}), **places.get(WRITTEN_IN_FACT, {})}})
                    node.files_changed()

    def _parts_read_from_shared(self, story: Node) -> list[Node]:
        """Each node story holds directly that was read from shared: its scenarios, its Background and its examples."""
        index = self._nodes.edge_index
        return [child for child in index.direct_children(story) if child.source is not None and child.source.file == self._shared]

    def _held_by_another(self, node: Node, story: Node) -> bool:
        """Whether a node other than story holds node, as an example of a table two stories of the shared file use."""
        return any(edge.child is node and edge.parent is not story for edge in self._nodes.edge_index.of("examples"))

    def _examples_read_from_shared(self) -> list[Node]:
        return [node for path in sorted(self._examples) for node in self._nodes.nodes_at_path(path) if node.source is not None and node.source.file == self._shared]

    def _headed_in_own(self, story: Node) -> None:
        """Have story headed in own where it was headed in shared, as a read of own would place its heading."""
        headings = [[file, line] for file, line in story.get_fact(_HEADED_IN_FACT) or [] if file != self._shared]
        story.set_fact(_HEADED_IN_FACT, [*headings, [self._own, self._own_line]])

    def _epic_headed_in_own(self) -> None:
        """Have the epic or sub-epic own's first heading names (``# Sub-epic: Pay``) headed in own, as a read of own
        heads it once own heads a story: a file that headed none before the move headed no epic either, so a rename of
        the epic left its old name in own's heading (card 74c5be121f19)."""
        # The scenarios file's module imports the story map's, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownScenario
        from cdd_guidance.practices.stories.model.markdown.scenario_file import ScenarioFileReading
        from cdd_guidance.practices.stories.model.story_recording import EpicHeadings

        text = "".join(self._nodes.graph.file_texts.of(Path(self._nodes.source_root) / self._own))
        sections = ScenarioFileReading(text, self._own, MarkdownScenario).read()
        heading = next((section.tree_heading for section in sections if section.tree_heading is not None and section.tree_heading.path), None)
        if heading is not None:
            headings = EpicHeadings(self._nodes)
            for epic in headings.epics_at(heading.path):
                headings.give(epic, {self._own}, [[self._own, heading.line]])

    def _recorded_from_own(self, story: Node) -> bool:
        """Record under story what own writes of it, as a read of own records it: its Background and the examples of its
        Examples table (*Story* ``record_backgrounds``), then each scenario, in order, as an addition of each is
        recorded. Whether own writes the story and the graph took every scenario."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Scenario, Story
        from cdd_guidance.practices.stories.model.story_recording import StoryRecording

        as_read = FileAsItReads(self._nodes, self._own)
        read = as_read.story_map()
        # own may head other stories of the sub-epic before it, when the section was put in after them.
        part = next((each for each in read.written_parts if isinstance(each, Story) and as_read.path_of(each) == self._story_path), None)
        if part is None:
            return False
        with read.batch_schema_sync():
            part.record_backgrounds(StoryRecording(read, self._practice, None), story)
        added = StoryMovedInGraph(self._nodes, self._own)
        scenarios = [path for each in read.written_parts if isinstance(each, Scenario) and (path := as_read.path_of(each)).startswith(f"{self._story_path}/")]
        taken = all(added.scenario_added(path, self._story_path, self._practice) for path in scenarios)
        # own's File node stands for the lines put in it, and the story counts its scenarios again, none of them too.
        added.kept_as_read([story])
        return taken
