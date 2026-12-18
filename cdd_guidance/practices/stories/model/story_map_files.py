"""Where story maps and story files sit. This is the one place that knows a story map's file name, a story's own file
name, the files scenarios and increments are written in, and which folders are searched for them, so the practice, the
markdown format, its links, and a story test's reader all find the same files."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Iterable, Iterator, List, Optional

from harness.annotations.name import Name
from harness.graph.file_lines import walk
from harness.graph.graph import Source
from harness.graph.skipped_folders import skips_folder
from harness.markdown.front_matter import FrontMatter
from harness.process.whole_path import whole_path


def source_at(file: str, start: int = 0, end: int | None = None) -> Source:
    """Where a story node sits: its file and its first and last line, 0 while the line is not known; one line when no
    last line is given."""
    return Source(file, start, start if end is None else end)


def path_from(base: Path, path: Path) -> str:
    """*path* as a path from *base*, the way a node names its file; its bare name when it sits outside *base*."""
    resolved = whole_path(path)
    if base != resolved and base not in resolved.parents:
        return resolved.name
    return resolved.relative_to(base).as_posix()

# The formats a story map is read from, in the order one is chosen when a map is in several: markdown, then the drawio.
STORY_MAP_SUFFIXES = (".md", ".drawio")
# Documents go in a folder's `.context` while code sits straight in the folder, so a story map may sit in either.
CONTEXT_FOLDER = ".context"
# A project keeps its story map in its `.context` and the map's scenarios and story tests in `story_tests` beside it,
# one folder per epic and sub-epic.
STORY_TESTS_FOLDER = "story_tests"
# How a story test that drives a screen ends before its language's extension: a browser story test, run by Playwright
# against the real server (`.story.ui.spec`), or a page-tier story test, run by vitest on the page's own components
# with no browser (`.story.ui.test`). Both say their story and scenarios by their describe names.
SCREEN_SPEC_STEMS = (".story.ui.spec", ".story.ui.test")
# A screen spec's name ends in its stem and its language's one extension, so a helper or a backup named after it, such
# as `orders.story.ui.spec.ts.bak` or `place-order.story.ui.test.helpers.ts`, is no story test.
_SCREEN_SPEC_NAME = re.compile(rf"(?:{'|'.join(re.escape(stem) for stem in SCREEN_SPEC_STEMS)})\.\w+$")


def is_screen_spec_file(file: "str | Path") -> bool:
    """Whether the file at file is a story test that drives a screen, in a browser or on the page's own components: its
    name ends in one of SCREEN_SPEC_STEMS and its language's extension."""
    name = str(file).replace("\\", "/").rpartition("/")[2]
    return bool(_SCREEN_SPEC_NAME.search(name))


_MARKDOWN = ".md"
# A story's own markdown file: `submit_order_story.test.md`, `submit_order_story.spec.md`.
STORY_FILE_SUFFIXES = ("_story.test.md", "_story.spec.md")
# What the front matter of a scenarios file says it is (`artifact: [story-scenarios]`), as the scenarios template
# writes it, so a file of scenarios with no step yet still reads as one.
SCENARIOS_ARTIFACT = "story-scenarios"
_SCENARIOS_TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "md" / "scenarios.md"


class ScenariosTemplateWithoutSettings(Exception):
    """The scenarios template a story's first scenarios file takes its settings from is not there, or opens with none,
    so the file would be written under an empty settings block that says nothing of what it is."""

    def __init__(self, template: Path) -> None:
        self.template = template
        why = "is not there" if not template.is_file() else "opens with no settings between --- lines"
        super().__init__(f"the scenarios template {template} {why}; a story's first scenarios file is written under its settings")


def scenarios_front_matter() -> str:
    """The front matter the scenarios template opens a scenarios file with, its ``---`` lines included, which a story's
    first scenarios file is written under; refused, naming the template, when it is not there or opens with no settings
    (*ScenariosTemplateWithoutSettings*)."""
    settings = FrontMatter.of_file(_SCENARIOS_TEMPLATE).settings
    if not settings.strip():
        raise ScenariosTemplateWithoutSettings(_SCENARIOS_TEMPLATE)
    return f"---\n{settings}\n---"


