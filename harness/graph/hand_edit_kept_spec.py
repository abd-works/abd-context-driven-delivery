"""What a person wrote in a file before a tool's edit that read the file and wrote nothing in it, such as one refused: the
next edit of the file took the text the graph had read for the file's own and wrote it over the person's, with nobody told
(card 8821c7a75dd6)."""

import os
import time
from pathlib import Path

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject
from harness.graph.two_module_shop_spec_support import CART, CART_CARD, ShopOfTwoModules
from harness.graph.waiting_shop_spec_support import CALLER, CARD, FILES, TASK, Shop
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from space.session.spec_support.throwaway_project import OPEN_PROJECTS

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
