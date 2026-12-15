"""How soon a thread that comes back from a system call runs Python again, while other threads run it too. Every thread
of a process shares one interpreter; the one running Python hands it on only once another has waited the switch interval.

On Windows that wait is made by the system clock, whose steps are about 16 ms unless a process asks for finer ones. Beside
two long calls each file a call looked at then waited 12 ms, against 0.01 ms with the process to itself, so an edit that
looks at 2,500 files waited 30 seconds behind two checks of the repository (card 300fb6bcbc31)."""

from __future__ import annotations

import sys
from contextlib import contextmanager
from typing import Iterator

# The longest a thread waits before the one running Python is asked to hand the interpreter on. A shorter interval is
# none at all on Windows, which waits in whole milliseconds: two long calls side by side then took four times as long.
TURN_SECONDS = 0.001
_CLOCK_STEP_MILLISECONDS = 1


@contextmanager
def short_turns() -> Iterator[None]:
    """Have this process's threads hand the interpreter on every ``TURN_SECONDS`` while the block runs, with the system
    clock that fine, as a process that answers short calls beside long ones asks for while it serves; both are as they
    were after it. Nothing outside Windows, whose clock alone makes the wait long."""
    if sys.platform != "win32":
        yield
        return
    import ctypes

    clock, interval = ctypes.windll.winmm, sys.getswitchinterval()
    clock.timeBeginPeriod(_CLOCK_STEP_MILLISECONDS)
    sys.setswitchinterval(TURN_SECONDS)
    try:
        yield
    finally:
        sys.setswitchinterval(interval)
        clock.timeEndPeriod(_CLOCK_STEP_MILLISECONDS)
