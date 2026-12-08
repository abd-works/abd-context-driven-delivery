"""StoriesReadAgain. What a refresh of story tests and scenarios files reads again when the story map is not among
them: only the files of the stories those files write. A story takes its place from the story map and its scenarios from
its story tests, so a refresh that leaves the map alone keeps every epic and story node and reads again the parts of the
stories the changed files write, from all the files those stories are written in, and nothing of any other story. Clean
Engineering then reads again no story test nobody changed, and the steps of every other story keep their links."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Iterable

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownScenario
from cdd_guidance.practices.stories.model.markdown.scenario_file import ScenarioFileReading
from cdd_guidance.practices.stories.model.story_map import CODE_FILE_FACT, HEADED_IN_FACT
from cdd_guidance.practices.stories.model.story_map_files import STORY_GRAPH_FILE, THIN_SLICING_FILES, is_story_map_file

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

# The node types the story map writes, which a refresh of story tests alone never drops.
_MAP_TYPES = ("Epic", "SubEpic", "Story", "Increment")
# The node types that hold no part of a story: the practice's root and the file nodes.
_UNHELD_TYPES = ("Practice", "File")


class StoriesReadAgain:
    """The Stories files one refresh reads again, worked out from the graph as it holds the stories before the refresh
    drops anything."""

    def __init__(self, reading: "PracticeReading") -> None:
        self._reading = reading
        self._in_graph = reading.in_graph
        self._root = Path(self._in_graph.source_root).resolve()

    def files_with(self, files: list[Path]) -> list[Path] | None:
        """The files a refresh of files reads with them, when each is a story test or scenarios file that is there and
        every story it writes is one the story map holds: every file a part of those stories was read from, and of every
        story written in one of those files too. None when the refresh reads every story file again: a story map, a thin
        slice or a saved story graph among files, a file that is gone, a file no story type or Stories format reads, such
        as a story test's server tier in TypeScript, a story the map does not hold, or a story only a story test holds,
        whose node and epics that file itself gives."""
        if not files or any(self._read_with_the_map(path) for path in files):
            return None
        story_files = self._reading.practice.story_files(self._root)
        if any(story_files.reader_of(path) is None and self._reading.practice.formats.reading(path) is None for path in files):
            return None
        mapped = self._stories_on_a_map()
        named = self._story_names_in(files, story_files)
        if not named <= mapped.keys():
            return None
        parts = self._parts_by_story()
        written = {self._relative(path) for path in files}
        stories = {id(story): story for name in named for story in mapped[name]}
        stories.update((id(story), story) for story, held in parts.values() if held & written)
        stories.update((id(story), story) for story in self._headed_in(written))
        read = self._closed_over(stories, parts) | written
        if any(node.type in _MAP_TYPES for node in self._in_graph.nodes() if node.source.file in read):
            return None
        return sorted(self._root / file for file in read)

    def reads_stories_alone(self, named: Iterable[Path]) -> bool:
        """Whether a read of named, the files a refresh reads, reads the parts of some stories onto the story nodes the
        graph holds: no story map, thin slice or saved story graph is among them, and the graph holds a story read from
        a story map."""
        named = list(named)
        if not named or any(is_story_map_file(path) or path.name in THIN_SLICING_FILES or path.name == STORY_GRAPH_FILE for path in named):
            return False
        return any(is_story_map_file(story.source.file or "") for story in self._in_graph.nodes("Story"))

    def _read_with_the_map(self, path: Path) -> bool:
        """Whether a refresh of path reads every story file again: a story map, a thin slice, a saved story graph, a
        file that is gone, or one outside the folder the practice reads."""
        return not path.is_file() or self._root not in Path(path).resolve().parents or is_story_map_file(path) or path.name in THIN_SLICING_FILES or path.name == STORY_GRAPH_FILE

    def _stories_on_a_map(self) -> dict[str, list["Node"]]:
        """The story nodes read from a story map, by name."""
        found: dict[str, list[Node]] = {}
        for story in self._in_graph.nodes("Story"):
            if is_story_map_file(story.source.file or ""):
                found.setdefault(story.name, []).append(story)
        return found

    def _story_names_in(self, files: list[Path], story_files: "ProjectStoryFiles") -> set[str]:
        """The name of every story files write, each read as a whole read reads it: a story test in code by its story
        type, a scenarios file in markdown by its story sections, which the story map those stories are on takes."""
        names: set[str] = set()
        for path in files:
            text = path.read_text(encoding="utf-8")
            reader = story_files.reader_of(path)
            if reader is not None:
                names.update(story.name for story in reader.story_file(self._relative(path), text, story_files.project).stories)
                continue
            names.update(section.name for section in ScenarioFileReading(text, self._relative(path), MarkdownScenario).read())
        return names

    def _parts_by_story(self) -> dict[int, tuple["Node", set[str]]]:
        """Each story with the files its parts were read from: the files of every node under it, and of every node an
        edge from one of those reaches, such as an example an examples module declares that two stories' scenarios use."""
        tree = self._reading.story_tree
        found: dict[int, tuple[Node, set[str]]] = {}

        def take(story: "Node | None", node: "Node") -> None:
            if story is not None:
                found.setdefault(id(story), (story, set()))[1].update(_files_of(node))

        for node in self._in_graph.nodes():
            if node.type not in (*_MAP_TYPES, *_UNHELD_TYPES):
                take(tree.story_of(node), node)
        for edge in self._in_graph.edge_index.of():
            if edge.child.practice is self._reading.practice and edge.child.type not in (*_MAP_TYPES, *_UNHELD_TYPES):
                take(edge.parent if edge.parent.type == "Story" else tree.story_of(edge.parent), edge.child)
        return found

    def _headed_in(self, files: set[str]) -> list["Node"]:
        """The stories whose heading or story call one of files writes."""
        return [story for story in self._in_graph.nodes("Story") if any(file in files for file, _line in story.get_fact(HEADED_IN_FACT) or [])]

    def _closed_over(self, stories: dict[int, "Node"], parts: dict[int, tuple["Node", set[str]]]) -> set[str]:
        """The files of the parts of stories, and of every story with a part in one of those files, until no story adds
        a file."""
        read: set[str] = set()
        waiting = list(stories)
        while waiting:
            held = parts.get(waiting.pop())
            if held is None:
                continue
            for file in held[1] - read:
                read.add(file)
                for key, (_story, files) in parts.items():
                    if file in files and key not in stories:
                        stories[key] = parts[key][0]
                        waiting.append(key)
        return read

    def _relative(self, path: Path) -> str:
        return Path(path).resolve().relative_to(self._root).as_posix()


def _files_of(node: "Node") -> set[str]:
    """The files node was read from: its own and, for a scenario markdown and code both write, the story test."""
    own = {node.source.file} if node.source is not None and node.source.file else set()
    code = node.get_fact(CODE_FILE_FACT) if node.type == "Scenario" else ""
    return own | ({code} if code else set())
