"""An edit of a story whose browser story test (``*.story.ui.spec.ts``) writes it with ``test.describe``, ``test`` and
``step``: a story, a scenario, an outline and a step's words renamed there, where the test kept the old ones and nobody
was told; and a Background, which only the person can write there, told (card d8a4494eed73)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

FOLDER = "story_tests/show-boards/open-boards/open-any-board"
SCENARIOS, TEST = f"{FOLDER}/open_any_board_story.test.md", f"{FOLDER}/open_any_board.story.ui.spec.ts"
STORY = "show-boards/open-boards/open-any-board"
BACKGROUND = "### Background\n\n*Given* a session is open\n\n"


def step(words: str, code: str) -> str:
    return f"    await step(page, {words}, async () => {{\n      await {code};\n    }});\n"


def opened_by(kind: str) -> str:
    return f'  test("Open by kind | {kind}", async ({{ page }}) => {{\n' + step(f'"When the Person opens a {kind}"', f'page.click("#{kind}")') + step(f'"Then the {kind} shows"', f'see("{kind}")') + "  });\n"


OPENING = (
    'import { expect, test } from "@playwright/test";\nimport { step } from "../../../test-utils/step-capture";\n\ntest.describe("Open Any Board", () => {\n'
    "  test.beforeEach(async ({ page }) => {\n" + step('"Given a session is open"', "page.goto(BOARDS)") + "  });\n\n"
)
PLAIN = "  test('Open a board', async ({ page }) => {\n" + step('"When the Person presses it"', "page.click()") + step('"Then the board opens"', "expect(page).toBeOpen()") + "  });\n\n"
# A step whose callback holds one call and no braces, on one line and wrapped over two.
PRESSED, OPENED_STEP, STAYS = (
    "    await step(page, 'When the Person presses it', () => page.click())\n",
    "    await step(page, 'Then the Person\\'s board opens', () =>\n      expect(page).toBeOpen({ timeout: 5 }))\n",
    "    await step(page, 'And it stays', () => see('it'))\n",
)
ONE_CALL = OPENING + "  test('Open a board', async ({ page }) => {\n" + PRESSED + OPENED_STEP + STAYS + "  });\n});\n"
ONE_CALL_WRITTEN = f"# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n{BACKGROUND}#### Scenario: Open a board\n\n*When* the Person presses it\n*Then* the Person's board opens\n*And* it stays\n"
# A test in its story's own folder that holds another story beside it, as a person adds one.
BESIDE = 'test.describe("Open Any Chart", () => {\n  test("Open a chart", async ({ page }) => {\n' + step('"When the Person asks for it"', "page.ask()") + "  });\n});\n"
# A test a formatter left its first line deeper than the next in, which names no steps.
DEEPER = 'test.describe("Open Any Board", () => {\n  test("Open a board", async ({ page }) => {\n      await page.click();\n    await expect(page).toBeOpen();\n  });\n});\n'
NAMED = OPENING + PLAIN + opened_by("drawing") + "\n" + opened_by("table") + "});\n"
LOOPED = (
    OPENING
    + "  for (const row of rows) {\n    test(`Open by kind | ${row.kind}`, async ({ page }) => {\n"
    + step("`When the Person opens a ${row.kind}`", "page.click(row.kind)")
    + step("`Then the ${row.kind} shows`", "see(row.kind)")
    + "    });\n  }\n});\n"
)
OPENS = step('"Then the board opens"', "expect(page).toBeOpen()")
LOOPED_BESIDE_PLAIN = LOOPED.replace("  for (const row", PLAIN + "  for (const row")
# The outline written as one test that says no example's value, which runs it once, not in a loop.
ONCE = LOOPED.replace("  for (const row of rows) {\n", "").replace("`Open by kind | ${row.kind}`", '"Open by kind"').replace("${row.kind}", "board").replace("row.kind", '"board"').replace("    });\n  }\n});", "    });\n});")
JS_TEST = TEST.replace(".ts", ".js")
LOOP_TOLD = "12: runs Open by kind in a loop over rows its own code holds, so add this example to them yourself: kind=chart"
# The same with the loop's test one level in, as a formatter leaves it.
LOOPED_DEEPER = LOOPED.replace("    await step", "      await step").replace("      await page.click(row", "        await page.click(row").replace("      await see(row", "        await see(row").replace(";\n    });\n", ";\n      });\n").replace("BOARDS);\n      });", "BOARDS);\n    });")
NO_STEPS = OPENING + "  test('Open a board', async ({ page }) => {\n    await page.click();\n  });\n});\n"
PYTHON_TEST = f"{FOLDER}/open_any_board_story.test.py"
OPENED_IN_PYTHON = (
    'from story_test import scenario, story, then, when\n\nwith story("Open Any Board"):\n    with scenario("Open a board"):\n'
    '        with when("the Person presses it"):\n            world.press()\n        with then("the board opens"):\n            world.opens()\n'
)
NOT_WRITTEN = '      throw new Error("not implemented");\n'
# A page story test (``*.story.ui.test.tsx``), run by the app's vitest with no browser: one ``it`` for each step, a Given and
# a Then each with an And chained onto it, as the guidance panel's page story tests are written (card e22a05c0871e).
PAGE_TEST = f"{FOLDER}/open_any_board.story.ui.test.tsx"
PAGE = (
    "import { describe, it } from 'vitest';\n\ndescribe('Open Any Board', () => {\n  describe('Open a board', () => {\n"
    "    it('Given a board is listed', () => {\n      listed();\n    });\n    it('And it is closed', () => {\n      closed();\n    });\n"
    "    it('When the Person presses it', () => {\n      press();\n    });\n    it('Then the board opens', async () => {\n      await opens();\n    });\n"
    "    it('And it takes 4/7 of the row', () => {\n      share();\n    });\n  });\n});\n"
)
PAGE_WRITTEN = (
    "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario: Open a board\n\n*Given* a board is listed\n*And* it is closed\n"
    "*When* the Person presses it\n*Then* the board opens\n*And* it takes 4/7 of the row\n"
)
# The scenario linked by its Test: line to the page test, which writes its block under another name, so the graph holds no
# place of its steps there; and the page test that says no step's words in the Then's it while every other it does
# (card adba224851ea).
PAGE_LINKED = PAGE_WRITTEN.replace("#### Scenario: Open a board\n\n", f"#### Scenario: Open a board\n\nTest: `{PAGE_TEST}`.\n\n")
PAGE_UNDER_ANOTHER_NAME = PAGE.replace("describe('Open a board'", "describe('Open the board'")
PAGE_THEN_UNSAID = PAGE.replace("it('Then the board opens', async", "it('shows the board open', async")
GROUPED = OPENING + '  test.describe("Open a board", () => {\n    test("When the Person presses it", async () => {\n      await press();\n    });\n    test("Then the board opens", async () => {\n      await seen();\n    });\n  });\n});\n'
WRITTEN = (
    f"# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n{BACKGROUND}#### Scenario: Open a board\n\n*When* the Person presses it\n*Then* the board opens\n\n"
    "#### Scenario Outline: Open by kind\n\n*When* the Person opens a {kind}\n*Then* the {kind} shows\n\n#### Examples\n\n| kind |\n|---|\n| drawing |\n| table |\n"
)


def boards_project(test: str, written: str = WRITTEN, beside: dict[str, str] | None = None, formats: tuple[str, ...] = ("typescript",), tests: tuple[str, ...] = (TEST,)) -> BoardsProject:
    """A project of the story with test as each of its browser story tests tests, which its session writes in formats,
    and the files of beside."""
    project = BoardsProject(
        {MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n", SCENARIOS: written, **{file: test for file in tests}, **(beside or {})},
        toolsets=("cdd_guidance.practices.stories.model.story_map:Background",),
    )
    for format in formats:
        project.call_from_chat("story-map.activate_format", file=SCENARIOS, format=format)
    return project


def caught_up(test: str, edits: list[tuple[str, str, dict]], by_hand: str) -> list[str]:
    """The lines of by_hand, what a person made of the browser story test test while edits of the story waited, that a
    new server's synch wrote anew."""
    asked = [(tool, {"file": SCENARIOS, "read_path": f"{STORY}/{path}", **arguments}) for tool, path, arguments in edits]
    project = boards_project(test).started_again_after(asked, lambda root: (root / TEST).write_text(by_hand, encoding="utf-8"))
    project.synch()
    return lines_written(project.text_of(TEST), by_hand)


