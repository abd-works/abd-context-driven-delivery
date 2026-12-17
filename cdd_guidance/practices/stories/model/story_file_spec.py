"""Specs for a story file in code, read once by the kind its language's model picks: block by block, or from its text
alone when its blocks cannot be read."""
from pathlib import Path

from expects import be_a, be_none, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.brace_story_file import BraceStoryFile
from cdd_guidance.practices.stories.model.python.python_story_map import PythonStoryMap
from cdd_guidance.practices.stories.model.python.shared_story_file import SharedStoryFile
from cdd_guidance.practices.stories.model.python.story_file import PythonStoryFile
from cdd_guidance.practices.stories.model.screen_spec_file import ScreenSpecFile
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft
from cdd_guidance.practices.stories.model.typescript.typescript_story_map import TypeScriptStoryMap
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_PYTHON = 'with story("Pay by card"):\n    with scenario("the card is charged"):\n        with given("a basket"):\n            pass\n'
_BROKEN_PYTHON = 'with story("Pay by card"):\n    with scenario("the card is charged"):\n        with given("a basket"):\n            basket.add(\n'
_SHARED = '@stories.scenario("Pay by card", "the card is charged")\ndef charged(s):\n    pass\n'
_SCREEN = "test.describe('Pay by card', () => {\n  test('the card is charged', async ({ page }) => {\n    await page.goto('/');\n  });\n});\n"
# A test that seeds a file which does not read, its text a brace nothing closes (from show-tickets-on-board.story.ui.spec.ts,
# where the five scenarios below one were never read, so an edit of their steps neither wrote nor named their lines).
_SEEDS_A_BRACE = (
    "test.describe('Display Board', () => {\n  test.describe('Show the other tickets', () => {\n    test.beforeEach(async () => {\n"
    "      writeInto('session.json', '{broken')\n    })\n\n    test('Then billing-report shows', async () => {\n      await shown()\n    })\n  })\n\n"
    "  test.describe('Announce a ticket', () => {\n    test('Then a toast says so', async () => {\n      await toast()\n    })\n  })\n})\n\n"
    "test.describe('Display Ticket Card', () => {\n  test('Draw the card', async ({ page }) => {\n    await step(page, 'Then it reads', async () => {\n      await reads()\n    })\n  })\n})\n"
)


with description("a story file in code"):
    with it("should be read block by block in Python"):
        expect(PythonStoryMap().story_file("pay_story.test.py", _PYTHON)).to(be_a(PythonStoryFile))

    with it("should be a shared story file when Python writes its scenarios as functions"):
        expect(PythonStoryMap().story_file("pay.story.shared.py", _SHARED)).to(be_a(SharedStoryFile))

    with it("should be a screen spec when TypeScript describes tests"):
        expect(TypeScriptStoryMap().story_file("pay.story.ui.spec.ts", _SCREEN)).to(be_a(ScreenSpecFile))

    with it("should be a screen spec when its name says it is a page-tier story test, which vitest runs with describe and it"):
        expect(TypeScriptStoryMap().story_file("pay.story.ui.test.tsx", "describe('Pay by card', () => {});\n")).to(be_a(ScreenSpecFile))

    with it("should be a story file in TypeScript when it is a page-tier story test written in TSX"):
        expect(TypeScriptStoryMap().is_story_file("story_tests/pay/pay.story.ui.test.tsx")).to(equal(True))

    with it("should be read block by block in TypeScript otherwise"):
        expect(TypeScriptStoryMap().story_file("pay_story.test.ts", "story('Pay by card', () => {});\n")).to(be_a(BraceStoryFile))

    with description("whose browser test seeds a file with a brace nothing closes"):
        with before.all:
            self.stories = TypeScriptStoryMap().story_file("board.story.ui.spec.ts", _SEEDS_A_BRACE).stories

        with it("should still hold each scenario below it, with its steps"):
            held = [(story.name, scenario.name, [step.text for step in scenario.steps]) for story in self.stories for scenario in story.scenarios]
            expect(held).to(
                equal([("Display Board", "Show the other tickets", ["billing-report shows"]), ("Display Board", "Announce a ticket", ["a toast says so"]), ("Display Ticket Card", "Draw the card", ["it reads"])])
            )

    with description("whose blocks it reads"):
        with it("should hold each story with its scenarios"):
            story = PythonStoryMap().story_file("pay_story.test.py", _PYTHON).stories[0]
            expect([story.name, [scenario.name for scenario in story.scenarios]]).to(equal(["Pay by card", ["the card is charged"]]))

        with it("should keep the file's own code around its stories"):
            expect(PythonStoryMap().story_file("pay_story.test.py", _PYTHON).own_code.path).to(equal("pay_story.test.py"))

    with description("that Python cannot parse"):
        with it("should still hold its stories, read from its text"):
            story = PythonStoryMap().story_file("pay_story.test.py", _BROKEN_PYTHON).stories[0]
            expect([story.name, [scenario.name for scenario in story.scenarios]]).to(equal(["Pay by card", ["the card is charged"]]))

        with it("should keep none of its own code"):
            expect(PythonStoryMap().story_file("pay_story.test.py", _BROKEN_PYTHON).own_code).to(be_none)

    with description("with no story block"):
        with it("should be one story read from its text"):
            expect(len(PythonStoryMap().story_file("pay_story.test.py", "x = 1\n").stories)).to(equal(1))