# What the name of a file holding scenarios every tier runs says, in each language: `fill_cart.story.shared.py`.
SHARED_STORY_FILE = ".story.shared."
# The markdown a map's increments are written in, in the order a folder is searched for them.
THIN_SLICING_FILES = ("thin-slicing.md", "thin-slice.md", "thin-slices.md", "increments.md")
# The name a map's first thin slice is written under, in a folder that holds none yet.
NEW_THIN_SLICE_FILE = "thin-slice.md"


def map_files_beside(story_map: Path) -> list[Path]:
    """The thin slice beside the story map at story_map, when it is a story map and one is on disk: the file its
    increments are read from."""
    if not is_story_map_file(story_map):
        return []
    found = StoryMapFiles(story_map.parent).thin_slicing()
    return [found] if found is not None else []


def story_tests_beside(story_map: Path) -> Path | None:
    """The folder a story map's story files sit in, named for the map's epics: the story_tests beside the map, or beside
    the .context that keeps it; none when there is none."""
    folder = story_map.parent
    candidates = [folder / STORY_TESTS_FOLDER, *([folder.parent / STORY_TESTS_FOLDER] if folder.name == CONTEXT_FOLDER else [])]
    return next((each for each in candidates if each.is_dir()), None)


def story_tests_of(source: Path) -> Path | None:
    """The story_tests folder of source, a story map or a story file in it; none when there is none."""
    return next((folder for folder in source.parents if folder.name == STORY_TESTS_FOLDER), None) or story_tests_beside(source)


def is_story_map_file(path: Path | str) -> bool:
    """A story map is a markdown or drawio file named story-map (or story_map), alone or after a prefix."""
    path = Path(path)
    stem = Name(path.stem).title_slug
    return path.suffix.lower() in STORY_MAP_SUFFIXES and (stem == "story-map" or stem.endswith("-story-map"))


# What marks a folder as a project's own: its git checkout. A folder holding `.sessions` need not be one: a home folder can.
_PROJECT_MARKS = (".git",)
# The folders and file names scenarios are written in, in the order a folder's scenario files are read.
_SCENARIO_FOLDERS = ("scenarios", "md")
_SCENARIO_FILES = ("scenarios.md",)
_STORY_SCENARIO_FILES = ("story-scenarios.md",)
_STORIES_FOLDER = "stories"
# The file a story map saved as JSON is written to.
STORY_GRAPH_FILE = "story-graph.json"


def _scenario_file_kind(relative: PurePosixPath) -> Optional[int]:
    """Which kind of scenario file a markdown path is, by the order they are read in; none for another markdown file."""
    folders = relative.parts[:-1]
    kinds = (
        any(folder in _SCENARIO_FOLDERS[:1] for folder in folders) or relative.name in _SCENARIO_FILES,
        any(folder in _SCENARIO_FOLDERS[1:] for folder in folders),
        relative.name.endswith(STORY_FILE_SUFFIXES),
        relative.name in _STORY_SCENARIO_FILES,
        _STORIES_FOLDER in folders,
    )
    return next((index for index, matches in enumerate(kinds) if matches), None)


def may_hold_scenarios(path: Path) -> bool:
    """Whether path, a whole path, may be a markdown file scenarios are written in, told by its name and every folder
    above it: a folder's own walk reads only the folders below where it starts, so this says yes to some files no walk
    takes, never no to one a walk takes."""
    return Path(path).suffix.lower() == ".md" and _scenario_file_kind(PurePosixPath(Path(path).as_posix())) is not None


