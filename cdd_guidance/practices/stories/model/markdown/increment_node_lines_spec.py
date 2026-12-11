"""The lines a thin slice writes one increment on: a new increment put in after them numbered past every increment
number the thin slice writes, the numbers its notes mention among them, so a new increment never takes the number the
file already uses for another."""

import shutil
import tempfile
from pathlib import Path

from expects import contain, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays

_MAP_FILE = ".context/story-map.md"
_SLICE_FILE = ".context/thin-slice.md"
_STORY_MAP = "# (E) Manage Orders\n\n## (E) Take Orders\n\n### (S) Customer --> Submit Order\n"


def _thin_slice(notes: str) -> str:
    return f"# Thin Slice\n\n### Increment 1: First\n\nThe first.\n\n**Stories in this increment:**\n\n- *Submit Order*\n{notes}"


with description("a thin slice with an increment put in after its last"):
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        (self.root / ".context").mkdir()
        (self.root / _MAP_FILE).write_text(_STORY_MAP, encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    def put_after_first(self, notes: str) -> str:
        (self.root / _SLICE_FILE).write_text(_thin_slice(notes), encoding="utf-8")
        graph = Graph()
        graph.load_files(str(self.root), ["stories"], [_MAP_FILE, _SLICE_FILE])
        first = next(node for node in graph.practices.named("stories").reading.in_graph.nodes() if node.name == "First")
        IncrementNodeLines(first, graph.file_texts).increment_put_after("Second")
        return (self.root / _SLICE_FILE).read_text(encoding="utf-8")

    with it("should number it one past the last increment"):
        expect(self.put_after_first("")).to(contain("### Increment 2: Second\n"))

    with context("whose notes mention an increment numbered higher, merged into another"):
        with it("should number it past the number the notes mention"):
            expect(self.put_after_first("\nIncrement 7 (Track Changes) was merged into this one.\n")).to(contain("### Increment 8: Second\n"))
