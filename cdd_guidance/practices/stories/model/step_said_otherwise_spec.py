"""An edit of a step in a scenario whose story test writes more or fewer steps than its scenarios file does, so the graph
gives each step the first line of its kind there. A line that says other words is another step's, or a person's own: the
edit leaves it as it is, with its code, and its answer names it (card d8a4494eed73)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import ToolCall  # noqa: E402
from cdd_guidance.practices.stories.rules.acceptance_tests import StoryTestWritesItsScenariosSteps  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, SCENARIO, SCENARIOS_FILE, SHARED_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

BROWSER_TEST = "story_tests/show-boards/open-boards/open-boards.story.ui.spec.ts"
MAP = "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n"
WRITTEN = (
    "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario: Open a board\n\n*Given* a session holds a board\n*When* the Person presses Open\n"
    "*Then* the dialog lists the boards\n*And* the board is still closed\n*When* the Person chooses the board\n*Then* the board opens\n*And* the dialog stays open\n"
)
# The browser test of it, as this repository's start-backlog-item is: it checks the last Thens alone, one test to each.
STAYS = "    test('Then the dialog stays open', async ({ page }) => {\n      await expect(page.dialog).toBeVisible()\n    })\n"
OPENS = "    test('And the board opens', async ({ page }) => {\n      await expect(page.board).toBeVisible()\n    })\n"
OPEN_TESTS = f"test.describe('Open Any Board', () => {{\n  test.describe('Open a board', () => {{\n{STAYS}\n{OPENS}  }})\n}})\n"
# A shared story file of it, which sets the board up in one step more and has no step of the dialog.
SEEDED = '    @s.given("the Person may open boards")\n    def _(world):\n        world.allow()\n\n'
SHARED = (
    'shared_stories = SharedStories("Open Boards")\n\n\n@shared_stories.scenario("Open Any Board", "Open a board")\ndef _(s):\n'
    + SEEDED
    + '    @s.when("the Person presses Open")\n    def _(world):\n        world.press()\n\n    @s.then("the board opens")\n    def _(world):\n        world.opened()\n'
)
# A story test of the story's own, whose Given says another, in words enough alike to be shown as its code.
OWN_TEST = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.py"
OWN = (
    'from story_test import given, scenario, story, then, when\n\nwith story("Open Any Board"):\n    with scenario("Open a board"):\n'
    '        with given("a session of the Person holds a board"):\n            world.seed()\n        with when("the Person presses Open"):\n            world.press()\n'
)


class StepEdit:
    """One edit of the step at place of the scenario, with both story tests written: the scenarios file and the story
    tests after it, after two synchs, and what its answer says was left; with started_again, written in the story tests by
    a server that starts after it."""

    def __init__(self, tool: str, place: str, started_again: bool = False, **arguments) -> None:
        project = BoardsProject({MAP_FILE: MAP, SCENARIOS_FILE: WRITTEN, BROWSER_TEST: OPEN_TESTS, SHARED_FILE: SHARED})
        project.call_from_chat("story-map.activate_format", file=SCENARIOS_FILE, format="typescript")
        asked = {"file": SCENARIOS_FILE, "read_path": f"{SCENARIO}/{place}".rstrip("/"), **arguments}
        if started_again:
            project = project.started_again_after([(tool, asked)])
        else:
            project.call_from_chat(tool, **asked)
            self.left = project.sent.get("code_left", "")
        self.waits = [*project.synch(), *project.synch()]
        self.written, self.browser, self.shared = (project.text_of(file) for file in (SCENARIOS_FILE, BROWSER_TEST, SHARED_FILE))


with description("an edit of a step whose story test writes other steps than its scenarios file") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    # Judged on 2026-12-15 on this repository's start-backlog-item: the step that says the dialog lists the folders took
    # out the test that says the dialog stays open, and the answer said done.
    with context("that takes out a step the story tests do not say"):
        with before.all:
            self.edit = StepEdit("step.remove", "step-3")

        with it("should take it out of the scenarios file"):
            expect(self.edit.written).not_to(contain("the dialog lists the boards"))

        with it("should leave every test of the browser story test, with its code"):
            expect(self.edit.browser).to(equal(OPEN_TESTS))

        with it("should leave every step of the Python story test, with its code"):
            expect(self.edit.shared).to(equal(SHARED))

        with it("should name each line it left alone, under its story test"):
            expect(self.edit.left).to(contain(f"{BROWSER_TEST}\n3: test('Then the dialog stays open', async ({{ page }}) => {{"))
            expect(self.edit.left).to(contain(f'{SHARED_FILE}\n14: @s.then("the board opens")'))

        with it("should leave nothing waiting"):
            expect(self.edit.waits).to(equal([]))

    with context("that says a step anew where the line of its kind says another"):
        with before.all:
            self.edit = StepEdit("step.rename", "step-1", name="a session holds two boards")
            self.chained = StepEdit("step.rename", "step-3/step-1", name="no board is open yet")

        with it("should say it in the scenarios file"):
            expect(self.edit.written).to(contain("*Given* a session holds two boards"))

        with it("should keep the words the story tests say"):
            expect([self.edit.shared, self.edit.browser, self.chained.shared, self.chained.browser]).to(equal([SHARED, OPEN_TESTS] * 2))

        with it("should name the line it left alone"):
            expect(self.edit.left).to(equal(f'{SHARED_FILE}\n6: @s.given("the Person may open boards")'))

    with context("that gives a step another keyword, or moves it, where the line of its kind says another"):
        with before.all:
            self.keyword = StepEdit("step.edit_keyword", "step-3/step-1", keyword="But")
            self.moved = StepEdit("step.move_before", "step-3", other={"file": SCENARIOS_FILE, "read_path": f"{SCENARIO}/step-2"})

        with it("should keep the story tests as they are"):
            expect([self.keyword.shared, self.keyword.browser, self.moved.shared, self.moved.browser]).to(equal([SHARED, OPEN_TESTS] * 2))

    with context("that chains a step onto one where the line of its kind says another"):
        with before.all:
            self.edit = StepEdit("step.new_continuation", "step-1", keyword="And", text="the Person is its owner")

        with it("should put it after no step of another's"):
            expect(self.edit.shared).to(equal(SHARED))

        with it("should name the line it left alone"):
            expect(self.edit.left).to(contain(f"{SHARED_FILE}\n6: "))

    with context("that chains a step onto one no line of the story tests is given to"):
        with before.all:
            self.edit = StepEdit("step.new_continuation", "step-5", keyword="And", text="a toast says so")

        with it("should put neither of them in, and name each story test that lacks them"):
            expect([self.edit.shared, self.edit.browser, self.edit.waits]).to(equal([SHARED, OPEN_TESTS, []]))
            expect(self.edit.left).to(contain(f"{SHARED_FILE}\nwrites no step saying the board opens"))

    # A Then after the scenario's last Then is chained onto it as an And, so it goes where a line chained onto step-5 goes.
    with context("that adds a Then after the scenario's last Then, no line of the story tests given to it"):
        with before.all:
            self.edit = StepEdit("scenario.new_step", "", step_type="then", text="a toast says so")

        with it("should put it in as an And nowhere, and name each story test that lacks its Then"):
            expect([self.edit.shared, self.edit.browser, self.edit.waits]).to(equal([SHARED, OPEN_TESTS, []]))
            expect(self.edit.left).to(contain(f"{SHARED_FILE}\nwrites no step saying the board opens"))

    # A When, a step of its own after the scenario's Then: a Then would be chained onto that Then (card 27a56b0a00bc).
    with context("that adds a step"):
        with before.all:
            self.edit = StepEdit("scenario.new_step", "", step_type="when", text="the Person closes the toast")

        with it("should put that step in after the others, and none of those the story test leaves out"):
            added = '\n    @s.when("the Person closes the toast")\n    def _(world):\n        raise NotImplementedError\n'
            expect(self.edit.shared).to(equal(f"{SHARED}{added}"))

    # A server that stops before it writes a removal in code reads the story test with the step, the scenarios file without.
    with context("that takes out a step before the server stopped, and is written in code once it starts again"):
        with before.all:
            self.other = StepEdit("step.remove", "step-2", started_again=True)
            self.alone = StepEdit("step.remove", "step-1", started_again=True)

        with it("should take out the step that says its words, wherever it stands"):
            press = '    @s.when("the Person presses Open")\n    def _(world):\n        world.press()\n\n'
            expect([self.other.shared, self.other.waits]).to(equal([SHARED.replace(press, ""), []]))

        with it("should leave each story test that writes none as it is"):
            expect([self.alone.shared, self.alone.browser, self.alone.waits]).to(equal([SHARED, OPEN_TESTS, []]))

    with context("that says anew a step the story test does say"):
        with before.all:
            self.edit = StepEdit("step.rename", "step-2", name="the Person clicks Open")

        with it("should say it there too, and leave no line alone"):
            expect([self.edit.shared, self.edit.left]).to(equal([SHARED.replace("the Person presses Open", "the Person clicks Open"), ""]))

    with context("whose story was renamed first, which names its story test anew"):
        with before.all:
            project = BoardsProject({MAP_FILE: MAP, SCENARIOS_FILE: WRITTEN, OWN_TEST: OWN})
            project.call_from_chat("graph.refresh", paths=[SCENARIOS_FILE, OWN_TEST])
            project.call_from_chat("story.rename", file=MAP_FILE, read_path="show-boards/open-boards/open-any-board", name="Open Every Board")
            project.call_from_chat("step.rename", file=SCENARIOS_FILE, read_path=f"{SCENARIO.replace('any', 'every')}/step-1", name="a session holds two boards")
            self.test = next(text for file, text in project.sources.items() if file.endswith("open-every-board/open_any_board_story.test.py"))

        with it("should still leave the line that says another step"):
            expect(self.test).to(equal(OWN.replace("Open Any Board", "Open Every Board")))

    # Read one by one on 2026-12-15: of this repository's 114 steps joined to a line that says other words, 48 showed another
    # step's line and code.
    with context("as the knowledge graph reads it"):
        with before.all:
            reworded = SHARED.replace("the board opens", "the dialog lists the boards, each by name")
            project = BoardsProject({MAP_FILE: MAP, SCENARIOS_FILE: WRITTEN, BROWSER_TEST: OPEN_TESTS, SHARED_FILE: reworded})
            project.call_from_chat("graph.refresh", paths=[SCENARIOS_FILE, SHARED_FILE])
            nodes = ToolCall({}, project.root).session.graph.practices.named("stories").reading.in_graph
            self.read = {place: next(iter(nodes.nodes_at_path(f"{SCENARIO}/{place}".rstrip("/")))) for place in ("", "step-1", "step-2", "step-3")}

        with it("should show no code for a step whose line says another"):
            expect([self.read["step-1"].places.get("python"), self.read["step-1"].get_fact("body_text")]).to(equal([None, ""]))

        with it("should show the code of a step its line says, word for word or with a few words more"):
            expect([self.read[place].places["python"].line for place in ("step-2", "step-3")]).to(equal([10, 14]))

        with it("should say once, on the scenario, which steps its story tests have no line for"):
            found = StoryTestWritesItsScenariosSteps().check(self.read[""], None)
            expect([len(found), "'a session holds a board'" in found[0].message]).to(equal([1, True]))

    with after.all:
        self.made.remove()
        OPEN_PROJECTS.close_all()
