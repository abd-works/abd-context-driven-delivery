"""The targets the cdd server is held to, read from what a process of their own writes."""
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect, raise_error
from mamba import before, context, description, it

from cdd_guidance.practices.performance.targets_read_apart import TargetsReadApart, TargetsUnread
from harness.metrics.measure_types import MEMORY, SPEED
from harness.metrics.target import Target


class _Worker:
    """A worker that writes targets, or ends with a reason in place of them."""

    def __init__(self, targets: list[Target] | None = None, exit_code: int = 0, reason: str = "") -> None:
        self._targets, self._exit_code, self._reason = targets, exit_code, reason
        self.written: Path | None = None

    def run(self, arguments, errors) -> int:
        self.written = Path(arguments[0])
        errors.write(self._reason)
        if self._targets is not None:
            TargetsReadApart.write(self._targets, self.written)
        return self._exit_code


with description("the targets of a bookshop's server, read in a process of their own") as self:
    with context("that wrote them"):
        with before.each:
            self.targets = [Target("shop/search/step-3", SPEED, 0.3, "one-shelf", "search.test.md:12"), Target("shop/server", MEMORY, 500, "one-day-of-orders")]
            self.worker = _Worker(self.targets)
            self.read = TargetsReadApart(self.worker).read()

        with it("should be the targets as they were written"):
            expect(self.read).to(equal(self.targets))

        with it("should leave no file behind"):
            expect(self.worker.written.parent.exists()).to(equal(False))

    with context("that ended without them"):
        with it("should say why it ended"):
            expect(lambda: TargetsReadApart(_Worker(exit_code=1, reason="no such scenario")).read()).to(raise_error(TargetsUnread, contain("no such scenario")))

        with it("should say so when it wrote no reason"):
            expect(lambda: TargetsReadApart(_Worker()).read()).to(raise_error(TargetsUnread, contain("it wrote no reason")))
