"""Whether a file's text, written by somebody else, holds what an edit changed in it (*EditHeld*): the one check that ends a
file's wait without anybody being told, so it says held only for a text that really has the edit (card 48021480a0cb, from
the review of 7f62f1f11f3e)."""

from expects import be_false, be_true, expect
from mamba import context, description, it

from harness.graph.edit_held import EditHeld

_CLASS = "class Till:\n    def show(self) -> str:\n        return ''\n"
_MEMBER_ADDED = _CLASS + "\n    def total(self) -> int:\n        raise NotImplementedError\n"


with description("an edit held against a text somebody else wrote"):
    with context("that added a member, its stub body aside"):
        with it("should be held by the member written by hand with a body of its own"):
            expect(EditHeld(_CLASS, _MEMBER_ADDED, "till.py").is_in(_CLASS + "\n    def total(self) -> int:\n        return 3 + 4\n")).to(be_true)

        with it("should be held by its line written with words of the hand's own after it"):
            expect(EditHeld(_CLASS, _MEMBER_ADDED, "till.py").is_in(_CLASS + "\n    def total(self) -> int:  # by hand\n        return 7\n")).to(be_true)

        with it("should not be held by its words scattered over other lines"):
            expect(EditHeld(_CLASS, _MEMBER_ADDED, "till.py").is_in(_CLASS + "    # total, self\n    # def int\n")).to(be_false)

        with it("should not be held by its words on one line with others between them"):
            expect(EditHeld("timeout = 10\n", "timeout = 30\n", "till.py").is_in("timeout = 20  # was 30\n")).to(be_false)

    with context("that put in only a line with no words"):
        with it("should not be held by a file holding that line no more times than before"):
            expect(EditHeld("a\n", "a\n}\n", "till.py").is_in("a\n")).to(be_false)

        with it("should be held by a file holding that line as many times as the edit left it"):
            expect(EditHeld("a\n", "a\n}\n", "till.py").is_in("a\n}\n")).to(be_true)

    with context("that put in a line the file held before"):
        with it("should not be held by a file holding it only as many times as before"):
            expect(EditHeld("def f(self):\n    return self\n", "def f(self):\n    return self\n    return self\n", "till.py").is_in("def f(self):\n    return self\n")).to(be_false)

    with context("that put in only a stub body"):
        with it("should not be held, having nothing to prove"):
            expect(EditHeld("a\n", "a\npass\n", "till.py").is_in("totally different\n")).to(be_false)

    with context("that only took lines out"):
        with it("should be held by the file with those lines gone and the lines beside them kept"):
            expect(EditHeld("a\nb\nc\n", "a\nc\n", "till.py").is_in("a\nc\nd\n")).to(be_true)

        with it("should not be held by the file with the lines still there"):
            expect(EditHeld("a\nb\nc\n", "a\nc\n", "till.py").is_in("a\nb\nc\n")).to(be_false)

        with it("should not be held by a file that has nothing of it"):
            expect(EditHeld("a\nb\nc\n", "a\nc\n", "till.py").is_in("zzz\n")).to(be_false)

    with context("that changed a line"):
        with it("should not be held by a file with the old line back beside a line of the new one's words"):
            expect(EditHeld("timeout = 10\n", "timeout = 30\n", "till.py").is_in("timeout = 10\nretries = 30\n")).to(be_false)

        with it("should not be held by a file put back nearly as it was"):
            expect(EditHeld("def old(self):\n", "def new(self):\n", "till.py").is_in("def old(self, x):\n# new\n")).to(be_false)

    with context("that made a file"):
        with it("should not be held by a file holding its words anywhere"):
            expect(EditHeld(None, "x = 1\n", "till.py").is_in("x = 2\nvalue 1\n")).to(be_false)

        with it("should be held by a file holding its lines"):
            expect(EditHeld(None, "x = 1\n", "till.py").is_in("# made by hand\nx = 1\n")).to(be_true)

    with context("that put in a line between two it kept"):
        with it("should be held by the file with the line between them and the hand's own lines after"):
            expect(EditHeld("a = 1\nc = 3\n", "a = 1\nb = 2\nc = 3\n", "till.py").is_in("a = 1\nb = 2\nc = 3\nd = 4\n")).to(be_true)

        with it("should not be held by a file whose hand changed a line beside it, reusing the edit's words"):
            expect(EditHeld("a = 1\nc = 3\n", "a = 1\nb = 2\nc = 3\n", "till.py").is_in("a = 1\nb = 2\nc = 4\n")).to(be_false)

    with context("that put in a line of code"):
        with it("should not be held by the line left only in a comment"):
            expect(EditHeld("a\n", "a\nx = compute(1)\n", "till.py").is_in("a\n# x = compute(1)\n")).to(be_false)

        with it("should not be held by the line left only in a comment of another language"):
            expect(EditHeld("a\n", "a\nx = compute(1);\n", "till.py").is_in("a\n// x = compute(1);\n")).to(be_false)

        with it("should not be held by the line with a sign of it changed"):
            expect(EditHeld("a\n", "a\nx = -1\n", "till.py").is_in("a\nx = 1\n")).to(be_false)

        with it("should not be held by the line with its brackets taken off"):
            expect(EditHeld("a\n", "a\nrun(x)\n", "till.py").is_in("a\nrun x\n")).to(be_false)

        with it("should be held by the line written with spaces of the hand's own"):
            expect(EditHeld("a\n", "a\nx = -1\n", "till.py").is_in("a\nx  =  -1\n")).to(be_true)

        with it("should not be held by the line left only in a comment after a call"):
            expect(EditHeld("a\n", "a\nx = 1\n", "till.py").is_in("a\nfoo()  # x = 1\n")).to(be_false)

        with it("should not be held by the line left only in a comment of another language after a call"):
            expect(EditHeld("a\n", "a\nx = 1;\n", "till.ts").is_in("a\nfoo();  // x = 1;\n")).to(be_false)

        with it("should not be held by a longer line holding its words"):
            expect(EditHeld("a\n", "a\nreturn x\n", "till.py").is_in("a\nreturn x + 1\n")).to(be_false)

        with it("should not be held by the line with its multiplication signs taken off"):
            expect(EditHeld("a\n", "a\ny = a*b*c\n", "till.py").is_in("a\ny = abc\n")).to(be_false)

        with it("should not be held by the line with the stars of its arguments taken off"):
            expect(EditHeld("a\n", "a\nf(*args, **kwargs)\n", "till.py").is_in("a\nf(args, *kwargs)\n")).to(be_false)

    with context("that put in a comment"):
        with it("should be held by the file holding that comment"):
            expect(EditHeld("a\n", "a\n# keep the till open\n", "till.py").is_in("a\n# keep the till open\n")).to(be_true)

    with context("that only moved lines"):
        with it("should be held by the file with them in the new order"):
            expect(EditHeld("a\nb\nc\n", "b\nc\na\n", "till.py").is_in("b\nc\na\n")).to(be_true)

        with it("should not be held by the file with them in the old order"):
            expect(EditHeld("a\nb\nc\n", "b\nc\na\n", "till.py").is_in("a\nb\nc\n")).to(be_false)

    with context("that only put in a blank line"):
        with it("should be held by the file with the lines beside it in their order"):
            expect(EditHeld("a\nb\n", "a\n\nb\n", "till.py").is_in("a\nb\n")).to(be_true)

        with it("should not be held by a file without the lines beside it"):
            expect(EditHeld("a\nb\n", "a\n\nb\n", "till.py").is_in("zzz\n")).to(be_false)

    with context("that put in a step whose words carry markdown marks"):
        with it("should be held by the step written in code without the marks"):
            expect(EditHeld("a\n", 'a\nwith then("`f.py` holds *Ledger*, **Agent** said"):\n', "till.py").is_in('a\nwith then("f.py holds Ledger, Agent said"):\n')).to(be_true)

        with it("should be held by the step written in a scenarios file without the marks"):
            expect(EditHeld("a\n", "a\n*Given* `f.py` holds *Ledger*\n", "steps.md").is_in("a\n*Given* f.py holds Ledger\n")).to(be_true)

        with it("should not be held by a line that lost a multiplication sign"):
            expect(EditHeld("a\n", "a\nx = a * b\n", "till.py").is_in("a\nx = a b\n")).to(be_false)

    with context("that wrote steps in place of a stub body"):
        with it("should be held by a file with the steps and a stub of another scenario since"):
            expect(EditHeld('with scenario("A"):\n    pass\nwith scenario("B"):\n    pass\n', 'with scenario("A"):\n    with given("a till"):\n        till.open()\nwith scenario("B"):\n    pass\n', "till.py").is_in('with scenario("A"):\n    with given("a till"):\n        till.open()\nwith scenario("B"):\n    pass\nwith scenario("C"):\n    pass\n')).to(be_true)
