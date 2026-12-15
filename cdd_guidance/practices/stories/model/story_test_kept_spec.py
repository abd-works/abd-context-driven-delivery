"""The check every edit of a story test passes before the file is written."""

from expects import contain, equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.story_test_kept import StoryTestKept
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft

PYTHON = ['with story("Buy"):', '    with scenario("One"):', "        pay()", '    with scenario("Two"):', "        pay_twice()"]
BRACES = ['story("Buy", () => {', '  scenario("One", () => {', '    say("})");', "  });", "});"]


def _told(before: list, after: list, is_python: bool = True, given_up: "list | None" = None, scenarios: "list | None" = None) -> str:
    try:
        StoryTestKept(before, after, is_python).refuse_lost(given_up or [], scenarios or [])
    except StoryTestLeft as left:
        return str(left)
    return ""


with description("a story test an edit is about to write") as self:
    with context("that would lose a scenario"):
        with it("should be left, the scenario named"):
            expect(_told(PYTHON, PYTHON[:3], given_up=PYTHON[3:])).to(contain("would lose its scenario 'Two'"))

        with it("should be written when the edit takes that scenario out"):
            expect(_told(PYTHON, PYTHON[:3], given_up=PYTHON[3:], scenarios=["Two"])).to(equal(""))

    with context("that would lose a line the edit does not say it takes"):
        with it("should be left, the line told"):
            expect(_told(PYTHON, [*PYTHON[:2], "        pass", *PYTHON[3:]])).to(contain("line 3, `pay()`, would be lost"))

    with context("that would no longer read as code"):
        with it("should be left"):
            expect(_told(PYTHON, [*PYTHON[:4]], given_up=PYTHON[4:])).to(contain("no longer reading as code"))
            expect(_told(BRACES, BRACES[:4], False, given_up=BRACES[4:])).to(contain("no longer reading as code"))

        with it("should be written when it did not read as code before"):
            expect(_told(BRACES[:4], BRACES[:3], False, given_up=[BRACES[3]])).to(equal(""))
