"""An edit of a scenario, or of one of its steps, that two Python story tests write: the story's own and the story file
its sub-epic's test tiers share. Only one of the two was written, and the chat was told that all were, with the markdown
link of the step put in the code (card d8a4494eed73, changes 3584 to 3587 of this repository)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, SCENARIO, SCENARIOS_FILE, SHARED_FILE, STORY, TWO_STORIES, BoardsProject  # noqa: E402

OWN_FILE = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.py"
OWN = '''from story_test import and_, given, scenario, story, then, when

with story("Open Any Board"):
    with scenario("Open a board"):
        with given("the session holds a board"):
            self.boards = Boards()
        with when("the Person presses the board"):
            self.boards.press()
        with then("the board opens"):
            expect(self.boards.is_open).to(equal(True))
'''
SHARED = FILES[SHARED_FILE]


def edited(*edits: tuple) -> BoardsProject:
    """The board project with a story test of the story's own beside the shared one, after each of edits, a tool and
    its arguments, on its scenarios file."""
    project = BoardsProject({**FILES, OWN_FILE: OWN})
    for tool, arguments in edits:
        project.call_from_chat(tool, file=SCENARIOS_FILE, **arguments)
    return project


def step(place: int) -> str:
    return f"{SCENARIO}/step-{place}"


def said(project: BoardsProject) -> list[str]:
    """What each story test says once project's edits are written, and the failure told of them, empty for none."""
    return [project.text_of(OWN_FILE), project.text_of(SHARED_FILE), project.python_failure]


