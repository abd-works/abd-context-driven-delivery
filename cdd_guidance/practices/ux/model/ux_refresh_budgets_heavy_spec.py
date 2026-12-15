"""The person's budget for a refresh of a UX map or a scenarios file changed by hand, held on a slice of this
repository: its story map, every markdown scenarios file, and its own UX map, read by Stories and UX.

On that slice on 2026-12-14 (card 400e2767a734), warm, a refresh of the UX map took 0.28 to 0.35 s and one of a
scenarios file 0.29 to 0.30 s. Of the UX map's refresh, the links between documents took 0.08 to 0.10 s, following 886
links of the 50 scenarios files that name ux.json, before they followed only the links to the files a refresh read
(0.05 s, none followed); linking every interaction's When and Then again took 0.016 s on any refresh before it linked
only those whose steps' file was read or whose pair lost a step (0.004 s). Each budget is about twice those times, for
a loaded machine, so a refresh that reads or links the whole map or every scenarios file again fails here.
graph_reading_spec and document_links_spec hold which interactions and links are followed again, on a few files.
Reading the slice whole takes a few seconds of this spec, so it is read once and each refresh made on that graph."""

import shutil
import time
from pathlib import Path

from expects import be_below, expect
from mamba import after, before, context, description, it

from harness.graph.file_lines import long_path
from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.folder_reaper import remove_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[4]
_UX_FOLDER = "harness/.context/ux"
_UX_MAP = f"{_UX_FOLDER}/ux.json"
# The files copied, as globs from the repository's root.
_COPIED = (".context/story-map.md", "story_tests/**/*_story.test.md", _UX_MAP)
_UX_MAP_BUDGET_SECONDS = 0.7
_SCENARIOS_FILE_BUDGET_SECONDS = 0.7


class _RepositorySlice:
    """A throwaway copy of the slice, its graph read whole, its files changed as a person's editor changes them."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="ux-"))
        for source in (found for copied in _COPIED for found in _REPOSITORY.glob(copied)):
            target = long_path(self.root / source.relative_to(_REPOSITORY))
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(long_path(source), target)
        (self.root / ".git").mkdir()
        self._changes = 0
        self._graph = Graph()
        roots = {"stories": str(self.root), "ux": str(self.root / _UX_FOLDER)}
        self._graph.load_working_copy(str(self.root), roots, database=str(self.root), force=True)

    @property
    def scenarios_file(self) -> str:
        """The first scenarios file of the slice that writes a When."""
        found = sorted((self.root / "story_tests").glob("**/*_story.test.md"))
        return next(path.relative_to(self.root).as_posix() for path in found if "*When*" in long_path(path).read_text(encoding="utf-8"))

    def refreshed_after_changing(self, file: str) -> float:
        """The seconds a refresh of file took in this process once it was changed by hand, the second time: the first is
        the warm-up, as on a server that has run."""
        self._refresh_after_changing(file)
        return self._refresh_after_changing(file)

    def _refresh_after_changing(self, file: str) -> float:
        self._change(file)
        started = time.perf_counter()
        self._graph.reads.refresh([str(self.root / file)], apart=False)
        return time.perf_counter() - started

    def _change(self, file: str) -> None:
        """Change file by hand: the UX map saved again with a line added at its end, a When reworded in a scenarios file."""
        self._changes += 1
        path = long_path(self.root / file)
        text = path.read_text(encoding="utf-8")
        if file == _UX_MAP:
            path.write_text(f"{text}\n", encoding="utf-8")
            return
        line_end = text.index("\n", text.index("*When*"))
        path.write_text(f"{text[:line_end]} again {self._changes}{text[line_end:]}", encoding="utf-8")


with description("a graph of this repository's story map, scenarios files and UX map") as self:
    with before.all:
        self.slice = _RepositorySlice()

    with after.all:
        remove_folder(self.slice.root)

    with context("with its UX map changed by hand"):
        with before.all:
            self.took = self.slice.refreshed_after_changing(_UX_MAP)

        with it("should refresh it within its budget"):
            expect(self.took).to(be_below(_UX_MAP_BUDGET_SECONDS))

    with context("with a scenarios file changed by hand"):
        with before.all:
            self.took = self.slice.refreshed_after_changing(self.slice.scenarios_file)

        with it("should refresh it within its budget"):
            expect(self.took).to(be_below(_SCENARIOS_FILE_BUDGET_SECONDS))
