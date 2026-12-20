"""BDD spec for a session's practices (*Practices*), the session's one instance of each practice: every practice read
without opening the session's knowledge graph, and one practice found by its key in the graph the session opens."""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be, be_none, equal, expect, raise_error
from mamba import after, before, context, description, it

from space.session.practices.session_practices import UnknownPracticeError
from space.session.spec_support.refund_order_examples import RefundOrderSession


with description("a session's practices") as self:
    with before.each:
        self.refund = RefundOrderSession()
        self.practices = self.refund.session.practices

    with after.each:
        self.refund.close()

    with context("read every one"):
        with it("should hold one practice for each practice of the catalogue"):
            expect("stories" in [practice.name for practice in self.practices.every]).to(equal(True))

        with it("should leave the session's knowledge graph unopened"):
            _ = self.practices.every
            expect(self.refund.session.session_graph.made).to(be_none)

        with it("should answer the same practices each time"):
            expect(self.practices.every).to(be(self.practices.every))

    with context("found by its key"):
        with it("should answer the practice of that key"):
            expect(self.practices["stories"]).to(be(next(practice for practice in self.practices.every if practice.name == "stories")))

        with it("should open the session's knowledge graph first"):
            _ = self.practices["stories"]
            expect(self.refund.session.session_graph.made).not_to(be_none)

    with context("found by a key no practice has"):
        with it("should refuse it, naming the key"):
            expect(lambda: self.practices["astrology"]).to(raise_error(UnknownPracticeError, "Unknown practice astrology"))

        with it("should leave the session's knowledge graph unopened"):
            try:
                _ = self.practices["astrology"]
            except UnknownPracticeError:
                pass
            expect(self.refund.session.session_graph.made).to(be_none)
