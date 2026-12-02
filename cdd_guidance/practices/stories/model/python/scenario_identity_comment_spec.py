"""A Python story test whose scenario carries its identity as a comment on its opening line: read, the scenario carries
that identity; written again after a rename, the comment stays on the new line, so the scenario its markdown writes and
the one its code writes are known as one."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.python.python_story_map import PythonStoryMap

_FILE = "tests/checkout/checkout_story.test.py"
_STORY_TEST = (
    "from story_test import given, scenario, story\n"
    "\n"
    "# Epic: Checkout\n"
    "\n"
    "# Story: Pay by card\n"
    'with story("Pay by card"):\n'
    '    with scenario("the card is charged"):  # id:sc-8d1w0q\n'
    '        with given("a basket"):\n'
    "            pass\n"
)


def _scenario(story_map):
    return story_map.epics[0].stories[0].scenarios[0]


with description("a Python story test whose scenario carries its identity as a comment"):
    with before.each:
        self.parsed = PythonStoryMap().parse({_FILE: _STORY_TEST})

    with context("that is read"):
        with it("should give the scenario that identity"):
            expect(_scenario(self.parsed).identity).to(equal("sc-8d1w0q"))

        with it("should name the scenario without the comment"):
            expect(_scenario(self.parsed).name).to(equal("the card is charged"))

    with context("whose scenario is renamed and written again"):
        with before.each:
            _scenario(self.parsed).name = "the card is charged once"
            self.written = PythonStoryMap().render(self.parsed)[_FILE]

        with it("should write the new name with the scenario's identity"):
            expect(self.written).to(contain('    with scenario("the card is charged once"):  # id:sc-8d1w0q\n'))
