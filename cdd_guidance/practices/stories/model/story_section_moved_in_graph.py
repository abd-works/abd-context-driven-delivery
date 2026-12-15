"""StorySectionMovedInGraph: a story's section moved out of the scenarios file it shared with its sub-epic's other
stories into its own scenarios file (*StorySectionMoved*), taken into the knowledge graph in place, no file read again
(card c2d6d17c39bf, #183, as #185 asks of every move of story files)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.graph import WRITTEN_IN_FACT

from cdd_guidance.practices.stories.model.moved_in_graph import FileAsItReads, StoryMovedInGraph, code_kept, code_of
from cdd_guidance.practices.stories.model.said_otherwise import SAID_OTHERWISE_FACT

if TYPE_CHECKING:
    from cdd_guidance.practices.source_code import CodeBody
    from harness.graph.graph import Node, PracticeNodes
    from harness.guidance.guidance import PracticeGuidance

# The fact a story keeps each heading that names it in a file it is not read from, a file and a line.
_HEADED_IN_FACT = "headed_in"
# The fact a file's first story keeps of the front matter the file opens with.
_FRONT_MATTER_FACT = "front_matter"


class WrittenElsewhere:
    """*WrittenElsewhere* is where the nodes of a section moved from left, a scenarios file, to into, another or the same
    one, both named from the source root, are written besides, such as in their story tests, which the section's nodes,
    read again from into, keep, and the code their story tests give them."""

    def __init__(self, nodes: PracticeNodes, left: str, into: str) -> None:
        self._nodes = nodes
        self._left, self._into = left, into
        # The code its story test gives each step of, by its path, the section's nodes are asked for (``of``).
        self._code: dict[str, CodeBody] = {}

    def of(self, parts: list[Node]) -> dict[str, dict]:
        """By its path, where each of parts and each node under them read from left is written besides left, such
        as a scenario's block in a story test, as the graph holds it before they are dropped."""
        found: dict[str, dict] = {}
        pending = list(parts)
        while pending:
            node = pending.pop()
            places = {name: place for name, place in (node.data.get(WRITTEN_IN_FACT) or {}).items() if place and place[0] != self._left}
            # A second story test of a format that writes the node too, beside the one place kept for each format.
            again = [place for place in node.data.get(_HEADED_IN_FACT) or [] if place[0] != self._left]
            said_otherwise = node.data.get(SAID_OTHERWISE_FACT)
            held = found.setdefault(node.path, {}) if places or again or said_otherwise else {}
            if places:
                held[WRITTEN_IN_FACT] = {**held.get(WRITTEN_IN_FACT, {}), **places}
            if again:
                held[_HEADED_IN_FACT] = again
            if said_otherwise:
                held[SAID_OTHERWISE_FACT] = said_otherwise
            if held and not (code := code_of(node)).is_empty:
                self._code[node.path] = code
            pending.extend(child for child in self._nodes.edge_index.direct_children(node) if child.source is not None and child.source.file == self._left)
        return found

    def kept(self, elsewhere: dict[str, dict]) -> None:
        """Give each node read from into the places its node read from left was written at besides left, at its
        path, so a story test that writes a scenario or step keeps being written there."""
        for path, places in elsewhere.items():
            for node in self._nodes.nodes_at_path(path):
                if node.source is not None and node.source.file == self._into:
                    node.data.update({**places, WRITTEN_IN_FACT: {**(node.data.get(WRITTEN_IN_FACT) or {}), **places.get(WRITTEN_IN_FACT, {})}})
                    node.files_changed()
                    if path in self._code:
                        code_kept(node, self._code[path])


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
        self._elsewhere = WrittenElsewhere(nodes, self._shared, self._own)

    def made(self) -> bool:
        """Make the move; whether the graph held the story and took every scenario own writes."""
        story = next((node for node in self._nodes.nodes_at_path(self._story_path) if node.type == "Story"), None)
        if story is None:
            return False
        left = StoryMovedInGraph(self._nodes, self._shared)
        gone = {id(node): node for node in [*self._parts_read_from_shared(story), *self._examples_read_from_shared()]}
        elsewhere = self._elsewhere.of(list(gone.values()))
        for node in gone.values():
            if self._held_by_another(node, story, gone):
                self._nodes.edge_index.drop(lambda edge, node=node: edge.parent is story and edge.child is node)
            else:
                left._removed(node)
        self._headed_in_own(story)
        self._epic_headed_in_own()
        self._front_matter_given(story)
        recorded = self._recorded_from_own(story)
        self._elsewhere.kept(elsewhere)
        return recorded

    def _parts_read_from_shared(self, story: Node) -> list[Node]:
        """Each node story holds directly that was read from shared: its scenarios, its Background and its examples."""
        index = self._nodes.edge_index
        return [child for child in index.direct_children(story) if child.source is not None and child.source.file == self._shared]

    def _held_by_another(self, node: Node, story: Node, gone: dict[int, Node]) -> bool:
        """Whether a node other than story, and none of gone, those that leave with it, holds node, as an example of a
        table two stories of the shared file use."""
        return any(edge.child is node and edge.parent is not story and id(edge.parent) not in gone for edge in self._nodes.edge_index.of("examples"))

    def _examples_read_from_shared(self) -> list[Node]:
        return [node for path in sorted(self._examples) for node in self._nodes.nodes_at_path(path) if node.source is not None and node.source.file == self._shared]

    def _headed_in_own(self, story: Node) -> None:
        """Have story headed in own where it was headed in shared, as a read of own would place its heading."""
        headings = [[file, line] for file, line in story.get_fact(_HEADED_IN_FACT) or []]
        own, at = [self._own, self._own_line], next((at for at, heading in enumerate(headings) if heading[0] == self._shared), len(headings))
        story.set_fact(_HEADED_IN_FACT, [*headings[:at], own, *(heading for heading in headings[at:] if heading[0] != self._shared)])

    def _front_matter_given(self, story: Node) -> None:
        """Give what each of the two files opens with to the first story it heads now, as a read of it does: in own to
        story when it heads no other above it, and in shared to the one left first there."""
        # The story section's module imports the story map's, which imports this one.
        from cdd_guidance.practices.stories.model.story_section_moved import front_matter_of

        for file in (self._own, self._shared):
            headed = [(line, node) for node in self._nodes.nodes("Story") for held, line in node.data.get(_HEADED_IN_FACT) or [] if held == file]
            first = min(headed, key=lambda each: each[0] or 0)[1] if headed else None
            opening = self._nodes.graph.file_texts.of(Path(self._nodes.source_root) / file) if headed else []
            front = "\n".join(line.rstrip() for line in front_matter_of(list(opening))[0])
            given = StoryMovedInGraph(self._nodes, file)
            if first is not None and (first is story or front):
                given._fact_or_none(first, _FRONT_MATTER_FACT, front)
            if file == self._own and first is not story:
                given._fact_or_none(story, _FRONT_MATTER_FACT, "")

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
        Examples table (*Story* ``record_backgrounds``), its notes as own writes them, then each scenario, in order, as an addition of each is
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
        if part.notes != (story.get_fact("notes") or ""):
            # own is in another folder, so each domain term the notes link is reached by another path.
            added.given_notes(self._story_path, part.notes)
        scenarios = [path for each in read.written_parts if isinstance(each, Scenario) and (path := as_read.path_of(each)).startswith(f"{self._story_path}/")]
        taken = all(added.scenario_added(path, self._story_path, self._practice) for path in scenarios)
        # own's File node stands for the lines put in it, and the story counts its scenarios again, none of them too.
        added.kept_as_read([story])
        return taken
