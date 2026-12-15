"""The lists a tier's spec file names the scenarios it replays from a shared story file in (``only=WIRING``, and the
reasons it leaves others out), kept naming the scenarios the shared story file holds. A scenario taken out of the shared
file while a list still named it left the whole spec file failing to load with a LookupError (card a94db2d0b70a)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, RENAMED_FILES, SCENARIO, SCENARIOS_FILE, SHARED_FILE, BoardsProject, scenario_removed  # noqa: E402
from cdd_guidance.practices.stories.model.python.replay_lists import ReplayLists  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

SERVER_FILE = "story_tests/show-boards/open-boards/open-boards.story.server.spec.py"
OTHER_SERVER_FILE = "story_tests/show-boards/open-boards/close-boards.story.server.spec.py"


def server_tier(wiring: str, left_out: str = "", shared: str = "open-boards") -> str:
    """A server tier's spec file replaying shared, its WIRING list and LEFT_OUT reasons written as given."""
    return (
        '"""Open Boards at the server tier."""\n\nfrom space.kanban.session_board_tiers import ServerTier\n'
        f"from space.kanban.story_test import load_shared, replay\n\nLEFT_OUT = {{\n{left_out}}}\n\nWIRING = [\n{wiring}]\n\n"
        f'globals().update(replay(load_shared(__file__, "{shared}"), ServerTier(), LEFT_OUT, only=WIRING))\n'
    )


with description("the replay lists of a spec file, one scenario a line") as self:
    with before.all:
        self.lists = ReplayLists(server_tier("    'Open a board',\n    \"Close a person's board\",  # by hand\n", '    "Print a board": (\n        "no tool prints, "\n        "so none is called"\n    ),\n'), "open-boards")

    with it("should name each scenario replayed or left out"):
        expect(self.lists.names).to(equal({"Open a board", "Close a person's board", "Print a board"}))

    with it("should write a new name in its place, every other line as it was"):
        expect(self.lists.renamed("Open a board", "Open any board")).to(equal(self.lists.text.replace("'Open a board'", "'Open any board'")))

    with it("should quote a name that holds an apostrophe"):
        expect(self.lists.renamed("Open a board", "Open a person's board")).to(contain('    "Open a person\'s board",\n'))

    with it("should take out the line of a scenario removed"):
        expect(self.lists.without("Close a person's board")).to(equal(self.lists.text.replace("    \"Close a person's board\",  # by hand\n", "")))

    with it("should take out a left out scenario with its reason"):
        expect(self.lists.without("Print a board")).to(contain("LEFT_OUT = {\n}\n"))

    with it("should change nothing for a name in no list"):
        expect(self.lists.without("Draw a board")).to(equal(self.lists.text))


with description("the replay lists of a spec file, all on one line") as self:
    with before.all:
        self.text = 'from space.kanban.story_test import load_shared, replay\n\nreplay(load_shared(__file__, "open-boards"), None, only=["Open a board", "Éteindre", "Close a board"])\n'
        self.lists = ReplayLists(self.text, "open-boards")

    with it("should take out the first with the comma after it"):
        expect(self.lists.without("Open a board")).to(contain('only=["Éteindre", "Close a board"]'))

    with it("should take out the last with the comma before it"):
        expect(self.lists.without("Close a board")).to(contain('only=["Open a board", "Éteindre"]'))


with description("a spec file that replays another shared story file") as self:
    with it("should name none of this one's scenarios"):
        expect(ReplayLists(server_tier("    'Open a board',\n", shared="close-boards"), "open-boards").names).to(equal(set()))


with description("a scenario a server tier's replay list names, edited from a chat") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.files = {**FILES, SERVER_FILE: server_tier("    'Open a board',\n"), OTHER_SERVER_FILE: server_tier("    'Open a board',\n", shared="close-boards")}

    with context("with the scenario renamed"):
        with before.all:
            self.project = BoardsProject(self.files)
            self.project.call_from_chat("scenario.rename", file=SCENARIOS_FILE, read_path=SCENARIO, name="Open any board")

        with it("should name it by its new name in the shared story file"):
            expect(self.project.scenarios).to(equal(['"Open Any Board", "Open any board"']))

        with it("should name it by its new name in the list"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("    'Open any board',\n")))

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
            self.project = BoardsProject({**self.files, SHARED_FILE: f"{FILES[SHARED_FILE]}{same_name}"})
            self.project.call_from_chat("scenario.remove", file=SCENARIOS_FILE, read_path=SCENARIO)

        with it("should leave the list naming the other story's"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(self.files[SERVER_FILE]))

    with context("with its removal waiting in Python until graph.synch"):
        with before.all:
            removed = {**RENAMED_FILES, SERVER_FILE: self.files[SERVER_FILE], SCENARIOS_FILE: "# Sub-epic: Open Boards\n\n## Story: Open Every Board\n"}
            self.project = BoardsProject(removed, (scenario_removed(),), python_passed=1)
            self.project.synch()

        with it("should take it out of the shared story file"):
            expect(self.project.scenarios).to(equal(['"Close Any Board", "Close a board"']))

        with it("should take it out of the list"):
            expect(self.project.text_of(SERVER_FILE)).to(equal(server_tier("")))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
