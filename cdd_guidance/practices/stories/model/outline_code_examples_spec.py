"""A scenario written in markdown and again in a story test: what it takes from the code. An outline's examples are the
rows of its Examples table, so the fixtures its code calls stay out of them; any other scenario takes each example its
code uses that the markdown does not name."""

from expects import equal, expect
from mamba import description, it

from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, StepType, Story, StoryMap, StoryTestScenarios
from cdd_guidance.practices.stories.model.story_map_files import source_at


# The identity Apply Voucher carries on the map and in its story test, which joins the two.
_STORY_IDENTITY = "st-aplvch"


def _written_in_code(*names: str) -> Scenario:
    code = Scenario("A voucher stacks with the family discount")
    for name in names:
        code.examples[name] = name
    return code


def _story_with_outline(identity: str) -> tuple:
    outline = Scenario("Apply a voucher to one line")
    outline.is_outline, outline.source = True, source_at("tests/story_tests/apply_voucher_story.test.md", 10)
    outline.identity = identity
    outline.steps = [Step("the Customer applies {voucher}", StepType.WHEN, 1)]
    outline.examples["ALL10"] = {"example": "ALL10"}
    story = Story("Apply Voucher", 1)
    story.identity = _STORY_IDENTITY
    story.scenarios = [outline]
    epic = Epic("Choose Lines", 1)
    epic.stories.append(story)
    story_map = StoryMap()
    story_map.epics.append(epic)
    return story, story_map


def _read_story(scenario_name: str, identity: str) -> Story:
    read = Story("Apply Voucher", 1)
    read.identity = _STORY_IDENTITY
    read.scenarios = [_written_in_code("draftCart")]
    read.scenarios[0].name, read.scenarios[0].identity = scenario_name, identity
    return read


with description("a markdown scenario taking the code of its story test") as self:
    with it("should keep an outline's examples to the rows of its Examples table"):
        outline = Scenario("A voucher stacks with the family discount")
        outline.is_outline = True
        for row in ("ALL10", "CART10", "TRAVEL25"):
            outline.examples[row] = {"example": row}
        outline.take_code_of(_written_in_code("draftCart", "seedPlanCatalog", "familyOfThree"), "choose_lines.story.shared.ts")
        expect(list(outline.examples)).to(equal(["ALL10", "CART10", "TRAVEL25"]))

    with it("should merge the story test's outline, named with its row placeholder, into the markdown outline carrying its identity"):
        story, story_map = _story_with_outline("sc-4k2p9x")
        read = _read_story("Apply a voucher to one line: ${row.example}", "sc-4k2p9x")
        StoryTestScenarios(story_map).take([read], "choose_lines.story.shared.ts")
        expect([(scenario.name, list(scenario.examples), scenario.code_file) for scenario in story.scenarios]).to(equal([
            ("Apply a voucher to one line", ["ALL10"], "choose_lines.story.shared.ts")]))

    with it("should merge a story test's scenario into the markdown scenario carrying its identity, whatever the code names it"):
        story, story_map = _story_with_outline("sc-4k2p9x")
        read = _read_story("Vouchers renamed in code", "sc-4k2p9x")
        StoryTestScenarios(story_map).take([read], "choose_lines.story.shared.ts")
        expect([(scenario.name, scenario.code_file) for scenario in story.scenarios]).to(equal([
            ("Apply a voucher to one line", "choose_lines.story.shared.ts")]))

    with it("should keep a story test's scenario of the same name apart when it carries another identity"):
        story, story_map = _story_with_outline("sc-4k2p9x")
        read = _read_story("Apply a voucher to one line", "sc-7m3q8w")
        StoryTestScenarios(story_map).take([read], "choose_lines.story.shared.ts")
        expect([(scenario.name, scenario.identity) for scenario in story.scenarios]).to(equal([
            ("Apply a voucher to one line", "sc-4k2p9x"), ("Apply a voucher to one line", "sc-7m3q8w")]))

    with it("should keep a story test's scenario of the same name apart when it carries no identity"):
        story, story_map = _story_with_outline("sc-4k2p9x")
        read = _read_story("Apply a voucher to one line", "")
        StoryTestScenarios(story_map).take([read], "choose_lines.story.shared.ts")
        expect([scenario.source.file for scenario in story.scenarios]).to(equal([
            "tests/story_tests/apply_voucher_story.test.md", "choose_lines.story.shared.ts"]))

    with it("should give each markdown step the code of the story test's step at its place, whatever words either says"):
        scenario = Scenario("Pay for the cart")
        scenario.steps = [Step("the cart holds a line", StepType.GIVEN, 1), Step("the cart holds a voucher", StepType.GIVEN, 2)]
        code = Scenario("Pay for the cart")
        code.steps = [Step("the cart holds a voucher", StepType.GIVEN, 1), Step("the cart holds a line", StepType.GIVEN, 2)]
        code.steps[0].body, code.steps[1].body = ["voucher()"], ["line()"]
        scenario.take_code_of(code, "pay_story.test.py")
        expect([step.body for step in scenario.steps]).to(equal([["voucher()"], ["line()"]]))

    with it("should give a scenario that is no outline each example its code uses that the markdown does not name"):
        scenario = Scenario("View the cart with a voucher")
        scenario.examples["Atlas with TRAVEL25"] = "Atlas with TRAVEL25"
        scenario.take_code_of(_written_in_code("draftCart"), "choose_lines.story.shared.ts")
        expect(list(scenario.examples)).to(equal(["Atlas with TRAVEL25", "draftCart"]))
