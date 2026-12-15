"""The person's budget for a refresh of a few files changed by hand, held on a slice of this repository: the story map,
the story tests of Map Work Into Knowledge Graph, part of the graph's code with its specs, and the spec support those
specs call, read by Stories, Clean Engineering and BDD.

A refresh of 50 files took 68 s on the whole repository on 2026-12-14, most of it reading and linking files the change
never reached, and 20 s once a refresh read again only the stories its files change and linked again only the calls
they change (card f872a04f3ef5). What it read in vain grew with the repository, so a budget on this slice shows it.
The same refreshes on the slice, warm, before that change (30338348e~1) and after it (400fc4d1a):

- the story map and a code file: 7.4 to 7.5 s before, as Stories read every story file again with the map; 0.9 s after
- the story map and a scenarios file: 5.1 s before, for the same reason; 0.9 to 1.0 s after
- two scenarios files: 0.5 to 0.6 s before and after; held here so it stays so
- a spec support file: 2.3 s before, as every spec calling it was linked again; 0.9 s after

stories_read_again_spec and observation_links_refresh_spec hold which files are read and linked again, on a few files.
Reading the slice whole takes about 15 s of this spec, so it is read once and each refresh made on that graph."""

import shutil
import time
from pathlib import Path

from expects import be_below, expect
from mamba import after, before, context, description, it

from harness.graph.file_lines import long_path
from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.folder_reaper import remove_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
_STORY_MAP = ".context/story-map.md"
_STORY_TESTS = "story_tests/map-work-into-knowledge-graph"
# How the story map's line of a story of those story tests links to its scenarios.
_STORY_LINK = f"](../{_STORY_TESTS}/"
_CODE = "harness/graph/file_lines.py"
_SPEC_SUPPORT = "space/session/spec_support/spec_folders.py"
# The files copied, as globs from the repository's root.
_COPIED = (
    _STORY_MAP,
    ".context/config.json",
    f"{_STORY_TESTS}/**/*_story.test.*",
    "harness/graph/[d-g]*.py",
    "space/session/spec_support/*.py",
)
_PRACTICES = ("stories", "clean_engineering", "bdd")
# Each about twice its time on the slice, for a loaded machine, and under its time before card f872a04f3ef5.
_STORY_MAP_WITH_ANOTHER_FILE_BUDGET_SECONDS = 2.0
_TWO_SCENARIOS_FILES_BUDGET_SECONDS = 1.2
_SPEC_SUPPORT_BUDGET_SECONDS = 1.7


class _RepositorySlice:
    """A throwaway copy of the slice, its graph read whole, its files changed as a person's editor changes them."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="ff-"))
        for source in (found for copied in _COPIED for found in _REPOSITORY.glob(copied)):
            target = long_path(self.root / source.relative_to(_REPOSITORY))
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(long_path(source), target)
        (self.root / ".git").mkdir()
        self._changes = 0
        self._graph = Graph()
        self._graph.load_working_copy(str(self.root), {practice: str(self.root) for practice in _PRACTICES}, database=str(self.root), force=True)

    @property
    def scenarios_files(self) -> list[str]:
        """The slice's scenarios files that write a When, in order."""
        found = sorted((self.root / _STORY_TESTS).glob("**/*_story.test.md"))
        return [path.relative_to(self.root).as_posix() for path in found if "*When*" in long_path(path).read_text(encoding="utf-8")]

    def refreshed_after_changing(self, *files: str) -> float:
        """The seconds a refresh of files took in this process once each was changed by hand, the second time: the first
        is the warm-up, as on a server that has run."""
        self._refresh_after_changing(files)
        return self._refresh_after_changing(files)

    def _refresh_after_changing(self, files: tuple[str, ...]) -> float:
        for file in files:
            self._change(file)
        started = time.perf_counter()
        self._graph.reads.refresh([str(self.root / file) for file in files], apart=False)
        return time.perf_counter() - started

    def _change(self, file: str) -> None:
        """Change file by hand: a description added on the story map to a story of the slice's story tests, a When reworded in a scenarios file, a
        function added to a code file."""
        self._changes += 1
        path = long_path(self.root / file)
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".py":
            path.write_text(f"{text}\n\ndef added_by_hand_{self._changes}():\n    return {self._changes}\n", encoding="utf-8")
            return
        marker, added = (_STORY_LINK, f"\n\nDescribed by hand {self._changes}.") if file == _STORY_MAP else ("*When*", f" again {self._changes}")
        line_end = text.index("\n", text.index(marker))
        path.write_text(f"{text[:line_end]}{added}{text[line_end:]}", encoding="utf-8")


with description("a graph of a slice of this repository") as self:
    with before.all:
        self.slice = _RepositorySlice()

    with after.all:
        remove_folder(self.slice.root)

    with context("with its story map and a code file changed by hand"):
        with before.all:
            self.took = self.slice.refreshed_after_changing(_STORY_MAP, _CODE)

        with it("should refresh both within their budget"):
            expect(self.took).to(be_below(_STORY_MAP_WITH_ANOTHER_FILE_BUDGET_SECONDS))

    with context("with its story map and a scenarios file changed by hand"):
        with before.all:
            self.took = self.slice.refreshed_after_changing(_STORY_MAP, self.slice.scenarios_files[0])

        with it("should refresh both within their budget"):
            expect(self.took).to(be_below(_STORY_MAP_WITH_ANOTHER_FILE_BUDGET_SECONDS))

    with context("with two scenarios files changed by hand"):
        with before.all:
            self.took = self.slice.refreshed_after_changing(*self.slice.scenarios_files[:2])

        with it("should refresh both within their budget"):
            expect(self.took).to(be_below(_TWO_SCENARIOS_FILES_BUDGET_SECONDS))

    with context("with the spec support its specs call changed by hand"):
        with before.all:
            self.took = self.slice.refreshed_after_changing(_SPEC_SUPPORT)

        with it("should refresh it within its budget"):
            expect(self.took).to(be_below(_SPEC_SUPPORT_BUDGET_SECONDS))
