"""A step added to a scenario with any keyword a page offers, Given, When, Then, And or But: the scenario decides where an
And or But line goes, chained onto its last step, or a Given while it has none, so no page decides it (card 1fdf43015170,
F8: the Story UI's newStep)."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, ONE_BOOK, SCENARIOS, STORY, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

with description("a step added to a scenario") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop(FILES)
        self.shop.call("scenario.new_step", file=SCENARIOS, read_path=ONE_BOOK, step_type="and", text="the Cart holds Tiny Tales")
        self.shop.call("scenario.new_step", file=SCENARIOS, read_path=ONE_BOOK, step_type="But", text="the Cart holds no gift")
        self.shop.call("story.new_scenario", file=SCENARIOS, read_path=STORY, name="Add nothing")
        self.shop.call("scenario.new_step", file=SCENARIOS, read_path=f"{STORY}/add-nothing", step_type="and", text="the Customer has an empty Cart")
        self.text = self.shop.text(SCENARIOS)

    with after.all:
        self.made.remove()

    with context("that is an And line"):
        with it("should be chained onto the scenario's last step"):
            expect(self.text).to(contain("*Then* the Cart total is 5  \n  *And* the Cart holds Tiny Tales"))

    with context("that is a But line"):
        with it("should be chained onto the scenario's last step, after the lines chained onto it already"):
            expect(self.text).to(contain("*And* the Cart holds Tiny Tales  \n  *But* the Cart holds no gift"))

    with context("that is an And line of a scenario with no steps"):
        with it("should be the scenario's first step, a Given"):
            expect(self.text).to(contain("#### Scenario: Add nothing\n\n*Given* the Customer has an empty Cart"))

    with context("of a word no step opens with"):
        with it("should be refused, naming the keywords a step takes"):
            refused = None
            try:
                self.shop.call("scenario.new_step", file=SCENARIOS, read_path=ONE_BOOK, step_type="maybe", text="the Cart is full")
            except Exception as error:
                refused = str(error)
            expect(refused).to(contain("a step is a Given, When, Then, And or But, not maybe"))

        with it("should leave the scenario's steps as they were"):
            expect(self.shop.text(SCENARIOS)).to(equal(self.text))