class StoryMapFiles:
    """The story maps around one folder: the one in it or the nearest folder above it, up to the top folder the search
    stops at (the project the folder belongs to, when one is given), and the ones below it."""

    def __init__(self, folder: Path, top: Optional[Path] = None) -> None:
        folder = whole_path(folder)
        self.folder = folder.parent if folder.is_file() else folder
        self.top = whole_path(top) if top is not None else None

    def nearest(self) -> Optional[Path]:
        """The story map in this folder or the nearest folder above it, up to the top folder, or in that folder's
        ``.context``, in markdown, the story map's current format: a drawing of a map is a render format the graph reads
        no story from (CDR 0006). A map outside the project is another project's, and the folders above a project can
        hold far more files than it."""
        for candidate in self._this_and_above():
            markdown = [path for path in self._maps_in(candidate) if path.suffix.lower() == _MARKDOWN]
            if markdown:
                return markdown[0]
        return None

    def holds_story_tests_of_a_map(self) -> bool:
        """Whether this folder is the `story_tests` a project keeps beside its story map, in the project's folder or
        its `.context`: the story tests there give that map's stories their scenarios."""
        return self.folder.name == STORY_TESTS_FOLDER and bool(self._maps_in(self.folder.parent))

    def story_graph(self) -> Optional[Path]:
        """The story map this folder holds saved as JSON (``story-graph.json``); none when it holds none."""
        saved = self.folder / STORY_GRAPH_FILE
        return saved if saved.is_file() else None


    def markdown_below(self) -> List[Path]:
        """The markdown story maps this folder holds: its own when it has one, else every one in the folders below it."""
        own = [path for path in self._maps_in(self.folder) if path.suffix.lower() == _MARKDOWN]
        if own:
            return own
        return sorted(path for path in self._markdown_below() if is_story_map_file(path))

    def thin_slicing(self) -> Optional[Path]:
        """The markdown that slices the map into increments: `thin-slicing.md` (or `thin-slice.md`, `thin-slices.md`,
        `increments.md`, in that order), in this folder, else the first in the folders below it; none when there is
        none."""
        for name in THIN_SLICING_FILES:
            beside = self.folder / name
            if beside.is_file():
                return whole_path(beside)
        # Only a folder with no thin slice beside it walks the folders below, which on a real project hold every
        # scenarios file and story test.
        below = list(self._markdown_below())
        for name in THIN_SLICING_FILES:
            found = next((path for path in below if path.name == name), None)
            if found is not None:
                return found
        return None

    def scenario_files_below(self) -> List[Path]:
        """Each markdown file scenarios are written in, in this folder and the folders below it: in a `scenarios`, `md`
        or `stories` folder, a `scenarios.md` or `story-scenarios.md`, or a story's own file. Grouped by the kind of
        file in that order, then by path, so a folder's scenarios read in the same order every time."""
        return self.scenario_files_among([path for walked in self.story_folders() for path in self._markdown_in(walked)])

    def scenario_files_among(self, files: Iterable[Path]) -> List[Path]:
        """Those of files, whole paths, that ``scenario_files_below`` reads, in the order it reads them, so a read of some
        of them gives a story its scenarios and its headings in the order a read of them all does."""
        walked = self.story_folders()
        markdown = [(path, folder) for path in files if path.suffix.lower() == _MARKDOWN for folder in walked if folder in path.parents]
        found = [(kind, path) for path, folder in markdown for kind in [_scenario_file_kind(PurePosixPath(path.relative_to(folder).as_posix()))] if kind is not None]
        return [path for _kind, path in sorted(found)]

    def story_folders(self) -> List[Path]:
        """The folders this folder's story files sit in: this folder and, for a project's `.context`, the project's
        `story_tests` beside it, where the map kept in that `.context` has its scenarios and story tests."""
        story_tests = self.folder.parent / STORY_TESTS_FOLDER
        return [self.folder, whole_path(story_tests)] if self.folder.name == CONTEXT_FOLDER and story_tests.is_dir() else [self.folder]

    def _markdown_below(self) -> Iterator[Path]:
        """Every markdown file in this folder and the folders below it, and in the `story_tests` beside a project's
        `.context`."""
        for walked in self.story_folders():
            yield from self._markdown_in(walked)

    def _markdown_in(self, top: Path) -> Iterator[Path]:
        """Every markdown file in top and the folders below it, entering each folder's `.context`, where documents are
        kept, and no folder a working-copy scan never enters."""
        return self._files_in(top, (_MARKDOWN,))

    def _files_in(self, top: Path, endings: tuple) -> Iterator[Path]:
        """Every file in top and the folders below it whose name ends with one of endings, entering each folder's
        `.context` and no folder a working-copy scan never enters."""
        for folder, folders, names in walk(top):
            folders[:] = sorted(name for name in folders if name == CONTEXT_FOLDER or not skips_folder(name))
            yield from (whole_path(Path(folder, name)) for name in sorted(names) if name.lower().endswith(endings))

    def _this_and_above(self) -> List[Path]:
        """This folder and those above it, up to the top folder; with none given, up to the project the folder sits
        in (the nearest folder holding a git checkout), and this folder alone when it sits in no
        project: a temporary folder's parent can hold hundreds of thousands of files."""
        folders = [self.folder, *self.folder.parents]
        top = self.top if self.top is not None else next((folder for folder in folders if self._is_project(folder)), self.folder)
        if top not in folders:
            return folders
        return folders[: folders.index(top) + 1]

    def _maps_in(self, folder: Path) -> List[Path]:
        """The story maps in folder and its `.context`; none in a folder that is not there, such as a ticket's worktree
        before the ticket is opened."""
        held = [path for place in (folder, folder / CONTEXT_FOLDER) if place.is_dir() for path in place.iterdir()]
        return sorted(whole_path(path) for path in held if path.is_file() and is_story_map_file(path))

    def _is_project(self, folder: Path) -> bool:
        return any((folder / mark).exists() for mark in _PROJECT_MARKS)


