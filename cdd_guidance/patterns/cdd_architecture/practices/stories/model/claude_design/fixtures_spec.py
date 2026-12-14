"""Mamba spec for the CDD architecture's canvas fixtures (CddCanvasFixtures): the bundle a story canvas loads, built from
a project's scenario files, each scenario binding the example rows its steps link."""

import json
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.patterns.cdd_architecture.cdd_architecture import CddArchitecture
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STORY_PATH = "arrange-panes/choose-panes-to-show/turn-on-practice-with-its-pane"
SCENARIOS = """# Choose Panes To Show

## Story: Turn On Practice With Its Pane

### Examples

#### [session](model.md#session)

| session | example | stage | practices enabled |
| --- | --- | --- | --- |
| session | Stories disabled | Specification | Clean Engineering |

#### [pane layout](model.md#panelayout)

| pane layout | example | panes on, left to right, with their share of the row |
| --- | --- | --- |
| pane layout | every pane off | none |

### Behaviors

#### Scenario Outline: Turn on Stories with a pane that shows it

*Given* the [session](model.md#session) [Stories disabled](#arrange-panes/choose-panes-to-show/turn-on-practice-with-its-pane/stories-disabled) saved Stories disabled
*And* the [pane layout](model.md#panelayout) [every pane off](#arrange-panes/choose-panes-to-show/turn-on-practice-with-its-pane/every-pane-off) has every pane off
*When* the Person turns ${pane} on
*Then* ${pane} shows

##### Examples

| pane | practice |
| --- | --- |
| the `Story UI` | Stories |
| the Story Explorer | Stories |
"""


def bundle_data(text: str) -> dict:
    return json.loads(text.split("var DATA = ", 1)[1].split(";\n", 1)[0])


with description("a CDD project's canvas fixtures") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.workspace = Path(SPEC_FOLDERS.made())
        folder = self.workspace / "story_tests" / "arrange-panes" / "choose-panes-to-show"
        folder.mkdir(parents=True)
        (folder / "choose_panes_to_show_story.test.md").write_text(SCENARIOS, encoding="utf-8")
        self.fixtures = CddArchitecture().canvas_fixtures(self.workspace)

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("built for a story whose scenario file the project holds"):
        with before.each:
            out = self.fixtures.build([STORY_PATH], self.workspace / "fixtures" / "canvas-fixtures.js")
            self.data = bundle_data(out.read_text(encoding="utf-8"))
            self.scenario = self.data["stories"][STORY_PATH]["scenarios"][0]

        with it("should know the story by its path on the story map"):
            expect(list(self.data["stories"])).to(equal([STORY_PATH]))

        with it("should know each scenario by its story's path and its own name"):
            expect(self.scenario["id"]).to(equal(STORY_PATH + "/turn-on-stories-with-a-pane-that-shows-it"))

        with it("should list the example rows each step links, an And in its place after the step it continues"):
            expect([step["examples"] for step in self.scenario["steps"]]).to(equal([[STORY_PATH + "/stories-disabled"], [STORY_PATH + "/every-pane-off"], [], []]))

        with it("should keep each example row under its table's name, as a JavaScript name"):
            expect(self.data["examples"][STORY_PATH + "/every-pane-off"]["name"]).to(equal("paneLayout"))

        with it("should leave the table's own name out of the row's values"):
            expect(self.data["examples"][STORY_PATH + "/stories-disabled"]["values"]).to(equal(
                {"example": "Stories disabled", "stage": "Specification", "practices enabled": "Clean Engineering"}))

        with it("should keep an outline's rows in order, their words without code marks"):
            expect(self.scenario["rows"]).to(equal([{"pane": "the Story UI", "practice": "Stories"},
                                                    {"pane": "the Story Explorer", "practice": "Stories"}]))

        with it("should count the steps a load covers before the When and after it"):
            expect(self.scenario["reach"]).to(equal([2, 4]))

    with context("built for a story no scenario file writes"):
        with it("should leave the story out of the bundle"):
            out = self.fixtures.build(["arrange-panes/stack-panes"], self.workspace / "canvas-fixtures.js")
            expect(bundle_data(out.read_text(encoding="utf-8"))["stories"]).to(equal({}))
