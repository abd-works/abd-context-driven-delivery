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
