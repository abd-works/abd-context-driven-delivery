"""A change of the Change Log on a class a format holds no place for, which leaves nothing waiting, and one on a class
whose card a person renamed by hand, which is written beside that hand edit (card 5ae6eb761302: a member added to
ListedChoices, a class no model markdown has a card of, kept every later card edit of the repository waiting)."""

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.two_module_shop_spec_support import CART, CART_CARD, CART_CODE, CODE, FILES, TILL, TILL_CARD, TILL_CODE, ShopOfTwoModules

GIFT = "cart/gift"
# No card of the model markdown declares Gift.
_WITH_GIFT = {CART_CODE: CODE.format(name="Cart") + "\n\n" + CODE.format(name="Gift")}
EDITS_OF_GIFT = (
    ("new_class_after", {"name": "Wrapping", "description": "A wrapping."}),
    ("new_member", {"declaration": "wrapped(): bool"}),
    ("edit_member", {"member": f"{GIFT}/show", "declaration": "show(): bool"}),
    ("rename_member", {"member": f"{GIFT}/show", "name": "shown"}),
    ("remove_member", {"member": f"{GIFT}/shown"}),
    ("set_bases", {"bases": ["Cart"]}),
    ("edit_description", {"description": "A gift."}),
    ("rename", {"name": "Present"}),
)


with description("a class its code declares and no card of the model markdown"):
    with before.all:
        self.shop = ShopOfTwoModules(_WITH_GIFT)

    with after.all:
        self.shop.removed()

    with context("given each edit of a class in turn"):
        with before.all:
            self.told = {}
            for edit, arguments in EDITS_OF_GIFT:
                self.shop.call(f"ooad-class.{edit}", file=CART_CODE, read_path=GIFT, **arguments)
                if self.shop.waiting("markdown") or self.shop.failure_told("markdown"):
                    self.told[edit] = self.shop.failure_told("markdown")

        with it("should leave no edit waiting for the markdown, and tell no failure"):
            expect(self.told).to(equal({}))

        with it("should leave the markdown as it was"):
            expect(self.shop.text(CART_CARD)).to(equal(FILES[CART_CARD]))

        with context("then a class of the same code given a member, which its card takes"):
            with before.all:
                self.shop.new_member(CART_CODE, CART, "total(): int")

            with it("should write it on the card and in the code, once each"):
                expect([self.shop.text(file).count("total(") for file in (CART_CARD, CART_CODE)]).to(equal([1, 1]))


with description("a class given a member in its code once a person renamed its card by hand"):
    with before.all:
        self.shop = ShopOfTwoModules(_WITH_GIFT)
        self.shop.new_member(CART_CODE, CART, "open(): bool")
        self.shop.by_hand(CART_CARD, "## Cart", "## Basket")
        self.shop.new_member(CART_CODE, CART, "total(): int")
        self.told, self.waiting = self.shop.failure_told("markdown"), self.shop.waiting("markdown")

    with after.all:
        self.shop.removed()

    with it("should hold the member on the card the person renamed, with nothing told or waiting"):
        expect([self.shop.text(CART_CARD).count(words) for words in ("## Basket", "## Cart", "total(")]).to(equal([1, 0, 1]))
        expect((self.told, self.waiting)).to(equal(("", [])))

    with context("the cdd server having started again"):
        with before.all:
            self.shop.server_started_again()
            self.told, self.waiting = self.shop.failure_told("markdown"), self.shop.waiting("markdown")

        with it("should have nothing told or waiting still"):
            expect((self.told, self.waiting)).to(equal(("", [])))

    with context("the person having put the card back, and graph.synch called"):
        with before.all:
            self.shop.by_hand(CART_CARD, "## Basket", "## Cart")
            self.shop.call("graph.synch")

        with it("should write the member on the card once, with nothing left waiting"):
            expect((self.shop.text(CART_CARD).count("total("), self.shop.waiting("markdown"))).to(equal((1, [])))
