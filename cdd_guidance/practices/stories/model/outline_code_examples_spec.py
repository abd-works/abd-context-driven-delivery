"""A scenario written in markdown and again in a story test: what it takes from the code. An outline's examples are the
rows of its Examples table, so the fixtures its code calls stay out of them; any other scenario takes each example its
code uses that the markdown does not name."""

from expects import equal, expect
from mamba import description, it

from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, StepType, Story, StoryMap, StoryTestScenarios
from cdd_guidance.practices.stories.model.story_map_files import source_at


def _written_in_code(*names: str) -> Scenario:
    code = Scenario("A voucher stacks with the family discount")
    for name in names:
        code.examples[name] = name
    return code


with description("a markdown scenario taking the code of its story test") as self:
    with it("should keep an outline's examples to the rows of its Examples table"):
        outline = Scenario("A voucher stacks with the family discount")
        outline.is_outline = True
        for row in ("ALL10", "CART10", "TRAVEL25"):
            outline.examples[row] = {"example": row}
        outline.take_code_of(_written_in_code("draftCart", "seedPlanCatalog", "familyOfThree"), "choose_lines.story.shared.ts")
        expect(list(outline.examples)).to(equal(["ALL10", "CART10", "TRAVEL25"]))

    with it("should merge the story test's outline, named with its row placeholder, into the markdown outline it writes again"):
        outline = Scenario("Apply a voucher to one line")
        outline.is_outline, outline.source = True, source_at("tests/story_tests/apply_voucher_story.test.md", 10)
        outline.steps = [Step("the Customer applies {voucher}", StepType.WHEN, 1)]
        outline.examples["ALL10"] = {"example": "ALL10"}
        story = Story("Apply Voucher", 1)
        story.scenarios = [outline]
        epic = Epic("Choose Lines", 1)
        epic.stories.append(story)
        story_map = StoryMap()
        story_map.epics.append(epic)
        read = Story("Apply Voucher", 1)
        read.scenarios = [_written_in_code("draftCart")]
        read.scenarios[0].name = "Apply a voucher to one line: ${row.example}"
        StoryTestScenarios(story_map).take([read], "choose_lines.story.shared.ts")
        expect([(scenario.name, list(scenario.examples), scenario.code_file) for scenario in story.scenarios]).to(equal([
            ("Apply a voucher to one line", ["ALL10"], "choose_lines.story.shared.ts")]))

    with it("should give a scenario that is no outline each example its code uses that the markdown does not name"):
        scenario = Scenario("View the cart with a voucher")
        scenario.examples["Atlas with TRAVEL25"] = "Atlas with TRAVEL25"
        scenario.take_code_of(_written_in_code("draftCart"), "choose_lines.story.shared.ts")
        expect(list(scenario.examples)).to(equal(["Atlas with TRAVEL25", "draftCart"]))
