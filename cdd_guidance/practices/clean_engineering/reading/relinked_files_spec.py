"""Whether a file's code uses a name a refresh changed, which decides the files a refresh links again: asked of every
code file the graph holds on each refresh, so a file that holds none of the names is answered without reading its words
(card 9a4a99728aad)."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.reading import relinked_files
from cdd_guidance.practices.clean_engineering.reading.relinked_files import names_any

# Code that writes many words, none of them the changed name.
_LONG_CODE = "def keep(self, entry):\n    self.entries.append(entry)\n" * 1_000


def _words_read(ask) -> list[str]:
    """The texts whose words ask reads, counted by a fake of the pattern a name is matched by."""
    read: list[str] = []
    kept = relinked_files._WORD

    class _Counted:
        def findall(self, text: str) -> list[str]:
            read.append(text)
            return kept.findall(text)

    relinked_files._WORD = _Counted()
    try:
        ask()
    finally:
        relinked_files._WORD = kept
    return read


with description("code text asked whether it uses a name a refresh changed"):
    with context("with the name written as a word"):
        with it("should use it"):
            expect(names_any("total = cart.total()\n", {"total"})).to(equal(True))

    with context("with the name written only inside a longer word"):
        with it("should not use it"):
            expect(names_any("subtotal = cart.subtotals()\n", {"total"})).to(equal(False))

    with context("with no changed name"):
        with it("should not use one"):
            expect(names_any("total = cart.total()\n", set())).to(equal(False))

    # Card 055a899e26f5: whether the words were read is counted, not timed, so a slow machine cannot fail it.
    with context("with a file that holds none of the names, its words counted as they are read"):
        with before.all:
            self.read = _words_read(lambda: names_any(_LONG_CODE, {"JsonParts"}))

        with it("should not read its words"):
            expect(self.read).to(equal([]))

    with context("with a file that holds a name only inside a longer word, its words counted as they are read"):
        with before.all:
            self.read = _words_read(lambda: names_any("subtotal = cart.subtotals()\n", {"total"}))

        with it("should read its words to tell"):
            expect(self.read).to(equal(["subtotal = cart.subtotals()\n"]))


def _refreshed(times: int):
    """The files read whole, then the cart refreshed times times with a line added each time: the reads, the first
    first."""
    from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files

    fixture = practice_from_files({"shop/cart.py": "class Cart:\n    def total(self) -> int:\n        return 1\n"})
    reading = fixture.practice.reading
    reads = [reading.relinked_files]
    cart = fixture.root / "shop/cart.py"
    for time in range(times):
        cart.write_text(cart.read_text(encoding="utf-8") + f"\n# refreshed {time}\n", encoding="utf-8")
        reading.graph.reads.refresh([str(cart)], apart=False, checks=False)
        reads.append(reading.relinked_files)
    return reads


# Card 2f5349326f11: the TDD overlay walks test files beside the rules only, so it weighs every read of Clean Engineering
# since it last walked, not only the last, which a refresh with no rules before it would hide.
with description("the reads of a graph's code since a reader last weighed one (RelinkedFiles.since)"):
    with before.all:
        self.reads = _refreshed(3)

    with it("should answer every refresh after the read weighed, the first first"):
        expect(self.reads[-1].since(self.reads[1])).to(equal(self.reads[2:]))

    with it("should answer none after the read weighed when it is the last"):
        expect(self.reads[-1].since(self.reads[-1])).to(equal([]))

    with it("should answer that every file is weighed again since a whole read"):
        expect(self.reads[-1].since(None)).to(equal(None))

    with context("past the reads a read keeps"):
        with before.all:
            self.reads = _refreshed(relinked_files.READS_KEPT + 1)

        with it("should answer that every file is weighed again since a read it let go of"):
            expect(self.reads[-1].since(self.reads[1])).to(equal(None))

        with it("should still answer the refreshes since a read it keeps"):
            expect(self.reads[-1].since(self.reads[-3])).to(equal(self.reads[-2:]))
