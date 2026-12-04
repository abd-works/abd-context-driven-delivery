"""A thin slice whose increment headings carry identity marks: each increment carries the identity its heading names, is
named without the mark, and is written back with it, so a tool names an increment by its identity as it names every
other part of the story map."""

import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.markdown.thin_slice import ThinSlice

_MAP = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n### (S) Customer --> Cancel Order\n"

_THIN_SLICE = (
    "# Thin slicing\n"
    "\n"
    "## Increments\n"
    "\n"
    "### Increment 1: First Sales <!-- id:in-4k2p9x -->\n"
    "\n"
    "**Stories in this increment:**\n"
    "\n"
    "- *Place Order*\n"
    "\n"
    "### Increment 2: Change Of Mind\n"
    "\n"
    "**Stories in this increment:**\n"
    "\n"
    "- *Cancel Order*\n"
)


def _read(text: str) -> tuple:
    """The thin slice text holds, read onto a story map in a folder of its own: the thin slice and the map."""
    folder = Path(tempfile.mkdtemp())
    (folder / "thin-slice.md").write_text(text, encoding="utf-8")
    story_map = MarkdownStoryMap().parse(_MAP)
    return ThinSlice.from_folder(folder, story_map, folder), story_map


with description("a thin slice whose increment headings carry identity marks"):
    with before.all:
        self.thin_slice, self.story_map = _read(_THIN_SLICE)

    with context("that is read"):
        with it("should give an increment the identity its heading names"):
            expect(self.story_map.increments[0].identity).to(equal("in-4k2p9x"))

        with it("should name the increment without the mark"):
            expect(self.story_map.increments[0].name).to(equal("First Sales"))

        with it("should give an increment whose heading carries none no identity"):
            expect(self.story_map.increments[1].identity).to(equal(""))

    with context("that is written back unchanged"):
        with it("should write the thin slice it was read from"):
            expect(self.thin_slice.text(self.story_map.increments)).to(equal(_THIN_SLICE))

    with context("whose marked increment is renamed"):
        with before.all:
            thin_slice, story_map = _read(_THIN_SLICE)
            story_map.increments[0].name = "First Orders"
            self.written = thin_slice.text(story_map.increments)

        with it("should write the new name with the increment's identity"):
            expect(self.written).to(contain("### Increment 1: First Orders <!-- id:in-4k2p9x -->\n"))

    with context("whose unmarked increment is given an identity"):
        with before.all:
            thin_slice, story_map = _read(_THIN_SLICE)
            story_map.increments[1].identity = "in-7m3q1z"
            self.written = thin_slice.text(story_map.increments)

        with it("should write its heading with that identity"):
            expect(self.written).to(contain("### Increment 2: Change Of Mind <!-- id:in-7m3q1z -->\n"))
