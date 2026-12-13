"""A throwaway project's folder is removed when the process that opened it ends, however it ends: killed while the
project is open, killed with its whole process tree, or ending without closing the project. A spec process ended early
left its projects in %TEMP%, about 1,500 cdd-p-* folders in a day (card 495ea92c53cf). Each example runs a real Python
process that opens a project holding a read-only file, as git's objects are, and ends it."""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from expects import be_false, expect
from mamba import before, context, description, it

_REPO = Path(__file__).resolve().parents[3]

# How long the folder may take to go once its process has ended: the process that removes it waits for the ended one's
# handles to close first.
_GONE_WITHIN_SECONDS = 30.0

# The process that opens a project, writes a read-only file in it, says where it is, then waits to be ended or ends.
_OPENER = """
import os, sys, time
from pathlib import Path
from space.session.spec_support.throwaway_project import ThrowawayProject
project = ThrowawayProject()
held = project.root / ".git" / "objects" / "held"
held.parent.mkdir(parents=True)
held.write_text("held", encoding="utf-8")
os.chmod(held, 0o444)
print(project.folder, flush=True)
if sys.argv[1] == "close":
    project.close()
elif sys.argv[1] == "wait":
    time.sleep(600)
"""


class _OpeningProcess:
    """A Python process holding one open throwaway project."""

    def __init__(self, ending: str) -> None:
        self._process = subprocess.Popen(
            [sys.executable, "-c", _OPENER, ending], cwd=_REPO, stdout=subprocess.PIPE, text=True,
            env={**os.environ, "PYTHONPATH": str(_REPO)}, start_new_session=sys.platform != "win32",
        )
        assert self._process.stdout is not None
        self.folder = Path(self._process.stdout.readline().strip())
        assert self.folder.name.startswith("cdd-p-"), self.folder

    def killed(self) -> None:
        self._process.kill()
        self._process.wait()

    def killed_with_its_tree(self) -> None:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self._process.pid)], capture_output=True, check=True)
        else:
            os.killpg(self._process.pid, signal.SIGKILL)
        self._process.wait()

    def ended(self) -> None:
        self._process.wait()

    def folder_left(self) -> bool:
        """Whether the project's folder is still there once the removal has had its time."""
        deadline = time.monotonic() + _GONE_WITHIN_SECONDS
        while self.folder.exists() and time.monotonic() < deadline:
            time.sleep(0.2)
        return self.folder.exists()


with description("a throwaway project whose process ends"):
    with context("that is killed while the project is open"):
        with before.all:
            self.process = _OpeningProcess("wait")
            self.process.killed()

        with it("should leave nothing of the project's folder"):
            expect(self.process.folder_left()).to(be_false)

    with context("that is killed with its whole process tree while the project is open"):
        with before.all:
            self.process = _OpeningProcess("wait")
            self.process.killed_with_its_tree()

        with it("should leave nothing of the project's folder"):
            expect(self.process.folder_left()).to(be_false)

    with context("that ends without closing the project"):
        with before.all:
            self.process = _OpeningProcess("leave")
            self.process.ended()

        with it("should leave nothing of the project's folder"):
            expect(self.process.folder_left()).to(be_false)

    with context("that closes the project before it ends"):
        with before.all:
            self.process = _OpeningProcess("close")
            self.process.ended()

        with it("should leave nothing of the project's folder, its read-only files too"):
            expect(self.process.folder_left()).to(be_false)
