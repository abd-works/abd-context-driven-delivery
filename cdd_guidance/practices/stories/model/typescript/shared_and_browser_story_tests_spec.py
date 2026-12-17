"""A step said anew, and a story's missing scenarios written, where an epic's TypeScript story tests run its stories as
pml-web lays them out: one shared story test (``*.story.shared.ts``) and one browser story test (``*.story.ui.spec.ts``)
in the epic's folder, each story's scenarios file in the story's own folder. Where the session has chosen TypeScript for
its story tests, the edit writes both; where it has not, the edit writes neither, as the person decided on 2026-12-16,
and its answer says so instead of saying nothing (card e51be83fe8df)."""

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import Shop
from cdd_guidance.practices.stories.model.opened_story_map import StoryMapEditRefused
from space.session.spec_support.spec_folders import SPEC_FOLDERS

MAP = ".context/story-map.md"
FOLDER = "story_tests/choose-lines"
DISPLAY = f"{FOLDER}/display-plans/display_plans_story.test.md"
VOUCHER = f"{FOLDER}/apply-voucher/apply_voucher_story.test.md"
SHARED = f"{FOLDER}/choose_lines.story.shared.ts"
BROWSER = f"{FOLDER}/choose_lines.story.ui.spec.ts"
PYTHON = f"{FOLDER}/display-plans/display_plans_story.test.py"
CATALOG = "choose-lines/display-plans/see-the-plan-catalog"
FIRST_STEP = "choose-lines/display-plans/see-the-plan-catalog/step-1"
APPLY_VOUCHER = "choose-lines/apply-voucher"

FILES = {
    MAP: "# Story Map\n\n# (E) Choose Lines\n## (S) Customer --> Display Plans\n## (S) Customer --> Apply Voucher\n",
    DISPLAY: (
        "# Story: Display Plans\n\n#### Scenario: See the plan catalog\n\n"
        "*Given* the **User** has no account  \n*When* the **User** opens My Paradise  \n*Then* the system displays the plans\n"
    ),
    VOUCHER: (
        "# Story: Apply Voucher\n\n#### Scenario: Apply a voucher\n\n"
        "*Given* the **User** has a cart  \n*When* the **User** applies a voucher  \n*Then* the cart shows the discount\n\n"
        "#### Scenario: Apply a voucher twice\n\n"
        "*Given* the **User** has applied a voucher  \n*When* the **User** applies it again  \n*Then* the system says it is applied already\n"
    ),
    SHARED: """import { scenario, shareStory } from 'test-utils/story-test/story-test';

shareStory('Display Plans', () => {
  scenario('See the plan catalog', ({ given, when, then }) => {
    given('the User has no account', () => {
      cart = new Cart();
    });
    when('the User opens My Paradise', () => {
      plans = Plan.all();
    });
    then('the system displays the plans', () => {
      expect(plans).toHaveLength(4);
    });
  });
});

shareStory('Apply Voucher', () => {
  scenario('Apply a voucher', ({ given, when, then }) => {
    given('the User has a cart', () => {
      cart = new Cart();
    });
    when('the User applies a voucher', () => {
      cart.apply(voucher);
    });
    then('the cart shows the discount', () => {
      expect(cart.discount).toBe(5);
    });
  });
});
""",
    BROWSER: """import { expect, test } from '@playwright/test';
import { step } from '../../test-utils/story-test/step-capture';

test.describe('Display Plans', () => {
  test('See the plan catalog', async ({ page }) => {
    await step(page, 'Given the User has no account', () => undefined);
    await step(page, 'When the User opens My Paradise', async () => {
      await page.goto('/');
    });
    await step(page, 'Then the system displays the plans', async () => {
      await expect(page.getByRole('list')).toBeVisible();
    });
  });
});

test.describe('Apply Voucher', () => {
  test('Apply a voucher', async ({ page }) => {
    await step(page, 'Given the User has a cart', () => undefined);
    await step(page, 'When the User applies a voucher', async () => {
      await page.getByRole('button', { name: 'Apply' }).click();
    });
    await step(page, 'Then the cart shows the discount', async () => {
      await expect(page.getByText('-$5')).toBeVisible();
    });
  });
});
""",
}
FILES[PYTHON] = '''from story_test import given, scenario, story, then, when

with story("Display Plans"):
    with scenario("See the plan catalog"):
        with given("the User has no account"):
            cart = Cart()
        with when("the User opens My Paradise"):
            plans = Plan.all()
        with then("the system displays the plans"):
            assert len(plans) == 4
'''
TYPESCRIPT_CHOSEN = (("acceptance_tests", "typescript"),)
# A step said with every mark a scenarios file gives it: its actor in bold, a term underlined, and a link to the model.
MARKED = "the **User** has ++no account++ with [My Paradise](../../../.context/domain-model.md#my-paradise) yet"
PLAIN = "the User has no account with My Paradise yet"


def _refusal(call) -> str:
    try:
        call()
    except StoryMapEditRefused as refused:
        return str(refused)
    return ""


