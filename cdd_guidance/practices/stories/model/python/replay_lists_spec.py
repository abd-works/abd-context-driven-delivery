"""The lists a tier's spec file names the scenarios it replays from a shared story file in (``only=WIRING``, and the
reasons it leaves others out), kept naming the scenarios the shared story file holds. A scenario taken out of the shared
file while a list still named it left the whole spec file failing to load with a LookupError (card a94db2d0b70a). Each list names a scenario by its path under its sub-epic,
never by its title, so two scenarios of one name under two stories are two (card f6b2bb738018)."""

from pathlib import Path
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, RENAMED_FILES, SCENARIO, SCENARIOS_FILE, SHARED_FILE, STORY, BoardsProject, scenario_removed, server_tier  # noqa: E402
from cdd_guidance.practices.stories.model.python.replay_lists import ReplayLists  # noqa: E402
from cdd_guidance.practices.stories.model.story_names_in_code import StoryNamesInCode, TierNotFound  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

SERVER_FILE = "story_tests/show-boards/open-boards/open-boards.story.server.spec.py"
OTHER_SERVER_FILE = "story_tests/show-boards/open-boards/close-boards.story.server.spec.py"
DOMAIN_FILE = "story_tests/show-boards/open-boards/open-boards.story.domain.spec.py"
DOMAIN_TEXT = 'from space.kanban.story_test import load_shared, replay\n\nglobals().update(replay(load_shared(__file__, "open-boards"), DomainTier()))\n'


# An outline of Open Any Board whose shared story file writes a scenario for each row of its Examples table, called by
# the outline's name and the row's cells, and a server tier naming the whiteboard row's scenario by its path.
OUTLINE = "show-boards/open-boards/open-any-board/open-a-board-by-its-kind"


def _run(kind: str, outline: str = "Open a board by its kind") -> str:
    return f'\n\n@shared_stories.scenario("Open Any Board", "{outline} | {kind}")\ndef _(s):\n    @s.when("the Person opens a {kind}")\n    def _(world):\n        world.open("{kind}")\n'


OUTLINE_FILES = {
    MAP_FILE: FILES[MAP_FILE],
    SCENARIOS_FILE: (
        "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario Outline: Open a board by its kind\n\n"
        "*When* the Person opens a {kind}\n\n#### Examples\n\n| kind |\n|---|\n| whiteboard |\n| drawing |\n"
    ),
    SHARED_FILE: f'shared_stories = SharedStories("Open Boards"){_run("whiteboard")}{_run("drawing")}\n',
    SERVER_FILE: server_tier("    'open-any-board/open-a-board-by-its-kind-whiteboard',\n"),
}


with description("the replay lists of a spec file, one scenario a line") as self:
    with before.all:
        self.lists = ReplayLists(server_tier("    'open-any-board/open-a-board',\n    \"close-any-board/close-a-person-s-board\",  # by hand\n", '    "print-boards/print-a-board": (\n        "no tool prints, "\n        "so none is called"\n    ),\n'), "open-boards")

    with it("should name each scenario replayed or left out"):
        expect(self.lists.paths).to(equal({"open-any-board/open-a-board", "close-any-board/close-a-person-s-board", "print-boards/print-a-board"}))

    with it("should write a new name in its place, every other line as it was"):
        expect(self.lists.renamed("open-any-board/open-a-board", "open-any-board/open-any-board")).to(equal(self.lists.text.replace("'open-any-board/open-a-board'", "'open-any-board/open-any-board'")))

    with it("should write each path under a story renamed under its new name"):
        expect(self.lists.story_renamed("open-any-board", "open-every-board")).to(equal(self.lists.text.replace("'open-any-board/", "'open-every-board/")))

    with it("should take out the line of a scenario removed"):
        expect(self.lists.without("close-any-board/close-a-person-s-board")).to(equal(self.lists.text.replace("    \"close-any-board/close-a-person-s-board\",  # by hand\n", "")))

    with it("should take out a left out scenario with its reason"):
        expect(self.lists.without("print-boards/print-a-board")).to(contain("LEFT_OUT = {\n}\n"))

    with it("should change nothing for a path in no list"):
        expect(self.lists.without("draw-boards/draw-a-board")).to(equal(self.lists.text))

    with it("should write a scenario left out last among the reasons, taken out of the scenarios run alone"):
        expect(self.lists.left_out_as("open-any-board/open-a-board", "the page tier runs it")).to(equal(server_tier("    \"close-any-board/close-a-person-s-board\",  # by hand\n", '    "print-boards/print-a-board": (\n        "no tool prints, "\n        "so none is called"\n    ),\n    "open-any-board/open-a-board": "the page tier runs it",\n')))


