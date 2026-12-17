"""What a person wrote in a file before a tool's edit that read the file and wrote nothing in it, such as one refused: the
next edit of the file took the text the graph had read for the file's own and wrote it over the person's, with nobody told
(card 8821c7a75dd6)."""

import os
import time
from pathlib import Path

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import DESK, DESK_CARD, FILES as DESK_FILES
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES as BOARD_FILES, MAP_FILE, SCENARIOS_FILE, BoardsProject
from harness.graph.two_module_shop_spec_support import CART, CART_CARD, ShopOfTwoModules
from harness.graph.waiting_shop_spec_support import CALLER, CARD, FILES, TASK, Shop
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from space.session.spec_support.throwaway_project import OPEN_PROJECTS

# A class the desk's Tray extends, in a file of its own (card adbdfb982e64).
_STACK = "desk/stack.py"
_STACK_TEXT = '''class Stack:
    """Lines kept in order."""
'''

_JOB, _DRAWING = "work/job.py", "cart/.context/cart-model.drawio"
_EMPTY = '<mxfile><diagram id="cart" name="cart"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/></root></mxGraphModel></diagram></mxfile>'
_FOLDER = "story_tests/show-boards/open-boards/open-any-board"
_SCENARIOS, _BROWSER_TEST = f"{_FOLDER}/open_any_board_story.test.md", f"{_FOLDER}/open_any_board.story.ui.spec.ts"
_SCENARIO = "show-boards/open-boards/open-any-board/open-a-board"
_WRITTEN = "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario: Open a board\n\n*When* the Person presses it\n*Then* the board opens\n"
_STEP = "    await step(page, '{}', async () => {{\n      await page.click();\n    }});\n"
_OPENS = _STEP.format("Then the board opens")
_STAYS = _STEP.format("Then it stays") + "    // seen on a phone too\n"
_TEST = (
    "import { test } from '@playwright/test';\nimport { step } from '../../../test-utils/step-capture';\n\ntest.describe('Open Any Board', () => {\n  test('Open a board', async ({ page }) => {\n"
    + _STEP.format("When the Person presses it") + _OPENS + "  });\n});\n"
)


# The class Job by its code file, as a node tool names it.
_JOB_CLASS = {"file": _JOB, "read_path": "work/job"}
_RENAMED = ("ooad-class.rename", {"name": "Task"})
_HELD_ALREADY = ("ooad-class.new_member", {"declaration": "run(): None"})


def _saved_a_minute_ago(file: Path, text: str) -> None:
    """Write text in file as a person did a while before the edit: a save of this very moment is compared by its text."""
    file.write_text(text, encoding="utf-8", newline="\n")
    os.utime(file, (time.time() - 60,) * 2)


def _edited_after_refusal(file: str, text: str, refused: tuple[str, dict], *then: tuple[str, dict]) -> Shop:
    """The shop whose person wrote text in file, then made the call refused, which fails, then those of then, and had
    the files written: each a node tool and what it is called with, on the class Job unless it names another."""
    shop = Shop()
    shop.callers
    _saved_a_minute_ago(shop.project.root / file, text)
    try:
        shop.called(refused[0], **{**_JOB_CLASS, **refused[1]})
    except Exception as refusal:  # noqa: BLE001 - the spec asks that it was refused
        shop.refused = f"{type(refusal).__name__}: {refusal}"
    shop.as_refused = shop.project.texts[file]
    for tool, named in then:
        shop.called(tool, **{**_JOB_CLASS, **named})
    shop.called("graph.synch")
    return shop


def _member_drawn(shop: ShopOfTwoModules, declaration: str) -> None:
    """Add a member to the class on its card, and have its drawing drawn."""
    shop.new_member(CART_CARD, CART, declaration)
    WRITES_AFTER_ANSWER.of(shop.graph.changes).write_waiting()