def story_path_in(file: str, name: str) -> str:
    """The path of the story called name in the story file file, a scenarios file or a story test in code: the folders
    file sits in under ``story_tests``, the epic and sub-epic that hold the story, then the kebab case of name; empty
    for a file outside ``story_tests``, whose folders name no epic. A last folder named as the story is the story's own folder, as the acceptance tests
    fidelity declares it (``{epic}/{sub-epic}/{story}/{story_snake}_story.test.md``), and no epic."""
    folders = PurePosixPath(file.replace("\\", "/")).parent.parts
    if STORY_TESTS_FOLDER not in folders:
        return ""
    under = list(folders[len(folders) - folders[::-1].index(STORY_TESTS_FOLDER):])
    own = Name(name.strip()).kebab
    if under and under[-1] == own:
        under.pop()
    return "/".join([*under, own])


# Where a story file's own name ends and the kind of story file it is begins: `move_ticket_story.test.md`,
# `move-ticket.story.shared.py`.
_STORY_FILE_KIND = re.compile(r"(?:_story\.|\.story\.)")


def story_paths_in(file: str, name: str) -> list[str]:
    """Each path the story called name in the story file file may have, the one ``story_path_in`` gives first. A last
    folder named as the story is the story's own folder, or the folder of a sub-epic of the story's name holding a story
    file one folder too high, as the board's Move Ticket browser test sat: the second path is the story of that name
    under the sub-epic. A last folder named as the file is a story's own folder, so a story the file names that is not
    the folder's, such as one its scenarios were moved to, is under the sub-epic above it. A join takes the first path
    the map holds, so a story file never draws a second story of a name the map holds."""
    first = story_path_in(file, name)
    if not first:
        return []
    folders = PurePosixPath(file.replace("\\", "/")).parent.parts
    last = folders[-1] if folders and folders[-1] != STORY_TESTS_FOLDER else ""
    own = Name(name.strip()).kebab
    stem = Name(_STORY_FILE_KIND.split(PurePosixPath(file.replace("\\", "/")).name, maxsplit=1)[0]).kebab
    paths = [first]
    if last == own:
        paths.append(f"{first}/{own}")
    elif last and last == stem:
        paths.append(f"{first.rsplit('/', 2)[0]}/{own}" if first.count("/") >= 2 else own)
    return paths