with description("the replay of a spec file given no reasons to leave a scenario out") as self:
    with it("should write a LEFT_OUT table above the replay and give it to the replay"):
        text = 'from space.kanban.story_test import load_shared, replay\n\nglobals().update(replay(load_shared(__file__, "open-boards"), DomainTier()))\n'
        expect(ReplayLists(text, "open-boards").left_out_as("open-any-board/open-a-board", "the page tier runs it")).to(equal('from space.kanban.story_test import load_shared, replay\n\nLEFT_OUT = {\n    "open-any-board/open-a-board": "the page tier runs it",\n}\n\nglobals().update(replay(load_shared(__file__, "open-boards"), DomainTier(), left_out=LEFT_OUT))\n'))


with description("the replay lists of a spec file, all on one line") as self:
    with before.all:
        self.text = 'from space.kanban.story_test import load_shared, replay\n\nreplay(load_shared(__file__, "open-boards"), None, only=["a/open-a-board", "a/éteindre", "a/close-a-board"])\n'
        self.lists = ReplayLists(self.text, "open-boards")

    with it("should take out the first with the comma after it"):
        expect(self.lists.without("a/open-a-board")).to(contain('only=["a/éteindre", "a/close-a-board"]'))

    with it("should take out the last with the comma before it"):
        expect(self.lists.without("a/close-a-board")).to(contain('only=["a/open-a-board", "a/éteindre"]'))


with description("a spec file that replays another shared story file") as self:
    with it("should name none of this one's scenarios"):
        expect(ReplayLists(server_tier("    'open-any-board/open-a-board',\n", shared="close-boards"), "open-boards").paths).to(equal(set()))


