"""BDD spec — the gate that keeps tool calls and a stop of the cdd server apart."""
import sys
import threading
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect, raise_error
from mamba import before, description, context, it

from harness.mcp.stop_gate import ServerStopping, _StopGate

# How long the holder stays inside the gate: long enough for this thread, which goes to the gate as soon as the holder
# is inside, to reach it before the holder lets go.
HOLD_SECONDS = 0.05


def _hold(enter, events: list[str], name: str, seconds: float) -> threading.Thread:
    """Go through the gate on another thread and stay inside for seconds; answers once that thread is inside."""
    inside = threading.Event()

    def run() -> None:
        with enter():
            events.append(f"{name} started")
            inside.set()
            time.sleep(seconds)
            events.append(f"{name} ended")

    thread = threading.Thread(target=run)
    thread.start()
    inside.wait(5)
    return thread


with description("a stop gate") as self:
    with before.each:
        self.gate = _StopGate()
        self.events = []

    with context("with two tool calls"):
        with it("should run them at the same time"):
            first = _hold(self.gate.running_call, self.events, "first", HOLD_SECONDS)
            running_call = self.gate.running_call
            with running_call():
                self.events.append("second started")
            first.join()
            expect(self.events).to(equal(["first started", "second started", "first ended"]))

    with context("with a call waiting for news running"):
        with it("should close for a stop without waiting for the call"):
            waiting = _hold(self.gate.waiting_for_news, self.events, "waiting call", HOLD_SECONDS)
            self.events.append(f"calls left {self.gate.close_for_stop(5)}")
            waiting.join()
            expect(self.events).to(equal(["waiting call started", "calls left 0", "waiting call ended"]))


# A repin or an install stops the whole server process; the gate keeps the calls it is answering from being cut off.
with description("a stop gate closed for a stop of the server") as self:
    with before.each:
        self.gate = _StopGate()
        self.events = []

    with context("with a tool call running"):
        with it("should answer only after the call ends, with no call left running"):
            call = _hold(self.gate.running_call, self.events, "call", HOLD_SECONDS)
            self.events.append(f"calls left {self.gate.close_for_stop(5)}")
            call.join()
            expect(self.events).to(equal(["call started", "call ended", "calls left 0"]))

        with it("should answer once its wait runs out, with the call still running"):
            ended = threading.Event()
            running_call = self.gate.running_call
            inside = threading.Event()

            def call() -> None:
                with running_call():
                    inside.set()
                    ended.wait(5)

            calling = threading.Thread(target=call)
            calling.start()
            inside.wait(5)
            left = self.gate.close_for_stop(HOLD_SECONDS / 5)
            ended.set()
            calling.join()
            expect(left).to(equal(1))

    # Reported 2026-12-02: two installs waited up to ten minutes each for a long render, and every new call, such as a
    # sessions.switch, hung behind them, its caller told only "still running" again and again.
    with context("with no tool call running"):
        with it("should refuse a new call at once, saying the server is about to restart, rather than hold it"):
            self.gate.close_for_stop(5)
            running_call = self.gate.running_call
            expect(lambda: running_call().__enter__()).to(raise_error(ServerStopping, contain("about to restart")))

        with it("should run new calls again once it is opened, as after a stop that never came"):
            self.gate.close_for_stop(5)
            self.gate.reopen()
            running_call = self.gate.running_call
            with running_call():
                self.events.append("call started")
            expect(self.events).to(equal(["call started"]))

        with it("should answer a second ask at once, before it is opened again"):
            self.gate.close_for_stop(5)
            started = time.monotonic()
            self.gate.close_for_stop(5)
            expect(time.monotonic() - started < HOLD_SECONDS).to(equal(True))
