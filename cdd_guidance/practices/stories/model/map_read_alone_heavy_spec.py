"""The person's limits for reading a story file changed by hand again, held on this repository's own story map and story
tests: 10 s for the story map, 5 s for one other file, in CDD's own working time (2026-12-14). Each figure is the time
of one refresh in this process, from the call to the graph holding the change, its rules run, after a first refresh of
the same kind as a warm-up, and is recorded as a measured fact under the cell it fills in the table of combinations.

On a copy of the whole repository, one description changed by hand on the story map was read again in 0.70 to 0.80 s with
its rules at 656eddd08, against 1.4 to 1.5 s before the card, and one step of a scenarios file in 0.74 s against 0.86 s
(card 6a49c46a2354). A story test whose story only it holds read every story file again, 16.6 to 20.8 s, before card
277f7e1f10eb. map_read_alone_spec holds which nodes are recorded again, on a few stories."""

import shutil
import time
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.git.git import Git
from harness.graph.file_lines import long_path
from harness.graph.graph import Graph
from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact_log import FactAlreadyRecorded
from harness.metrics.measurements import Measurements
from harness.metrics.target import Target
from space.session.spec_support.copied_tree import copy_tree
from space.session.spec_support.folder_reaper import remove_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[4]
_STORY_MAP = ".context/story-map.md"
_SCENARIOS = "story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/switch-format-on-and-synch-it/switch_format_on_and_synch_it_story.test.md"
# A story test whose story the story map does not hold, under the top epic with the most such stories.
_OFF_THE_MAP = "story_tests/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/browse-ticket-folder/browse_ticket_folder_story.test.py"
# How the story map's line of a story links to its scenarios in that sub-epic.
_STORY_LINK = "](../story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/"
_COPIED = (_STORY_MAP, ".context/thin-slice.md", ".context/config.json", "story_tests")
_PRACTICES = ("stories", "clean_engineering", "bdd")
_DATASET = "cdd-story-map-and-story-tests"


class _StoriesCopied:
    """A throwaway copy of this repository's story map and story tests, its graph read whole, its files changed as a
    person's editor changes them."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="ma-"))
        for path in _COPIED:
            source, target = _REPOSITORY / path, self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                copy_tree(long_path(source), long_path(target), ignore=shutil.ignore_patterns("__pycache__", "node_modules", "*.png"))
            else:
                shutil.copyfile(long_path(source), long_path(target))
        # The story tests hold targets, whose measured facts the Performance overlay orders by the commits of a checkout.
        git = Git(self.root)
        git.run("init", "-q")
        git.run("-c", "user.name=spec", "-c", "user.email=spec@example.invalid", "commit", "-q", "--allow-empty", "-m", "copied")
        self._changes = 0
        self._graph = Graph()
        self._graph.load_working_copy(str(self.root), {practice: str(self.root) for practice in _PRACTICES}, database=str(self.root), force=True)

    def refreshed_after_adding(self, file: str, after_line: str, added: str) -> float:
        """The seconds a refresh of file took once added was written by hand after the first line that holds after_line,
        the second time: the first is the warm-up, as on a server that has run."""
        return [self._refreshed_after_adding(file, after_line, added) for _ in range(2)][-1]

    def _refreshed_after_adding(self, file: str, after_line: str, added: str) -> float:
        self._changes += 1
        path = long_path(self.root / file)
        text = path.read_text(encoding="utf-8")
        line_end = text.index("\n", text.index(after_line))
        path.write_text(f"{text[:line_end]}{added} {self._changes}{text[line_end:]}", encoding="utf-8")
        started = time.perf_counter()
        self._graph.reads.refresh([str(path)], apart=False, checks=True)
        return time.perf_counter() - started


def _meets(cell: str, limit: float, took: float) -> bool:
    """Whether took, recorded as the measured fact of cell on the commit checked out, keeps to limit. One figure for each
    commit is kept, so a second run on a commit is only judged."""
    target = Target(cell, SPEED, limit, _DATASET)
    try:
        Measurements(_REPOSITORY).record(target, took)
    except FactAlreadyRecorded:
        pass
    return target.met_by(took)


with description("a graph of this repository's story map and story tests, a file of them changed by hand") as self:
    with before.all:
        self.stories = _StoriesCopied()

    with after.all:
        remove_folder(self.stories.root)

    with context("with a description added on the story map"):
        with before.all:
            self.took = self.stories.refreshed_after_adding(_STORY_MAP, _STORY_LINK, "\n\nDescribed by hand")

        with it("should read the map again within the person's limit for it"):
            expect(_meets(f"story/change-description/hand-edit/{_DATASET}", 10.0, self.took)).to(equal(True))

    with context("with a step of a scenarios file reworded"):
        with before.all:
            self.took = self.stories.refreshed_after_adding(_SCENARIOS, "*When*", " again")

        with it("should read the file again within the person's limit for one file"):
            expect(_meets(f"step/change-text/hand-edit/{_DATASET}", 5.0, self.took)).to(equal(True))

    with context("with a comment added to a story test whose story the story map does not hold"):
        with before.all:
            self.took = self.stories.refreshed_after_adding(_OFF_THE_MAP, "from __future__ import annotations", "\n# Written by hand")

        with it("should read the file again within the person's limit for one file"):
            expect(_meets(f"story-off-the-map/change-code/hand-edit/{_DATASET}", 5.0, self.took)).to(equal(True))
