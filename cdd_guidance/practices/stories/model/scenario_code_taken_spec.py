"""What ``scenario.remove`` and ``example.remove`` take out of a story test that a person wrote: the code of the steps was
lost with no word of it, and so was a comment or a helper in the scenario (card d8a4494eed73)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from cdd_guidance.practices.stories.model.story_calls import says_no_code  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

FOLDER = "story_tests/show-boards/open-boards"
SCENARIOS = f"{FOLDER}/open-any-board/open_any_board_story.test.md"
STORY = "show-boards/open-boards/open-any-board"
FILES = {
    MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n",
    SCENARIOS: (
        "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario: Close a board\n\n*When* the Person closes the board\n*Then* the list shows\n\n"
        "#### Scenario Outline: Open a board\n\n*When* the Person opens a {kind}\n\n#### Examples\n\n| kind |\n|---|\n| drawing |\n| table |\n"
    ),
}
PYTHON = f"{FOLDER}/open-any-board/open_any_board_story.test.py"
SHARED = f"{FOLDER}/open-boards.story.shared.py"
TYPESCRIPT = f"{FOLDER}/open-any-board/open_any_board_story.test.ts"
WRITTEN = {
    PYTHON: (
        'from story_test import scenario, story, then, when\n\nwith story("Open Any Board"):\n    with scenario("Close a board"):\n        with when("the Person closes the board"):\n            close_board()\n'
        '        with then("the list shows"):\n            expect_list()\n\n    with scenario("Open a board | drawing"):\n        with when("the Person opens a drawing"):\n            open_board("drawing")\n\n'
        '    with scenario("Open a board | table"):\n        with when("the Person opens a table"):\n            open_board("table")\n'
    ),
    SHARED: (
        'from story_test import SharedStories\n\nshared_stories = SharedStories("Open Boards")\n\n\n@shared_stories.scenario("Open Any Board", "Close a board")\ndef _(s):\n    @s.when("the Person closes the board")\n'
        '    def _():\n        s.close_board()\n\n    @s.then("the list shows")\n    def _():\n        s.expect_list()\n\n\n@shared_stories.scenario("Open Any Board", "Open a board | drawing")\ndef _(s):\n'
        '    @s.when("the Person opens a drawing")\n    def _():\n        s.open_board("drawing")\n'
    ),
    TYPESCRIPT: (
        'import { scenario, story } from "../../../story-test";\n\nstory("Open Any Board", () => {\n  scenario("Close a board", ({ when, then }) => {\n    when("the Person closes the board", () => closeBoard());\n'
        '    then("the list shows", () => {\n      expectList();\n    });\n  });\n\n  scenario("Open a board | drawing", ({ when }) => {\n    when("the Person opens a drawing", () => {\n      openBoard("drawing");\n    });\n  });\n});\n'
    ),
}
FIRST = {PYTHON: '    with scenario("Close a board"):\n', SHARED: "def _(s):\n", TYPESCRIPT: '  scenario("Close a board", ({ when, then }) => {\n'}
# The code of each step of "Close a board", and of the drawing's scenario, with the line it stands on, as an answer names them.
CLOSED = {PYTHON: ["6: close_board()", "8: expect_list()"], SHARED: ["10: s.close_board()", "14: s.expect_list()"], TYPESCRIPT: ['5: when("the Person closes the board", () => closeBoard());', "7: expectList();"]}
DRAWN = {PYTHON: ['12: open_board("drawing")'], SHARED: ['21: s.open_board("drawing")'], TYPESCRIPT: ['13: openBoard("drawing");']}


class Removal:
    """tool, called from a chat, on the node at path of the seed project whose story test, file, says text."""

    def __init__(self, file: str, text: str, tool: str, path: str, **arguments) -> None:
        self.project, self.refused = BoardsProject({**FILES, file: text}), ""
        self._file = file
        if file == TYPESCRIPT:
            self.project.call_from_chat("story-map.activate_format", file=SCENARIOS, format="typescript")
        try:
            self.project.call_from_chat(tool, file=SCENARIOS, read_path=f"{STORY}/{path}", **arguments)
        except Exception as refused:
            self.refused = str(refused)

    @property
    def told(self) -> list:
        return self.project.sent.get("code_taken", "").splitlines()

    @property
    def left(self) -> str:
        return self.project.text_of(self._file)


with description("a scenario a person wrote the code of, removed from a chat") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("in a Python, a shared Python and a TypeScript story test"):
        with before.all:
            self.scenarios = {file: Removal(file, text, "scenario.remove", "close-a-board") for file, text in WRITTEN.items()}
            self.examples = {file: Removal(file, text, "example.remove", "open-a-board/example-1") for file, text in WRITTEN.items()}

        with it("should name each line of its steps' code it took, under the story test, and no line a tool wrote"):
            expect({file: removal.told for file, removal in self.scenarios.items()}).to(equal({file: [file, *lines] for file, lines in CLOSED.items()}))

        with it("should name those an example's removal took with the scenario that ran it"):
            expect({file: removal.told for file, removal in self.examples.items()}).to(equal({file: [file, *lines] for file, lines in DRAWN.items()}))

    with context("with a comment of the person's beside its steps"):
        with before.all:
            self.texts = {file: text.replace(FIRST[file], f"{FIRST[file]}        {'//' if file == TYPESCRIPT else '#'} Ann asked for this one.\n", 1) for file, text in WRITTEN.items()}
            self.kept = {file: Removal(file, text, "scenario.remove", "close-a-board") for file, text in self.texts.items()}
            self.taken = {file: Removal(file, text, "scenario.remove", "close-a-board", with_code=True) for file, text in self.texts.items()}

        with it("should be refused, naming the line, and leave the story test as it was"):
            for file, removal in self.kept.items():
                expect(removal.refused).to(contain(file, "Ann asked for this one.", "with_code"))
                expect(removal.left).to(equal(self.texts[file]))

        with it("should be taken out when the person says so, the comment named with the rest"):
            for removal in self.taken.values():
                expect(removal.left).not_to(contain("Close a board"))
                expect("\n".join(removal.told)).to(contain("Ann asked for this one."))

    with context("whose example's scenario holds a helper of the person's"):
        with before.all:
            self.text = WRITTEN[PYTHON].replace('    with scenario("Open a board | drawing"):\n', '    with scenario("Open a board | drawing"):\n        def board():\n            return 1\n\n', 1)
            self.example = Removal(PYTHON, self.text, "example.remove", "open-a-board/example-1")
            self.outline = Removal(PYTHON, self.text, "scenario.remove", "open-a-board")

        with it("should refuse the example's removal, and the outline's, naming the helper"):
            expect(self.example.refused).to(contain("def board():"))
            expect(self.outline.refused).to(contain("def board():"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


with description("a line of a step that says no code") as self:
    with it("should be a call that opens a block, whatever its words say"):
        lines = ['with given("a => b"):', 'given("a (b), c)", () => {', "then('it', async ({ page }) => {", '}).and("x", () => {', '@s.when("x")', "def _():", 'given("x", () => {});']
        expect([line for line in lines if not says_no_code(line)]).to(equal([]))

    with it("should not be one that runs its code on the same line"):
        lines = ['with given("x"): open_cart()', 'given("x", () => world.seed(0));', 'given("x", openCart);', '}).and("x", () => expect(1).toBe(1));', 'given("x", () => { open(); });']
        expect([line for line in lines if says_no_code(line)]).to(equal([]))