with description("an epic's shared and browser story tests in TypeScript") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("with TypeScript chosen for the session's story tests"):
        with context("that a step their stories run is said anew"):
            with before.all:
                self.shop = Shop(FILES, chosen=TYPESCRIPT_CHOSEN)
                self.answer = self.shop.call("step.rename", file=DISPLAY, read_path=FIRST_STEP, name="the **User** has no account yet")

            with it("should say the step's new words in the shared story test"):
                expect(self.shop.text(SHARED)).to(equal(FILES[SHARED].replace("given('the User has no account'", "given('the User has no account yet'", 1)))

            with it("should say the step's new words in the browser story test, after its keyword"):
                expect(self.shop.text(BROWSER)).to(equal(FILES[BROWSER].replace("'Given the User has no account'", "'Given the User has no account yet'", 1)))

        with context("that a story's missing scenarios are written"):
            with before.all:
                self.shop = Shop(FILES, chosen=TYPESCRIPT_CHOSEN)
                self.answer = self.shop.call("story.write_missing_scenarios", file=VOUCHER, read_path=APPLY_VOUCHER)

            with it("should write the scenario the shared story test lacks there"):
                expect(self.shop.text(SHARED)).to(contain("  scenario('Apply a voucher twice', ({ given, when, then }) => {\n"))

            with it("should name the scenario the browser story test lacks, for the person to write there"):
                expect(self.answer["code_left"]).to(contain(f"{BROWSER}\nholds no test of Apply a voucher twice"))

    # Card 1f24ac5d779b, the person through pml-web: a story test in code says a step's plain words, as pml-web's and
    # this repository's story tests do, never the bold, underline or links its scenarios file marks it with.
    with context("with TypeScript and Python chosen, and a step said anew with the marks of a scenarios file"):
        with before.all:
            self.shop = Shop(FILES, chosen=TYPESCRIPT_CHOSEN)
            self.shop.call("step.rename", file=DISPLAY, read_path=FIRST_STEP, name=MARKED)

        with it("should say the step's plain words in the shared story test"):
            expect(self.shop.text(SHARED)).to(contain(f"given('{PLAIN}', () => {{"))

        with it("should say the step's plain words in the browser story test, after its keyword"):
            expect(self.shop.text(BROWSER)).to(contain(f"await step(page, 'Given {PLAIN}', () => undefined);"))

        with it("should say the step's plain words in the Python story test"):
            expect(self.shop.text(PYTHON)).to(contain(f'with given("{PLAIN}"):'))

        with it("should keep the marks in the scenarios file"):
            expect(self.shop.text(DISPLAY)).to(contain(f"*Given* {MARKED}"))

    with context("with TypeScript and Python chosen, and steps added with the marks of a scenarios file"):
        with before.all:
            self.shop = Shop(FILES, chosen=TYPESCRIPT_CHOSEN)
            self.shop.call("scenario.new_step", file=DISPLAY, read_path=CATALOG, step_type="then", text="the **User** sees the ++[plan catalog](../../../.context/domain-model.md#plan-catalog)++")
            self.shop.call("step.new_continuation", file=DISPLAY, read_path=f"{CATALOG}/step-1", keyword="And", text="the **User** has an ++empty cart++")

        with it("should say a new step's plain words in the shared story test"):
            # A Then added after the scenario's Then is chained onto it as an And (card 27a56b0a00bc).
            expect(self.shop.text(SHARED)).to(contain(".and('the User sees the plan catalog'"))

        with it("should say a new step's plain words in the Python story test"):
            expect(self.shop.text(PYTHON)).to(contain('with and_("the User sees the plan catalog"):'))

        with it("should say a chained step's plain words in the shared story test"):
            expect(self.shop.text(SHARED)).to(contain("'the User has an empty cart'"))

        with it("should say a chained step's plain words in the Python story test"):
            expect(self.shop.text(PYTHON)).to(contain('"the User has an empty cart"'))

    with context("with TypeScript chosen, and a scenario written with the marks of a scenarios file"):
        with before.all:
            self.shop = Shop(FILES, chosen=TYPESCRIPT_CHOSEN)
            self.shop.call("story.write_missing_scenarios", file=VOUCHER, read_path=APPLY_VOUCHER)

        with it("should say its steps' plain words in the shared story test"):
            expect(self.shop.text(SHARED)).to(contain("given('the User has applied a voucher'"))

    # pml-web's session chose Python for its story tests, which are all TypeScript: step.rename and
    # story.write_missing_scenarios wrote nothing and said nothing, so a robot edited the .ts files by hand.
    with context("with TypeScript not chosen for the session's story tests"):
        with context("that a step their stories run is said anew"):
            with before.all:
                self.shop = Shop(FILES, chosen=())
                self.answer = self.shop.call("step.rename", file=DISPLAY, read_path=FIRST_STEP, name="the **User** has no account yet")

            with it("should leave the shared story test as it is"):
                expect(self.shop.text(SHARED)).to(equal(FILES[SHARED]))

            with it("should name the shared story test it left, and the language to choose to bring it in line"):
                expect(self.answer["code_left"]).to(contain(f"{SHARED} still holds the step under its old name: typescript is not chosen"))

            with it("should name the browser story test it left too"):
                expect(self.answer["code_left"]).to(contain(f"{BROWSER} still holds the step under its old name"))

        with context("that a story's missing scenarios are asked for"):
            with before.all:
                self.shop = Shop(FILES, chosen=())
                self.refused = _refusal(lambda: self.shop.call("story.write_missing_scenarios", file=VOUCHER, read_path=APPLY_VOUCHER))

            with it("should refuse, naming the story test and the language to choose"):
                expect(self.refused).to(contain(f"{SHARED} writes Apply Voucher in typescript, which this session has not chosen for its story tests"))

            with it("should leave the shared story test as it is"):
                expect(self.shop.text(SHARED)).to(equal(FILES[SHARED]))
