"""A Stories markdown file written before nodes were named by their paths, whose headings, steps and example rows still
carry an identity mark (`<!-- id:sc-8d1w0q -->`): it is read by its words alone, and written back without the marks,
since the knowledge graph names every node by its path."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap

_MARKED = (
    "# Sub-epic: Display Board <!-- id:ep-d1spl4 -->\n"
    "\n"
    "## Story: Open Board <!-- id:st-0p3nbd -->\n"
    "\n"
    "### Scenario: Board opens on its columns <!-- id:sc-8d1w0q -->\n"
    "\n"
    "*Given* a board with three columns <!-- id:sp-g1v3n1 -->  \n"
    "*When* the person opens the board  \n"
    "*Then* the three columns are drawn  \n"
)

_UNMARKED = (
    "# Sub-epic: Display Board\n"
    "\n"
    "## Story: Open Board\n"
    "\n"
    "### Scenario: Board opens on its columns\n"
    "\n"
    "*Given* a board with three columns  \n"
    "*When* the person opens the board  \n"
    "*Then* the three columns are drawn  \n"
)

_MAP = "# (E) Sell Books <!-- id:ep-s3llbk -->\n\n## (S) Customer --> Pay For Order <!-- id:st-p4y0rd -->\n"


def _scenarios(story_map):
    return [scenario for epic in story_map.epics for sub in [epic, *epic.epics] for story in sub.stories for scenario in story.scenarios]


with description("a Stories markdown file whose lines still carry identity marks"):
    with context("that is a scenarios document"):
        with before.all:
            self.parsed = MarkdownStoryMap().parse(_MARKED)

        with it("should name the scenario without the mark"):
            expect(_scenarios(self.parsed)[0].name).to(equal("Board opens on its columns"))

        with it("should write the document back without its marks"):
            expect(MarkdownStoryMap().render(self.parsed)).to(equal(_UNMARKED))

    with context("that is an outline story map"):
        with it("should write its headings back without their marks"):
            written = MarkdownStoryMap().render(MarkdownStoryMap().parse(_MAP))
            expect(written).to(contain("## (S) Customer --> Pay For Order\n"))
