"""A story's Background found and edited on the lines of a story test alone, with no graph: each case a block of code."""

from expects import contain, equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.givens_in_code import SaidGiven
from cdd_guidance.practices.stories.model.python.python_story_map import PythonStoryMap
from cdd_guidance.practices.stories.model.section_in_code import SectionInCode
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft
from cdd_guidance.practices.stories.model.story_test_spans import SpanAsRead
from cdd_guidance.practices.stories.model.typescript.typescript_story_map import TypeScriptStoryMap

SHOP, CLERK = SaidGiven("a Shop", (1, 0)), SaidGiven("a Clerk", (2, 0))


def _edited(adapter: type, block: str, operation: str, /, **arguments) -> str:
    """block, a story's, as operation leaves it."""
    span = SpanAsRead(block.strip("\n").split("\n"), adapter().writing)
    return "\n".join(SectionInCode(span, is_scenario=False).made(operation, {"name": "background", **arguments}))


def _left(adapter: type, block: str, operation: str, /, **arguments) -> str:
    """What tells that block was left as it was."""
    try:
        _edited(adapter, block, operation, **arguments)
    except StoryTestLeft as told:
        return str(told)
    return ""


CLERK_BLOCK = """    with background.each:
        with given("a Clerk"):
            clerk = Clerk()

"""
OWN_ALONE = """
with story("Buy"):
    with scenario("One"):
        # background: background
        # background-step: Given | a Shop
        with when("x"):
            pass
"""
SETUP = """
with story("Buy"):
    with background.each:
        with given("a Shop"):
            shop = Shop()
        clock = Clock()
"""
ONE_MORE = """
with story("Buy"):
    with background.each:
        with given("a server"):
            boot()
        with given("a Shop"):
            shop = Shop()
        with given("a Clerk"):
            clerk = Clerk()
"""
ONE_LINE = """
story("Buy", () => {
  background(({ given }) => {
    given("a Shop", () => { open(/[)'"]/); }).and("a till", () => { till(); });
    given("a Clerk", () => { clerk(); });
  });
});
"""
CHAINED_ON_CLOSING = """
story("Buy", () => {
  background(({ given }) => {
    given("a Shop", () => {
      shop();
    }).and("a till", () => {
      till();
    });

    scenario("One", () => {});
  });
});
"""
ALL_AND_EACH = """
with story("Buy"):
    with background.all:
        with given("a Shop"):
            shop = Shop()
        with and_("a till"):
            till = Till()

    with background.each:
        with given("a Clerk"):
            clerk = Clerk()

    with scenario("One"):
        pass
"""
EACH = """
story("Buy", () => {
  background("each", ({ given }) => {
    given("a Shop", () => {
      shop();
    });
  });

  // The plainest case.
  scenario("One", () => {});
});
"""

