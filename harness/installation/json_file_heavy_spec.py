"""A chat's prompt queue changed by two calls at once while a third reads it, as robots mark steps done and the band
reads the queue on the same cdd server (card 54c25a8ad980): item.done, item.set_steps and item-step.edit were refused
with ``PermissionError [WinError 5] Access is denied`` on the swap of the queue's staged text into its place, and a
read made the moment a swap took its place was answered as if the file were not there. Real threads, real swaps."""

import shutil
import threading
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.installation.json_file import JsonFile, KeptJsonFile
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# How many changes each of the two callers makes.
_CHANGES = 40


class _ChangedWhileRead:
    """Two callers each making _CHANGES held changes to one queue file while a third reads it until both are done;
    what each refused or failed with is kept."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self.refused: list[str] = []
        self.failed_reads: list[str] = []
        self._changing = threading.Event()

    def run(self) -> None:
        JsonFile(self._path).write({"changes": 0})
        self._changing.set()
        reader = threading.Thread(target=self._read)
        changers = [threading.Thread(target=self._change) for _ in range(2)]
        reader.start()
        for changer in changers:
            changer.start()
        for changer in changers:
            changer.join()
        self._changing.clear()
        reader.join()

    def _change(self) -> None:
        file = KeptJsonFile(self._path)
        try:
            for _ in range(_CHANGES):
                with file.held():
                    queue = file.read()
                    queue["changes"] += 1
                    file.write(queue)
        except OSError as refused:
            self.refused.append(repr(refused))

    def _read(self) -> None:
        while self._changing.is_set():
            try:
                JsonFile(self._path).read()
            except ValueError as failed:
                self.failed_reads.append(repr(failed))


with description("a chat's queue file two callers change while a third reads it"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="queue-changed-while-read-"))
        self.path = self.folder / "prompt-queue.json"
        self.run = _ChangedWhileRead(self.path)
        self.run.run()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should make every change"):
        expect(self.run.refused).to(equal([]))

    with it("should keep every change"):
        expect(JsonFile(self.path).read()).to(equal({"changes": 2 * _CHANGES}))

    with it("should answer every read"):
        expect(self.run.failed_reads).to(equal([]))
