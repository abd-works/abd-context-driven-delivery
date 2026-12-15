"""The stand-ins a test file puts at a boundary, each with the line it is on (``stubs_in``), which the TDD overlay reads
from every test file on the first refresh after a start."""

from expects import equal, expect
from mamba import context, description, it

from cdd_guidance.practices.tdd.tiers import stubs_in

_SPEC = (
    "from unittest.mock import patch\n"
    "\n"
    "def check():\n"
    "    with patch('shop.till.Till'):\n"
    "        cart = FakeCart()\n"
    "    git = MockGit()\n"
    "    jest.spyOn(cart, 'total')\n"
)

with description("the stand-ins a test file puts at a boundary"):
    with context("with several, on lines of their own"):
        with it("should answer each with the line it is on, in order"):
            expect(stubs_in(_SPEC)).to(equal([(4, "patch"), (5, "FakeCart"), (6, "MockGit"), (7, "jest.spyOn")]))

    with context("with two on one line"):
        with it("should answer both on that line"):
            expect(stubs_in("a = 1\nb = MockGit(FakeCart())\n")).to(equal([(2, "MockGit"), (2, "FakeCart")]))

    with context("with none, though it declares a class named as a fake"):
        with it("should answer none"):
            expect(stubs_in("class FakeCart():\n    pass\n\ndef check():\n    return Cart()\n")).to(equal([]))

    with context("writing none of the words a stand-in's call holds"):
        with it("should answer none"):
            expect(stubs_in("def check():\n    return Cart().total()\n")).to(equal([]))