def lines_written(test: str, read: str) -> list[str]:
    """Each line of test that read does not hold."""
    return [line.strip() for line in test.splitlines() if line not in read.splitlines()]


class BrowserTestEdit:
    """One edit of the story whose browser story test is test, kept at test_file: what the test says after it and after
    two synchs, what its answer says of it and of what it leaves, and the changes that wait."""

    def __init__(self, test: str, tool: str, path: str = "", written: str = WRITTEN, test_file: str = TEST, **arguments) -> None:
        self._read, self._test_file, self._project = test, test_file, boards_project(test, written, tests=(test_file,))
        self._project.call_from_chat(tool, file=SCENARIOS, read_path=f"{STORY}/{path}".rstrip("/"), **arguments)
        self.told, self.left, self.waits = self._project.sent.get("givens_not_run", ""), self._project.sent.get("code_left", ""), self._project.failure_of("typescript")
        self.lines, self.texts, self.waits_at_synch = [], [], []
        for synch in (lambda: None, self._project.synch, self._project.synch):
            synch()
            self.lines.append(self._changed())
            self.texts.append(self._test_text())
            self.waits_at_synch.append(self._project.failure_of("typescript"))

    def _changed(self) -> list[str]:
        """Each line of the test the edit wrote anew."""
        return lines_written(self._test_text(), self._read)

    def _test_text(self) -> str:
        """What the test says where it is now: a story's rename takes it to the folder of the story's new name."""
        return next(text for file, text in self._project.sources.items() if file.endswith(Path(self._test_file).name))