# A browser story test can name each step itself: `await step(page, "When ...", async () => {...})`. Its steps are those
# calls, never the code around them, such as the line that makes the page's visitor (from pml-web).
_SCREEN_WITH_STEPS = """test.describe('Verify Id With Persona', () => {
  test("Open Persona's ID check", async ({ page }) => {
    const visitor = new MyParadiseVisitor(page);
    await step(page, "Given the Customer's line on Ace has a new number", async () => {
      await visitor.reachPickNumber();
    });
    let personaAsked = Promise.resolve(null);
    await step(page, 'When the Customer goes on to verify their ID', async () => {
      personaAsked = page.waitForRequest(asked => asked.url().startsWith(PERSONA_INQUIRY));
      await visitor.continueWithSim();
    });
    await step(page, `Then the Persona inquiry opens`, async () => {
      await expect(page.getByTestId('verify-id-view')).toBeAttached();
    });
    await step(page, 'And the Verify ID step shows', async () => {
      await expect(page.getByText('Verify ID')).toBeVisible();
    });
  });
});
"""


def _steps_of(text: str) -> list:
    scenario = TypeScriptStoryMap().story_file("verify.story.ui.spec.ts", text).stories[0].scenarios[0]
    return [(step.keyword, step.text) for step in scenario.steps]


with description("a screen spec whose tests name their steps"):
    with it("should take each named step, with its keyword and words, and no code line as a step"):
        expect(_steps_of(_SCREEN_WITH_STEPS)).to(equal([
            ("Given", "the Customer's line on Ace has a new number"),
            ("When", "the Customer goes on to verify their ID"),
            ("Then", "the Persona inquiry opens"),
            ("And", "the Verify ID step shows"),
        ]))

    with it("should give each step the code inside its call as its body"):
        scenario = TypeScriptStoryMap().story_file("verify.story.ui.spec.ts", _SCREEN_WITH_STEPS).stories[0].scenarios[0]
        expect("continueWithSim" in scenario.steps[1].body.text).to(equal(True))


# A step's words can be a template literal naming a message its examples module exports, as pml-web's choose-lines
# browser test does: `Then the Customer is told "${invalidCode}"`. The step reads the message, not the name.
_SCREEN_TOLD = """import { invalidCode } from './examples/choose_lines.examples';

test.describe('Redeem Voucher', () => {
  test('Redeem an invalid code', async ({ page }) => {
    await step(page, `Then the Customer is told "${invalidCode}"`, async () => {
      await expect(page.getByTestId('redeem-voucher-view')).toContainText(invalidCode);
    });
    await step(page, `And the ${row.example} stays`, async () => {});
  });
});
"""


def _told_steps(project) -> list:
    examples = project / "tests" / "choose-lines" / "examples"
    examples.mkdir(parents=True)
    (examples / "choose_lines.examples.ts").write_text("export const invalidCode = 'Invalid code. Please try again.';\n", encoding="utf-8")
    story_file = TypeScriptStoryMap().story_file("tests/choose-lines/choose_lines.story.ui.spec.ts", _SCREEN_TOLD, project)
    return [step.text for step in story_file.stories[0].scenarios[0].steps]


with description("a screen spec whose step words name a message its examples module exports"):
    with before.each:
        self.folder = SPEC_FOLDERS.temporary()
        self.steps = _told_steps(Path(self.folder.name))

    with after.each:
        self.folder.cleanup()

    with it("should read the message in the step's words"):
        expect(self.steps[0]).to(equal('the Customer is told "Invalid code. Please try again."'))

    with it("should keep an outline row's placeholder for the row to fill"):
        expect(self.steps[1]).to(equal("the ${row.example} stays"))


