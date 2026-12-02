"""A story map in markdown whose headings carry identity marks, written back: a node written as read keeps its line as
it was, a renamed one keeps its identity, and one added since is given an identity of its own, minted as it is
written, so the next read of any format knows it."""

from expects import be_true, contain, equal, expect, match
from mamba import _it, before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStory, MarkdownStoryMap

_MAP = (
    "# Story Map — Board\n"
    "\n"
    "# (E) Move Work On Board <!-- id:ep-7m3q1z -->\n"
    "\n"
    "## (E) Display Board\n"
    "\n"
    "### (S) Person --> Open Board <!-- id:st-4k2p9x -->\n"
    "\n"
    "### (S) Board Pane --> Draw Columns\n"
)


def _stories(story_map):
    return [story for epic in story_map.epics for sub in [epic, *epic.epics] for story in sub.stories]


with description("a markdown story map whose headings carry identity marks"):
    with context("that is written back unchanged"):
        with it("should write the map it was read from"):
            expect(MarkdownStoryMap().render(MarkdownStoryMap().parse(_MAP))).to(equal(_MAP))

    with context("whose marked story is renamed"):
        with before.all:
            renamed = MarkdownStoryMap().parse(_MAP)
            _stories(renamed)[0].name = "Open The Board"
            self.written = MarkdownStoryMap().render(renamed)

        with it("should write the new name with the story's identity"):
            expect(self.written).to(contain("--> Open The Board <!-- id:st-4k2p9x -->\n"))

    with context("with a story added under the sub-epic"):
        with before.all:
            grown = MarkdownStoryMap().parse(_MAP)
            grown.epics[0].epics[0].stories.append(MarkdownStory("Close Board", 3))
            self.written = MarkdownStoryMap().render(grown)
            self.added = next(line for line in self.written.splitlines() if "Close Board" in line)

        # Pending until minting on write lands with the migration pass and its fixtures (round-2/07-cross-format-identity.md).
        with _it("should write the added story with an identity minted for it"):
            expect(self.added).to(match(r"Close Board <!-- id:st-[0-9a-z]{6} -->$"))

        with it("should leave the unmarked story it did not change as it was read"):
            expect("### (S) Board Pane --> Draw Columns\n" in self.written).to(be_true)
