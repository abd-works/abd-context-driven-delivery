"""A story removed from its story map is taken out of every format the session keeps it in: the map, its scenarios file
and its story tests in each language, so nothing of it is drawn again from a file it left (the person, 2026-12-18:
"deleteing a stroy in mardown or in code or what not a auto delete in oter format")."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, PAYING, PYTHON, SCENARIOS, STORY, TYPESCRIPT, JAVASCRIPT, Shop
from cdd_guidance.practices.stories.model.story_map import StoryMapEditRefused
from space.session.spec_support.spec_folders import SPEC_FOLDERS

PAYING_SCENARIOS = f"story_tests/{PAYING}/pay_for_cart_story.test.md"
PAYING_PYTHON = f"story_tests/{PAYING}/pay_for_cart_story.test.py"
PAYING_TYPESCRIPT = f"story_tests/{PAYING}/pay_for_cart_story.test.ts"
# Pay For Cart with a scenarios file and story tests of its own, in its own folder.
PAYING_FILES = {
    PAYING_SCENARIOS: "## Story: Pay For Cart\n\n### Behaviors\n\n#### Scenario: Pay by card\n\n*When* the Customer pays by card  \n*Then* the order is paid\n",
    PAYING_PYTHON: 'from story_test import scenario, story, then, when\n\n# Story: Pay For Cart\n# Actor: Customer\nwith story("Pay For Cart"):\n'
    '    with scenario("Pay by card"):\n        with when("the Customer pays by card"):\n            pay()\n',
    PAYING_TYPESCRIPT: 'import { scenario, story } from "../../../story-test";\n\n/**\n * Story: Pay For Cart\n */\nstory("Pay For Cart", () => {\n'
    '  scenario("Pay by card", ({ when }) => {\n    when("the Customer pays by card", () => {\n      pay();\n    });\n  });\n});\n',
}
# A helper a person wrote beside Add Book To Cart's block, which no tool wrote.
WITH_HELPER = {PYTHON: FILES[PYTHON].replace("# Story: Add Book To Cart\n", 'def tiny_tales():\n    return Book("Tiny Tales", 5)\n\n\n# Story: Add Book To Cart\n')}


def _removed(shop: Shop, path: str, **given) -> dict:
    return shop.answer("story.remove", file=MAP, read_path=path, **given)


with description("a story removed from its story map") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("whose scenarios file and story tests are its own"):
        with before.all:
            self.shop = Shop({**FILES, **PAYING_FILES})
            _removed(self.shop, PAYING)

        with it("should leave the story map"):
            expect(self.shop.text(MAP)).not_to(contain("Pay For Cart"))

        with it("should take away its scenarios file and each of its story tests"):
            expect([file for file in PAYING_FILES if self.shop.text(file)]).to(be_empty)

        with it("should be written in every format with no failure"):
            expect([format for format in ("drawio", "python", "typescript") if self.shop.graph.changes.failure_of(format)]).to(be_empty)

    # Issue 298: the story's scenarios file held no node of its own once its only scenario moved, and the removal
    # failed with AttributeError: 'NoneType' object has no attribute 'practice'.
    with context("whose only scenario was moved under another story, its scenarios file still heading it"):
        with before.all:
            self.shop = Shop({**FILES, PAYING_SCENARIOS: PAYING_FILES[PAYING_SCENARIOS]})
            self.shop.answer("scenario.move_under", file=PAYING_SCENARIOS, read_path=f"{PAYING}/pay-by-card", parent={"file": MAP, "read_path": STORY})
            _removed(self.shop, PAYING)

        with it("should leave the story map"):
            expect(self.shop.text(MAP)).not_to(contain("Pay For Cart"))

        with it("should take away its scenarios file, which holds nothing else"):
            expect(self.shop.text(PAYING_SCENARIOS)).to(equal(""))

    with context("whose scenarios its sub-epic's scenarios file writes beside another story's"):
        with before.all:
            self.shop = Shop(FILES)
            _removed(self.shop, STORY)

        with it("should take its section out of that scenarios file, the other story's kept"):
            expect([("Add Book To Cart" in self.shop.text(SCENARIOS), "## Story: Change Quantity" in self.shop.text(SCENARIOS))]).to(equal([(False, True)]))

        with it("should take away its own story test in each language"):
            expect([file for file in (PYTHON, TYPESCRIPT, JAVASCRIPT) if "Add Book To Cart" in self.shop.text(file)]).to(be_empty)

    with context("whose story test holds a line a person wrote outside its scenarios"):
        with before.all:
            self.shop = Shop({**FILES, **WITH_HELPER})
            try:
                _removed(self.shop, STORY)
                self.refused = ""
            except StoryMapEditRefused as refused:
                self.refused = str(refused)

        with it("should be refused, naming that line"):
            expect(self.refused).to(contain(PYTHON, "def tiny_tales():", "with_code"))

        with it("should change no file"):
            expect([self.shop.text(MAP), self.shop.text(PYTHON)]).to(equal([FILES[MAP], WITH_HELPER[PYTHON]]))

        with context("asked again with with_code"):
            with before.all:
                _removed(self.shop, STORY, with_code=True)

            with it("should take away its story test, the helper with it"):
                expect(self.shop.text(PYTHON)).to(equal(""))
