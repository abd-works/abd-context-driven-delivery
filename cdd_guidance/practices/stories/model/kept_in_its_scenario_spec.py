"""A step stays in its scenario and an example in its table. In 297 commits of this repository a person moved a step to
another scenario twice and an example never, so a move there is refused, saying what to do instead, and not written in the
story tests, which wait for it no longer."""

from expects import contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, ONE_BOOK, OPENED, SCENARIOS, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

with description("a step moved before a step of another scenario") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.shop = Shop(FILES)
        self.refused = None
        try:
            self.shop.call("step.move_before", file=SCENARIOS, read_path=f"{ONE_BOOK}/step-2", other={"file": SCENARIOS, "read_path": f"{OPENED}/step-1"})
        except Exception as refused:
            self.refused = str(refused)

    with after.all:
        self.made.remove()

    with it("should be refused, saying to take it out and add it there"):
        expect(self.refused).to(contain("take the Customer adds Tiny Tales out with step.remove, then add it there with scenario.new_step"))

    with it("should change no file"):
        expect([file for file in FILES if self.shop.text(file) != FILES[file]]).to(equal([]))
