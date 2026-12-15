"""A story whose scenarios file holds scenarios its story test never received, written there from a chat by
``story.write_missing_scenarios``: five scenarios of Choose Ticket Workpath And Areas stood in no story test, since an
edit of a story no story test named passed as written (card a94db2d0b70a)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, SCENARIOS_FILE, SHARED_FILE, STORY, TWO_STORIES, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

OTHER_STORY = "show-boards/open-boards/close-any-board"
CLOSED_FROM_MENU = "\n#### Scenario: Close it from the menu\n\n*Given* the board is open\n*And* the menu is shown\n*When* the Person picks Close\n*Then* the board closes\n"
DRAWN_IN_THE_APP = "\n#### Scenario: Fade the board out\n\nTest: `app/src/board/fade.spec.ts`.\n\n*When* the Person closes the board\n*Then* the board fades out\n"
STEP = "    @s.{call}(\"{words}\")\n    def _({world}):\n        raise NotImplementedError\n"


def steps(*written: tuple[str, str]) -> str:
    return "\n".join(STEP.format(call=call, words=words, world="world") for call, words in written)


CLOSE_A_BOARD = '\n\n@shared_stories.scenario("Close Any Board", "Close a board")\ndef _(s):\n' + steps(("when", "the Person closes the board"))
CLOSE_FROM_MENU = '\n\n@shared_stories.scenario("Close Any Board", "Close it from the menu")\ndef _(s):\n' + steps(
    ("given", "the board is open"), ("and_", "the menu is shown"), ("when", "the Person picks Close"), ("then", "the board closes")
)


def write_missing(project: BoardsProject, story: str = OTHER_STORY, file: str = SCENARIOS_FILE) -> dict:
    return project.call_from_chat("story.write_missing_scenarios", file=file, read_path=story)


def refusal(act) -> str:
    try:
        act()
    except Exception as refused:
        return str(refused)
    return ""


with description("a story whose scenarios file holds scenarios its story test never received") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("the story named nowhere in its sub-epic's shared story file"):
        with before.all:
            self.project = BoardsProject({**TWO_STORIES, SCENARIOS_FILE: TWO_STORIES[SCENARIOS_FILE] + CLOSED_FROM_MENU + DRAWN_IN_THE_APP, SHARED_FILE: FILES[SHARED_FILE]})
            self.answer = write_missing(self.project)

        with it("should write each after the story before it, every other line as it was"):
            expect(self.project.shared).to(equal(FILES[SHARED_FILE] + CLOSE_A_BOARD + CLOSE_FROM_MENU))

        with it("should leave out the one whose test line names a test in another language, and say so"):
            expect(self.answer["scenarios_left"]).to(contain("Fade the board out", "app/src/board/fade.spec.ts"))

        with it("should say so to the chat, which is sent the story in place of the whole map"):
            expect((self.project.sent["name"], self.project.sent.get("scenarios_left", ""))).to(equal(("Close Any Board", self.answer["scenarios_left"])))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

        with context("and written again"):
            with before.all:
                self.written = self.project.shared
                write_missing(self.project)

            with it("should change nothing"):
                expect(self.project.shared).to(equal(self.written))

        with context("and a step of one then renamed"):
            with before.all:
                self.project.call_from_chat("step.rename", file=SCENARIOS_FILE, read_path=f"{OTHER_STORY}/close-it-from-the-menu/step-3", name="the board is gone")

            with it("should write the step there"):
                expect(self.project.shared).to(contain('@s.then("the board is gone")'))

    with context("the story before another in its shared story file"):
        with before.all:
            self.other = TWO_STORIES[SHARED_FILE].removeprefix(FILES[SHARED_FILE])
            self.head = FILES[SHARED_FILE].partition("\n\n\n")[0]
            self.project = BoardsProject({**TWO_STORIES, SHARED_FILE: f"{self.head}\n{self.other}"})
            write_missing(self.project, STORY)

        with it("should name its own story in the scenario written"):
            expect(self.project.scenarios).to(equal(['"Close Any Board", "Close a board"', '"Open Any Board", "Open a board"']))

    # Card 33c0429ed024: a batch answers the last edit's node alone, so what an earlier edit left out was never told.
    with context("written in a batch with another edit after it"):
        with before.all:
            self.project = BoardsProject({**TWO_STORIES, SCENARIOS_FILE: TWO_STORIES[SCENARIOS_FILE] + CLOSED_FROM_MENU + DRAWN_IN_THE_APP, SHARED_FILE: FILES[SHARED_FILE]})
            self.project.call_from_chat("graph.batch", edits=[
                {"tool": "story.write_missing_scenarios", "arguments": {"file": SCENARIOS_FILE, "read_path": OTHER_STORY}},
                {"tool": "scenario.rename", "arguments": {"file": SCENARIOS_FILE, "read_path": f"{STORY}/open-a-board", "name": "Open one board"}},
            ])

        with it("should tell the chat which scenario that edit left out"):
            expect(self.project.sent["edits"][0]["told"]["scenarios_left"][0]).to(contain("Fade the board out", "app/src/board/fade.spec.ts"))

        with it("should tell nothing left out by the other edit"):
            expect(self.project.sent["edits"][1]["told"]).to(equal({}))

    with context("one of its scenarios there, with a body, lacking its last step"):
        with before.all:
            self.held = FILES[SHARED_FILE].rpartition('\n    @s.then("the board opens")')[0]
            self.project = BoardsProject({**FILES, SCENARIOS_FILE: FILES[SCENARIOS_FILE] + CLOSED_FROM_MENU, SHARED_FILE: self.held})
            write_missing(self.project, STORY)

        with it("should write the step and the other scenario, the body as it was"):
            expect(self.project.shared).to(equal(self.held + "\n" + steps(("then", "the board opens")) + CLOSE_FROM_MENU.replace("Close Any", "Open Any")))

    with context("no story test anywhere for its sub-epic"):
        with before.all:
            self.project = BoardsProject({file: text for file, text in TWO_STORIES.items() if file != SHARED_FILE})
            self.refused = refusal(lambda: write_missing(self.project))

        with it("should be refused, saying so"):
            expect(self.refused).to(contain("no story test writes Close Any Board"))

    with context("asked for from the story map, which shows none of its scenarios"):
        with before.all:
            self.project = BoardsProject({**TWO_STORIES, SHARED_FILE: FILES[SHARED_FILE]})
            self.refused = refusal(lambda: write_missing(self.project, file=MAP_FILE))

        with it("should be refused, naming the file to ask it of"):
            expect(self.refused).to(contain("its scenarios file"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
