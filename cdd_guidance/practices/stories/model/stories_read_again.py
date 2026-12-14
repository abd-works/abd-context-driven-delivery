"""StoriesReadAgain. What a refresh of Stories files reads again: only the files of the stories it changes. A story
takes its place from the story map and its scenarios from its story tests, so a refresh that leaves the map alone keeps
every epic and story node and reads again the parts of the stories the changed files write, from all the files those
stories are written in, and nothing of any other story; and a refresh of the map alone reads again the files of the
stories whose headings it changed, while every other story's parts keep their nodes, which the stories the map records
take again. Clean Engineering then reads again no story test nobody changed."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable

from harness.graph.file_lines import long_path

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownScenario
from cdd_guidance.practices.stories.model.markdown.scenario_file import ScenarioFileReading
from cdd_guidance.practices.stories.model.story_map import CODE_FILE_FACT, HEADED_IN_FACT, Epic
from cdd_guidance.practices.stories.model.story_map_files import STORY_GRAPH_FILE, THIN_SLICING_FILES, is_story_map_file, may_hold_scenarios

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
    from cdd_guidance.practices.stories.model.story_map import Story
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

# The node types the story map writes, which a refresh of story tests alone never drops.
_MAP_TYPES = ("Epic", "SubEpic", "Story", "Increment")
# The node types that hold no part of a story: the practice's root and the file nodes.
_UNHELD_TYPES = ("Practice", "File")
# The node types a story file writes that hold the examples their steps use.
_EXAMPLE_HOLDERS = ("Scenario", "Background")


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
        story written in one of those files too. A file that is gone gives up the nodes read from it, and the story files
        in its folder no node was read from are read with it, as a rename there leaves its new place
        (``_in_place_of_gone``). None when the refresh reads every story file again: a story map, a thin slice or a saved
        story graph among files, a file that is neither a story test in code nor a markdown file scenarios may be written
        in, such as a story test's server tier in TypeScript, a folder, or a file of another practice whose nodes Stories
        links to (a domain model, a UX map's JSON), a story the map does not hold, but one a scenarios file read holds
        under no epic, which the read keeps there (``_unplaced_from``), a story only a story test holds, whose node and
        epics that file itself gives, or a story the map holds that a gone file was headed in and no file read writes
        now, whose notes and terms only that file gave."""
        maps = [path for path in files if is_story_map_file(path)]
        if maps and all(is_story_map_file(path) or Path(path).name in THIN_SLICING_FILES for path in files):
            return self._files_with_maps_and_slices(maps, files)
        if not files or any(self._read_with_the_map(path) for path in files):
            return None
        story_files = self._reading.practice.story_files(self._root)
        if any(story_files.reader_of(path) is None and not may_hold_scenarios(path) for path in files):
            return None
        files = [*files, *self._in_place_of_gone(files, story_files)]
        mapped = self._stories_on_a_map()
        there = [path for path in files if long_path(path).is_file()]
        named = self._story_names_in(there, story_files)
        written = {self._relative(path) for path in files}
        if not named - mapped.keys() <= {story.name for story in self._unplaced_from(written)}:
            return None
        parts = self._parts_by_story()
        gone = written - {self._relative(path) for path in there}
        if any(story.name not in named for story in self._headed_in(gone) if is_story_map_file(story.source.file or "")):
            return None
        stories = {id(story): story for name in named for story in mapped.get(name, ())}
        stories.update((id(story), story) for story, held in parts.values() if held & written)
        stories.update((id(story), story) for story in self._headed_in(written))
        read = self._closed_over(stories, parts) | written
        unplaced = {id(story) for story in self._unplaced_from(read)}
        if any(node.type in _MAP_TYPES and id(node) not in unplaced for node in self._in_graph.nodes() if node.source.file in read and node.source.file not in gone):
            return None
        return sorted(self._root / file for file in read)

    def _unplaced_from(self, files: set[str]) -> list["Node"]:
        """The stories read from the scenarios files in markdown among files that no story map holds, each under no
        epic: a read of those files alone keeps each such story it writes, under no epic, as a whole read keeps it
        (``StoryRecording.write_stories_read_again``)."""
        edges = self._reading.graph.edges
        return [
            story
            for story in self._in_graph.nodes("Story")
            if story.source.file in files and may_hold_scenarios(Path(story.source.file)) and edges.direct_parent(story) is None
        ]

    def _in_place_of_gone(self, files: list[Path], story_files: "ProjectStoryFiles") -> list[Path]:
        """The story files that may have taken the place of each of files that is gone: each story file in the gone
        file's folder that no node of the practice was read from. A story file sits in its story's folder, so a file
        renamed in it, the refresh naming only its old place, is read at its new place, its stories with it, and still
        no whole read (card 89d8cee33bc1)."""
        folders = sorted({Path(path).resolve().parent for path in files if not long_path(path).exists()})
        if not folders:
            return []
        held = {node.source.file for node in self._in_graph.nodes() if node.source is not None}
        return [
            path
            for folder in folders
            if long_path(folder).is_dir()
            for path in sorted(folder.iterdir())
            if path.is_file() and (story_files.reader_of(path) is not None or may_hold_scenarios(path)) and self._relative(path) not in held
        ]

    def _files_with_maps_and_slices(self, maps: list[Path], files: list[Path]) -> list[Path] | None:
        """The files a refresh of story maps and thin slices reads with them: what the maps read with them, and the thin
        slices too, as an edit that finds its map changed outside the graph reads the map with the slice beside it."""
        read = self._files_with_maps(maps)
        return None if read is None else sorted({*read, *(Path(path).resolve() for path in files)})

    def _files_with_maps(self, maps: list[Path]) -> list[Path] | None:
        """The files a refresh of story maps alone reads with them: the thin slices beside them, whose increments deliver
        their stories, and every file a part of a story whose heading the maps changed was read from, as the graph holds
        them: a story renamed, moved under another epic or taken off a map, and a story added whose name a story only a
        story file holds has. Every other story keeps the parts the graph holds, which the map's stories take again. None
        when a map is gone or written in a format no Stories format reads, or the graph holds no story or epic read from
        any of them. A story only one of those files holds is read again with it. A map's drawing, which an edit draws
        again beside the markdown it was drawn from, holds no node of its own and is read with that markdown, even when
        the drawing alone changed."""
        maps = sorted({*maps, *(self._markdown_beside_drawio(path) for path in maps)} - {None})
        if any(not long_path(path).is_file() or self._reading.practice.formats.reading(path) is None for path in maps):
            return None
        if not any(self._held_from(path) for path in maps):
            return None
        placed = self._placed_again(maps)
        # Only a story placed anew reads its parts' files again: a description written by hand places none, and working
        # out every story's parts walks every Stories node and edge, about 0.1 s on this repository (card a9d45fb6a011).
        read = self._closed_over({id(story): story for story in placed}, self._parts_by_story()) if placed else set()
        slices = {path.parent / name for path in maps for name in THIN_SLICING_FILES if (path.parent / name).is_file()}
        return sorted({*(Path(path).resolve() for path in maps), *slices, *(self._root / file for file in read)})

    def reads_map_alone(self, files: list[Path]) -> bool:
        """Whether a refresh of files reads the story maps among them by themselves, with the thin slices beside them,
        every story keeping the scenarios, backgrounds and examples the graph holds for it: each of files is a story map
        in markdown or a thin slice, the graph holds the epics and stories read from each map, and the maps place no
        story anew (``_placed_again``). A description written on the map by hand then reads no story test again: a read
        of the whole map with every story file took 23 s on this repository (card 2f5349326f11)."""
        maps = [Path(path) for path in files if is_story_map_file(path)]
        if not maps or any(not is_story_map_file(path) and Path(path).name not in THIN_SLICING_FILES for path in files):
            return False
        if any(path.suffix != ".md" or not long_path(path).is_file() or not self._held_from(path) for path in maps):
            return False
        return not self._placed_again(maps)

    def held_from_maps(self, files: list[Path]) -> list["Node"]:
        """The epics, sub-epics and stories the graph read from the story maps among files."""
        return [node for path in files if is_story_map_file(path) for node in self._held_from(Path(path))]

    def _placed_again(self, maps: list[Path]) -> list["Node"]:
        """The story nodes maps place anew: each read from them that they no longer write under the same epics, as one
        renamed, moved under another epic or taken off a map, and each a story file alone holds whose name a story the
        maps add has."""
        held = [story for path in maps for story in self._held_from(path) if story.type == "Story"]
        written = {self._chain_written(story) for path in maps for story in self._stories_written_in(path)}
        kept = {self.chain_held(story) for story in held}
        moved = [story for story in held if self.chain_held(story) not in written]
        added = {chain[-1] for chain in written - kept}
        unplaced = [story for story in self._in_graph.nodes("Story") if story.name in added and not is_story_map_file(story.source.file or "")]
        return [*moved, *unplaced]

    def drop_epics_left_empty(self) -> None:
        """Drop each epic and sub-epic the graph read from a folder of story tests, where no map names one, once it holds
        nothing more: the map took its stories. Such an epic is read from its folder, so a refresh of the files in the
        folder drops no node of it, and the epic stayed beside the map's own."""
        while empty := [node for kind in ("Epic", "SubEpic") for node in self._in_graph.nodes(kind) if self._is_folder_left_empty(node)]:
            for practice in self._in_graph.graph.practices.opened.values():
                practice.reading.in_graph.edge_index.drop_touching(empty)
            self._in_graph.drop(empty)

    def _is_folder_left_empty(self, epic: "Node") -> bool:
        file = epic.source.file if epic.source is not None else ""
        return bool(file) and not Path(file).suffix and not self._in_graph.graph.edges.direct_children(epic)

    def _markdown_beside_drawio(self, path: Path) -> Path | None:
        """The story map in markdown beside the draw.io file at path, under the same name; none for a file
        that is no draw.io file, or one with no markdown beside it."""
        if path.suffix != ".drawio":
            return None
        markdown = path.with_suffix(".md")
        return markdown if long_path(markdown).is_file() else None

    def _held_from(self, path: Path) -> list["Node"]:
        """The epics, sub-epics and stories the graph read from the story map at path."""
        file = self._relative(path)
        return [node for kind in ("Epic", "SubEpic", "Story") for node in self._in_graph.nodes(kind) if node.source.file == file]

    def _stories_written_in(self, path: Path) -> list["Story"]:
        """The stories the story map at path writes now, read from that file alone, none of the scenarios files beside
        it."""
        read = self._reading.practice.formats.for_file(path).opened_from(path, self._reading.practice.story_files(self._root).project)
        return read.descendants.stories()

    def chain_held(self, story: "Node") -> tuple[str, ...]:
        """The names of the epics above the story map node story, from the top, and its own."""
        names = [story.name]
        above = self._reading.graph.edges.direct_parent(story)
        while above is not None and above.type in ("Epic", "SubEpic"):
            names.append(above.name)
            above = self._reading.graph.edges.direct_parent(above)
        return tuple(reversed(names))

    def _chain_written(self, story: "Story") -> tuple[str, ...]:
        """The names of the epics above story on the map that writes it, from the top, and its own."""
        names = [story.name]
        above = story.parent
        while isinstance(above, Epic):
            names.append(above.name)
            above = above.parent
        return tuple(reversed(names))

    def reads_stories_alone(self, named: Iterable[Path]) -> bool:
        """Whether a read of named, the files a refresh reads, reads the parts of some stories onto the story nodes the
        graph holds: no story map, thin slice or saved story graph is among them, and the graph holds a story read from
        a story map."""
        named = list(named)
        if not named or any(is_story_map_file(path) or path.name in THIN_SLICING_FILES or path.name == STORY_GRAPH_FILE for path in named):
            return False
        return any(is_story_map_file(story.source.file or "") for story in self._in_graph.nodes("Story"))

    def _read_with_the_map(self, path: Path) -> bool:
        """Whether a refresh of path reads every story file again: a story map, a thin slice, a saved story graph, or one
        outside the folder the practice reads. A story file that is gone, as one a move took to another folder
        (``epic.move_story_tests``), only gives up the nodes the graph read from it, the story nodes it gave of its own
        among them, so the refresh reads again only the files of the stories it wrote (card e208ac102b89): every story
        file read with it was a whole graph build in a worker on a real project, minutes inside the call."""
        return self._root not in Path(path).resolve().parents or is_story_map_file(path) or path.name in THIN_SLICING_FILES or path.name == STORY_GRAPH_FILE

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
            text = long_path(path).read_text(encoding="utf-8")
            reader = story_files.reader_of(path)
            if reader is not None:
                names.update(story.name for story in reader.story_file(self._relative(path), text, story_files.project).stories)
                continue
            names.update(section.name for section in ScenarioFileReading(text, self._relative(path), MarkdownScenario).read())
        return names

    def _parts_by_story(self) -> dict[int, tuple["Node", set[str]]]:
        """Each story with the files its parts were read from: the files of every node under it, and of every node an
        edge from one of those reaches. An example a scenario takes from an examples module, a file no story is written
        in, is placed at its declaration there but named by the story file that uses it (``Example.record``), so the
        module is none of the story's files: a read of the story's files takes the example back by its identity
        (``examples_placed_apart``), and a refresh of the module itself reads every story again (``files_with``). Taken
        as the story's, the module closed over every story of its sub-epic whose story test imports it, nine files read
        again for one scenarios file reworded (card 3f1a7a65122c). An example a story node holds keeps the module among
        its files, since the story node, read from the map, is kept and would keep the example as its own."""
        tree = self._reading.story_tree
        found: dict[int, tuple[Node, set[str]]] = {}
        written_in = self._story_file_test()

        def take(story: "Node | None", node: "Node") -> None:
            if story is None:
                return
            files = _files_of(node)
            if node.type == "Example" and not all(map(written_in, files)) and not self._held_by_a_story(node):
                files = {file for file in files if written_in(file)}
            found.setdefault(id(story), (story, set()))[1].update(files)

        for node in self._in_graph.nodes():
            if node.type not in (*_MAP_TYPES, *_UNHELD_TYPES):
                take(tree.story_of(node), node)
        for edge in self._in_graph.edge_index.of():
            if edge.child.practice is self._reading.practice and edge.child.type not in (*_MAP_TYPES, *_UNHELD_TYPES):
                take(edge.parent if edge.parent.type == "Story" else tree.story_of(edge.parent), edge.child)
        return found

    def _story_file_test(self) -> "Callable[[str], bool]":
        """Whether a file, named from the practice's root, is one a story is written in: a story test in code or a
        markdown file scenarios may be written in, as ``files_with`` tells them; each file told once."""
        story_files = self._reading.practice.story_files(self._root)
        told: dict[str, bool] = {}

        def written_in(file: str) -> bool:
            if file not in told:
                path = self._root / file
                told[file] = story_files.reader_of(path) is not None or may_hold_scenarios(path)
            return told[file]

        return written_in

    def _held_by_a_story(self, example: "Node") -> bool:
        """Whether a story node, read from the story map, holds example under it."""
        holder = self._reading.graph.edges.direct_parent(example)
        return holder is not None and holder.type == "Story"

    def examples_placed_apart(self, files: list[Path]) -> list["Node"]:
        """The examples the scenarios and backgrounds read from files use that are placed in a file not among files,
        such as a constant of an examples module a story test imports: a refresh of files keeps each, and the read of
        files takes each it still uses back by its identity (``StoryRecording.add``), with the edges the example kept to
        the code; those it no longer uses go after the read (``drop_examples_left_unused``)."""
        read_from = self._in_graph.loading.from_root(files)
        edges = self._reading.graph.edges
        holders = [node for node in self._in_graph.naming_lines_where(read_from.__contains__) if node.type in _EXAMPLE_HOLDERS and node.source.file in read_from]
        placed = {id(edge.child): edge.child for holder in holders for edge in edges.from_parent("examples", holder)}
        return [example for example in placed.values() if example.source is not None and example.source.file not in read_from]

    def drop_examples_left_unused(self, examples: list["Node"]) -> None:
        """Drop each of examples, the examples placed apart a refresh kept (``examples_placed_apart``), that no node of
        the practice uses after the read: an import taken out of the story test that used it."""
        if not examples:
            return
        used = {id(edge.child) for edge in self._in_graph.edge_index.of("examples")}
        unused = [example for example in examples if self._in_graph.holds_this(example) and id(example) not in used]
        if not unused:
            return
        for practice in self._in_graph.graph.practices.opened.values():
            practice.reading.in_graph.edge_index.drop_touching(unused)
        self._in_graph.drop(unused)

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
    # The scenario keeps its story test as its own fact: asking its ancestors would place every explorer tree.
    code = node.get_fact(CODE_FILE_FACT) if node.type == "Scenario" and node.has_fact(CODE_FILE_FACT) else ""
    return own | ({code} if code else set())
