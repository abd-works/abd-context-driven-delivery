"""Specs for a server started as an orphan process, outliving the end of its starter's whole process tree. Heavy:
starts real Python processes and ends the starter's tree with ``taskkill /T``, as a lane's cdd server is ended when it
is replaced; orphan_start_spec.py proves the same start with the short-lived Python stubbed."""
import subprocess
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.process.process import RunningProcess

WAIT_SECONDS = 5
# How long the tree's end is given to reach every process in it.
TREE_ENDED_SECONDS = 1
# A starter that starts a server, prints its id and waits, as a cdd server does: as an orphan or as its own child.
STARTER = """
import subprocess, sys, time
sys.path.insert(0, sys.argv[2])
from harness.process.orphan_start import OrphanStart
server = [sys.executable, "-c", "import time; time.sleep(60)"]
if sys.argv[1] == "orphan":
    print(OrphanStart().start(server, ".").pid, flush=True)
else:
    print(subprocess.Popen(server, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).pid, flush=True)
time.sleep(60)
"""


def server_after_tree_end(way: str) -> RunningProcess:
    """The server a starter started in way, once the starter's whole tree has been ended."""
    starter = subprocess.Popen([sys.executable, "-c", STARTER, way, str(_REPO_ROOT)], stdout=subprocess.PIPE, text=True)
    server = RunningProcess(int(starter.stdout.readline()))
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(starter.pid)], capture_output=True, check=False)
    else:
        starter.kill()
    starter.wait(WAIT_SECONDS)
    starter.stdout.close()
    time.sleep(TREE_ENDED_SECONDS)
    return server


with description("a server its starter started") as self:
    with after.each:
        self.server.stop(WAIT_SECONDS)

    with context("as an orphan process, whose starter's whole tree is then ended"):
        with before.each:
            self.server = server_after_tree_end("orphan")

        with it("should still run"):
            expect(self.server.alive).to(equal(True))

    with context("as the starter's own child, whose starter's whole tree is then ended"):
        with before.each:
            self.server = server_after_tree_end("child")

        with it("should have ended with the tree, on Windows"):
            expect(self.server.alive).to(equal(sys.platform != "win32"))