# A page-tier story test, run by vitest: `describe` for the story and the scenario, `it` for each step. A call of a
# member named `it` or `describe` on some other object, such as `rows.it('...')`, is no step and no scenario.
_PAGE = (
    "describe('Place Order', () => {\n  describe('Order one book', () => {\n"
    "    it('Given a basket with no book', () => {\n      rows.it('the first row', () => {\n        rows.describe('it', () => {})\n      })\n    })\n"
    "    it('Then the basket holds one book', () => {\n      expect(basket.count).toBe(1)\n    })\n  })\n})\n"
)

with description("a page-tier story test whose steps call a member named it or describe on another object"):
    with it("should read only the describes and its vitest runs as its story, scenario and steps"):
        story_file = TypeScriptStoryMap().story_file("place-order.story.ui.test.tsx", _PAGE)
        expect([(story.name, [(scenario.name, [step.text for step in scenario.steps]) for scenario in story.scenarios]) for story in story_file.stories]).to(
            equal([("Place Order", [("Order one book", ["a basket with no book", "the basket holds one book"])])])
        )


def _described(story: str, *scenarios: str) -> str:
    """story's describe, each of scenarios a describe inside it holding one test."""
    inside = "\n".join(f"  test.describe('{name}', () => {{\n    test('Then it shows', async ({{ page }}) => {{\n      await page.check()\n    }})\n  }})\n" for name in scenarios)
    return f"test.describe('{story}', () => {{\n{inside}}})\n"


_HEAD = "import { test } from '@playwright/test'\n\n"
# Open a board's describe opens on line 4; Close Any Board's on line 11, its Close a board's on line 12, Shut a board's on line 18.
_OPEN_AND_CLOSE = f"{_HEAD}{_described('Open Any Board', 'Open a board')}\n{_described('Close Any Board', 'Close a board', 'Shut a board')}"
_CLOSE_LINES = [11, 12, 18]
_SOMEONES = "Close Someone\\'s Board"
_NOTED = "  // Opens the board the person picked.\n"


def _moved(text: str, line: int, story: str, story_lines: list[int], before_line: int | None) -> str:
    return TypeScriptStoryMap().story_file("open-boards.story.ui.spec.ts", text).scenario_moved_under(line, story, story_lines, before_line)


with description("a browser story test whose scenario moved under another story (issue 281)"):
    with it("should hold the scenario's describe last inside that story's describe, its old story's left with none"):
        moved = _moved(_OPEN_AND_CLOSE, 4, "Close Any Board", _CLOSE_LINES, None)
        expect(moved).to(equal(f"{_HEAD}test.describe('Open Any Board', () => {{\n}})\n\n{_described('Close Any Board', 'Close a board', 'Shut a board', 'Open a board')}"))

    with it("should hold it just before the scenario of that story that opens on the line it goes before"):
        moved = _moved(_OPEN_AND_CLOSE, 4, "Close Any Board", _CLOSE_LINES, 18)
        expect(moved).to(equal(f"{_HEAD}test.describe('Open Any Board', () => {{\n}})\n\n{_described('Close Any Board', 'Close a board', 'Open a board', 'Shut a board')}"))

    with it("should give a story the file does not describe a describe of its own after the old story's"):
        moved = _moved(_OPEN_AND_CLOSE, 4, "Print Any Board", [], None)
        expect(moved).to(equal(f"{_HEAD}test.describe('Open Any Board', () => {{\n}})\n\n{_described('Print Any Board', 'Open a board')}\n{_described('Close Any Board', 'Close a board', 'Shut a board')}"))

    with it("should find that story's describe by the line the graph holds it at, when its name is written with an escaped apostrophe"):
        someones = _OPEN_AND_CLOSE.replace("Close Any Board", _SOMEONES)
        moved = _moved(someones, 4, "Close Someone's Board", _CLOSE_LINES, None)
        expect(moved).to(equal(f"{_HEAD}test.describe('Open Any Board', () => {{\n}})\n\n{_described(_SOMEONES, 'Close a board', 'Shut a board', 'Open a board')}"))

    with it("should take the comment lines above the scenario's describe with it"):
        noted = _OPEN_AND_CLOSE.replace("  test.describe('Open a board'", f"{_NOTED}  test.describe('Open a board'")
        moved = _moved(noted, 5, "Close Any Board", [12, 13, 19], None)
        expect(moved.index(_NOTED) > moved.index("test.describe('Shut a board'")).to(equal(True))

    with it("should refuse a move from a line that opens no scenario, rather than answer it made"):
        refused = None
        try:
            _moved(_OPEN_AND_CLOSE, 3, "Close Any Board", _CLOSE_LINES, None)
        except StoryTestLeft as raised:
            refused = raised
        expect((refused.line, refused.file) if refused else None).to(equal((3, "open-boards.story.ui.spec.ts")))
