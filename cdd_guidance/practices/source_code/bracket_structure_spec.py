"""The bracket that closes another in a span of brace-language source (``BracketStructure.closing_bracket``), which
every reader of brace-language code asks."""

from expects import be_none, equal, expect
from mamba import context, description, it

from cdd_guidance.practices.source_code.bracket_structure import BracketStructure

_CODE = "const totals = { cart: { lines: [1, 2] }, till: {} };"

with description("the bracket that closes another"):
    with context("with brackets of the same kind nested inside it"):
        with it("should answer the one that closes it, past the nested pairs"):
            expect(BracketStructure(_CODE).closing_bracket(_CODE.index("{"))).to(equal(len(_CODE) - 2))

    with context("with brackets of another kind inside it"):
        with it("should answer the one of its own kind"):
            expect(BracketStructure(_CODE).closing_bracket(_CODE.index("["), "[", "]")).to(equal(_CODE.index("]")))

    with context("for a bracket nested inside another"):
        with it("should answer the one that closes the nested bracket"):
            nested = _CODE.index("{", 1 + _CODE.index("{"))
            expect(BracketStructure(_CODE).closing_bracket(nested)).to(equal(_CODE.index("}")))

    with context("read in a script, with one in a text, a comment, a pattern and a page between backticks"):
        with it("should answer the one its code closes it with"):
            code = 'run(() => { say("})"); /* }) */ find(/[})]/); // })\n  show(`})`); });'
            expect(BracketStructure.of_script(code).closing_bracket(code.index("{"))).to(equal(len(code) - 3))

    with context("that the text never closes"):
        with it("should answer none"):
            expect(BracketStructure("run({ a: (1, 2)").closing_bracket(0 + "run(".index("("), "(", ")")).to(be_none)
