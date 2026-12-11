"""A file's last-written time, trusted to show the next write to it only once the file is a moment old, whether that
time is in the past or, as for a file copied from a computer whose clock runs ahead, in the future."""
import time

from expects import equal, expect
from mamba import description, context, it

from harness.process.file_settling import SETTLE_SECONDS, is_settled

_NANOSECONDS = 1_000_000_000
# Far enough from now that the file is past the settle time either way.
_FAR_SECONDS = 60


def _written_seconds_from_now(seconds: float) -> int:
    return time.time_ns() + int(seconds * _NANOSECONDS)


with description("a file's last-written time"):
    with context("that is now"):
        with it("should not be trusted yet, since a second write in the same moment would leave it as it is"):
            expect(is_settled(_written_seconds_from_now(0))).to(equal(False))

    with context("that is a minute ago"):
        with it("should be trusted"):
            expect(is_settled(_written_seconds_from_now(-_FAR_SECONDS))).to(equal(True))

    with context("that is a minute ahead, as a clock running ahead writes it"):
        with it("should be trusted, being as far from now"):
            expect(is_settled(_written_seconds_from_now(_FAR_SECONDS))).to(equal(True))

    with context("that is a moment ahead"):
        with it("should not be trusted yet"):
            expect(is_settled(_written_seconds_from_now(SETTLE_SECONDS / 2))).to(equal(False))