with description("a story's Background in a story test") as self:
    with context("which a scenario of the story has and the story has not"):
        with it("should be told, for an edit of a given, and leave the scenario's alone"):
            expect(_left(PythonStoryMap, OWN_ALONE, "given_said", given=SHOP, text="two Shops", others=[])).to(contain("it writes no Background that says 'a Shop'"))

        with it("should have nothing to take out"):
            expect(_edited(PythonStoryMap, OWN_ALONE, "background_taken", givens=[SHOP])).to(equal(OWN_ALONE.strip("\n")))

    with context("that writes a given the scenarios file never said"):
        with it("should reword the given asked for, wherever it stands"):
            expect(_edited(PythonStoryMap, ONE_MORE, "given_said", given=CLERK, text="two Clerks", others=["a Shop"])).to(equal(ONE_MORE.strip("\n").replace('"a Clerk"', "'two Clerks'" if "'" in PythonStoryMap().writing.quote_mark else '"two Clerks"')))

        with it("should take out the given asked for and no other"):
            expect(_edited(PythonStoryMap, ONE_MORE, "given_taken", given=SHOP, chained=[], kept=["a Clerk"])).to(equal(ONE_MORE.strip("\n").replace('        with given("a Shop"):\n            shop = Shop()\n', "")))

        with it("should be left when it is taken out, its line told"):
            expect(_left(PythonStoryMap, ONE_MORE, "background_taken", givens=[SHOP, CLERK])).to(contain('line 3, `with given("a server"):`'))

    with context("that holds code beside its givens"):
        with it("should be left when it is taken out, the line of that code told"):
            expect(_left(PythonStoryMap, SETUP, "background_taken", givens=[SHOP])).to(contain("line 5, `clock = Clock()`"))

    with context("that is all its story writes in Python"):
        with it("should leave a story that is still code"):
            alone = SETUP.replace("        clock = Clock()\n", "")
            expect(_edited(PythonStoryMap, alone, "background_taken", givens=[SHOP])).to(equal('with story("Buy"):\n    pass'))

    with context("whose givens and the lines chained onto them share a line"):
        with it("should take out the chained one alone"):
            expect(_edited(TypeScriptStoryMap, ONE_LINE, "given_taken", given=SaidGiven("a till", (1, 1)), chained=[], kept=["a Shop", "a Clerk"])).to(equal(ONE_LINE.strip("\n").replace('.and("a till", () => { till(); })', "")))

        with it("should keep a chained one the scenarios file never said, and tell it"):
            expect(_left(TypeScriptStoryMap, ONE_LINE, "given_taken", given=SHOP, chained=[], kept=["a Clerk"])).to(contain("is chained onto 'a Shop'"))

    with context("whose given closes on the line that opens the one chained onto it, scenarios in its block"):
        with it("should be taken out whole, its scenarios kept and none of their lines told as taken"):
            taken = {"name": "background", "givens": [SHOP, SaidGiven("a till", (1, 1))]}
            expect(_edited(TypeScriptStoryMap, CHAINED_ON_CLOSING, "background_taken", **taken)).to(equal('story("Buy", () => {\n  scenario("One", () => {});\n});'))
            span = SpanAsRead(CHAINED_ON_CLOSING.strip("\n").split("\n"), TypeScriptStoryMap().writing)
            expect([line.strip() for _, line in SectionInCode(span, is_scenario=False).code_taken("background_taken", taken)]).to(equal(["shop();", "till();"]))

    with context("written as an `all` and an `each`, which the scenarios file says as one"):
        with it("should have a given of the second taken out of it, the block too when it says no other"):
            expect(_edited(PythonStoryMap, ALL_AND_EACH, "given_taken", given=CLERK, chained=[], kept=["a Shop", "a till"])).to(equal(ALL_AND_EACH.strip("\n").replace(CLERK_BLOCK, "")))

        with it("should have a given of the second reworded there"):
            expect(_edited(PythonStoryMap, ALL_AND_EACH, "given_said", given=CLERK, text="two Clerks", others=["a Shop", "a till"])).to(equal(ALL_AND_EACH.strip("\n").replace("a Clerk", "two Clerks")))

        with it("should be taken out whole, both blocks"):
            expect(_edited(PythonStoryMap, ALL_AND_EACH, "background_taken", givens=[SHOP, SaidGiven("a till", (1, 1)), CLERK])).to(equal('with story("Buy"):\n    with scenario("One"):\n        pass'))

        with it("should be left and told for a given neither says"):
            expect(_left(PythonStoryMap, ALL_AND_EACH, "given_taken", given=SaidGiven("a Guard", (2, 0)), chained=[], kept=["a Shop", "a till"])).to(contain("a Guard"))

    with context("that says when it runs, a comment a person wrote above the scenario after it"):
        with it("should be taken out, the comment kept"):
            expect(_edited(TypeScriptStoryMap, EACH, "background_taken", givens=[SHOP])).to(equal('story("Buy", () => {\n  // The plainest case.\n  scenario("One", () => {});\n});'))

    with context("in a story test that does not read as code"):
        with it("should be left and told"):
            expect(_left(TypeScriptStoryMap, ONE_LINE.replace("  });\n});", "});"), "given_taken", given=CLERK, chained=[], kept=["a Shop"])).to(contain("does not read as code"))
