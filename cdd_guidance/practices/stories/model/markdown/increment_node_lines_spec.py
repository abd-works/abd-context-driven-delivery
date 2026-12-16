"""The lines a thin slice writes one increment on: a new increment put in after them numbered past every increment
number the thin slice writes, the numbers its notes mention among them, so a new increment never takes the number the
file already uses for another."""

import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from cdd_guidance.practices.stories.model.markdown.increment_node_lines import IncrementNodeLines
from cdd_guidance.practices.stories.model.markdown.thin_slice import DeliveredLines, ThinSlice
from cdd_guidance.practices.stories.model.story_map import StoryMap
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP_FILE = ".context/story-map.md"
_SLICE_FILE = ".context/thin-slice.md"
_STORY_MAP = "# (E) Manage Orders\n\n## (E) Take Orders\n\n### (S) Customer --> Submit Order\n"


def _thin_slice(notes: str) -> str:
    return f"# Thin Slice\n\n### Increment 1: First\n\nThe first.\n\n**Stories in this increment:**\n\n- *Submit Order*\n{notes}"


with description("a thin slice with an increment put in after its last"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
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


_GAPPED_SLICE = (
    "# Thin Slice\n\n"
    "### Increment 0: Built\n\n**Stories in this increment:**\n\n- *Submit Order*\n\n"
    "### Increment 1: First\n\nIncrement 3 (Track Changes) was merged into this one.\n\n**Stories in this increment:**\n\n"
    "### Increment 2: Second\n\n**Stories in this increment:**\n\n"
    "### Increment 4: Third\n\n**Stories in this increment:**\n"
)


with description("a thin slice whose increment numbers skip the number of an increment merged into another"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / ".context").mkdir()
        (self.root / _MAP_FILE).write_text(_STORY_MAP, encoding="utf-8")
        (self.root / _SLICE_FILE).write_text(_GAPPED_SLICE, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE, _SLICE_FILE])
        self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    def headings(self) -> list:
        return [line for line in (self.root / _SLICE_FILE).read_text(encoding="utf-8").splitlines() if line.startswith("### ")]

    with context("with its last increment moved before the first (card e5986fc226b9)"):
        with before.each:
            IncrementNodeLines(self.nodes["Third"], self.graph.file_texts).moved_before(self.nodes["First"])

        with it("should give the headings, in their new order, the numbers they carried, the merged increment's number still skipped"):
            expect(self.headings()).to(equal(["### Increment 0: Built", "### Increment 1: Third", "### Increment 2: First", "### Increment 4: Second"]))

        with it("should end the file as it did, with no blank line left where the last increment was (card 7cb68d2b7fa1)"):
            expect((self.root / _SLICE_FILE).read_text(encoding="utf-8")[-40:]).to(equal("### Increment 4: Second\n\n**Stories in this increment:**\n"[-40:]))


_NEXT = "## What is next\n\nAda's words.\n\n### Increment of hope\n\n- *Submit Order*\n"
_FENCED = "```\n## no heading\n```\n\n"
_SECTIONED_SLICE = (
    "# Thin Slice\n\n"
    f"### Increment 1: First\n\n{_FENCED}**Stories in this increment:**\n\n- *Submit Order*\n\n"
    "## Parked\n\nBo's words.\n\n"
    f"### Increment 2: Second\n\n**Stories in this increment:**\n\n{_NEXT}"
)


with description("a thin slice with sections a person wrote between its increments and after the last (card 9b99bbcde8f2)"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / ".context").mkdir()
        (self.root / _MAP_FILE).write_text(_STORY_MAP, encoding="utf-8")

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with before.each:
        (self.root / _SLICE_FILE).write_text(_SECTIONED_SLICE, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE, _SLICE_FILE])
        self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}

    def edited(self, name: str, edit: str, *arguments) -> str:
        getattr(IncrementNodeLines(self.nodes[name], self.graph.file_texts), edit)(*arguments)
        return (self.root / _SLICE_FILE).read_text(encoding="utf-8")

    with it("should keep the section after the last increment when that increment is taken out"):
        expect(self.edited("Second", "taken_out")).to(equal(_SECTIONED_SLICE.replace("### Increment 2: Second\n\n**Stories in this increment:**\n\n", "")))

    with it("should keep each section where it stands when an increment moves"):
        moved = self.edited("Second", "moved_before", self.nodes["First"])
        expect([line for line in moved.splitlines() if line.startswith("##")]).to(equal(["### Increment 1: Second", "### Increment 2: First", "## no heading", "## Parked", "## What is next", "### Increment of hope"]))
        expect(moved).to(contain(f"Bo's words.\n\n{_NEXT}"))

    with it("should take a new increment above the section after the last"):
        expect(self.edited("Second", "increment_put_after", "Third")).to(contain(f"### Increment 3: Third\n\n**Stories in this increment:**\n\n{_NEXT}"))

    with it("should read no story of a section as one the increment delivers, and write the file back as it was"):
        text = DeliveredLines(_SECTIONED_SLICE).renamed("Submit Order", "Send Order")
        expect(text).to(equal(_SECTIONED_SLICE.replace("- *Submit Order*\n\n## Parked", "- *Send Order*\n\n## Parked")))
        story_map = StoryMap()
        expect(ThinSlice.from_folder(self.root / ".context", story_map, self.root).text(story_map.increments)).to(equal(_SECTIONED_SLICE))