def three_times(*lines: str) -> list[list[str]]:
    return [list(lines)] * 3


with description("a browser story test of a story") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("whose story is renamed"):
        with before.all:
            self.edit = BrowserTestEdit(NAMED, "story.rename", name="Open One Board")

        with it("should call its describe by the new name, also after each synch"):
            expect(self.edit.lines).to(equal(three_times('test.describe("Open One Board", () => {')))

    # Judged on 2026-12-15: the describe was written and the chat told at each synch that it was not, and the edits after it
    # were not written at all, with nobody told.
    with context("in a test that holds another story beside it"):
        with before.all:
            edits = [("story.rename", "", {"name": "Open One Board"}), ("scenario.rename", "open-a-board", {"name": "Open one"}), ("step.rename", "open-a-board/step-1", {"name": "the Person clicks"})]
            self.edits = [BrowserTestEdit(NAMED + BESIDE, tool, path, **asked) for tool, path, asked in edits]
            self.given = BrowserTestEdit(NAMED + BESIDE, "background.new_given", "background", given="a board is new")

        with it("should call its describe, its test and its step by the new words"):
            expect([edit.lines for edit in self.edits]).to(
                equal([three_times('test.describe("Open One Board", () => {'), three_times("test('Open one', async ({ page }) => {"), three_times('await step(page, "When the Person clicks", async () => {')])
            )

        with it("should leave no change waiting"):
            expect([edit.waits for edit in (*self.edits, self.given)]).to(equal([""] * 4))

        with it("should tell where the person changes a Background, as in a test of one story"):
            expect(self.given.told).to(contain(TEST))

    with context("whose first line is deeper than the next and which names no steps"):
        with before.all:
            self.edit = BrowserTestEdit(DEEPER, "scenario.rename", "open-a-board", name="Open it")

        with it("should call its test by the new name"):
            expect(self.edit.lines).to(equal(three_times('test("Open it", async ({ page }) => {')))

    # Issue #260: a step of this repository's organize-ticket-hierarchy.story.ui.spec.ts, which says no step's words, was
    # said anew, and the change waited with "typescript cannot write one Step's own lines yet", holding back every later one.
    with context("whose step is said anew where the test says no step's words"):
        with before.all:
            self.edit = BrowserTestEdit(DEEPER, "step.rename", "open-a-board/step-1", name="the Person clicks it")

        with it("should leave the test as it is"):
            expect(self.edit.lines).to(equal(three_times()))

        with it("should hold back no edit"):
            expect([self.edit.waits, *self.edit.waits_at_synch]).to(equal([""] * 4))

        with it("should name the test's line, with the step whose code the person checks there"):
            expect(self.edit.left).to(equal(f"{TEST}\n3: says no step's words, so CDD writes none there: check its code does this step: When the Person clicks it"))

    with context("whose scenario is renamed"):
        with before.all:
            self.edit = BrowserTestEdit(NAMED, "scenario.rename", "open-a-board", name="Open the Person's board")
            self.grouped = BrowserTestEdit(GROUPED, "scenario.rename", "open-a-board", name="Open it")

        with it("should call its test by the new name, in the quote marks it is written in"):
            expect(self.edit.lines).to(equal(three_times("test('Open the Person\\'s board', async ({ page }) => {")))

        with it("should call the describe that groups its steps by the new name"):
            expect(self.grouped.lines).to(equal(three_times('test.describe("Open it", () => {')))

    with context("whose outline is renamed"):
        with before.all:
            self.edit = BrowserTestEdit(NAMED, "scenario.rename", "open-by-kind", name="Open each kind")
            self.looped = BrowserTestEdit(LOOPED, "scenario.rename", "open-by-kind", name="Open each kind")

        with it("should call the test of each example by the new name"):
            expect(self.edit.lines).to(
                equal(three_times('test("Open each kind | drawing", async ({ page }) => {', 'test("Open each kind | table", async ({ page }) => {'))
            )

        with it("should keep the example a loop over them ends the name with"):
            expect(self.looped.lines).to(equal(three_times("test(`Open each kind | ${row.kind}`, async ({ page }) => {")))

    # Judged on 2026-12-15: the rename was written at the synch as `Open each kind | \\${row.kind} | ${row.kind}`.
    with context("whose outline a loop runs is renamed behind a change that waits, until the person writes that one"):
        with before.all:
            stays = step('"Then it stays"', "see()")
            self.caught_up = caught_up(
                LOOPED_BESIDE_PLAIN,
                [("scenario.new_step", "open-a-board", {"step_type": "then", "text": "it stays"}), ("scenario.rename", "open-by-kind", {"name": "Open each kind"})],
                by_hand=LOOPED_BESIDE_PLAIN.replace(OPENS, OPENS + stays),
            )

        with it("should say the new name before the values the loop ends it with"):
            expect(self.caught_up).to(equal(["test(`Open each kind | ${row.kind}`, async ({ page }) => {"]))

    # Judged on 2026-12-15: the example waited with "typescript cannot write one Scenario's own lines yet", the person was not
    # told what to write, and a scenario rename made after it never reached the test, even after graph.synch.
    with context("whose outline a loop runs is given an example, then another scenario is renamed"):
        with before.all:
            project = boards_project(LOOPED_BESIDE_PLAIN)
            project.call_from_chat("scenario.new_example", file=SCENARIOS, read_path=f"{STORY}/open-by-kind", cells={"kind": "chart"})
            self.left, self.waits = project.sent.get("code_left", ""), project.failure_of("typescript")
            project.call_from_chat("scenario.rename", file=SCENARIOS, read_path=f"{STORY}/open-a-board", name="Open one")
            project.synch()
            self.lines, self.waits_at_synch = lines_written(project.text_of(TEST), LOOPED_BESIDE_PLAIN), project.failure_of("typescript")

        with it("should hold back no edit"):
            expect([self.waits, self.waits_at_synch]).to(equal(["", ""]))

        with it("should name the test, with the example the person adds to the rows its loop runs"):
            expect(self.left).to(contain(TEST))
            expect(self.left).to(contain("chart"))

        with it("should write the later rename in the test"):
            expect(self.lines).to(equal(["test('Open one', async ({ page }) => {"]))

    # Reviewed on 2026-12-15: every browser story test of the outline was said to run it in a loop, the same test was
    # not checked in JavaScript, and nobody saw what a story with the test in two formats was told.
    with context("whose outline is given an example, in each way a browser story test runs it"):
        with before.all:
            def told(test: str, formats: tuple[str, ...], tests: tuple[str, ...]) -> list[str]:
                project = boards_project(test, formats=formats, tests=tests)
                project.call_from_chat("scenario.new_example", file=SCENARIOS, read_path=f"{STORY}/open-by-kind", cells={"kind": "chart"})
                return [*project.sent.get("code_left", "").splitlines(), *(project.failure_of(format) for format in formats)]

            self.once = told(ONCE, ("typescript",), (TEST,))
            self.in_javascript = told(LOOPED, ("javascript",), (JS_TEST,))
            self.in_both = told(LOOPED, ("typescript", "javascript"), (TEST, JS_TEST))

        with it("should say a test that runs it once is no loop over its rows, and holds back no edit"):
            expect(self.once).to(equal([TEST, "11: holds one test of Open by kind, no loop over its rows, so CDD writes no example there: add this one yourself: kind=chart", ""]))

        with it("should tell a JavaScript test's example as a TypeScript one's, holding back no edit"):
            expect(self.in_javascript).to(equal([JS_TEST, LOOP_TOLD, ""]))

        with it("should name each test once where the story is written in two formats"):
            expect(self.in_both).to(equal([JS_TEST, LOOP_TOLD, TEST, LOOP_TOLD, "", ""]))

    with context("whose example's cell is changed"):
        with before.all:
            self.edit = BrowserTestEdit(NAMED, "example.edit_field", "open-by-kind/example-1", field="kind", text="sketch")

        with it("should say the new value in that example's test and steps"):
            expect(self.edit.lines).to(
                equal(three_times('test("Open by kind | sketch", async ({ page }) => {', 'await step(page, "When the Person opens a sketch", async () => {', 'await step(page, "Then the sketch shows", async () => {'))
            )

    with context("whose step is said anew"):
        with before.all:
            self.edit = BrowserTestEdit(NAMED, "step.rename", "open-by-kind/step-1", name="the Person picks a {kind}")
            self.looped = BrowserTestEdit(LOOPED, "step.rename", "open-by-kind/step-1", name="the Person picks a {kind}")

        with it("should say it in the test of each example"):
            expect(self.edit.lines).to(
                equal(three_times('await step(page, "When the Person picks a drawing", async () => {', 'await step(page, "When the Person picks a table", async () => {'))
            )

        with it("should say the column as the value a loop over the examples gives it"):
            expect(self.looped.lines).to(equal(three_times("await step(page, `When the Person picks a ${row.kind}`, async () => {")))

    # Card e22a05c0871e: in the guidance panel's page story tests, a Given renamed was said anew in its it(), but a Then
    # and the And under it kept their old words, so the test and its scenario disagreed with nobody told.
    with context("written as a page story test, one it for each step, whose steps are said anew"):
        with before.all:
            edit = lambda path, name: BrowserTestEdit(PAGE, "step.rename", path, PAGE_WRITTEN, PAGE_TEST, name=name)
            self.given_and = edit("open-a-board/step-1/step-1", "it is shut")
            self.then = edit("open-a-board/step-3", "the board shows")
            self.then_and = edit("open-a-board/step-3/step-1", "it takes an equal share of the row")

        with it("should say the And under a Given anew in its it"):
            expect(self.given_and.lines).to(equal(three_times("it('And it is shut', () => {")))

        with it("should say a Then anew in its it"):
            expect(self.then.lines).to(equal(three_times("it('Then the board shows', async () => {")))

        with it("should say the And under a Then anew in its it"):
            expect(self.then_and.lines).to(equal(three_times("it('And it takes an equal share of the row', () => {")))

        with it("should leave no change waiting"):
            expect([edit.waits for edit in (self.given_and, self.then, self.then_and)]).to(equal([""] * 3))

    # Card adba224851ea: a page story test left a renamed Then unwritten and the change was passed as written, with nobody
    # told. A step the graph holds no place of, or a place that opens no step there, in a page test its scenario links,
    # is told as a failed write and waits for graph.synch; a scenario whose source links no page test is passed.
    with context("written as a page story test its scenario links, whose step the test does not say where the graph places it"):
        with before.all:
            edit = lambda test, written: BrowserTestEdit(test, "step.rename", "open-a-board/step-3", written, PAGE_TEST, name="the board shows")
            self.unplaced = edit(PAGE_UNDER_ANOTHER_NAME, PAGE_LINKED)
            self.unlinked = edit(PAGE_UNDER_ANOTHER_NAME, PAGE_WRITTEN)
            self.unsaid = edit(PAGE_THEN_UNSAID, PAGE_LINKED)

        with it("should tell a failed write naming the page test, where the graph holds no place of the step in it"):
            expect(self.unplaced.waits).to(contain(PAGE_TEST))

        with it("should tell a failed write naming the page test, where the place it holds opens no step there"):
            expect(self.unsaid.waits).to(contain(PAGE_TEST))

        with it("should leave the change waiting for graph.synch in each"):
            expect([bool(each.waits_at_synch[-1]) for each in (self.unplaced, self.unsaid)]).to(equal([True, True]))

        with it("should pass the step of a scenario whose source links no page test, with no change waiting"):
            expect(self.unlinked.waits).to(equal(""))

    # Judged on 2026-12-15: 119 of this repository's 343 such calls were passed over, and the answer said done.
    with context("whose steps each hold one call and no braces"):
        with before.all:
            edit = lambda tool, path, **asked: BrowserTestEdit(ONE_CALL, tool, path, ONE_CALL_WRITTEN, **asked).texts
            self.said = edit("step.rename", "open-a-board/step-2", name="the board shows")
            self.keyword = edit("step.edit_keyword", "open-a-board/step-2/step-1", keyword="But")
            self.step_gone = edit("step.remove", "open-a-board/step-2/step-1")
            self.moved = edit("step.move_before", "open-a-board/step-2", other={"file": SCENARIOS, "read_path": f"{STORY}/open-a-board/step-1"})
            self.scenario_gone = edit("scenario.remove", "open-a-board")

        with it("should say a step anew, its call as it was"):
            expect(self.said).to(equal([ONE_CALL.replace("Then the Person\\'s board opens", "Then the board shows")] * 3))

        with it("should give a step another keyword"):
            expect(self.keyword).to(equal([ONE_CALL.replace("And it stays", "But it stays")] * 3))

        with it("should take a step out"):
            expect(self.step_gone).to(equal([ONE_CALL.replace(STAYS, "")] * 3))

        with it("should move a step with what goes on from it"):
            expect(self.moved).to(equal([ONE_CALL.replace(PRESSED, "").replace(STAYS, STAYS + PRESSED)] * 3))

        with it("should take the scenario out"):
            expect([text.count("test('Open a board'") for text in self.scenario_gone]).to(equal([0, 0, 0]))

    # Judged on 2026-12-15: the step waited, and each later edit of the test waited behind it until it was discarded. Of this
    # repository's 33 browser story tests, 18 call their steps with step(), 16 with test(), and 2 call none.
    with context("whose edit puts a step in"):
        # A Then added after a scenario's Then is chained onto it as an And (card 27a56b0a00bc), so each step put in here is an And.
        with before.all:
            new = {"step_type": "then", "text": "it's on"}
            self.called = BrowserTestEdit(NAMED, "scenario.new_step", "open-a-board", **new).texts
            self.grouped = BrowserTestEdit(GROUPED, "step.new_continuation", "open-a-board/step-1", keyword="And", text="it's on").texts
            self.one_call = BrowserTestEdit(ONE_CALL, "scenario.new_step", "open-a-board", ONE_CALL_WRITTEN, **new).texts
            self.outline = BrowserTestEdit(NAMED, "scenario.new_step", "open-by-kind", step_type="then", text="the {kind} stays").lines
            self.looped = BrowserTestEdit(LOOPED_DEEPER, "scenario.new_step", "open-by-kind", step_type="then", text="the {kind} stays").lines

        with it("should call it as the test calls its steps, and throw until the person writes it"):
            expect(self.called).to(equal([NAMED.replace(OPENS, OPENS + step('"And it\'s on"', "")[: -len("      await ;\n    });\n")] + NOT_WRITTEN + "    });\n")] * 3))

        with it("should give it a test of its own where each step has one"):
            pressed = "      await press();\n    });\n"
            expect(self.grouped).to(equal([GROUPED.replace(pressed, f'{pressed}    test("And it\'s on", async () => {{\n{NOT_WRITTEN}    }});\n')] * 3))

        with it("should end it as the step before it ends, in the quote marks that one is in"):
            expect(self.one_call).to(equal([ONE_CALL.replace(STAYS, f"{STAYS}    await step(page, 'And it\\'s on', async () => {{\n{NOT_WRITTEN}    }})\n")] * 3))

        with it("should say a column as each example's value, or as the value a loop gives it"):
            expect([line for line in self.outline[0] if "stays" in line]).to(equal(['await step(page, "And the drawing stays", async () => {', 'await step(page, "And the table stays", async () => {']))
            expect([line for line in self.looped[0] if "stays" in line]).to(equal(["await step(page, `And the ${row.kind} stays`, async () => {"]))

    with context("whose edit puts in what CDD cannot write there"):
        with before.all:
            self.step = BrowserTestEdit(NO_STEPS, "scenario.new_step", "open-a-board", step_type="then", text="it stays")
            self.column = BrowserTestEdit(LOOPED_DEEPER, "scenario.new_step", "open-by-kind", step_type="then", text="the {size} stays")
            self.scenario = BrowserTestEdit(NAMED, "story.new_scenario", name="Close a board")

        with it("should leave the test as it is"):
            expect([edit.lines for edit in (self.step, self.column, self.scenario)]).to(equal([three_times()] * 3))

        with it("should hold back no later edit"):
            expect([edit.waits_at_synch for edit in (self.step, self.column, self.scenario)]).to(equal([[""] * 3] * 3))

        with it("should name the test, with what the person writes there"):
            expect([edit.left.partition("\n")[0] for edit in (self.step, self.column, self.scenario)]).to(equal([TEST] * 3))
            expect(self.step.left).to(contain("write this one there yourself: And it stays"))
            expect(self.scenario.left).to(contain("holds no test of Close a board"))

    with context("whose story's missing scenarios are written, beside a Python story test"):
        with before.all:
            closed = "#### Scenario: Close a board\n\n*When* the Person closes it\n\n"
            project = boards_project(NAMED, WRITTEN.replace("#### Scenario Outline", closed + "#### Scenario Outline"), {PYTHON_TEST: OPENED_IN_PYTHON})
            project.call_from_chat("graph.refresh", paths=[SCENARIOS, TEST, PYTHON_TEST])
            project.call_from_chat("story.write_missing_scenarios", file=SCENARIOS, read_path=STORY)
            self.left, self.project = project.sent["code_left"], project

        with it("should name each scenario no test of it runs, and not an outline it runs for each example"):
            expect(self.left).to(equal(f"{TEST}\nholds no test of Close a board, and CDD writes no scenario in a browser story test: write it there yourself"))

        with it("should write them in the Python story test, with no change waiting"):
            expect(['with scenario("Close a board")' in self.project.text_of(PYTHON_TEST), self.project.failure_of("typescript"), self.project.text_of(TEST)]).to(equal([True, "", NAMED]))

    with context("whose Background is edited, which sets its tests up as the person wrote it"):
        with before.all:
            self.added = BrowserTestEdit(NAMED, "background.new_given", "background", given="a board is new")
            self.reworded = BrowserTestEdit(NAMED, "step.rename", "background/step-1", name="a session waits")
            self.taken_out = BrowserTestEdit(NAMED, "background.remove", "background")
            self.given_one = BrowserTestEdit(NAMED, "story.new_background", written=WRITTEN.replace(BACKGROUND, ""), name="background", givens=["Given a cart is open"])

        with it("should tell where the person changes it, when a given is added"):
            expect(self.added.told).to(contain(f"{TEST}: CDD writes no Background in a browser story test: make its set-up on line 5"))

        with it("should tell it when a given is said anew"):
            expect(self.reworded.told).to(contain("its set-up on line 5"))

        with it("should tell it when the Background is taken out"):
            expect(self.taken_out.told).to(contain("its set-up on line 5"))

        with it("should tell it when the story is given one"):
            expect(self.given_one.told).to(contain("its set-up on line 5"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
