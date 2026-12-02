"""A scenarios markdown document whose headings carry identity marks: each scenario carries the identity its heading
names, is named without the mark, and the document writes the marks back where they were."""

from expects import contain, equal, expect, match
from mamba import _it, before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap

_DOCUMENT = (
    "# Sub-epic: Display Board\n"
    "\n"
    "## Story: Open Board\n"
    "\n"
    "### Scenario: Board opens on its columns <!-- id:sc-8d1w0q -->\n"
    "\n"
    "*Given* a board with three columns  \n"
    "*When* the person opens the board  \n"
    "*Then* the three columns are drawn  \n"
    "\n"
    "### Scenario: Board opens empty\n"
    "\n"
    "*Given* a board with no columns  \n"
    "*When* the person opens the board  \n"
    "*Then* no column is drawn  \n"
)


def _scenarios(story_map):
    return [scenario for epic in story_map.epics for sub in [epic, *epic.epics] for story in sub.stories for scenario in story.scenarios]


with description("a scenarios document whose headings carry identity marks"):
    with before.all:
        self.parsed = MarkdownStoryMap().parse(_DOCUMENT)

    with context("that is read"):
        with it("should give a scenario the identity its heading names"):
            expect(_scenarios(self.parsed)[0].identity).to(equal("sc-8d1w0q"))

        with it("should name the scenario without the mark"):
            expect(_scenarios(self.parsed)[0].name).to(equal("Board opens on its columns"))

        with it("should give a scenario whose heading carries none no identity"):
            expect(_scenarios(self.parsed)[1].identity).to(equal(""))

    with context("that is rendered back"):
        with it("should write the document it was read from"):
            expect(MarkdownStoryMap().render(self.parsed)).to(equal(_DOCUMENT))

    with context("whose marked scenario is renamed"):
        with before.all:
            self.renamed = MarkdownStoryMap().parse(_DOCUMENT)
            _scenarios(self.renamed)[0].name = "Board opens on its three columns"
            self.written = MarkdownStoryMap().render(self.renamed)

        with it("should write the new name with the scenario's identity"):
            expect(self.written).to(contain("### Scenario: Board opens on its three columns <!-- id:sc-8d1w0q -->\n"))

    with context("with a scenario added to its story"):
        with before.all:
            grown = MarkdownStoryMap().parse(_DOCUMENT)
            story = grown.epics[0].stories[0] if grown.epics[0].stories else grown.epics[0].epics[0].stories[0]
            story.scenarios.append(type(_scenarios(grown)[0])("Board opens with its cards", 3))
            self.written = MarkdownStoryMap().render(grown)

        # Pending until minting on write lands with the migration pass and its fixtures (round-2/07-cross-format-identity.md).
        with _it("should write the added scenario with an identity minted for it"):
            expect(self.written).to(match(r"### Scenario: Board opens with its cards <!-- id:sc-[0-9a-z]{6} -->\n"))
