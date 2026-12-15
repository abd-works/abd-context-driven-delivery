"""The clock a watch counts by in a running product: one thread, woken when something is due. Each example makes
something due already, so none waits on real time; a limit reached in time is held by ``watch_budget_heavy_spec``."""
import threading

from expects import be_true, expect
from mamba import before, description, it

from harness.metrics.watch_clock import WatchClock

# Only a clock that never looks waits this long.
_PATIENCE = 2.0


with description("the clock of a running product's watch") as self:
    with before.each:
        self.clock = WatchClock()
        self.looked = threading.Event()
        self.clock.calls(self.looked.set)

    with it("should look at what is due"):
        self.clock.look_by(self.clock.now())
        expect(self.looked.wait(_PATIENCE)).to(be_true)

    with it("should look at what comes due before the thing it waits for"):
        self.clock.look_by(self.clock.now() + 3600)
        self.clock.look_by(self.clock.now())
        expect(self.looked.wait(_PATIENCE)).to(be_true)

    with it("should look again when the look answers that more is due"):
        answers = [self.clock.now(), None]

        def look():
            answer = answers.pop(0)
            if not answers:
                self.looked.set()
            return answer

        self.clock.calls(look)
        self.clock.look_by(self.clock.now())
        expect(self.looked.wait(_PATIENCE)).to(be_true)
