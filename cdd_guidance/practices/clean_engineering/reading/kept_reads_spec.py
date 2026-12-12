"""What the reading reads from a text, kept by a hash of the text from one check to the next."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptByNode, KeptReads, pair_key, text_digest, text_key


def _counting_reads(size: int) -> tuple[KeptReads, list[str]]:
    """Kept reads of each text's length, with the texts the read itself was given."""
    read: list[str] = []
    return KeptReads(lambda text: (read.append(text), len(text))[1], size), read


with description("a read of texts kept from one check to the next"):
    with context("that is asked for the same text again"):
        with before.all:
            self.kept, self.read = _counting_reads(4)
            self.first = self.kept("total = 0")
            self.again = self.kept("total = 0")

        with it("should answer what the read gave"):
            expect(self.again).to(equal(self.first))

        with it("should read the text once"):
            expect(self.read).to(equal(["total = 0"]))

    with context("that is asked for a text that changed"):
        with before.all:
            self.kept, self.read = _counting_reads(4)
            self.kept("total = 0")
            self.kept("total = 1")

        with it("should read the changed text"):
            expect(self.read).to(equal(["total = 0", "total = 1"]))

    with context("that is asked for one text with a different value beside it"):
        with before.all:
            read: list[str] = []
            kept = KeptReads(lambda text, callee: (read.append(callee), text.count(callee))[1], 4)
            kept("cart.add(line)", "add")
            kept("cart.add(line)", "line")
            self.read = read

        with it("should read it again for that value"):
            expect(self.read).to(equal(["add", "line"]))

    with context("that is asked for more texts than its size"):
        with before.all:
            self.kept, self.read = _counting_reads(2)
            for text in ("a", "bb", "ccc", "a"):
                self.kept(text)

        with it("should keep only as many as its size"):
            expect(len(self.kept)).to(equal(2))

        with it("should read again the text asked for longest ago"):
            expect(self.read).to(equal(["a", "bb", "ccc", "a"]))

    with context("that is told to keep at least more than its size"):
        with before.all:
            self.kept, self.read = _counting_reads(2)
            self.kept.keep_at_least(3)
            for text in ("a", "bb", "ccc", "a"):
                self.kept(text)

        with it("should read each text once"):
            expect(self.read).to(equal(["a", "bb", "ccc"]))

    with context("that is given the key to keep a result under"):
        with before.all:
            self.kept, self.read = _counting_reads(4)
            key = pair_key(text_key("cart"), text_key("till"))
            self.kept.keyed(key, "first")
            self.found = self.kept.keyed(key, "second")

        with it("should answer what is kept under the key"):
            expect(self.found).to(equal(len("first")))

    # Card 2f5349326f11: a near-copy check made the sets of runs of both bodies of every pair before it asked whether
    # the pair's share was kept, which it nearly always is after the first check.
    with context("that is asked only whether a result is kept under a key"):
        with before.all:
            self.kept, self.read = _counting_reads(4)
            key = pair_key(text_key("cart"), text_key("till"))
            self.missing = self.kept.kept(key)
            self.kept.keyed(key, "first")
            self.found = self.kept.kept(key)

        with it("should answer none while nothing is kept under it"):
            expect(self.missing).to(equal(None))

        with it("should answer what is kept under it once it is"):
            expect(self.found).to(equal(len("first")))

        with it("should read nothing for the asking"):
            expect(self.read).to(equal(["first"]))


with description("a digest of a text"):
    with it("should tell apart two texts of the same length"):
        expect(text_digest("## Internal") == text_digest("## Overview")).to(equal(False))


with description("the key of a text"):
    with it("should tell apart two texts of the same length"):
        expect(text_key("## Internal") == text_key("## Overview")).to(equal(False))

    with it("should tell apart a pair from the same texts the other way round"):
        expect(pair_key(text_key("cart"), text_key("till")) == pair_key(text_key("till"), text_key("cart"))).to(equal(False))


class _Operation:
    """An operation node, told apart from another of the same name only by being another object."""

    def __init__(self, name: str) -> None:
        self.name = name


def _counting_answers() -> tuple[KeptByNode, list[str]]:
    """Answers kept by node, with the names of the nodes the read itself was asked about."""
    return KeptByNode(), []


with description("answers kept by the node they were read for"):
    with context("that is asked again about the same node, read from the same objects"):
        with before.all:
            self.kept, self.read = _counting_answers()
            total, body = _Operation("total"), "return sum(lines)"
            self.kept.answer(total, (body,), lambda: self.read.append("total"))
            self.kept.keep_asked()
            self.kept.answer(total, (body,), lambda: self.read.append("total"))

        with it("should read the node once"):
            expect(self.read).to(equal(["total"]))

    with context("that is asked about a node read again, under the same name"):
        with before.all:
            self.kept, self.read = _counting_answers()
            self.kept.answer(_Operation("total"), (), lambda: self.read.append("total"))
            self.kept.keep_asked()
            self.kept.answer(_Operation("total"), (), lambda: self.read.append("total again"))

        with it("should read the new node"):
            expect(self.read).to(equal(["total", "total again"]))

    with context("that is asked about the same node, now calling another object"):
        with before.all:
            self.kept, self.read = _counting_answers()
            total = _Operation("total")
            self.kept.answer(total, (_Operation("add"),), lambda: self.read.append("total"))
            self.kept.keep_asked()
            self.kept.answer(total, (_Operation("add"),), lambda: self.read.append("total calling the add read again"))

        with it("should read the node again"):
            expect(self.read).to(equal(["total", "total calling the add read again"]))

    with context("that was not asked about a node in the record before"):
        with before.all:
            self.kept, self.read = _counting_answers()
            total = _Operation("total")
            self.kept.answer(total, (), lambda: self.read.append("total"))
            self.kept.keep_asked()
            self.kept.keep_asked()
            self.kept.answer(total, (), lambda: self.read.append("total after a record that let it go"))

        with it("should have let the node go"):
            expect(self.read).to(equal(["total", "total after a record that let it go"]))
