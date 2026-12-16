"""A step's link to a heading of the model document that writes no class any more, as once the class was removed: no node
is there to name it by, so it is named as the step writes it, and can be led to another class or taken out."""

from expects import contain, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, SCENARIOS, Shop

_STEP = "sell-books/fill-cart/add-book-to-cart/add-one-book/step-1"
_GONE = "../../../.context/domain-model.md#basket-entity"
_CART = "../../../.context/domain-model.md#cart-aggregate-root-entity"
_PLAIN = "the **Customer** has an empty Cart"
_LINKED = FILES[SCENARIOS].replace(_PLAIN, f"the **Customer** has an empty ++[Cart]({_GONE})++", 1)


def _edited(tool: str, **arguments: str) -> str:
    """The scenarios file once tool edited the step's link."""
    shop = Shop({**FILES, SCENARIOS: _LINKED})
    shop.call(tool, file=SCENARIOS, read_path=_STEP, relation="names", **arguments)
    return shop.text(SCENARIOS)


def _refused(tool: str, **arguments: str) -> str:
    try:
        return _edited(tool, **arguments) and ""
    except Exception as refused:  # noqa: BLE001 - whatever the tool is refused with is what the example reads
        return str(refused)


with description("a step that links a heading no class is written at"):
    with before.all:
        self.led = _edited("step.relink", old=_GONE, new="ordering/cart/cart")
        self.taken_out = _edited("step.unlink", target=_GONE)
        self.refused = _refused("step.unlink", target="ordering/cart/cart")

    with it("should have the link led to another class"):
        expect(self.led).to(equal(_LINKED.replace(_GONE, _CART)))

    with it("should have the link taken out"):
        expect(self.taken_out).to(contain("the **Customer** has an empty Cart  \n"))

    with it("should name the link as it is written where another is asked for"):
        expect(self.refused).to(contain(f"its names links are {_GONE}"))
