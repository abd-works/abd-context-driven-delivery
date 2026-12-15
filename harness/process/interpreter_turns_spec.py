"""The turns a process's threads take at its one interpreter."""

import ctypes
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import equal, expect
from mamba import before, description, it

from harness.process.interpreter_turns import TURN_SECONDS, short_turns


class WindowsClock:
    """The Windows clock, which keeps what a process asks of it in order."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    def timeBeginPeriod(self, milliseconds: int) -> None:
        self.asked.append(f"steps of {milliseconds} ms")

    def timeEndPeriod(self, milliseconds: int) -> None:
        self.asked.append(f"no more steps of {milliseconds} ms")


def served_on(platform: str) -> tuple[float, float, list[str]]:
    """How long a thread waits for the interpreter while a process on platform serves and after it, and what it asked of
    the Windows clock."""
    clock = WindowsClock()
    with patch.object(sys, "platform", platform), patch.object(ctypes, "windll", SimpleNamespace(winmm=clock), create=True):
        with short_turns():
            inside = sys.getswitchinterval()
        return round(inside, 6), sys.getswitchinterval(), clock.asked


with description("a process that answers short calls beside long ones") as self:
    with before.all:
        self.before = sys.getswitchinterval()

    with it("should hand the interpreter on every millisecond while it serves on Windows, and as before once it stops"):
        inside, after, _asked = served_on("win32")
        expect((inside, after)).to(equal((TURN_SECONDS, self.before)))

    with it("should have Windows keep its clock that fine until it stops, or a wait of a millisecond takes sixteen"):
        expect(served_on("win32")[2]).to(equal(["steps of 1 ms", "no more steps of 1 ms"]))

    with it("should change nothing on another system"):
        expect(served_on("linux")).to(equal((self.before, self.before, [])))
