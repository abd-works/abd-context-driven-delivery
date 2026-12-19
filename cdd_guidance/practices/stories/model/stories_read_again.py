"""StoriesReadAgain. What a refresh of Stories files reads again: only the files of the stories it changes. A story
takes its place from the story map and its scenarios from its story tests, so a refresh that leaves the map alone keeps
every epic and story node and reads again the parts of the stories the changed files write, from all the files those
stories are written in, and nothing of any other story; and a refresh of the map alone reads again the files of the
stories whose headings it changed, while every other story's parts keep their nodes, which the stories the map records
take again. Clean Engineering then reads again no story test nobody changed."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Iterable

from harness.annotations.name import Name
from harness.graph.file_lines import long_path, text_at
from harness.process.whole_path import whole_path

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownScenario
from cdd_guidance.practices.stories.model.markdown.scenario_file import ScenarioFileReading
from cdd_guidance.practices.stories.model.story_map import Epic
from cdd_guidance.practices.stories.model.story_map_files import (
    STORY_GRAPH_FILE,
    THIN_SLICING_FILES,
    is_story_map_file,
    may_hold_scenarios,
    story_tests_beside,
)
from cdd_guidance.practices.stories.model.stories_off_the_map import StoriesOffTheMap
from cdd_guidance.practices.stories.model.story_part_files import MAP_TYPES, StoryPartFiles, headed_in

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.project_story_files import ProjectStoryFiles
    from cdd_guidance.practices.stories.model.story_map import Story
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

# The node types a story file writes that hold the examples their steps use.
_EXAMPLE_HOLDERS = ("Scenario", "Background")


class StoriesReadAgain:
    """The Stories files one refresh reads again, worked out from the graph as it holds the stories before the refresh
    drops anything."""

    def __init__(self, reading: "PracticeReading") -> None:
        self._reading = reading
        self._in_graph = reading.in_graph
        self._root = whole_path(self._in_graph.source_root)
        self._off_the_map = StoriesOffTheMap(reading)

    def files_with(self, files: list[Path]) -> list[Path] | None:
        """The files a refresh of files reads with them, when each is a story test or scenarios file: every file a part
        of the stories they write was read from, and of every story written in one of those files too. A story the map
        does not hold is read with them the same way: one a scenarios file writes under no epic, where the read keeps
        it, and one only a story test in code holds under the epics its folders name, with the others the same epic of
        the map holds (*StoriesOffTheMap*). A file that is gone gives up the nodes read from it, and the story files
        in its folder no node was read from are read with it, as a rename there leaves its new place
        (``_in_place_of_gone``). None when the refresh reads every story file again: a story map, a thin slice or a saved
        story graph among files, a file that is neither a story test in code nor a markdown file scenarios may be written
        in, such as a story test's server tier in TypeScript, a folder, or a file of another practice whose nodes Stories
        links to (a domain model, a UX map's JSON), an epic or a story the map holds that one of the files read gave its
        place, or a story the map holds that a gone file was headed in and no file read writes now, whose notes and terms
        only that file gave."""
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
        parts = StoryPartFiles(self._reading, self._root)
        gone = written - {self._relative(path) for path in there}
        if any(story.name not in named for story in self._headed_in(gone) if is_story_map_file(story.source.file or "")):
            return None
        stories = {id(story): story for name in named for story in mapped.get(name, ())}
        stories.update(parts.stories_in(written))
        stories.update((id(story), story) for story in self._headed_in(written))
        # A scenarios file's story under no epic takes the scenarios of every file headed with its name.
        stories.update((id(story), story) for story in self._in_graph.nodes("Story") if story.name in named and self._is_unplaced(story))
        on_the_map = {self._path_of(self.chain_held(story)) for stories_named in mapped.values() for story in stories_named}
        stories.update(self._off_the_map.beside(path for path in story_files.paths_of_code_stories(there) if path not in on_the_map))
        read = self._closed_over(parts, stories, written)
        if self._gives_a_place_on_the_map(read - gone):
            return None
        return sorted(self._root / file for file in read)

    def _closed_over(self, parts: StoryPartFiles, stories: dict[int, "Node"], written: set[str]) -> set[str]:
        """written and the files of the parts of stories, of every story with a part in one of those files, and of every
        story off the map read with one of them (``StoriesOffTheMap.read_with``), until no story adds a file."""
        stories = dict(stories)
        read = parts.closed_over(stories) | written
        while added := {key: story for key, story in self._off_the_map.read_with(read).items() if key not in stories}:
            stories.update(added)
            read |= parts.closed_over(stories)
        return read

    def _gives_a_place_on_the_map(self, files: set[str]) -> bool:
        """Whether an epic or a story the map holds was read from one of files, and not from the map."""
        return any(
            node.type in MAP_TYPES and not self._is_unplaced(node) and not self._off_the_map.holds(node)
            for file in files
            for node in self._in_graph.naming_lines_of(file)
            if node.source.file == file
        )

    def _is_unplaced(self, node: "Node") -> bool:
        """Whether node is a story read from a scenarios file in markdown that no story map holds, under no epic: a read
        of its files alone keeps it there, as a whole read does (``StoryRecording.write_stories_read_again``)."""
        return node.type == "Story" and may_hold_scenarios(Path(node.source.file or "")) and self._reading.graph.edges.direct_parent(node) is None

    def epics_counted_again(self, files: list[Path]) -> list["Node"]:
        """The epics and sub-epics of the story map whose parts a refresh of files counts again, since it drops a story
        they hold that only one of files writes."""
        return self._off_the_map.holders_on_the_map(self._in_graph.loading.from_root(files))

    def _in_place_of_gone(self, files: list[Path], story_files: "ProjectStoryFiles") -> list[Path]:
        """The story files that may have taken the place of each of files that is gone: each story file in the gone
        file's folder that no node of the practice was read from. A story file sits in its story's folder, so a file
        renamed in it, the refresh naming only its old place, is read at its new place, its stories with it, and still
        no whole read (card 89d8cee33bc1)."""
        folders = sorted({whole_path(path).parent for path in files if not long_path(path).exists()})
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
        return None if read is None else sorted({*read, *(whole_path(path) for path in files)})

    def _files_with_maps(self, maps: list[Path]) -> list[Path] | None:
        """The files a refresh of story maps alone reads with them: the thin slices beside them, whose increments deliver
        their stories, and the files of the stories the maps place anew (``_files_of_placed``): a story renamed, moved
        under another epic or taken off a map, and a story added whose name a story only a story file holds has. Every other story keeps the parts the graph holds, which the map's stories take again. None
        when a map is gone or written in a format no Stories format reads, or the graph holds no story or epic read from
        any of them. A story only one of those files holds is read again with it. A map's drawing, which an edit draws
        again beside the markdown it was drawn from, holds no node of its own and is read with that markdown, even when
        the drawing alone changed."""
        maps = sorted({*maps, *(self._markdown_beside_drawio(path) for path in maps)} - {None})
        if any(not long_path(path).is_file() or self._reading.practice.formats.reading(path) is None for path in maps):
            return None
        if not any(self._held_from(path) for path in maps):
            return None
        read = self._files_of_placed(maps)
        slices = {path.parent / name for path in maps for name in THIN_SLICING_FILES if (path.parent / name).is_file()}
        return sorted({*(whole_path(path) for path in maps), *slices, *(self._root / file for file in read)})

    def reads_map_first(self, files: list[Path]) -> bool:
        """Whether a refresh of files reads the story maps among them by themselves, with the thin slices beside them,
        every story keeping the scenarios, backgrounds and examples the graph holds for it, and after them only the
        files of the stories the maps place anew: each map is in markdown, the graph holds the epics and stories read
        from it, and the rest of files are exactly those stories' files (``_files_of_placed``), none of them gone. A
        description written on the map by hand then reads no story test again, and a story renamed there only its own:
        a read of the whole map with every story file took 17 to 23 s on this repository (cards 2f5349326f11 and
        55f0218e9885)."""
        maps = [Path(path) for path in files if is_story_map_file(path)]
        rest = {self._relative(path) for path in files if not is_story_map_file(path) and Path(path).name not in THIN_SLICING_FILES}
        if not maps or any(path.suffix != ".md" or not long_path(path).is_file() or not self._held_from(path) for path in maps):
            return False
        if rest != self._files_of_placed(maps) or any(not long_path(self._root / file).is_file() for file in rest):
            return False
        return not self._gives_a_place_on_the_map(rest)

    def _files_of_placed(self, maps: list[Path]) -> set[str]:
        """The files of the stories maps place anew (``_placed_again``) and of those of the same names, since a story
        file writes the story of its name; of each story off the map under an epic maps renamed, moved, added or took
        off; of the stories off the map each of those is read with now, as the epics maps write place them; and the story
        tests in code at the path of a story maps add (``_story_tests_of_added``), with every story they hold a part of."""
        placed = self._placed_again(maps)
        names = {story.name for story in placed}
        stories = {id(story): story for story in self._in_graph.nodes("Story") if story.name in names}
        held = {self._path_of(self.chain_held(epic)) for epic in self.held_from_maps(maps) if epic.type != "Story"}
        written = {self._path_of(self._chain_written(epic)) for path in maps for epic in self._reading.maps_parsed.shown(path).descendants.epics()}
        replaced = [story for story in self._off_the_map.stories() if any(f"{story.path}/".startswith(f"{path}/") for path in held ^ written)]
        stories.update((id(story), story) for story in replaced)
        stories.update(self._off_the_map.beside([story.path for story in [*placed, *replaced]], written.__contains__))
        parts = StoryPartFiles(self._reading, self._root)
        tests = self._story_tests_of_added(maps)
        stories.update(parts.stories_in(tests))
        return self._closed_over(parts, stories, tests)

    def _story_tests_of_added(self, maps: list[Path]) -> set[str]:
        """The story tests in code that hold a story at the path of a story maps add (``_added_chains``), as their
        folders give it (``story_paths_in``): those in the story's own folder and in the folder of the epic above it. Once
        a map holds stories, a story only a story test holds is drawn nowhere (``ProjectStoryFiles``
        ``_take_stories_only_code_holds``), so a story renamed by hand and renamed back again has no node left to name the
        story tests it is written in; a whole read joins them to the map's story by that path, and so does this read
        (card 44a346e2f1dc)."""
        added = {self._path_of(chain) for chain in self._added_chains(maps)}
        if not added:
            return set()
        story_files = self._reading.practice.story_files(self._root)
        found = set()
        for path in maps:
            tests_folder = story_tests_beside(whole_path(path))
            if tests_folder is None:
                continue
            for story_path in added:
                own = tests_folder / story_path
                for folder in (own, own.parent):
                    if not long_path(folder).is_dir():
                        continue
                    tests = [file for file in sorted(folder.iterdir()) if file.is_file() and story_files.reader_of(file) is not None]
                    found |= {self._relative(file) for file in tests if story_path in story_files.paths_of_code_stories([file])}
        return found

    def _added_chains(self, maps: list[Path]) -> set[tuple[str, ...]]:
        """The chains of the stories maps write that the graph holds no story of the maps at: each story added, renamed
        or moved there."""
        held = {self.chain_held(story) for path in maps for story in self._held_from(path) if story.type == "Story"}
        return {self._chain_written(story) for path in maps for story in self._stories_written_in(path)} - held

    def _path_of(self, chain: tuple[str, ...]) -> str:
        """The path of the epic or story chain names, from the top epic down."""
        return "/".join(Name(name).kebab for name in chain)

    def held_from_maps(self, files: list[Path]) -> list["Node"]:
        """The epics, sub-epics and stories the graph read from the story maps among files."""
        return [node for path in files if is_story_map_file(path) for node in self._held_from(Path(path))]

    def _placed_again(self, maps: list[Path]) -> list["Node"]:
        """The story nodes maps place anew: each read from them that they no longer write under the same epics, as one
        renamed, moved under another epic or taken off a map, and each a story file alone holds whose name a story the
        maps add has."""
        held = [story for path in maps for story in self._held_from(path) if story.type == "Story"]
        written = {self._chain_written(story) for path in maps for story in self._stories_written_in(path)}
        moved = [story for story in held if self.chain_held(story) not in written]
        added = {chain[-1] for chain in self._added_chains(maps)}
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
        return self._reading.maps_parsed.shown(path).descendants.stories()

    def chain_held(self, story: "Node") -> tuple[str, ...]:
        """The names of the epics above the story map node story, from the top, and its own."""
        names = [story.name]
        above = self._reading.graph.edges.direct_parent(story)
        while above is not None and above.type in ("Epic", "SubEpic"):
            names.append(above.name)
            above = self._reading.graph.edges.direct_parent(above)
        return tuple(reversed(names))

    def _chain_written(self, story: "Story | Epic") -> tuple[str, ...]:
        """The names of the epics above story, a story or an epic, on the map that writes it, from the top, and its own."""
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
        return self._root not in whole_path(path).parents or is_story_map_file(path) or path.name in THIN_SLICING_FILES or path.name == STORY_GRAPH_FILE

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
            text = text_at(path)
            reader = story_files.reader_of(path)
            if reader is not None:
                names.update(story.name for story in reader.story_file(self._relative(path), text, story_files.project).stories)
                continue
            names.update(section.name for section in ScenarioFileReading(text, self._relative(path), MarkdownScenario).read())
        return names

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
        return [story for story in self._in_graph.nodes("Story") if headed_in(story) & files]

    def _relative(self, path: Path) -> str:
        return whole_path(path).relative_to(self._root).as_posix()