with description("a scenario a server tier's replay list names, edited from a chat") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.files = {**FILES, SERVER_FILE: server_tier("    'open-any-board/open-a-board',\n"), OTHER_SERVER_FILE: server_tier("    'open-any-board/open-a-board',\n", shared="close-boards")}

    with context("with the scenario renamed"):
        with before.all:
            self.project = BoardsProject(self.files)
            self.project.call_from_chat("scenario.rename", file=SCENARIOS_FILE, read_path=SCENARIO, name="Open any board")

        with it("should name it by its new name in the shared story file"):
            expect(self.project.scenarios).to(equal(['"Open Any Board", "Open any board"']))

        with it("should name it by its new name in the list"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("    'open-any-board/open-any-board',\n")))

        with it("should leave the list of a spec file that replays another shared story file"):
            expect(self.project.text_of(OTHER_SERVER_FILE)).to(equal(self.files[OTHER_SERVER_FILE]))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with the scenario removed"):
        with before.all:
            self.project = BoardsProject(self.files)
            self.project.call_from_chat("scenario.remove", file=SCENARIOS_FILE, read_path=SCENARIO)

        with it("should take it out of the list"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("")))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with the scenario removed, another story's scenario having its name"):
        with before.all:
            same_name = '\n\n@shared_stories.scenario("Close Any Board", "Open a board")\ndef _(s):\n    pass\n'
            both = server_tier("    'open-any-board/open-a-board',\n", '    "close-any-board/open-a-board": "no tool closes a board",\n')
            self.project = BoardsProject({**self.files, SHARED_FILE: f"{FILES[SHARED_FILE]}{same_name}", SERVER_FILE: both})
            self.project.call_from_chat("scenario.remove", file=SCENARIOS_FILE, read_path=SCENARIO)

        with it("should take the removed one out of the list and leave the other story's"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("", '    "close-any-board/open-a-board": "no tool closes a board",\n')))

    with context("with its removal waiting in Python until graph.synch"):
        with before.all:
            removed = {**RENAMED_FILES, SERVER_FILE: server_tier("    'open-every-board/open-a-board',\n"), SCENARIOS_FILE: "# Sub-epic: Open Boards\n\n## Story: Open Every Board\n"}
            self.project = BoardsProject(removed, (scenario_removed(),), python_passed=1)
            self.project.synch()

        with it("should take it out of the shared story file"):
            expect(self.project.scenarios).to(equal(['"Close Any Board", "Close a board"']))

        with it("should take it out of the list"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("")))

    with context("with its story renamed"):
        with before.all:
            self.project = BoardsProject(self.files)
            self.project.call_from_chat("story.rename", file=MAP_FILE, read_path=STORY, name="Open Every Board")

        with it("should name the scenario in the list under the story's new name"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("    'open-every-board/open-a-board',\n")))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    # Card 1ee90075b39c: a story rename wrote the lists under the new name before it named the story on the scenarios'
    # blocks, and left them so when that failed, so the tier file named scenarios the shared file did not hold.
    with context("with its story renamed while Python cannot name the story on its scenarios' blocks"):
        with before.all:
            self.project = BoardsProject(self.files)
            with patch.object(StoryNamesInCode, "named", return_value=False):
                self.project.call_from_chat("story.rename", file=MAP_FILE, read_path=STORY, name="Open Every Board")

        with it("should leave the list naming the scenario under the story's old name"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(self.files[SERVER_FILE]))

    with context("with the scenario left out of the domain tier, the page tier alone running it"):
        with before.all:
            self.project = BoardsProject({**self.files, DOMAIN_FILE: DOMAIN_TEXT})
            self.answer = self.project.call_from_chat("scenario.leave_out_of_tier", file=SCENARIOS_FILE, read_path=SCENARIO, tier="domain", reason="the page tier runs it")

        with it("should write it in a LEFT_OUT table the domain tier's replay is given"):
            expect(self.project.text_of(DOMAIN_FILE)).to(equal(DOMAIN_TEXT.replace("\nglobals()", '\nLEFT_OUT = {\n    "open-any-board/open-a-board": "the page tier runs it",\n}\n\nglobals()').replace("DomainTier()", "DomainTier(), left_out=LEFT_OUT")))

        with it("should keep the scenario's steps in the shared story file"):
            expect(self.project.text_of(SHARED_FILE)).to(equal(FILES[SHARED_FILE]))

    with context("with the scenario left out of a tier no spec file replays it on"):
        with before.all:
            self.project = BoardsProject(self.files)
            try:
                self.project.call_from_chat("scenario.leave_out_of_tier", file=SCENARIOS_FILE, read_path=SCENARIO, tier="domain", reason="the page tier runs it")
                self.refusal = None
            except TierNotFound as refusal:
                self.refusal = refusal

        with it("should be refused, naming the tier"):
            expect(str(self.refusal)).to(contain("no domain tier spec file replays"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


# Card 1ee90075b39c: an outline's rows are run as scenarios of their own, which a tier's list names by path too.
with description("an outline whose rows a server tier's replay list names, edited from a chat") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with a row's cell changed"):
        with before.all:
            self.project = BoardsProject(OUTLINE_FILES)
            self.project.call_from_chat("example.edit_field", file=SCENARIOS_FILE, read_path=f"{OUTLINE}/example-1", field="kind", text="table")

        with it("should name the row's scenario in the list by the path its new cells give it"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("    'open-any-board/open-a-board-by-its-kind-table',\n")))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with the outline renamed"):
        with before.all:
            self.project = BoardsProject(OUTLINE_FILES)
            self.project.call_from_chat("scenario.rename", file=SCENARIOS_FILE, read_path=OUTLINE, name="Open a board of a kind")

        with it("should name the row's scenario in the list under the outline's new name"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("    'open-any-board/open-a-board-of-a-kind-whiteboard',\n")))

        with it("should call each row's scenario by the outline's new name in the shared story file"):
            expect(self.project.text_of(SHARED_FILE)).to(equal(f'shared_stories = SharedStories("Open Boards"){_run("whiteboard", "Open a board of a kind")}{_run("drawing", "Open a board of a kind")}\n'))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
