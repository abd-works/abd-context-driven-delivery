"""OpenedSections. The edits of a story map written on the lines of one section of a file rather than on one node's own
lines: a story's or a scenario's section of its scenarios file, the estimate an epic carries on the story map, and an
increment's section of the thin slice."""

from __future__ import annotations

import os
from abc import abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.graph.opened_model import LinesEdit, OpenedModel
from harness.markdown.markdown import MarkdownText

from cdd_guidance.practices.stories.model.story_map_files import StoryMapFiles, is_story_map_file

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.markdown.section_lines import SectionLines
    from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines
    from cdd_guidance.practices.stories.model.opened_story_map import OpenedStoryMap
    from cdd_guidance.practices.stories.model.story_map import Background, Epic, Increment, Story, StoryMap, StoryNode


class OpenedSections(OpenedModel["StoryMap"]):
    """*OpenedSections* is what an *OpenedStoryMap* saves on the lines of a section: each edit changes the section's
    lines (*SectionLines*, *EpicLines*, *DeliveredLines*), every other line of the file left as it was, and the knowledge
    graph takes the section as it now reads (*SectionsInGraph*) with every node of it kept."""

    @property
    @abstractmethod
    def keeps_increments(self) -> bool:
        """Whether the file keeps increments, in the thin slice beside it."""

    def save_section(self, owner: StoryNode, change: Callable[[SectionLines], None]) -> StoryMap:
        """Save change, an edit of the lines owner, a story or a scenario, is written on in its scenarios file; answer
        the map as the graph then holds it. A story edited through the story map, which writes none of them, is edited
        in the scenarios file that holds it. Refused, every file as it was, when no scenarios file holds it or its lines
        do not write what the edit names."""
        # The markdown section's lines import the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.section_lines import SectionLines, SectionLinesRefused

        if is_story_map_file(self._path):
            holding = self._holding_of(owner)
            holding.save_section(holding.shown().part_with(owner.read_path), change)
            return self.shown()
        section = SectionLines(self._text_of(self._path), self._line_headed(owner))
        try:
            change(section)
        except SectionLinesRefused as refused:
            self._refused_off_own_lines(str(refused))
        return self._save_text(owner, self._path, section.text, lambda in_graph: in_graph.section_read_again(owner.read_path, self._practice))

    def naming_column(self, story: Story, example: str) -> str:
        """The column of story's own Examples table whose cell names example, one its scenarios share; empty when none
        does."""
        # The markdown section's lines import the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.section_lines import SectionLines

        return SectionLines(self._text_of(self._path), self._line_headed(story)).naming_of(example)

    def given_not_read(self, read_path: str) -> str:
        """What tells that a given of the background read_path names, or lies under, is written in marks its scenarios
        file is not read by (*GivenNotRead*), so the map holds no such background; empty when none is."""
        # The markdown section's lines and the story map's module import this one.
        from cdd_guidance.practices.stories.model.markdown.section_lines import SectionLines
        from cdd_guidance.practices.stories.model.story_map import Scenario, Story, StoryMapEditRefused

        under = [part for part in self._model.written_parts if isinstance(part, (Story, Scenario)) and read_path.startswith(f"{part.read_path}/")]
        owner = max(under, key=lambda part: len(part.read_path), default=None)
        if owner is None:
            return ""
        holding = self._scenarios_file_holding(owner) if is_story_map_file(self._path) else self
        if holding is None:
            return ""
        try:
            section = SectionLines(self._text_of(holding._path), holding._line_headed(owner))
        except StoryMapEditRefused:
            return ""
        unread = section.given_not_read(read_path[len(owner.read_path) + 1:].split("/")[0])
        return f"{holding.file} {unread.said}" if unread is not None else ""

    def save_notes(self, story: Story, notes: str) -> StoryMap:
        """Save notes as what story's scenarios file says under its heading, its Domain terms and Evidence among them
        (``save_described``)."""
        holding = self._holding_of(story)
        held = holding.shown().part_with(story.read_path)
        held.description_text = notes.strip()
        holding.save_described(held)
        return self.shown()

    def grounds_of(self, owner: StoryNode) -> list[Background]:
        """The backgrounds owner, a story or a scenario, starts from, as the scenarios file that holds it writes them;
        none for a story no scenarios file holds."""
        holding = self._scenarios_file_holding(owner) if is_story_map_file(self._path) else self
        return list(holding.shown().part_with(owner.read_path).backgrounds) if holding is not None else []

    def examples_shared_by(self, story: StoryNode) -> dict[str, dict]:
        """The examples the scenarios of story share, as the knowledge graph holds them under the story's node: each
        name beside the cells of its row, as a story test carries them."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Example

        index = self._practice.reading.in_graph.edge_index
        held = [edge.child for node in self._graph_nodes(story) for edge in index.from_parent("examples", node)]
        return {example.name: example.cells() for example in held if isinstance(example, Example)}

    def line_of_background(self, background: Background) -> int:
        """The line of its scenarios file that heads background."""
        node = next((node for node in self._graph_nodes(background) if node.source is not None and self._holds_own_lines(node.source.file)), None)
        if node is None:
            self._refused_off_own_lines(f"no scenarios file writes {background.name} under a heading")
        return node.source.start_line

    def parts_linking(self, path: str) -> list[StoryNode]:
        """Each step whose words link the example at path, and each example a cell of which does, as the knowledge graph
        holds them now, on the map of the scenarios file that writes it."""
        # The story map's module, which this links the examples of, imports this one.
        from cdd_guidance.practices.stories.model.example_links import ExampleLinks

        linking = ExampleLinks(self._practice.reading.story_tree).linking({path}).get(path, [])
        root = Path(self._practice.reading.in_graph.source_root)
        shown = {file: type(self)(root / file, self._session).shown() for file in dict.fromkeys(node.source.file for node in linking)}
        return [shown[node.source.file].part_with(node.path) for node in linking]

    def parts_linking(self, path: str) -> list[StoryNode]:
        """Each step whose words link the example at path, and each example a cell of which does, as the knowledge graph
        holds them now, on the map of the scenarios file that writes it."""
        # The examples' links import the recording of a story test, whose module imports this one.
        from cdd_guidance.practices.stories.model.example_links import ExampleLinks

        linking = ExampleLinks(self._practice.reading.story_tree).linking({path}).get(path, [])
        root = Path(self._practice.reading.in_graph.source_root)
        shown = {file: type(self)(root / file, self._session).shown() for file in dict.fromkeys(node.source.file for node in linking)}
        return [shown[node.source.file].part_with(node.path) for node in linking]

    def example_at(self, path: str) -> Node | None:
        """The example the knowledge graph holds at path, once it has read the files behind it; none when it holds none."""
        self._session.graph.reads.open_path(self._practice.key, path)
        node = self._practice.reading.in_graph.node_at_path(path)
        return node if node is not None and node.type == "Example" else None

    def target_of(self, path: str) -> str:
        """What a link in this file names the class at path by: the model document that writes it, from this file's folder,
        and the anchor of its heading there; path itself when it is written so, as a link to a class no model writes any
        more is. Refused when no model document writes a class at path."""
        if ".md#" in path:
            return path
        reading = self._practice.reading
        models = [model for model in (reading.domain_model, reading.object_model) if model is not None]
        node = next((node for model in models for node in model.in_graph.nodes_at_path(path) if node.source is not None and node.source.file.endswith(".md")), None)
        if node is None:
            self._refused_off_own_lines(f"no model document writes a class at {path}")
        document = (Path(node.practice.reading.in_graph.source_root) / node.source.file).resolve()
        section = next(each for each in MarkdownText(self._text_of(document)).sections() if each.start_line == node.source.start_line)
        return f"{Path(os.path.relpath(document, self._path.parent)).as_posix()}#{section.anchor}"

    def _holding_of(self, story: StoryNode) -> OpenedStoryMap:
        """The scenarios file that holds story: this one, or the one the map names for it; refused when none does."""
        holding = self._scenarios_file_holding(story) if is_story_map_file(self._path) else self
        if holding is None:
            self._refused_off_own_lines(f"no scenarios file holds {story.name}; add a scenario to it first")
        return holding

    def save_estimated(self, epic: Epic) -> StoryMap:
        """Save the estimate of epic, made on the map last shown, on its ``* approx ...`` line of the story map; answer
        the map as the graph then holds it."""
        # The markdown section's lines import the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.section_lines import EpicLines

        nodes = self._nodes_read_here(epic) if is_story_map_file(self._path) else []
        if not nodes:
            self._refused_off_own_lines("an epic's estimate is written on the story map")
        lines = EpicLines(self._text_of(self._path), nodes[0].source.start_line)
        lines.estimated(epic.estimate)
        self.text_taken = self._taken_from(self._path, lines.taken)
        return self._save_text(epic, self._path, lines.text, lambda in_graph: in_graph.estimated(epic.read_path, epic.estimate))

    def save_front_matter(self, story: Story, front_matter: str) -> StoryMap:
        """Save front_matter as the front matter of the scenarios file that holds story, which the first story of the
        file keeps; refused for another story of the file."""
        if is_story_map_file(self._path):
            holding = self._holding_of(story)
            holding.save_front_matter(holding.shown().part_with(story.read_path), front_matter)
            return self.shown()
        first = min(self._line_headed(each) for each in self._model.descendants.stories())
        if self._line_headed(story) != first:
            self._refused_off_own_lines(f"{self.file} keeps its front matter for its first story, not for {story.name}")
        # The markdown section's lines import the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.section_lines import with_front_matter

        text = with_front_matter(self._text_of(self._path), front_matter)
        return self._save_text(story, self._path, text, lambda in_graph: in_graph.section_read_again(story.read_path, self._practice))

    def save_retires(self, increment: Increment, taken_out: Story | None, put_in: Story | None) -> StoryMap:
        """Save increment retiring put_in, and no longer taken_out, either of them none, on its bullets of the thin
        slice."""
        return self._save_increment_section(
            increment,
            lambda lines: lines.retired(increment, taken_out.name if taken_out is not None else "", put_in.name if put_in is not None else ""),
            lambda in_graph, node: in_graph.related_stories(node, "retires", [story.read_path for story in increment.retires]),
        )

    def save_stories_ordered(self, increment: Increment, given: Story | None = None) -> StoryMap:
        """Save the stories increment delivers, changed or put in another order, on its bullets of the thin slice; given,
        the story the edit gives it, if any, is taken off every other increment."""
        names, known = [story.name for story in increment.stories], set(self._model.descendants.stories_by_name())
        return self._save_increment_section(
            increment,
            lambda lines: lines.ordered(increment, names, known, given.name if given is not None else ""),
            lambda in_graph, node: in_graph.delivers(node, [story.read_path for story in increment.stories], given.read_path if given is not None else ""),
        )

    def _save_increment_section(self, increment: Increment, change: Callable[[DeliveredLines], str | None], take: Callable) -> StoryMap:
        written, nodes = self._slice_written(change), self._increment_nodes(increment)
        if written is None or not nodes:
            self._refused_off_own_lines("the thin slice beside it writes no such increment")
        return self._save_on_own_lines(LinesEdit(increment, [], lambda lines, node: True, lambda in_graph: take(in_graph, nodes[0]), written))

    def _save_text(self, part: StoryNode, path: Path, text: str, take: Callable) -> StoryMap:
        """Write path as text and have the graph take it (take), which is told its *MovedInGraph*."""
        def write() -> bool:
            self._file_rewritten(path, text)
            return True

        return self._save_on_own_lines(LinesEdit(part, [], lambda lines, node: True, take, (path, write)))

    def _text_of(self, path: Path) -> str:
        return "".join(self._session.graph.file_texts.of(path))

    def _line_headed(self, owner: StoryNode) -> int:
        """The line of this scenarios file that heads owner, a story or a scenario: where its node is read from, else
        the heading the file names a story of the story map by."""
        read = [node.source.start_line for node in self._nodes_read_here(owner)]
        headed = [place.line for node in self._graph_nodes(owner) for place in self._practice.reading.headings_of(node) if place.file == self._file_in_graph]
        if not read and not headed:
            self._refused_off_own_lines(f"{self.file} names {owner.name} under no heading of its own")
        return (read or headed)[0]

    def _scenarios_file_holding(self, story: StoryNode) -> OpenedStoryMap | None:
        """The scenarios file the knowledge graph read story's scenarios from, such as its sub-epic's, as the map shown
        from the graph names it (``scenarios_files``), opened in the session; none when the graph read them from none.
        The story map shows none of the scenarios a scenarios file holds, so a scenario added through it belongs there."""
        held = [self._session.paths.path_named(file) for file in getattr(story, "scenarios_file_paths", [])]
        return next((type(self)(path, self._session) for path in held if not is_story_map_file(path) and path.resolve() != self._path), None)

    def _slice_written(self, change: Callable[[DeliveredLines], str | None], named: bool = False, path: Path | None = None) -> tuple[Path, Callable[[], bool]] | None:
        """The thin slice at path, the one beside the file when none is given, and the write of the text change makes of it, through the lines the knowledge
        graph keeps of the file (*NodeLines* ``rewrite_file`` on its File node), so the graph's nodes read from it below
        the change move with it, answering whether change made one; none when the file keeps no thin slice. What change
        takes out of a story's bullet is kept for the edit's answer (``text_taken``): each line that says more than the
        story's name, or, when named, each line."""
        # The thin slice's markdown imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines

        path = path or self._slice_path
        if path is None:
            return None

        def write() -> bool:
            lines = DeliveredLines(self._text_of(path))
            text = change(lines)
            if text is None:
                return False
            self.text_taken = self._taken_from(path, lines.taken if named else lines.words_taken)
            self._file_rewritten(path, text)
            return True

        return path, write

    def _taken_from(self, path: Path, taken: list[tuple]) -> str:
        """Each of taken, a line number and the line an edit took out of path, as the edit's answer says it."""
        return f"{self._session.paths.from_project(path)}: {'; '.join(f'line {number}, `{line.strip()}`' for number, line in taken)}" if taken else ""

    def _increment_nodes(self, increment: StoryNode) -> list[Node]:
        """The knowledge graph's node of increment read from the thin slice beside the file; none when it keeps none."""
        path = self._slice_path
        if path is None or self.refusal:
            return []
        file = self._named_in_graph(path)
        return [node for node in self._practice.reading.in_graph.nodes() if node.source is not None and node.source.file == file and node.type == "Increment" and node.name == increment.name][:1]

    @property
    def _slice_path(self) -> Path | None:
        """The thin slice beside the file, when it keeps one."""
        path = StoryMapFiles(self._path.parent).thin_slicing() if self.keeps_increments else None
        return path.resolve() if path is not None else None
