"""A scenarios markdown document whose headings carry identity marks: each scenario carries the identity its heading
names, is named without the mark, and the document writes the marks back where they were."""

import re

from expects import contain, equal, expect, match
from mamba import before, context, description, it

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


def _example_identities(story_map):
    return [example.identity for example in story_map.written_parts if type(example).__name__.endswith("Example")]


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

        with it("should write the added scenario with an identity minted for it"):
            expect(self.written).to(match(r"### Scenario: Board opens with its cards <!-- id:sc-[0-9a-z]{6} -->\n"))

_STEPS_AND_EXAMPLES = (
    "# Sub-epic: Display Board\n"
    "\n"
    "## Story: Open Board\n"
    "\n"
    "### Scenario Outline: Board opens on its columns <!-- id:sc-8d1w0q -->\n"
    "\n"
    "*Given* a board with {columns} columns <!-- id:gi-2b7c0d -->  \n"
    "*When* the person opens the board  \n"
    "*Then* {columns} columns are drawn  \n"
    "\n"
    "### Examples\n"
    "\n"
    "| example | columns |\n"
    "| --- | --- |\n"
    "| three columns | 3 | <!-- id:ex-5f2a9q -->\n"
)


def _outline(story_map):
    return _scenarios(story_map)[0]


with description("a scenarios document whose steps and example rows carry identity marks"):
    with before.all:
        self.parsed = MarkdownStoryMap().parse(_STEPS_AND_EXAMPLES)

    with context("that is read"):
        with it("should give a step the identity its line names"):
            expect(_outline(self.parsed).steps[0].identity).to(equal("gi-2b7c0d"))

        with it("should give the step its text without the mark"):
            expect(_outline(self.parsed).steps[0].text).to(equal("a board with {columns} columns"))

        with it("should give an example the identity its row names"):
            expect(_outline(self.parsed).examples["three columns"].identity).to(equal("ex-5f2a9q"))

        with it("should keep the example's identity on a copy of it"):
            expect(_outline(self.parsed).examples["three columns"].clone().identity).to(equal("ex-5f2a9q"))

        with it("should give the example its cells without the mark"):
            expect(_outline(self.parsed).examples["three columns"].row.get("columns")).to(equal("3"))

    with context("that is rendered back"):
        with it("should write the document it was read from"):
            expect(MarkdownStoryMap().render(self.parsed)).to(equal(_STEPS_AND_EXAMPLES))

    with context("whose marked step is reworded and marked example changes a cell"):
        with before.all:
            changed = MarkdownStoryMap().parse(_STEPS_AND_EXAMPLES)
            _outline(changed).steps[0].text = "a board holding {columns} columns"
            _outline(changed).examples["three columns"].value["columns"] = "4"
            self.written = MarkdownStoryMap().render(changed)

        with it("should write the reworded step with its identity"):
            expect(self.written).to(contain("*Given* a board holding {columns} columns <!-- id:gi-2b7c0d -->  \n"))

        with it("should write the changed row with its identity"):
            expect(self.written).to(contain("| three columns | 4 | <!-- id:ex-5f2a9q -->\n"))


_UNMARKED = (
    "# Sub-epic: Display Board\n"
    "\n"
    "## Examples\n"
    "\n"
    "### story boards in the workspace\n"
    "\n"
    "| example | columns |\n"
    "| --- | --- |\n"
    "| three columns | 3 |\n"
    "\n"
    "## Story: Open Board\n"
    "\n"
    "### Scenario: Board opens on its columns\n"
    "\n"
    "*Given* a board with three columns  \n"
    "*When* the person opens the board  \n"
    "*Then* the three columns are drawn  \n"
)


with description("a scenarios document whose headings and steps carry no identity marks"):
    with context("that is read"):
        with it("should read an examples heading that starts with the word story as no story"):
            parsed = MarkdownStoryMap().parse(_UNMARKED)
            stories = [story.name for epic in parsed.epics for sub in [epic, *epic.epics] for story in sub.stories]
            expect(stories).to(equal(["Open Board"]))

    with context("whose identities are minted once"):
        with before.all:
            self.minted = MarkdownStoryMap().parse(_UNMARKED)
            self.minted.mint_identities()
            self.written = MarkdownStoryMap().render(self.minted)
            self.read = MarkdownStoryMap().parse(self.written)

        with it("should write the scenario's heading with the identity minted for it"):
            expect(_scenarios(self.read)[0].identity).to(equal(_scenarios(self.minted)[0].identity))

        with it("should write each step with the identity minted for it"):
            expect([step.identity for step in _scenarios(self.read)[0].steps]).to(equal([step.identity for step in _scenarios(self.minted)[0].steps]))

        with it("should write each example's row with the identity minted for it"):
            expect(_example_identities(self.read)).to(equal(_example_identities(self.minted)))

        with it("should give every example an identity"):
            expect([bool(identity) for identity in _example_identities(self.minted)]).to(equal([True]))

        with it("should keep every line it marks as it was written"):
            unmarked = re.sub(r" <!-- id:[0-9a-z]{2}-[0-9a-z]{6} -->", "", self.written)
            expect(unmarked).to(equal(_UNMARKED))
