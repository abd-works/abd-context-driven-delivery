"""A tracked file written again and again while ``git diff`` reads it in a loop, as every chat and robot runs it in a
shared checkout: git maps each tracked file it diffs into memory, and Windows then refuses to open the file to write
it (``OSError [Errno 22] Invalid argument``), which lost the after-edit check of ``.sessions/main/edited-graph.json``
and an edit's write of a story test file (card ff092ef022bc). Staged beside and swapped in (``FileSwap.write_text``),
every write is made."""

import subprocess
import threading
import time
from pathlib import Path

from expects import be_above, equal, expect
from mamba import after, before, description, it

from harness.process.file_swap import FileSwap
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# How long git diffs the file while it is written, and how large the file is: large enough that each diff maps it for
# long enough to be met.
_DIFFED_SECONDS = 3.0
_TEXT_SIZE = 3_000_000


class _DiffedRepository:
    """A git repository holding one tracked file, which a thread diffs in a loop until it is stopped."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="diffed-"))
        self.file = self.root / "edited-graph.json"
        self._git("init", "-q")
        self.file.write_text("0" * _TEXT_SIZE, encoding="utf-8")
        self._git("add", ".")
        self._git("-c", "user.email=spec@example.com", "-c", "user.name=spec", "commit", "-qm", "tracked")
        self._diffing = threading.Event()
        self._diffing.set()
        self._thread = threading.Thread(target=self._diffed, daemon=True)
        self._thread.start()

    def _git(self, *arguments: str) -> None:
        subprocess.run(["git", "-C", str(self.root), *arguments], check=True, capture_output=True)

    def _diffed(self) -> None:
        while self._diffing.is_set():
            subprocess.run(["git", "-C", str(self.root), "diff", "--stat"], capture_output=True)

    def refused_writes(self, write) -> int:
        """Write the file with write, again and again for _DIFFED_SECONDS; how many writes were refused."""
        refused, written, ends = 0, 0, time.monotonic() + _DIFFED_SECONDS
        while time.monotonic() < ends:
            written += 1
            try:
                write(self.file, str(written % 10) * _TEXT_SIZE)
            except OSError:
                refused += 1
        return refused

    def stop(self) -> None:
        self._diffing.clear()
        self._thread.join(30)


with description("a tracked file written while git diff reads it in a loop") as self:
    with before.all:
        self.repository = _DiffedRepository()
        self.refused_opened = self.repository.refused_writes(lambda file, text: file.write_text(text, encoding="utf-8"))
        self.refused_swapped = self.repository.refused_writes(lambda file, text: FileSwap(file).write_text(text))

    with after.all:
        self.repository.stop()

    with it("should be refused, opened to be written, while git maps it"):
        expect(self.refused_opened).to(be_above(0))

    with it("should be written every time, staged beside it and swapped in"):
        expect(self.refused_swapped).to(equal(0))
