"""UnsavedGraphs - the graphs of this process whose changes are not yet in their JSON files."""

from __future__ import annotations

import os
import threading
import weakref
from pathlib import Path
from typing import TYPE_CHECKING

from harness.agent_tools.worker_process import WORKER_PROCESSES
from harness.graph.put_off_reads import PUT_OFF_READINGS
from harness.process.process_ending import PROCESS_ENDING

if TYPE_CHECKING:
    from harness.graph.put_off_save import PutOffSave


class UnsavedGraphs:
    """The graphs of this process whose changes are not yet in their JSON files, by file, so a read of a file first
    writes the changes its graph holds, and the process writes every one before it exits. A graph let go of is not
    kept alive: its file then holds an older graph, whose manifest names the files to read again."""

    def __init__(self) -> None:
        self._by_file: weakref.WeakValueDictionary[str, PutOffSave] = weakref.WeakValueDictionary()
        self._guard = threading.Lock()

    def keep(self, path: Path, save: PutOffSave) -> None:
        with self._guard:
            self._by_file[_file_key(path)] = save

    def save_before_reading(self, path: Path) -> None:
        """Write the changes the graph saved at path holds, if any, before the caller reads that file."""
        if not self._by_file:
            return
        with self._guard:
            save = self._by_file.get(_file_key(path))
        if save is not None:
            save.wait_until_saved()

    def save_all(self) -> None:
        """Write every graph's changes into its file, when the folder it is saved in is still there: a spec's throwaway
        project removed already keeps nothing worth writing."""
        with self._guard:
            waiting = [(Path(path), save) for path, save in self._by_file.items() if save.is_waiting]
        for path, save in waiting:
            if path.parent.is_dir():
                save.wait_until_saved()

    def save_all_before_stop(self) -> None:
        """Save every graph as far as it has read before the process is stopped, as a cdd server the front door swapped
        away from is, at once when another process stops it: halt every graph's reads in the background, which would
        start a worker nobody stops, stop the workers, whose builds then end with the graph as it was, then save each
        graph (``save_all``). A file a build was reading is saved as it was before it, so the next server reads it
        again (*ReadsAhead*). A swap threw a running catch-up away at every restart (card 4f01d4c31b2c)."""
        PUT_OFF_READINGS.halt_every()
        WORKER_PROCESSES.stop_every()
        self.save_all()


def _file_key(path: Path) -> str:
    return os.path.normcase(os.path.abspath(path))


UNSAVED_GRAPHS = UnsavedGraphs()
# Written before the process ends, also when a cdd server the front door swapped away from ends itself at once.
PROCESS_ENDING.before_ending(UNSAVED_GRAPHS.save_all)
# Written when the server is about to be stopped, since the stop may end its process with no step run.
PROCESS_ENDING.when_stopping(UNSAVED_GRAPHS.save_all_before_stop)
# A stop that never came leaves the server serving, so the reads it halted go on.
PROCESS_ENDING.when_stop_called_off(PUT_OFF_READINGS.resume_every)
