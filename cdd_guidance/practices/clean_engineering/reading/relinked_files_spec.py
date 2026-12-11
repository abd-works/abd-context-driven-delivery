"""Whether a file's code uses a name a refresh changed, which decides the files a refresh links again: asked of every
code file the graph holds on each refresh, so a file that holds none of the names is answered without reading its words
(card 9a4a99728aad)."""

import time

from expects import be_below, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.reading.relinked_files import names_any

# Code that writes many words, none of them the changed name: about two megabytes, as a large file of the repository.
_LONG_CODE = "def keep(self, entry):\n    self.entries.append(entry)\n" * 40_000
# How long asking a file of that size may take when it holds none of the names: reading every word takes about 100 ms.
_UNNAMED_BUDGET_SECONDS = 0.01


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

    with context("with a long file that holds none of the names"):
        with before.all:
            started = time.perf_counter()
            self.used = names_any(_LONG_CODE, {"JsonParts"})
            self.seconds = time.perf_counter() - started

        with it("should not use one"):
            expect(self.used).to(equal(False))

        with it("should answer without reading its words"):
            expect(self.seconds).to(be_below(_UNNAMED_BUDGET_SECONDS))
