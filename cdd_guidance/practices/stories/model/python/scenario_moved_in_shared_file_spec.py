"""A scenario moved before another in its scenarios file, whose shared story file writes each scenario as a function
of its own under a decorator naming its story, with no block of the story to move its parts in (issue 286): python
moves the scenario's function before its target's, as the scenarios file orders them."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, SCENARIO, SCENARIOS_FILE, SHARED_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

SHUT = "show-boards/open-boards/open-any-board/shut-a-board"
SHUT_BLOCK = '@shared_stories.scenario("Open Any Board", "Shut a board")\ndef _(s):\n    @s.when("the Person shuts the board")\n    def _(world):\n        world.shut()\n'
HEAD, OPEN_BLOCK = FILES[SHARED_FILE].split("\n\n\n", 1)
# Open Any Board with Shut a board after Open a board, in its scenarios file and its shared story file alike.
SHUT_LAST = {
    **FILES,
    SCENARIOS_FILE: f"{FILES[SCENARIOS_FILE]}\n#### Scenario: Shut a board\n\n*When* the Person shuts the board\n",
    SHARED_FILE: f"{HEAD}\n\n\n{OPEN_BLOCK}\n\n{SHUT_BLOCK}",
}


with description("a scenario of a shared story file moved before another from a chat") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with the scenario last in the file moved before the first"):
        with before.all:
            self.project = BoardsProject(SHUT_LAST)
            self.project.call_from_chat("scenario.move_before", file=SCENARIOS_FILE, read_path=SHUT, other={"file": SCENARIOS_FILE, "read_path": SCENARIO})

        with it("should write its function before its target's, two blank lines between each"):
            expect(self.project.text_of(SHARED_FILE)).to(equal(f"{HEAD}\n\n\n{SHUT_BLOCK}\n\n{OPEN_BLOCK}"))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with the first scenario moved back after the other"):
        with before.all:
            self.project = BoardsProject({**SHUT_LAST, SHARED_FILE: f"{HEAD}\n\n\n{SHUT_BLOCK}\n\n{OPEN_BLOCK}", SCENARIOS_FILE: SHUT_LAST[SCENARIOS_FILE]})
            self.project.call_from_chat("scenario.move_before", file=SCENARIOS_FILE, read_path=SCENARIO, other={"file": SCENARIOS_FILE, "read_path": SHUT})

        with it("should write its function before its target's, the file ending as it did"):
            expect(self.project.text_of(SHARED_FILE)).to(equal(f"{HEAD}\n\n\n{OPEN_BLOCK}\n\n{SHUT_BLOCK}"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
