"""ProjectStoryFiles. A project's story maps and story tests as the Stories practice reads them: one object holds the
practice's formats, the project every node names its file from, and who hears each file a read takes."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Callable, Optional


from harness.graph.change_log import FormerPaths
from harness.graph.file_lines import long_path, text_at
from harness.graph.skipped_folders import scanned_files

from cdd_guidance.practices.stories.model.code_story_map import CodeStoryMap
from cdd_guidance.practices.stories.model.story_map_files import (
    STORY_FILE_SUFFIXES,
    STORY_TESTS_FOLDER,
    StoryMapFiles,
    is_story_map_file,
    path_from,
    story_path_in,
    story_paths_in,
)
from cdd_guidance.practices.stories.model.story_map import NOT_ON_STORY_MAP, Epic, StoryMap, StoryNode
from cdd_guidance.practices.stories.model.story_recording import StorySource, StorySources

# A story test names its story map: `# Map: ../../.context/story-map.md#story` or `Map: .context/story-map.md.`
_MAP_LINE = re.compile(r"Map:\s*(\S+?\.md)\b")
# Hears each file a read takes, by its path from the project, as it is read.
OnFile = Optional[Callable[[str], None]]
# The paths the stories held before the renames and moves the change log keeps, none before a graph holds them.
FormerPathsNow = Optional[Callable[[], Optional[FormerPaths]]]


class ProjectStoryFiles:
    """The story maps and story tests of one project, read by the Stories practice's formats: a folder's story map
    (``story_map_in``), the story map of files being edited (``story_map_of``), the map an edit to one file writes back
    (``opened``), and the sources a story test brings (``sources_of``). Every node names its file as a path from project."""

    def __init__(self, formats, project: Path, on_file: OnFile = None, former_paths: FormerPathsNow = None) -> None:
        self._formats = formats
        self.project = Path(project).resolve()
        self._on_file = on_file
        self._former_paths = former_paths

    @property
    def code_readers(self) -> list[CodeStoryMap]:
        """The code formats the practice reads story tests in."""
        return [reader for reader in (self._formats.adapter(name) for name in self._formats) if isinstance(reader, CodeStoryMap)]

    def take_code_scenarios(self, model: StoryMap, paths: list[Path], code_project: Path) -> None:
        """Give each story of model the scenarios the story files in code among paths hold, each file named from the
        project, each read with code_project as the folder its code imports resolve from. Each merges into the
        scenarios the map's markdown gave the story (*StoryTestScenarios*): no scenario the markdown writes is lost."""
        for path in paths:
            reader = self.reader_of(path)
            if reader is None:
                continue
            text = text_at(path)
            file = os.path.relpath(path, self.project).replace("\\", "/")
            model.sources.take(self.sources_of(StorySource(file, text)))
            model.test_scenarios.take(reader.story_file(file, text, code_project).stories, file)

    def with_code_scenarios(self, model: StoryMap, root: Path) -> StoryMap:
        """model, the story map read below root, with the scenarios of every story file in code below root merged in
        (``take_code_scenarios``) and each story only those story files hold placed under the epics their folders name
        (``_take_stories_only_code_holds``), as a read of those files alone places them; when model holds no epic, the
        map those story files are themselves (``story_map_of``), so a project that writes its scenarios in code alone
        has its stories read too."""
        code = self.code_story_files_in(root)
        if not model.epics:
            return self.story_map_of(code)
        self.take_code_scenarios(model, code, self.project)
        self._take_stories_only_code_holds(model, [path.resolve() for path in code if self.reader_of(path) is not None])
        return model

    def code_story_files_in(self, root: Path) -> list[Path]:
        """The files with the suffixes of a story file in a code format the practice reads, in the folders root's story
        files sit in: root and, for a project's .context, the story_tests beside it."""
        suffixes = {Path(suffix).suffix for reader in self.code_readers for suffix in reader.story_file_suffixes}
        return [path for folder in StoryMapFiles(root).story_folders() for path in scanned_files(folder, suffixes)]

    def story_map_in(self, root: Path) -> StoryMap:
        """The story map in the folder root: the nearest story map at or above it, else its story-graph.json, else the
        markdown story maps under it, with their scenarios and increments. A map under root names its files from root,
        as a read of the files being edited names them, so the two reads place each node in the same file; a map above
        root names them from its own folder."""
        files = StoryMapFiles(root)
        nearest = files.nearest()
        if nearest is not None:
            inside = Path(root).resolve() in nearest.resolve().parents
            return self._story_map_file(nearest, Path(root) if inside else nearest.parent)
        saved = files.story_graph()
        if saved is not None:
            return self._formats.adapter("json").read_file(saved, files.folder, self._on_file)
        return self._formats.adapter("markdown").read_folder(files.folder, files.folder, self._on_file) or StoryMap()

    def story_map_of(self, files: list[Path]) -> StoryMap:
        """The story maps and story tests among files, merged into one story map whose nodes name their files as paths
        from project. The story maps among files and the map beside or named by each of the rest are read
        (``_maps_to_read``), a story test's scenarios go on the map's Story of the same name, which it specifies, and a
        story only a story test in code holds goes under the epics its folders name
        (``_take_stories_only_code_holds``), so a story test read alone has the place its map gives it. With no story
        map among files, beside them or named by them, story tests in code under a project's story_tests are the map
        themselves (``_story_map_of_code``)."""
        return self._merged_of(files, lambda path: self._story_map_file(path, self.project))

    def stories_read_again(self, files: list[Path]) -> StoryMap:
        """The story maps and story tests among files merged as ``story_map_of`` merges them, each map giving its
        stories the scenarios of files alone (``with_scenarios_of``), never of every scenarios file beside it: what a
        refresh that reads some stories' files again reads, every other story keeping the parts the graph holds
        (*StoriesReadAgain*)."""
        paths = sorted(Path(item).resolve() for item in files)
        return self._merged_of(paths, lambda path: self._formats.for_file(path).with_scenarios_of(path, self.project, paths))

    def _merged_of(self, files: list[Path], map_read: Callable[[Path], StoryMap]) -> StoryMap:
        paths = [Path(item).resolve() for item in files]
        tests = [path for path in paths if self.reader_of(path) is not None]
        if not self._maps_to_read(paths, tests):
            from_code = self._story_map_of_code(tests)
            if from_code.epics:
                return from_code
        merged = StoryMap()
        for path in self._maps_to_read(paths, tests):
            self._take_map(merged, map_read(path))
        for path in tests:
            self._take_story_test(merged, self._read_story_test(path))
        self._take_stories_only_code_holds(merged, tests)
        return merged

    def maps_alone(self, maps: list[StoryMap]) -> StoryMap:
        """maps merged into one, each a story map read by itself with the increments of the thin slice beside it and none
        of the scenarios files or story tests its stories are written in (``opened_from``): what a refresh of the maps
        alone reads, each story keeping the parts the graph holds for it (*MapReadAlone*)."""
        merged = StoryMap()
        for story_map in maps:
            self._take_map(merged, story_map)
        return merged

    def _take_stories_only_code_holds(self, merged: StoryMap, tests: list[Path]) -> None:
        """The stories the story tests in code hold, under the epics their tests' folders name, when merged holds no story
        of a map: with a story map, the map and its scenarios markdown alone say which stories exist, and a story test only
        joins a story the map holds (``_take_story_test``), so a story only test code holds is drawn nowhere. One drawn
        from a browser test left in another sub-epic's folder could be neither removed nor renamed, since a story test is
        read and never edited (card 60fba6ae794c, issue 291). The one exception is a story a story test still names as
        the map did before a rename or a move the change log keeps (``_named_as_before``): it is taken, marked not on the
        map, so ``graph.synch`` finds the old name there and writes the new one (*StoryNamesInCode*), and a rename of a
        scenario is never lost in a story test that holds it."""
        held = merged.descendants.stories()
        if not held:
            for story in self._story_map_of_code_unheard(tests).descendants.stories():
                self._epic_along(merged, story).stories.append(story)
            return
        for story in self._named_as_before(tests, {own.path_by(None) for own in held}):
            self._epic_along(merged, story).stories.append(story)
            story.set_fact(NOT_ON_STORY_MAP, True)

    def _named_as_before(self, tests: list[Path], on_the_map: set[str]) -> list[StoryNode]:
        """The stories tests hold at a path no story of the map stands at and that a rename or a move the change log keeps
        took the map's story away from (*FormerPaths* ``left_behind``). Only the tests in a folder such a story may be in
        are read again, since reading every story test a second time costs seconds on a large map."""
        former = self._former_paths() if self._former_paths is not None else None
        if former is None:
            return []
        near = [path for path in tests if former.left_at_or_under(self._folder_under_story_tests(path))]
        stories = self._story_map_of_code_unheard(near).descendants.stories() if near else []
        placed = [(story, story_paths_in(story.source.file, story.name)) for story in stories if story.source is not None]
        return [story for story, paths in placed if on_the_map.isdisjoint(paths) and any(map(former.left_behind, paths))]

    def _folder_under_story_tests(self, test: Path) -> str:
        """The folders test sits in under ``story_tests``, joined as a path of the map; empty outside it."""
        folders = test.parent.parts
        if STORY_TESTS_FOLDER not in folders:
            return ""
        return "/".join(folders[len(folders) - folders[::-1].index(STORY_TESTS_FOLDER):])

    def _epic_along(self, merged: StoryMap, story: StoryNode) -> StoryNode:
        """The epic of merged at the epic names above story in its code map, made where merged lacks one."""
        holder: StoryNode = merged
        for code_epic in self._epics_above(story):
            found = next((epic for epic in holder.epics if epic.name == code_epic.name), None)
            if found is None:
                found = Epic(code_epic.name, len(holder.epics) + 1)
                found.source = code_epic.source
                holder.epics.append(found)
            holder = found
        return holder

    def _epics_above(self, story: StoryNode) -> list[StoryNode]:
        """The epics above story in the map its story test is, from the top one down, but for the story's own folder,
        which that map reads as an epic of the story's name."""
        above = []
        node = story.parent
        while isinstance(node, Epic):
            if node.name != story.name:
                above.insert(0, node)
            node = node.parent
        return above

    def paths_of_code_stories(self, files: list[Path]) -> list[str]:
        """The path of each story the story tests in code among files hold, as their folders give it
        (``story_path_in``); none for one its folders put under no epic."""
        tests = [path for path in files if self.reader_of(path) is not None]
        stories = self._story_map_of_code_unheard(tests).descendants.stories()
        return [story_path_in(story.source.file, story.name) for story in stories if story.source is not None and self._epics_above(story)]

    def _maps_to_read(self, paths: list[Path], tests: list[Path]) -> list[Path]:
        """The story maps among paths, and the map beside each story test and scenarios markdown file among them, which
        reads that file's scenarios as they are now: each map in markdown, its current format, since a drawing of a map is
        a render format the graph reads no story from (CDR 0006)."""
        maps = [path for path in paths if is_story_map_file(path) and path.suffix.lower() == ".md"]
        scenario_files = [path for path in paths if path.suffix.lower() == ".md" and path.name.endswith(STORY_FILE_SUFFIXES)]
        return maps + [found for found in self._maps_beside(tests + scenario_files) if found not in maps]

    def _take_map(self, merged: StoryMap, read: StoryMap) -> None:
        """The epics of read onto merged, with the increments of the thin slice beside it and the stories its scenarios
        files specify that it does not hold, each kept under no epic as a read of the whole folder keeps them."""
        merged.sources.take(read.sources)
        for epic in list(read.epics):
            merged.epics.append(epic)
        merged.increments.extend(read.increments)
        merged.unplaced_stories.extend(story for story in read.unplaced_stories if story.name not in {held.name for held in merged.unplaced_stories})

    def _read_story_test(self, path: Path) -> StorySource:
        file = path_from(self.project, path)
        if self._on_file is not None:
            self._on_file(file)
        return StorySource(file, text_at(path))

    def _take_story_test(self, merged: StoryMap, test: StorySource) -> None:
        """The story test's scenarios onto merged's Story of the same name, each step with the code the story test
        gives it, as a story test read with no map has it; and the story test's text and its examples modules'."""
        merged.sources.take(self.sources_of(test))
        reader = self.reader_of(self.project / test.file)
        merged.test_scenarios.take(reader.story_file(test.file, test.text, self.project).stories, test.file)

    def _story_map_of_code(self, tests: list[Path]) -> StoryMap:
        """The story map the story tests in code among tests hold under the project's story_tests, each language read
        by its own format: their folders are its epics and sub-epics, and their stories and scenarios its own, each
        naming its test as its file. An epic two languages both give is one epic holding the stories of both. Empty
        when none sits under story_tests."""
        return self._code_map(tests, self._on_file)

    def _story_map_of_code_unheard(self, tests: list[Path]) -> StoryMap:
        """The story map of code of tests, read again without telling on_file of each file a second time."""
        return self._code_map(tests, None)

    def _code_map(self, tests: list[Path], on_file: OnFile) -> StoryMap:
        merged = StoryMap()
        for reader, texts in self._texts_by_reader(tests).items():
            read = type(reader)(tests_root=STORY_TESTS_FOLDER).load(texts, on_file=on_file, project=self.project)
            merged.sources.take(read.sources)
            self._merge_epics(merged, read.epics)
        return merged

    def _merge_epics(self, holder: StoryNode, epics: list[Epic]) -> None:
        """Add epics under holder, a story map or an epic: one holder has no epic of the same name for is added whole;
        one it has gives that epic its stories and, the same way, its sub-epics."""
        for epic in list(epics):
            found = next((held for held in holder.epics if held.name == epic.name), None)
            if found is None:
                holder.epics.append(epic)
                continue
            for story in list(epic.stories):
                found.stories.append(story)
            self._merge_epics(found, list(epic.epics))

    def _texts_by_reader(self, tests: list[Path]) -> dict[type, dict[str, str]]:
        """Each story test's text by its path from project, grouped by the code format that reads it, in the order the
        practice holds its formats: the stories a format reads stand in the same order whichever story tests are read
        with them."""
        by_reader: dict[type, dict[str, str]] = {reader: {} for reader in self.code_readers}
        for path in tests:
            by_reader[self.reader_of(path)][path_from(self.project, path)] = text_at(path)
        return {reader: texts for reader, texts in by_reader.items() if texts}

    def reader_of(self, path: Path):
        """The code format whose story type reads the story test at path; none for any other file."""
        return next((reader for reader in self.code_readers if reader.is_story_file(path)), None)

    def _story_map_file(self, path: Path, project: Path) -> StoryMap:
        """The story map in the file at path, read by the format that reads its extension, each node naming its file
        as a path from project."""
        return self._formats.for_file(path).read_file(path, project, self._on_file)


    def _maps_beside(self, tests: list[Path]) -> list[Path]:
        """The story map each story test belongs to: in its own folder, or the nearest folder above it inside project,
        since story tests sit in epic folders below their map; else the map its text names on a ``Map:`` line, from its
        own folder or from project, for a story test that sits beside the code rather than under its map."""
        found = [StoryMapFiles(path.parent, top=self.project).nearest() or self._named_map(path) for path in tests]
        return list(dict.fromkeys(path for path in found if path))

    def _named_map(self, test: Path) -> Path | None:
        """The story map the story test at test names on a ``Map:`` line, from its own folder or from project; none when
        it names none that is there."""
        named = _MAP_LINE.search(text_at(test))
        if named is None:
            return None
        relative = named.group(1).split("#", 1)[0]
        return next((path for path in (test.parent / relative, self.project / relative) if path.is_file()), None)

    def sources_of(self, test: StorySource) -> StorySources:
        """The story test, and each examples module it imports that is there under project, which an example's facts
        read its exported names from."""
        sources = StorySources()
        sources.add(test.file, test.text)
        for module in test.imported_example_files():
            if long_path(self.project / module).is_file():
                sources.add(module, text_at(self.project / module))
        return sources
