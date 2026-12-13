"""A cdd server that dies, as the front door says why: the exit code of its process, which the front door reads because
it held the process from the moment it knew it, and the Python fault the server wrote to the lane's fault file (card
b5f1327aa861, fix-plan step 11: the server died twice, and the front door only said it "is dead"). Heavy: each example
starts a real Python process and has it end, one by a fault in C code."""
import shutil
import subprocess
import sys
from pathlib import Path

from expects import contain, expect
from mamba import after, before, description, it

from harness.mcp.front_door import FAULT_FILE, BackServer, FaultFile
from space.session.spec_support.spec_folders import SPEC_FOLDERS

CHECKOUT = Path(__file__).resolve().parents[2]
# The server's own start, as harness/mcp/__main__.py makes it, then a pause the front door holds the process in.
_RECORDING = "import sys, time; sys.path.insert(0, sys.argv[2]); from pathlib import Path; from harness.mcp.front_door import FaultFile; FaultFile(Path(sys.argv[1])).record_faults_of_this_process(); import os; print(os.getpid(), flush=True); time.sleep(0.5); "


def _died(folder: Path, ending: str) -> BackServer:
    """A server behind the front door, held while it runs, whose process records its faults and then ends by ending. The
    server is held by the pid it names, as its heartbeat names it, since the process started may only be a launcher of
    it, such as a virtual environment's python.exe."""
    process = subprocess.Popen([sys.executable, "-c", _RECORDING + ending, str(folder / FAULT_FILE), str(CHECKOUT)], stdout=subprocess.PIPE, text=True)
    server = BackServer(1, int(process.stdout.readline()), folder / "server.json")
    process.wait(60)
    return server


with description("a cdd server whose process has ended, as the front door that held it says why") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="server-death-"))
        self.faults = FaultFile(self.folder / FAULT_FILE)
        self.exited = _died(self.folder, "import os; os._exit(3)").death(self.faults)
        self.crashed = _died(self.folder, "import faulthandler; faulthandler._sigsegv()").death(self.faults)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should name the exit code of a server that exited"):
        expect(self.exited).to(contain("exit code 3 (0x3); it wrote no Python fault"))

    with it("should name the fault of a server that crashed in C code"):
        expect(self.crashed).to(contain("Current thread"))
