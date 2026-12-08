"""ProcessEnding - the steps a process runs before it ends, whether it exits normally or ends itself at once."""

from __future__ import annotations

import atexit
import os
import threading
from typing import Callable

# How long a process ending itself waits for its steps before it ends anyway: a step that waits on a build in a worker
# would otherwise keep a retired cdd server alive for as long as the build runs.
ENDING_SECONDS = 60.0


class ProcessEnding:
    """The steps registered to run before this process ends, such as writing a graph's unsaved changes to its file. A
    normal exit runs them (``atexit``); a process that ends itself at once, as a cdd server the front door swapped away
    from does with ``os._exit``, runs them through ``end``, which skips ``atexit``. The process keeps one
    (``PROCESS_ENDING``), so a module of a higher layer registers its step without the code that ends the process
    importing it."""

    def __init__(self, exit_now: Callable[[int], None] = os._exit) -> None:
        self._exit_now = exit_now
        self._steps: list[Callable[[], None]] = []

    def before_ending(self, step: Callable[[], None]) -> None:
        """Run step before this process ends."""
        self._steps.append(step)

    def run_steps(self) -> None:
        """Run every registered step, in the order they were registered."""
        for step in list(self._steps):
            step()

    def end(self, limit_seconds: float = ENDING_SECONDS) -> None:
        """Run the steps, waiting for them at most limit_seconds, then end the process at once with code 0."""
        running = threading.Thread(target=self.run_steps, name="process-ending", daemon=True)
        running.start()
        running.join(limit_seconds)
        self._exit_now(0)


PROCESS_ENDING = ProcessEnding()
atexit.register(PROCESS_ENDING.run_steps)
