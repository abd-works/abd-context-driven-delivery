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
from harness.graph.waiting_shop_spec_support import CARD, FILES, TASK, Shop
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


def _saved_a_minute_ago(file: Path, text: str) -> None:
    """Write text in file as a person did a while before the edit: a save of this very moment is compared by its text."""
    file.write_text(text, encoding="utf-8", newline="\n")
    os.utime(file, (time.time() - 60,) * 2)


def _renamed_after_refusal(file: str, text: str, source: str) -> Shop:
    """The shop whose person wrote text in file, then asked for a member the class holds, which is refused, and for its
    rename, each naming the class by source."""
    shop = Shop()
    shop.callers
    _saved_a_minute_ago(shop.project.root / file, text)
    try:
        shop.called("ooad-class.new_member", file=source, read_path="work/job", declaration="run(): None")
    except Exception as refused:  # noqa: BLE001 - the spec asks that it was refused
        shop.refused = str(refused)
    shop.renamed(file=source)
    shop.called("graph.synch")
    return shop


def _member_drawn(shop: ShopOfTwoModules, declaration: str) -> None:
    """Add a member to the class on its card, and have its drawing drawn."""
    shop.new_member(CART_CARD, CART, declaration)
    WRITES_AFTER_ANSWER.of(shop.graph.changes).write_waiting()


with description("a file a person wrote in before an edit that read it and wrote nothing"):
    with context("of Python code"):
        with before.all:
            shop = _renamed_after_refusal(_JOB, FILES[_JOB] + "\n\nMINE = 1\n", _JOB)
            self.refused, self.text = shop.refused, shop.project.texts[_JOB]

        with it("should hold what the person wrote and the next edit"):
            expect(self.refused).to(contain("already holds run"))
            expect(self.text).to(equal(TASK[_JOB] + "\n\nMINE = 1\n"))

    with context("of markdown"):
        with before.all:
            shop = _renamed_after_refusal(CARD, FILES[CARD] + "\nMy words.\n", CARD)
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

    with after.all:
        projects_closed()
        OPEN_PROJECTS.close_all()
