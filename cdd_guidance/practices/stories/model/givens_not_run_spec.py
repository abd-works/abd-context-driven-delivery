"""What an edit of a Background answers when a story test it is written in never runs its givens."""

from unittest.mock import patch

from expects import contain, end_with, equal, expect, start_with
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model import story_test_copy
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, ONE_BOOK, PYTHON, SCENARIOS, STORY, Shop
from cdd_guidance.practices.stories.model.fixtures.story_test_copies import CHANGED_BY_THE_PROJECT, NEW, OLDER, TrialInThisProcess
from cdd_guidance.practices.stories.model.story_test_copy import TEMPLATE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

COPY = "story_tests/story_test.py"
SHARED = ("story.new_background", {"file": MAP, "read_path": STORY, "name": "background", "givens": ["Given a stocked Shop"]})
OWN = ("scenario.new_background", {"file": SCENARIOS, "read_path": ONE_BOOK, "name": "background", "givens": ["Given a quiet morning"]})
MORE = ("background.new_given", {"file": SCENARIOS, "read_path": f"{STORY}/background", "given": "And a Clerk"})


def _told(files: dict, *edits: tuple) -> list:
    """What each of edits, made in turn on the Bookshop with files beside its own, tells of givens that do not run."""
    shop = Shop({**FILES, **files})
    return [shop.answer(tool, **arguments).get("givens_not_run") for tool, arguments in edits]


with description("an edit of a Background") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.trial = patch.object(story_test_copy, "TRIAL", TrialInThisProcess())
        self.trial.start()

    with after.all:
        self.trial.stop()
        self.made.remove()

    with context("of a project whose own story_test.py passes over a Background beside its scenarios"):
        with before.all:
            self.told = _told({COPY: OLDER}, SHARED, MORE, OWN)

        with it("should tell the story test, the line and the copy that never runs its givens, whichever tool asks"):
            said = f"{PYTHON}: the givens of the Background on line 9 never run, and one that fails goes unseen: {COPY}, the project's own copy of story_test.py, passes over them."
            expect(self.told[0]).to(start_with(said))
            expect(self.told[1]).to(equal(self.told[0]))

        with it("should say what to copy over it, and that the project's own changes go back in"):
            expect(self.told[0]).to(end_with(f"Copy {TEMPLATE} over it, then put back what the project changed in it"))

        with it("should tell of no Background it does run, such as one among a scenario's steps"):
            expect(self.told[2]).to(contain("the Background on line 9 never run"))

    with context("of a project whose own story_test.py runs them"):
        with before.all:
            self.told = [*_told({COPY: NEW}, SHARED), *_told({COPY: CHANGED_BY_THE_PROJECT}, SHARED)]

        with it("should tell nothing, changed by the project or not"):
            expect(self.told).to(equal([None, None]))

    with context("of a project whose own story_test.py stops on a Background"):
        with before.all:
            stopping = OLDER.replace("    def _givens_beside(self, body", '    def _givens_beside(self, body, *_):\n        raise LookupError("no step called background")\n\n    def _unused(self, body')
            self.told = _told({COPY: stopping}, SHARED)

        with it("should tell that nothing of the story test runs, and what it stops on"):
            expect(self.told[0]).to(start_with(f"{PYTHON}: none of it runs with the Background on line 9: {COPY}, the project's own copy of story_test.py, stops on it (LookupError: no step called background)."))

    with context("of a project that holds no story_test.py"):
        with before.all:
            self.told = _told({}, SHARED)

        with it("should tell where to copy it"):
            expect(self.told[0]).to(equal(f"{PYTHON}: the Background on line 9 cannot run, since the project holds no story_test.py, which the story test imports: copy {TEMPLATE} to {COPY}"))

    with context("that a story test holds in comments, as an older CDD wrote it"):
        with before.all:
            opened, scenario = '    with scenario("Add one book"):\n', "#### Scenario: Add one book\n"
            files = {
                COPY: NEW,
                PYTHON: FILES[PYTHON].replace(opened, f"{opened}        # background: background\n        # background-step: Given | a quiet morning\n"),
                SCENARIOS: FILES[SCENARIOS].replace(scenario, f"{scenario}\n##### Background\n\n*Given* a quiet morning\n"),
            }
            own = {"file": SCENARIOS, "read_path": f"{ONE_BOOK}/background"}
            self.told = _told(files, ("background.new_given", {**own, "given": "And some rain"}), ("background.remove", own), OWN)

        with it("should tell that its givens never run, and the edits that write them as steps"):
            expect(self.told[0]).to(equal(
                f"{PYTHON}: an older CDD wrote the Background on line 10 in comments, so no given there ever runs: "
                "take each out with background.remove, then add its givens again with scenario.new_background, which writes them as steps that run"
            ))

        with it("should tell nothing more once those edits are made"):
            expect(self.told[1:]).to(equal([None, None]))

    with context("made with others in one batch"):
        with before.all:
            shop = Shop({**FILES, COPY: OLDER})
            self.answered = shop.batch(("story.rename", STORY, {"name": "Put Book In Cart"}), ("story.new_background", f"{STORY.rpartition('/')[0]}/put-book-in-cart", {"name": "background", "givens": ["Given a stocked Shop"]}))

        with it("should tell it beside its own edit alone"):
            expect([each.get("told", {}).get("givens_not_run") is not None for each in self.answered["edits"]]).to(equal([False, True]))
