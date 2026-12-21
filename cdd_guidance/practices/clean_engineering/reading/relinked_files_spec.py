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
        reading.graph.reads.refresh([str(cart)], checks=False)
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


def _forgotten_then_read():
    """A cart and a till that calls its total, read whole; then the cart changed by a comment, forgotten as a graph opened
    from its saved file forgets a changed file that holds no part of the hierarchy (``GraphBuild.forget``), and read
    again as a node of it is opened: the read and the till's calls after it."""
    from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files

    fixture = practice_from_files({
        "shop/cart.py": "class Cart:\n    def total(self) -> int:\n        return 1\n",
        "shop/till.py": "from shop.cart import Cart\n\n\nclass Till:\n    def ring(self, cart: Cart) -> int:\n        return cart.total()\n",
    })
    reading = fixture.practice.reading
    cart = fixture.root / "shop/cart.py"
    cart.write_text(cart.read_text(encoding="utf-8") + "\n# changed since saved\n", encoding="utf-8")
    reading.graph.build.forget([cart])
    reading.graph.reads.refresh([str(cart)], checks=False)
    ring = next(node for node in reading.in_graph.nodes("Operation") if node.name == "ring")
    called = [edge.child.name for edge in reading.graph.edges.from_parent("invokes", ring)]
    return reading.relinked_files, called


# Card bdf717056bba: a graph opened from its saved file forgets a changed file and reads it when a node of it is opened;
# read with no names forgotten, every class and function it declares counted as new, and each of the 63 files importing
# harness/graph/graph_manifest.py was linked again whole, 10,118 members, 11 s for a comment appended to it.
with description("a file forgotten as changed since saved, read again when a node of it is opened"):
    with before.all:
        self.relinked, self.called = _forgotten_then_read()

    with it("should count no name as declared a different number of times"):
        expect(self.relinked.changed_names).to(equal(set()))

    with it("should link again only the file it read"):
        expect(self.relinked.files).to(equal({"shop/cart.py"}))

    with it("should keep the calls into it of a file that imports it"):
        expect(self.called).to(equal(["total"]))