with description("a file a person wrote in before an edit that read it and wrote nothing"):
    with context("of Python code"):
        with before.all:
            shop = _edited_after_refusal(_JOB, FILES[_JOB] + "\n\nMINE = 1\n", _HELD_ALREADY, _RENAMED)
            self.refused, self.text = shop.refused, shop.project.texts[_JOB]

        with it("should hold what the person wrote and the next edit"):
            expect(self.refused).to(contain("already holds run"))
            expect(self.text).to(equal(TASK[_JOB] + "\n\nMINE = 1\n"))

    with context("of markdown"):
        with before.all:
            on_card = {"file": CARD}
            shop = _edited_after_refusal(CARD, FILES[CARD] + "\nMy words.\n", (_HELD_ALREADY[0], {**_HELD_ALREADY[1], **on_card}), (_RENAMED[0], {**_RENAMED[1], **on_card}))
            self.refused, self.text = shop.refused, shop.project.texts[CARD]

        with it("should hold what the person wrote and the next edit"):
            expect(self.refused).to(contain("already holds run"))
            expect(self.text).to(equal(TASK[CARD] + "\nMy words.\n"))

    with context("that is a browser story test, whose new step only the person can write"):
        with before.all:
            project = BoardsProject({MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n", _SCENARIOS: _WRITTEN, _BROWSER_TEST: _TEST})
            project.call_from_chat("story-map.activate_format", file=_SCENARIOS, format="typescript")
            project.call_from_chat("scenario.new_step", file=_SCENARIOS, read_path=_SCENARIO, step_type="then", text="it stays")
            _saved_a_minute_ago(project.root / _BROWSER_TEST, _TEST.replace(_OPENS, _OPENS + _STAYS))
            project.call_from_chat("step.rename", file=_SCENARIOS, read_path=f"{_SCENARIO}/step-1", name="the Person touches it")
            for _ in range(2):
                project.synch()
            self.text = project.text_of(_BROWSER_TEST)

        with it("should hold the person's step and the step renamed"):
            expect(self.text).to(equal(_TEST.replace(_OPENS, _OPENS + _STAYS).replace("presses it", "touches it")))

    # A guard, right before the fault was mended too: a drawing changed by hand is never read as the graph read it
    # (``FilesWaiting.edited_as_read``), but drawn over with what the person changed (*DrawingMerge*).
    with context("that is a drawing"):
        with before.all:
            self.shop = ShopOfTwoModules({_DRAWING: _EMPTY}, ("markdown", "python", "drawio"))
            _member_drawn(self.shop, "open(): bool")
            _saved_a_minute_ago(self.shop.root / _DRAWING, self.shop.text(_DRAWING).replace("Voucher", "Gift Voucher"))
            try:
                _member_drawn(self.shop, "open(): bool")
            except Exception as refused:  # noqa: BLE001 - the spec asks that it was refused
                self.refused = str(refused)
            _member_drawn(self.shop, "total(): int")

        with after.all:
            self.shop.removed()

        with it("should hold what the person wrote and the next edit"):
            expect(self.refused).to(contain("already holds open"))
            expect(self.shop.text(_DRAWING)).to(contain("Gift Voucher"))
            expect(self.shop.text(_DRAWING)).to(contain("total("))

# An edit refused once it has begun to write has each file it wrote hold the text from before it again, which is the text
# the graph had read: kept as the file's own, the next edit of any kind wrote it over what the person had written.
with description("a code file a person wrote in before an edit refused once it had begun to write"):
    with context("for what the person wrote where the edit writes too"):
        with before.all:
            self.text = FILES[CALLER].replace("import Job\n", "import Job  # mine\n")
            moved = ("ooad-class.move_to", {"to": "work/task.py"})
            self.again = _edited_after_refusal(CALLER, self.text, moved, moved)
            self.then = _edited_after_refusal(CALLER, self.text, moved, ("ooad-class.rename_member", {"member": "work/job/run", "name": "go"}))

        with it("should hold what the person wrote after the refusal"):
            expect(self.again.refused).to(contain("CodeFilesInConflict"))
            expect(self.again.as_refused).to(equal(self.text))

        with it("should hold it beside what the same edit writes, asked for again on the file as it is now"):
            expect(self.again.project.texts[CALLER]).to(equal(self.text.replace("work.job", "work.task")))

        with it("should hold it beside what another edit writes there"):
            expect(self.then.project.texts[CALLER]).to(equal(self.text.replace("run(", "go(")))

    with context("for a name the language does not take"):
        with before.all:
            misnamed, then = ("ooad-class.rename", {"name": "Night Job"}), ("ooad-class.new_member", {"declaration": "stop(): None"})
            self.in_code = _edited_after_refusal(_JOB, "# mine\n" + FILES[_JOB], misnamed, then)
            self.on_card = _edited_after_refusal(CARD, FILES[CARD] + "\nMy words.\n", misnamed, then)

        with it("should hold what the person wrote beside what the next edit writes"):
            expect(self.in_code.refused).to(contain("UnreadableSource"))
            expect(self.in_code.project.texts[_JOB]).to(contain("# mine\n"))
            expect(self.in_code.project.texts[_JOB]).to(contain("def stop(self)"))

        with it("should keep what the person wrote on the card too"):
            expect(self.on_card.project.texts[CARD]).to(contain("\nMy words.\n"))
            expect(self.on_card.project.texts[CARD]).to(contain("+ stop(): None"))

    with after.all:
        projects_closed()
        OPEN_PROJECTS.close_all()


# Card 77e642189849 (issue 278): a robot wrote a body by hand in a class's code, or a step body in a story test, then
# called a node tool on the same file without graph.synch first, and the chat bar showed a failure for each such edit,
# though the hand edit and the edit touch different lines.
_OWN_TEST = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.py"
_OWN_TEST_TEXT = (
    'from story_test import given, scenario, story, then, when\n\n# Story: Open Any Board\nwith story("Open Any Board"):\n'
    '    with scenario("Open a board"):\n        with given("the session holds a board"):\n            pass\n'
    '        with when("the Person presses the board"):\n            pass\n        with then("the board opens"):\n            pass\n'
)

with description("a file a person wrote in on other lines than a node tool's edit, which no synch read first"):
    with context("of a class's code, given a member named by its card and one named by its code"):
        with before.all:
            self.project = EditedProject(DESK_FILES)
            _saved_a_minute_ago(self.project.root / DESK, DESK_FILES[DESK].replace("        self.lines = []\n", "        self.lines = []  # emptied by hand\n"))
            self.refused = [self.project.refusal("ooad-class.new_member", file=file, read_path="desk/tray", declaration=declaration) for file, declaration in ((DESK_CARD, "close(): None"), (DESK, "open(): None"))]
            self.told = [self.project.graph.changes.failure_of(format) for format in ("markdown", "python")]
            self.code = self.project.texts[DESK]

        with it("should answer each edit, refusing nothing"):
            expect(self.refused).to(equal(["", ""]))

        with it("should leave no failure waiting in the change log for the card or the code"):
            expect(self.told).to(equal(["", ""]))

        with it("should hold what the person wrote and each member added"):
            expect(["emptied by hand" in self.code, "def close(self)" in self.code, "def open(self)" in self.code]).to(equal([True, True, True]))

    with context("of the code of a class another class extends, given the description of a member of that other class"):
        with before.all:
            files = {**DESK_FILES, _STACK: _STACK_TEXT, DESK: DESK_FILES[DESK].replace("from dataclasses import dataclass\n", "from dataclasses import dataclass\n\nfrom desk.stack import Stack\n").replace("class Tray:", "class Tray(Stack):")}
            self.project = EditedProject(files)
            self.stack = _STACK_TEXT + "\n    def hold(self) -> None:\n        pass\n"
            _saved_a_minute_ago(self.project.root / _STACK, self.stack)
            self.refused = self.project.refusal("ooad-class.edit_member", file=DESK_CARD, read_path="desk/tray", member="desk/tray/empty", declaration="empty(): None", description="Empty the tray at the end of the day.")
            self.told = [self.project.graph.changes.failure_of(format) for format in ("markdown", "python")]

        with it("should answer the edit, refusing nothing"):
            expect(self.refused).to(equal(""))

        with it("should leave no failure waiting in the change log for the card or the code"):
            expect(self.told).to(equal(["", ""]))

        with it("should hold what the person wrote in the other class's code and the description written"):
            texts = [(self.project.root / file).read_text(encoding="utf-8") for file in (_STACK, DESK)]
            expect([texts[0] == self.stack, "Empty the tray at the end of the day." in texts[1]]).to(equal([True, True]))

    with context("of a story test, given a step of its scenario"):
        with before.all:
            self.project = BoardsProject({MAP_FILE: BOARD_FILES[MAP_FILE], SCENARIOS_FILE: BOARD_FILES[SCENARIOS_FILE], _OWN_TEST: _OWN_TEST_TEXT})
            _saved_a_minute_ago(self.project.root / _OWN_TEST, _OWN_TEST_TEXT.replace('presses the board"):\n            pass\n', 'presses the board"):\n            self.pressed = True\n'))
            try:
                self.project.call_from_chat("scenario.new_step", file=SCENARIOS_FILE, read_path="show-boards/open-boards/open-any-board/open-a-board", step_type="Then", text="the board shows its tickets")
                self.refused = ""
            except Exception as refusal:  # noqa: BLE001 - the spec asks that nothing was refused
                self.refused = f"{type(refusal).__name__}: {refusal}"
            self.test = (self.project.root / _OWN_TEST).read_text(encoding="utf-8")

        with it("should answer the edit, refusing nothing"):
            expect(self.refused).to(equal(""))

        with it("should hold what the person wrote and the step added"):
            expect(["self.pressed = True" in self.test, "the board shows its tickets" in self.test]).to(equal([True, True]))
