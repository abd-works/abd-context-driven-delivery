"""Answers worked out once each, where answers that need one another are worked out together until none changes."""

import sys
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cdd_guidance.practices.clean_engineering.reading.answer_groups import MOST_ROUNDS, AnswerGroups  # noqa: E402


class _Sums:
    """Answers each of which adds one to another it names, up to a ceiling, with how often each was read: `a` reads `b`
    and `b` reads `a` when they need each other, so `a` alone answers what the ceiling allows."""

    def __init__(self, needs: dict[str, str | None], ceiling: int) -> None:
        self.needs = needs
        self.ceiling = ceiling
        self.kept: dict[str, int | None] = {}
        self.reads: dict[str, int] = {}
        self.forgotten: list[str] = []
        self.groups = AnswerGroups(lambda kept, key: self.forgotten.append(key))

    def answer(self, name: str) -> int | None:
        return self.groups.once(self.kept, name, lambda: self._read(name))  # type: ignore[return-value]

    def _read(self, name: str) -> int:
        self.reads[name] = self.reads.get(name, 0) + 1
        other = self.needs[name]
        found = self.answer(other) if other is not None else None
        return min(self.ceiling, (found or 0) + 1)


with description("answer groups"):
    with context("whose answer needs no other"):
        with before.each:
            self.sums = _Sums({"a": None}, ceiling=5)
            self.sums.answer("a")
            self.second = self.sums.answer("a")

        with it("should answer what its read answers"):
            expect(self.second).to(equal(1))

        with it("should read it once"):
            expect(self.sums.reads).to(equal({"a": 1}))

    with context("whose two answers need each other"):
        with before.each:
            self.a_first = _Sums({"a": "b", "b": "a"}, ceiling=3)
            self.a_first.answer("a")
            self.b_first = _Sums({"a": "b", "b": "a"}, ceiling=3)
            self.b_first.answer("b")

        with it("should answer the same whichever is asked first"):
            expect((self.a_first.answer("a"), self.a_first.answer("b"))).to(equal((self.b_first.answer("a"), self.b_first.answer("b"))))

        with it("should answer the fixed point both reach"):
            expect((self.a_first.answer("a"), self.a_first.answer("b"))).to(equal((3, 3)))

        with it("should forget what each round kept beside an answer before reading it again"):
            expect("a" in self.a_first.forgotten and "b" in self.a_first.forgotten).to(equal(True))

    with context("whose chain of three answers loops back to the first"):
        with before.each:
            self.sums = _Sums({"a": "b", "b": "c", "c": "a"}, ceiling=4)
            self.first = self.sums.answer("b")

        with it("should keep every answer of the loop once it settles"):
            reads = dict(self.sums.reads)
            self.sums.answer("a")
            self.sums.answer("c")
            expect(self.sums.reads).to(equal(reads))

        with it("should answer the fixed point"):
            expect((self.sums.answer("a"), self.sums.answer("b"), self.sums.answer("c"))).to(equal((4, 4, 4)))

    with context("whose answers need each other and never stop changing"):
        with before.each:
            self.sums = _Sums({"a": "a"}, ceiling=10 * MOST_ROUNDS)
            self.found = self.sums.answer("a")

        with it("should keep what the last round answered"):
            expect(self.found).to(equal(MOST_ROUNDS))

        with it("should read no more rounds than the most it allows"):
            expect(self.sums.reads["a"]).to(equal(MOST_ROUNDS))