with description("a scenario that the story's own story test and the shared one both write") as self:
    with context("that had a step reworded with a markdown link and a term in it"):
        with before.all:
            self.project = edited(("step.rename", {"read_path": step(2), "name": "the [Person](../model.md#person) clicks ++the board++"}))

        with it("should say it in plain words in both"):
            old, new = "the Person presses the board", "the Person clicks the board"
            expect(said(self.project)).to(equal([OWN.replace(old, new), SHARED.replace(old, new), ""]))

    with context("that had a step reworded twice"):
        with before.all:
            self.project = edited(("step.rename", {"read_path": step(2), "name": "the Person clicks the board"}), ("step.rename", {"read_path": step(2), "name": "the Person taps the board"}))

        with it("should say the last in both"):
            old, new = "the Person presses the board", "the Person taps the board"
            expect(said(self.project)).to(equal([OWN.replace(old, new), SHARED.replace(old, new), ""]))

    with context("that had the keyword of a step changed"):
        with before.all:
            self.project = edited(("step.edit_keyword", {"read_path": step(3), "keyword": "When"}))

        with it("should open it with that keyword in both"):
            expect(said(self.project)).to(equal([OWN.replace('with then("', 'with when("'), SHARED.replace("@s.then(", "@s.when("), ""]))

    with context("that was renamed"):
        with before.all:
            self.project = edited(("scenario.rename", {"read_path": SCENARIO, "name": "Open one board"}))

        with it("should be called by its new name in both"):
            expect(said(self.project)).to(equal([OWN.replace("Open a board", "Open one board"), SHARED.replace("Open a board", "Open one board"), ""]))

    with context("that had a step taken out"):
        with before.all:
            self.project = edited(("step.remove", {"read_path": step(2)}))

        with it("should write it in neither"):
            own = OWN.replace('        with when("the Person presses the board"):\n            self.boards.press()\n', "")
            shared = SHARED.replace('    @s.when("the Person presses the board")\n    def _(world):\n        world.press()\n\n', "")
            expect(said(self.project)).to(equal([own, shared, ""]))

    with context("that had a step moved before another, and the step it then follows reworded"):
        with before.all:
            self.project = edited(
                ("step.move_before", {"read_path": step(3), "other": {"file": SCENARIOS_FILE, "read_path": step(2)}}),
                ("step.rename", {"read_path": step(3), "name": "the Person clicks the board"}),
            )

        with it("should write them in that order in both"):
            expect([[text.index("the board opens") < text.index("the Person clicks the board") for text in said(self.project)[:2]], self.project.python_failure]).to(equal([[True, True], ""]))

    with context("that had a step added, and one chained onto it, which was then reworded"):
        with before.all:
            self.project = edited(
                # A When, a step of its own after the scenario's Then: a Then would be chained onto that Then (card 27a56b0a00bc).
                ("scenario.new_step", {"read_path": SCENARIO, "step_type": "when", "text": "the Person shows the [board](../model.md#board)"}),
                ("step.new_continuation", {"read_path": step(4), "keyword": "And", "text": "it stays"}),
                ("step.rename", {"read_path": f"{step(4)}/step-1", "name": "it stays open"}),
            )

        with it("should write them after its other steps in both"):
            own, shared, failure = said(self.project)
            expect(failure).to(equal(""))
            expect(own).to(contain('        with when("the Person shows the board"):\n            raise NotImplementedError\n        with and_("it stays open"):\n'))
            expect(shared).to(contain('    @s.when("the Person shows the board")\n    def _(world):\n        raise NotImplementedError\n\n    @s.and_("it stays open")\n'))

    with context("that had a Then added after its Then"):
        with before.all:
            self.project = edited(("scenario.new_step", {"read_path": SCENARIO, "step_type": "then", "text": "the list closes"}))

        with it("should write it as an And after the Then in both"):
            own, shared, failure = said(self.project)
            expect(failure).to(equal(""))
            expect(own).to(contain('        with then("the board opens"):\n            expect(self.boards.is_open).to(equal(True))\n        with and_("the list closes"):\n'))
            expect(shared).to(contain('    @s.and_("the list closes")\n'))

    with context("that was removed"):
        with before.all:
            self.project = edited(("scenario.remove", {"read_path": SCENARIO}))

        with it("should be written in neither"):
            expect(["Open a board" in text for text in said(self.project)[:2]]).to(equal([False, False]))

    with context("that had a step reworded, and its story's scenarios then moved to a file of their own"):
        with before.all:
            into = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.md"
            project = BoardsProject({**TWO_STORIES, OWN_FILE: OWN})
            project.call_from_chat("story.move_scenarios_to", file=MAP_FILE, read_path=STORY, into=into)
            project.call_from_chat("step.rename", file=into, read_path=step(2), name="the Person clicks the board")
            self.project = project

        with it("should say it in each story test that writes it"):
            written = [file for file, text in self.project.sources.items() if file.endswith(".py") and "the Person clicks the board" in text]
            left = [file for file, text in self.project.sources.items() if "the Person presses the board" in text]
            expect([OWN_FILE in written, left, self.project.python_failure]).to(equal([True, [], ""]))

    with context("that had a step reworded by a server stopped before it wrote the story tests"):
        with before.all:
            project = BoardsProject({**FILES, OWN_FILE: OWN})
            self.project = project.started_again_after([("step.rename", {"file": SCENARIOS_FILE, "read_path": step(2), "name": "the Person clicks the board"})])

        with it("should say it in both once a server starts"):
            old, new = "the Person presses the board", "the Person clicks the board"
            expect(said(self.project)).to(equal([OWN.replace(old, new), SHARED.replace(old, new), ""]))

    with context("that was removed by a server stopped before it wrote the story tests"):
        with before.all:
            project = BoardsProject({**FILES, OWN_FILE: OWN})
            self.project = project.started_again_after([("scenario.remove", {"file": SCENARIOS_FILE, "read_path": SCENARIO})])

        with it("should be written in neither once a server starts"):
            expect([["Open a board" in text for text in said(self.project)[:2]], self.project.python_failure]).to(equal([[False, False], ""]))

    with context("that had a step reworded where the shared story test writes it over several lines, which no edit can write yet"):
        with before.all:
            project = BoardsProject({**FILES, OWN_FILE: OWN})
            (project.root / SHARED_FILE).write_text(SHARED.replace('@s.when("the Person presses the board")', '@s.when(\n        "the Person presses the board"\n    )'), encoding="utf-8")
            project.call_from_chat("step.rename", file=SCENARIOS_FILE, read_path=step(2), name="the Person clicks the board")
            self.project = project

        with it("should say which story test was not written"):
            expect(self.project.python_failure).to(contain(SHARED_FILE))
