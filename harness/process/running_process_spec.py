"""Specs for asking whether a process is still running."""
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect
from mamba import context, description, it

from harness.process import process
from harness.process.process import RunningProcess


def _refused(_path: str) -> str:
    raise PermissionError("the system refuses to say")


with description("a running process"):
    with context("that is this process"):
        with it("should be alive"):
            expect(RunningProcess(os.getpid()).alive).to(equal(True))

    with context("that a lock file names with no id"):
        with it("should not be alive"):
            expect(RunningProcess(0).alive).to(equal(False))

    with context("that listens on no port"):
        with it("should list no listening port"):
            expect(RunningProcess(0).listening_ports).to(equal([]))

    # An app server is told apart from another program on its port by the command that started it.
    with context("that was started by a command"):
        with it("should name that command line"):
            child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(5)  # started-by-this-spec"])
            try:
                expect(RunningProcess(child.pid).command_line).to(contain("started-by-this-spec"))
            finally:
                child.kill()
                child.wait()

    with context("that a lock file names with no id"):
        with it("should name no command line"):
            expect(RunningProcess(0).command_line).to(equal(""))

    # An app server is told apart from another project's server of a script of the same name by the folder it runs in;
    # a process started in a folder of its own is named in running_process_heavy_spec.py.
    with context("whose memory the system refuses to read"):
        with it("should name no working folder"):
            with patch.object(process, "_read_memory", lambda *_arguments: False), patch.object(process.os, "readlink", _refused):
                expect(RunningProcess(os.getpid()).working_folder).to(equal(""))

    with context("that a lock file names with no id"):
        with it("should name no working folder"):
            expect(RunningProcess(0).working_folder).to(equal(""))

    with context("that was asked about"):
        with it("should keep running"):
            child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(5)"])
            try:
                RunningProcess(child.pid).alive
                expect(child.poll()).to(equal(None))
            finally:
                child.kill()
                child.wait()
