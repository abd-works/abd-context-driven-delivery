"""A cdd server's start clears, on real folders, what ended processes and older code left behind: a runtime build no
lane serves, whose files run past Windows' 260-character path limit as a build's retired fixtures do, and a graph
answers folder of a process that has ended, each removed and measured, while the build the lane serves stays (card
eb3ecfb2cd64). The lane's home and the temp folder the graph's sweep reads are throwaway folders, so nothing of the
person's is touched; the clearing runs at once, with no delay."""
import json
import os
import shutil
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import equal, expect
from mamba import after, before, description, it

from harness.graph.graph_temp_folders import ANSWERS_PREFIX, GraphTempFolders
from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_address import McpAddress
from harness.mcp.mcp_daemon import ServingProcess
from harness.process.left_behind_clearing import LeftBehindClearing
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# No process runs with an id this large, so a folder or heartbeat naming it was left by a process that has ended.
_ENDED = 999_999_999
_PORT = 47999
# Windows refuses a path longer than this unless it carries the \\?\ prefix.
_WINDOWS_PATH_LIMIT = 260
_LONG_FILE_BYTES = 500
_AGENTS_BYTES = 100
_ANSWER_BYTES = 400


def _long_path(path: Path) -> str:
    return "\\\\?\\" + str(path) if os.name == "nt" else str(path)


def _runtime_build_in(home: CddHome, commit: str) -> Path:
    """A runtime build in home holding AGENTS.md and a file deep enough that its path runs past the Windows limit."""
    build = home.folder / f"runtime-{commit}"
    build.mkdir(parents=True)
    (build / "AGENTS.md").write_bytes(b"x" * _AGENTS_BYTES)
    deep = build / ("retired-fixtures-" + "a" * 90) / ("story-tests-" + "b" * 90) / ("examples-" + "c" * 60)
    os.makedirs(_long_path(deep))
    long_file = deep / "fixture.md"
    with open(_long_path(long_file), "wb") as written:
        written.write(b"y" * _LONG_FILE_BYTES)
    assert len(str(long_file)) > _WINDOWS_PATH_LIMIT
    return build


def _lines_logged(home: CddHome) -> list[str]:
    return [line.split(" ", 1)[1] for line in home.log_path.read_text(encoding="utf-8").splitlines()]


with description("a cdd server starting beside what ended processes and older code left behind") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="left-behind-"))
        self.home = CddHome(self.root / ".cdd")
        self.served = _runtime_build_in(self.home, "aaaaaaaaaaaa")
        self.unused = _runtime_build_in(self.home, "bbbbbbbbbbbb")
        self.home.runtime_record.write_text(json.dumps({"source": str(self.served), "mode": CddHome.PINNED, "commit": "aaaaaaaaaaaa"}), encoding="utf-8")
        temp = self.root / "temp"
        self.ended_answers = temp / f"{ANSWERS_PREFIX}{_ENDED}-k3j2h1"
        self.ended_answers.mkdir(parents=True)
        (self.ended_answers / "answer.json").write_bytes(b"z" * _ANSWER_BYTES)
        serving = ServingProcess(self.home, McpAddress(_PORT))
        serving.clearing = LeftBehindClearing()
        serving.clearing.clear_with(GraphTempFolders(root=temp).sweep)
        self.cleared = serving.clear_left_behind()

    with after.all:
        shutil.rmtree(_long_path(self.root), ignore_errors=True)

    with it("should remove the runtime build no lane serves, its long paths included"):
        expect(self.unused.exists()).to(equal(False))

    with it("should keep the runtime build the lane serves"):
        expect(self.served.is_dir()).to(equal(True))

    with it("should remove the graph answers folder of the process that ended"):
        expect(self.ended_answers.exists()).to(equal(False))

    with it("should measure each folder it removed, the files past the path limit included"):
        expect(sorted((folder.path.name, folder.size) for folder in self.cleared.removed)).to(equal(sorted(
            [(self.unused.name, _AGENTS_BYTES + _LONG_FILE_BYTES), (self.ended_answers.name, _ANSWER_BYTES)])))

    with it("should log how much it freed, from how many folders"):
        expect(_lines_logged(self.home)[-1]).to(equal(
            f"the cdd server, pid {os.getpid()}, as it started, freed 1000 bytes by removing 2 folders ended processes and older "
            "code left behind; removed the heartbeat files of 0 ended servers"))
