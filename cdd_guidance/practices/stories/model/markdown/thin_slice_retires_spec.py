"""A thin slice whose later increment retires stories an earlier one delivered: the increment that changes existing
behaviour names, under **Stories this increment retires:**, the stories its new stories replace, so the map keeps the
existing stories as its spine and every drawn thin slice can mark the ones that will go."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.markdown.thin_slice import ThinSlice
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP = (
    "# (E) Sell Books\n## (E) Take Orders\n"
    "### (S) Customer --> Place Order\n### (S) Customer --> Phone In Order\n### (S) Customer --> Order Online\n"
)

_THIN_SLICE = (
    "# Thin slicing\n"
    "\n"
    "## Increments\n"
    "\n"
    "### Increment 0: Built\n"
    "\n"
    "**Stories in this increment:**\n"
    "\n"
    "- *Place Order*\n"
    "- *Phone In Order*\n"
    "\n"
    "### Increment 1: Online Orders\n"
    "\n"
    "**Stories in this increment:**\n"
    "\n"
    "- *Order Online*\n"
    "\n"
    "**Stories this increment retires:**\n"
    "\n"
    "- *Phone In Order*\n"
)


def _read(text: str) -> tuple:
    """The thin slice text holds, read onto a story map in a folder of its own: the thin slice and the map."""
    folder = Path(SPEC_FOLDERS.made())
    (folder / "thin-slice.md").write_text(text, encoding="utf-8")
    story_map = MarkdownStoryMap().parse(_MAP)
    return ThinSlice.from_folder(folder, story_map, folder), story_map


with description("a thin slice whose later increment retires a story an earlier one delivered"):
    with before.all:
        self.made_all = SPEC_FOLDERS.since()
        self.thin_slice, self.story_map = _read(_THIN_SLICE)

    with after.all:
        made = getattr(self, "made_all", None)
        if made is not None:
            made.remove()

    with context("that is read"):
        with it("should give the later increment the map's stories it retires"):
            expect([story.name for story in self.story_map.increments[1].retires]).to(equal(["Phone In Order"]))

        with it("should keep the retired story delivered by the increment that delivered it"):
            expect([story.name for story in self.story_map.increments[0].stories]).to(equal(["Place Order", "Phone In Order"]))

        with it("should leave the retired story out of the stories the later increment delivers"):
            expect([story.name for story in self.story_map.increments[1].stories]).to(equal(["Order Online"]))

    with context("that is written back unchanged"):
        with it("should write the thin slice it was read from"):
            expect(self.thin_slice.text(self.story_map.increments)).to(equal(_THIN_SLICE))
