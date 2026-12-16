"""A story's own story test in code, made from a chat for a story no story test writes (``story.make_story_test``), and
taken away again (``story.remove_story_test``): no node tool made or removed one, so an agent wrote the file by hand
(card d8a4494eed73)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

FOLDER = "story_tests/show-boards/open-boards/close-any-board"
SCENARIOS = f"{FOLDER}/close_any_board_story.test.md"
TEST = f"{FOLDER}/close_any_board_story.test.py"
TYPESCRIPT = f"{FOLDER}/close_any_board_story.test.ts"
SHARED = f"{FOLDER}/close-any-board.story.shared.py"
CALLED = "story_tests/show-boards/open-boards/open-boards.story.shared.py"
SHARED_TEXT = (
    'from story_test import SharedStories, then, when\n\nshared_stories = SharedStories("Open Boards")\n\n\n'
    '@shared_stories.scenario("Close Any Board", "Close a board")\ndef _(s):\n'
    '    with when("the Person closes the board"):\n        s.close_board()\n    with then("the list of boards shows"):\n        s.expect_list()\n'
)
# The same, as the practice's template writes it: a function of the story's blocks, which each tier calls with its world.
CALLED_TEXT = (
    'from story_test import scenario, story, then, when\n\n\ndef close_any_board(world) -> None:\n    with story("Close Any Board"):\n        with scenario("Close a board"):\n'
    '            with when("the Person closes the board"):\n                world.close()\n            with then("the list of boards shows"):\n                world.expect_list()\n'
)
STORY = "show-boards/open-boards/close-any-board"
# A story of the map no scenarios file holds, with a story test a person began that writes no scenario of it.
OPEN_STORY = "show-boards/open-boards/open-any-board"
OPEN_TEST = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.py"
OPEN_TEST_TEXT = 'from story_test import story\n\n# Story: Open Any Board\nwith story("Open Any Board"):\n    pass\n'
STORY_MAP = "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n### (S) Person --> Close Any Board\n"
FILES = {
    MAP_FILE: STORY_MAP,
    SCENARIOS: (
        "# Sub-epic: Open Boards\n\n## Story: Close Any Board\n\n#### Scenario: Close a board\n\n*When* the Person closes the board  \n*Then* the list of boards shows\n\n"
        "#### Scenario: Fade the board out\n\nTest: `app/src/board/fade.spec.ts`.\n\n*When* the Person closes the board  \n*Then* the board fades out\n"
    ),
}
MADE = (
    "from __future__ import annotations\n\nfrom story_test import and_, background, but_, given, scenario, story, then, when\n\n# Epic: Open Boards\n# Orders: 0.0.0.2\n\n"
    '# Story: Close Any Board\n# Actor: Person\nwith story("Close Any Board"):\n    with scenario("Close a board"):\n'
    '        with when("the Person closes the board"):\n            raise NotImplementedError\n        with then("the list of boards shows"):\n            raise NotImplementedError\n'
)


def asked(project: BoardsProject, tool: str, **arguments) -> dict:
    return project.call_from_chat(tool, **{"file": SCENARIOS, "read_path": STORY, "language": "python", **arguments})


def refusal(project: BoardsProject, tool: str, **arguments) -> str:
    try:
        asked(project, tool, **arguments)
    except Exception as refused:
        return str(refused)
    return ""


def missing_scenarios_refusal(project: BoardsProject, **arguments) -> str:
    """What story.write_missing_scenarios, which takes no language, is refused with; empty when it is not."""
    try:
        project.call_from_chat("story.write_missing_scenarios", **arguments)
    except Exception as refused:
        return str(refused)
    return ""


with description("a story's own story test in Python") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("made for a story no story test writes"):
        with before.all:
            self.project = BoardsProject(FILES)
            self.answer = asked(self.project, "story.make_story_test")

        with it("should write the story's scenarios in the story's folder, each step failing until its code is written"):
            expect(self.project.text_of(TEST)).to(equal(MADE))

        with it("should say which scenario it left to a test in another language"):
            expect(self.project.sent["scenarios_left"]).to(contain("Fade the board out", "app/src/board/fade.spec.ts"))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

        with context("and made again"):
            with before.all:
                self.refused = refusal(self.project, "story.make_story_test")

            with it("should be refused, naming the file that writes the story"):
                expect(self.refused).to(contain(TEST))

        with context("and a step of the story then renamed"):
            with before.all:
                self.project.call_from_chat("step.rename", file=SCENARIOS, read_path=f"{STORY}/close-a-board/step-2", name="every board shows")

            with it("should write the step there"):
                expect(self.project.text_of(TEST)).to(equal(MADE.replace("the list of boards shows", "every board shows")))

        with context("and then removed"):
            with before.all:
                asked(self.project, "story.remove_story_test")

            with it("should take the file away and leave the scenarios file"):
                expect(sorted(path.name for path in (self.project.root / FOLDER).iterdir())).to(equal(["close_any_board_story.test.md"]))

            with it("should fail in Python for nothing"):
                expect(self.project.python_failure).to(equal(""))

        with context("and then removed and made once more"):
            with before.all:
                asked(self.project, "story.make_story_test")

            with it("should write it as at first"):
                expect(self.project.text_of(TEST)).to(contain('with scenario("Close a board"):'))

    with context("asked for where none can be made or removed"):
        with before.all:
            self.project = BoardsProject(FILES)
            self.from_the_map = refusal(self.project, "story.make_story_test", file=MAP_FILE)
            self.in_ruby = refusal(self.project, "story.make_story_test", language="ruby")
            self.removed = refusal(self.project, "story.remove_story_test")

        with it("should be refused from the story map, which shows no scenario, naming the file to open the story from"):
            expect(self.from_the_map).to(contain("open it from its scenarios file", SCENARIOS))

        with it("should be refused in a language Stories writes no story test in, naming those it writes"):
            expect(self.in_ruby).to(contain("ruby", "python"))

        with it("should be refused a removal, saying no story test writes the story"):
            expect(self.removed).to(contain("no story test in python writes Close Any Board"))

    # The Graph app's node view offers these on every story, so a story with no scenarios yet is asked too (issue 266):
    # it has no scenarios file to open it from, so the refusal says to add a scenario first.
    with context("asked from the story map for a story no scenarios file holds"):
        with before.all:
            self.project = BoardsProject({**FILES, OPEN_TEST: OPEN_TEST_TEXT})
            self.missing = missing_scenarios_refusal(self.project, file=MAP_FILE, read_path=OPEN_STORY)
            self.made = refusal(self.project, "story.make_story_test", file=MAP_FILE, read_path=OPEN_STORY)
            self.removed = refusal(self.project, "story.remove_story_test", file=MAP_FILE, read_path=OPEN_STORY)

        with it("should refuse to write its missing scenarios, saying to add a scenario first"):
            expect(self.missing).to(contain("Open Any Board has no scenarios yet: add one first (story.new_scenario)"))

        with it("should refuse to make its story test, saying to add a scenario first"):
            expect(self.made).to(contain("Open Any Board has no scenarios yet: add one first (story.new_scenario)"))

        with it("should refuse to remove its story test, saying to add a scenario first"):
            expect(self.removed).to(contain("Open Any Board has no scenarios yet: add one first (story.new_scenario)"))

        with it("should never send the person to a scenarios file it does not have"):
            expect(self.missing + self.made + self.removed).not_to(contain("open it from its scenarios file"))

    with context("that holds code a person wrote, removed"):
        with before.all:
            self.written = MADE.replace("            raise NotImplementedError\n", "            close_board()\n", 1)
            self.project = BoardsProject({**FILES, TEST: self.written})
            self.refused = refusal(self.project, "story.remove_story_test")

        with it("should be refused, naming a step whose code would be lost"):
            expect(self.refused).to(contain("the Person closes the board", "with_code"))

        with it("should leave the file as it was"):
            expect(self.project.text_of(TEST)).to(equal(self.written))

        with context("and removed with its code"):
            with before.all:
                asked(self.project, "story.remove_story_test", with_code=True)

            with it("should take the file away"):
                expect((self.project.root / TEST).exists()).to(equal(False))

    with context("made by the tool, then a step's code typed in an editor, removed"):
        with before.all:
            self.project = BoardsProject(FILES)
            asked(self.project, "story.make_story_test")
            self.typed = self.project.text_of(TEST).replace("            raise NotImplementedError\n", "            cart = Cart()\n", 1)
            (self.project.root / TEST).write_text(self.typed, encoding="utf-8", newline="\n")
            self.refused = refusal(self.project, "story.remove_story_test")
            self.synch_failures = self.project.synch()

        with it("should be refused, naming the step whose code would be lost"):
            expect(self.refused).to(contain("the Person closes the board", "with_code"))

        with it("should keep the file with the person's code once the formats are synched"):
            expect(self.project.text_of(TEST) if (self.project.root / TEST).exists() else "").to(equal(self.typed))

    with context("made, then removed from the story map, which shows no scenario"):
        with before.all:
            self.project = BoardsProject(FILES)
            asked(self.project, "story.make_story_test")
            self.from_the_map = refusal(self.project, "story.remove_story_test", file=MAP_FILE)

        with it("should be refused, naming the file to open the story from"):
            expect(self.from_the_map).to(contain("open it from its scenarios file"))

        with it("should leave the file"):
            expect((self.project.root / TEST).exists()).to(equal(True))

    with context("whose steps nobody has written, with lines of a person's beside them, removed"):
        with before.all:
            self.added = {
                "a helper": ("# Epic:", "def shop():\n    return Shop()\n\n\n# Epic:"),
                "an import": ("# Epic:", "from shop import Shop\n\n# Epic:"),
                "a comment": ("# Epic:", "# Ask Ann before changing the totals.\n# Epic:"),
                "a set-up outside the steps": ('    with scenario("Close a board"):\n', '    with scenario("Close a board"):\n        self.board = opened()\n'),
            }
            self.answers = {}
            for what, (before_it, with_it) in self.added.items():
                project = BoardsProject({**FILES, TEST: MADE.replace(before_it, with_it, 1)})
                self.answers[what] = (refusal(project, "story.remove_story_test"), (project.root / TEST).exists())

        with it("should be refused, naming the first line the removal would lose"):
            said = {what: next((line for line in ("def shop():", "from shop import Shop", "# Ask Ann", "self.board = opened()") if line in refused), "") for what, (refused, _) in self.answers.items()}
            expect(said).to(equal({"a helper": "def shop():", "an import": "from shop import Shop", "a comment": "# Ask Ann", "a set-up outside the steps": "self.board = opened()"}))

        with it("should leave the file"):
            expect([there for _, there in self.answers.values()]).to(equal([True] * 4))

    with context("that writes another story too, removed"):
        with before.all:
            project = BoardsProject({**FILES, TEST: f'{MADE}\nwith story("Open Any Board"):\n    pass\n'})
            self.refused = refusal(project, "story.remove_story_test")

        with it("should be refused, naming the other story"):
            expect(self.refused).to(contain("Open Any Board"))

    with context("that is a shared story file other files run, removed"):
        with before.all:
            project = BoardsProject({**FILES, SHARED: SHARED_TEXT})
            self.refused = refusal(project, "story.remove_story_test", with_code=True)
            self.kept = project.text_of(SHARED)

        with it("should be refused, saying other files run it"):
            expect(self.refused).to(contain(SHARED, "other files run"))

        with it("should leave it as it was"):
            expect(self.kept).to(equal(SHARED_TEXT))

    with context("of a story a shared story file writes in a function each tier calls"):
        with before.all:
            self.files = {MAP_FILE: f"{STORY_MAP}## (E) Keep Boards\n### (S) Person --> Save Board\n", SCENARIOS: FILES[SCENARIOS], CALLED: CALLED_TEXT}
            self.project = BoardsProject(self.files)
            self.made_again = refusal(self.project, "story.make_story_test")
            self.removed = refusal(self.project, "story.remove_story_test", with_code=True)

        with it("should be made no second time beside it, saying which file writes the story"):
            expect(self.made_again).to(contain(CALLED, "writes it already"))
            expect((self.project.root / TEST).exists()).to(equal(False))

        with it("should be refused a removal, saying other files run it"):
            expect(self.removed).to(contain(CALLED, "other files run"))

        with context("with its scenario renamed"):
            with before.all:
                self.project.call_from_chat("scenario.rename", file=SCENARIOS, read_path=f"{STORY}/close-a-board", name="Shut a board")

            with it("should write the name in the function"):
                expect(self.project.text_of(CALLED)).to(equal(CALLED_TEXT.replace("Close a board", "Shut a board")))

        with context("with its story moved to another sub-epic"):
            with before.all:
                self.moved = BoardsProject(self.files)
                self.moved.call_from_chat("story.move_before", file=MAP_FILE, read_path=STORY, other={"file": MAP_FILE, "read_path": "show-boards/keep-boards/save-board"})

            with it("should leave the function in its file, which the files of each tier import"):
                expect(self.moved.text_of(CALLED)).to(equal(CALLED_TEXT))

            with it("should say which function to move by hand, and where to"):
                expect(self.moved.python_failure).to(contain("line 5", "to story_tests/show-boards/keep-boards/close-any-board/close_any_board.story.shared.py", "graph.synch"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


with description("a story's own story test in TypeScript") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = BoardsProject(FILES)
        self.switched_off = refusal(self.project, "story.make_story_test", language="typescript")
        self.project.call_from_chat("story-map.activate_format", file=SCENARIOS, format="typescript")
        asked(self.project, "story.make_story_test", language="typescript")
        self.written = self.project.text_of(TYPESCRIPT)
        asked(self.project, "story.remove_story_test", language="typescript")

    with context("holding a test of a person's own beside its scenarios, none of whose steps is written"):
        with before.all:
            (self.project.root / TYPESCRIPT).write_text(self.written.replace("  scenario(", "  it('keeps the board', () => {\n    expect(board()).toBe(1);\n  });\n  scenario(", 1), encoding="utf-8", newline="\n")
            self.refused = refusal(self.project, "story.remove_story_test", language="typescript")

        with it("should be refused a removal, naming that test"):
            expect(self.refused).to(contain("it('keeps the board'"))

        with it("should stay on the disk"):
            expect((self.project.root / TYPESCRIPT).exists()).to(equal(True))

    with context("made by the tool, then a step's code typed in an editor, removed"):
        with before.all:
            typed = BoardsProject(FILES)
            typed.call_from_chat("story-map.activate_format", file=SCENARIOS, format="typescript")
            asked(typed, "story.make_story_test", language="typescript")
            self.typed = typed.text_of(TYPESCRIPT).replace('throw new Error("not implemented");', "const cart = new Cart();", 1)
            (typed.root / TYPESCRIPT).write_text(self.typed, encoding="utf-8", newline="\n")
            self.typed_refused = refusal(typed, "story.remove_story_test", language="typescript")
            typed.synch()
            self.typed_kept = typed.text_of(TYPESCRIPT) if (typed.root / TYPESCRIPT).exists() else ""

        with it("should be refused, naming the step whose code would be lost"):
            expect(self.typed_refused).to(contain("the Person closes the board", "with_code"))

        with it("should keep the file with the person's code once the formats are synched"):
            expect(self.typed_kept).to(equal(self.typed))

    with it("should be refused while the session has TypeScript switched off, saying so"):
        expect(self.switched_off).to(contain("typescript is switched off"))

    with it("should be written with its scenarios"):
        expect(self.written).to(contain("story('Close Any Board'", "scenario('Close a board'"))

    with it("should write no Python story test"):
        expect((self.project.root / TEST).exists()).to(equal(False))

    with it("should be gone once removed"):
        expect((self.project.root / TYPESCRIPT).exists()).to(equal(False))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
