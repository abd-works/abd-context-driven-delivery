"""The copy of story_test.py a Python story test runs through, found from what it imports."""

from expects import be_none, equal, expect
from mamba import after, before, describe, it

from cdd_guidance.practices.stories.model.fixtures.story_test_copies import NEW
from cdd_guidance.practices.stories.model.story_test_copy import StoryTestCopy
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ThrowawayProject

TEST = "story_tests/sell-books/add_book_story.test.py"


def _run_by(imports: str, *files: str, test: str = TEST, text: str = NEW) -> "str | None":
    """The path of the copy a story test with imports runs through, in a project that holds files, each saying text."""
    root = ThrowawayProject().root.resolve()
    for file in files:
        (root / file).parent.mkdir(parents=True, exist_ok=True)
        (root / file).write_text(text, encoding="utf-8")
    found = StoryTestCopy.run_by(root / test, f"from __future__ import annotations\n{imports}\n", root)
    return found.path.relative_to(root).as_posix() if found is not None else None


with describe("the copy of story_test.py a story test runs through") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with it("should be the nearest in the folders above it"):
        expect(_run_by("from story_test import given, scenario", "story_test.py", "story_tests/story_test.py")).to(equal("story_tests/story_test.py"))

    with it("should be the one its import names by its folders, and by its own file name"):
        expect(_run_by("from story_tests.support.steps import given, scenario", "story_test.py", "story_tests/support/steps.py")).to(equal("story_tests/support/steps.py"))

    with it("should be the one a relative import leads to"):
        expect(_run_by("from ..story_test import given, scenario", "story_test.py", "story_tests/sell-books/story_test.py", "story_tests/story_test.py")).to(equal("story_tests/story_test.py"))

    with it("should be one in any folder of the project, as a runner may put any on its path, when none stands above it"):
        expect(_run_by("from story_test import given, scenario", "support/story_test.py")).to(equal("support/story_test.py"))

    with it("should be the template in CDD's own repository, whose story tests run through it"):
        template = "cdd_guidance/practices/stories/templates/py/story_test.py"
        expect(_run_by("from story_test import given, scenario", template)).to(equal(template))

    with it("should be none when the project holds none, another module of that name being no copy"):
        expect(_run_by("from story_test import given, scenario", "support/story_test.py", text="class SharedStories: ...\n")).to(be_none)
