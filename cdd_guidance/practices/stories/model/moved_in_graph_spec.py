"""A Stories file as it reads now, once an edit put a new epic or story's lines in it: the part its read begins at a
line, which the knowledge graph takes as the new node (*MovedInGraph* ``added_at``)."""

import shutil
from pathlib import Path

from expects import be_none, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP_FILE = "story-map.md"
_STORY_MAP = (
    "# (E) Sell Books\n"
    "\n"
    "## (E) Take Orders\n"
    "\n"
    "### (S) Customer --> Gift Order\n"
    "\n"
    "### (S) Customer --> Pay Order\n"
)


with description("a story map file as it reads now"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / _MAP_FILE).write_text(_STORY_MAP, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
        self.parts = self.graph.practices.named("stories").reading.parts_as_read(_MAP_FILE)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("at the line a story's heading is on"):
        with it("should begin that story"):
            expect(self.parts.part_at_line(7).name).to(equal("Pay Order"))

    with context("at the line a sub-epic's heading is on"):
        with it("should begin that sub-epic"):
            expect(self.parts.part_at_line(3).name).to(equal("Take Orders"))

    with context("at a blank line"):
        with it("should begin no part"):
            expect(self.parts.part_at_line(6)).to(be_none)
