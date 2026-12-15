"""What a project's copy of story_test.py runs, tried in a process of its own."""

from expects import contain, equal, expect, raise_error
from mamba import after, before, describe, it

from cdd_guidance.practices.stories.model.fixtures.story_test_copies import CHANGED_BY_THE_PROJECT, OLDER
from cdd_guidance.practices.stories.model.story_test_copy import CopyNotTried, StoryTestCopy
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ThrowawayProject

BESIDE = 'with story("shape"):\n    with background.each:\n        with given("shape"):\n            given_tried(0)\n    with scenario("shape"):\n        pass\n'


def _left_out(text: str, **files: str) -> list[int]:
    root = ThrowawayProject().root
    for name, held in {"story_test": text, **files}.items():
        (root / f"{name}.py").write_text(held, encoding="utf-8")
    return StoryTestCopy(root / "story_test.py").left_out(BESIDE, root)


with describe("a project's copy of story_test.py") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with it("should leave out the givens of a Background beside its scenarios when it is older than they run"):
        expect(_left_out(OLDER)).to(equal([0]))

    with it("should leave out none when the project changed a newer one, with a module of its own"):
        expect(_left_out(CHANGED_BY_THE_PROJECT + "import own_steps\n", own_steps="")).to(equal([]))

    with it("should leave out what its trial finds, whatever it prints as it loads, in any encoding"):
        expect(_left_out(OLDER + "import sys\nsys.stdout.buffer.write(b'caf\\xe9 ')\nprint('loading', end='')\n")).to(equal([0]))

    with it("should be told as not tried when it ends its process as it loads"):
        expect(lambda: _left_out(CHANGED_BY_THE_PROJECT + "print('bye')\nraise SystemExit\n")).to(raise_error(CopyNotTried, contain("bye")))

    with it("should be told as not tried when it cannot be loaded"):
        expect(lambda: _left_out(CHANGED_BY_THE_PROJECT + "import nowhere_to_be_found\n")).to(raise_error(CopyNotTried, contain("nowhere_to_be_found")))
