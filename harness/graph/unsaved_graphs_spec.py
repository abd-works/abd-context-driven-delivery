"""The graphs of a cdd server told it is about to be stopped, as one the front door swapped away from is: it halts their
reads in the background, stops its worker processes, then saves each graph as far as it has read, since the stop may
end the process at once, with nothing saved as it ends. A swap threw a running catch-up away at every restart (card
4f01d4c31b2c)."""

from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import before, description, it

from harness.agent_tools.worker_process import WORKER_PROCESSES
from harness.graph.put_off_reads import PUT_OFF_READINGS
from harness.graph.unsaved_graphs import UnsavedGraphs


class _WaitingSave:
    """A graph's save that waits to be written, and notes when it is."""

    def __init__(self, done: list[str]) -> None:
        self._done = done
        self.is_waiting = True

    def wait_until_saved(self) -> None:
        self._done.append("saved the graph")
        self.is_waiting = False


with description("the unsaved graphs of a server told it is about to be stopped"):

    with before.each:
        self.done: list[str] = []
        graphs = UnsavedGraphs()
        self.save = _WaitingSave(self.done)
        graphs.keep(Path(__file__).parent / "graph.json", self.save)
        with patch.object(PUT_OFF_READINGS, "halt_every", lambda: self.done.append("halted the reads in the background")), \
                patch.object(WORKER_PROCESSES, "stop_every", lambda: self.done.append("stopped the workers")):
            graphs.save_all_before_stop()

    with it("should halt the reads in the background, stop the workers, then save each graph"):
        expect(self.done).to(equal(["halted the reads in the background", "stopped the workers", "saved the graph"]))
