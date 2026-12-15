"""What watching costs the product watched, with the running product's own clock: the target *Watch* ``action`` writes
in its doc comment, timed over ten thousand actions, each started and ended while a hundred others run, and recorded
for the commit. It took 0.012 s on 2026-12-14, with none or a hundred running."""
import threading
from pathlib import Path

from expects import be_above, be_true, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.performance.graph_overlay import WrittenTarget
from harness.metrics.limit_break import WatchedWork
from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact_log import FactAlreadyRecorded
from harness.metrics.measurements import Measurements
from harness.metrics.target import Target
from harness.metrics.watch import Watch
from harness.metrics.watch_clock import WatchClock

_REPOSITORY = Path(__file__).resolve().parents[2]
_OPERATION = "harness/metrics/watch/action"
_SEARCH = Target("search-by-title/step-3", SPEED, 0.05, "fifty-thousand-books")
_WORK = WatchedWork(_SEARCH.node_path, _SEARCH.dataset, "catalogue search")
_ACTIONS = 10_000
_RUNNING = 100


def _seconds_of_ten_thousand_actions() -> float:
    """The best of three runs, so another program's moment on the processor is not counted as the watch's."""
    watch = Watch([Target(_SEARCH.node_path, SPEED, 60, _SEARCH.dataset)])
    for _ in range(_RUNNING):
        watch.action(_WORK)
    clock, runs = WatchClock(), []
    for _ in range(3):
        started = clock.now()
        for _ in range(_ACTIONS):
            watch.action(_WORK).end()
        runs.append(clock.now() - started)
    return min(runs)


with description("a watch in a running product") as self:
    with it("should start and end ten thousand actions within its own target"):
        target = WrittenTarget.in_docstring(Watch.action.__doc__).on(_OPERATION, "harness/metrics/watch.py")
        seconds = _seconds_of_ten_thousand_actions()
        try:
            Measurements(_REPOSITORY).record(target, round(seconds, 4))
        except FactAlreadyRecorded:
            pass  # an earlier run on this commit kept one
        expect((target.met_by(seconds), seconds if not target.met_by(seconds) else 0)).to(equal((True, 0)))

    with context("an action that goes on past its limit"):
        with before.each:
            self.watch = Watch([_SEARCH])
            self.told, self.heard = [], threading.Event()

            def tell(each) -> None:
                self.told.append(each)
                self.heard.set()

            self.watch.tell_with(tell)

        with it("should be told while it still runs, and not before its limit"):
            action = self.watch.action(_WORK)
            expect(self.heard.wait(5)).to(be_true)
            expect(self.told[0].is_running).to(be_true)
            expect(self.told[0].figure).to(be_above(_SEARCH.limit - 0.001))
            action.end()
