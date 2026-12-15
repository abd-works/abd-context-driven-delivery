"""The temp folders a graph's worker builds write in (*GraphTempFolders*): each is named for the process that made it, and
the first one a process makes removes those a process left behind when it ended without removing them, as a cdd server
stopped from outside on a restart leaves its graph's answers folder and the folder of a build it was running (card
4f5abe036fca: %TEMP% held 25 GB of them and a worker ran out of disk)."""

import os
import shutil
import tempfile
import time
from pathlib import Path

from expects import be_false, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph_temp_folders import ANSWERS_PREFIX, BUILD_PREFIX, GraphTempFolders
from harness.process.left_behind_clearing import LEFT_BEHIND_CLEARING, RemovedFolder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# No process runs with an id this large, so a folder named for it is one an ended process left behind.
_ENDED_PROCESS = 999_999_999
_HOURS_AGO = time.time() - 7 * 60 * 60
# The ids the fake process table answers for: one process that has ended and one still running.
_ENDED = 101
_RUNNING = 202


class _ProcessTable:
    """The processes running, by id, as the system would answer for them; a spec ends one when it says so."""

    def __init__(self, *running: int) -> None:
        self.running = set(running)

    def __call__(self, pid: int) -> bool:
        return pid in self.running


class _Later:
    """Each look a sweep asks for later, with the seconds it waits, carried out only when the spec says time has passed."""

    def __init__(self) -> None:
        self.asked: list[tuple[float, object]] = []

    def __call__(self, seconds: float, look) -> None:
        self.asked.append((seconds, look))

    def pass_time(self) -> None:
        asked, self.asked = self.asked, []
        for _, look in asked:
            look()


def _folder(root: Path, name: str, touched: float | None = None) -> Path:
    folder = root / name
    folder.mkdir()
    (folder / "answer-1.json").write_text("{}", encoding="utf-8")
    if touched is not None:
        os.utime(folder, (touched, touched))
    return folder


with description("the temp folders of a process's graph builds"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="graph-temp-folders-spec-"))
        self.folders = GraphTempFolders(self.root)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that it makes"):
        with it("should name an answers folder for the process"):
            expect(self.folders.made(ANSWERS_PREFIX).name.startswith(f"{ANSWERS_PREFIX}{os.getpid()}-")).to(be_true)

        with it("should name a build's folder for the process"):
            build = self.folders.build_folder()
            expect(Path(build.name).name.startswith(f"{BUILD_PREFIX}{os.getpid()}-")).to(be_true)
            build.cleanup()

        with it("should remove a build's folder when the build ends"):
            build = self.folders.build_folder()
            build.cleanup()
            expect(Path(build.name).exists()).to(be_false)

    with context("with folders other processes left"):
        with before.each:
            self.processes = _ProcessTable(_RUNNING)
            self.later = _Later()
            self.folders = GraphTempFolders(self.root, processes=self.processes, later=self.later)
            self.ended_answers = _folder(self.root, f"{ANSWERS_PREFIX}{_ENDED}-abc123")
            self.ended_build = _folder(self.root, f"{BUILD_PREFIX}{_ENDED}-def456")
            self.running = _folder(self.root, f"{ANSWERS_PREFIX}{_RUNNING}-ghi789")
            self.unnamed_old = _folder(self.root, f"{ANSWERS_PREFIX}k2j4h6g8", touched=_HOURS_AGO)
            self.unnamed_recent = _folder(self.root, f"{BUILD_PREFIX}m1n3b5v7")
            self.other = _folder(self.root, "cdd-graph-canvas-x9y8z7", touched=_HOURS_AGO)
            self.folders.made(ANSWERS_PREFIX)

        with it("should remove the answers folder of a process that has ended"):
            expect(self.ended_answers.exists()).to(be_false)

        with it("should remove the build folder of a process that has ended"):
            expect(self.ended_build.exists()).to(be_false)

        with it("should keep the folder of a process still running"):
            expect(self.running.exists()).to(be_true)

        with it("should remove a folder that names no process and that nothing has written in for hours"):
            expect(self.unnamed_old.exists()).to(be_false)

        with it("should keep a folder that names no process but was written in lately"):
            expect(self.unnamed_recent.exists()).to(be_true)

        with it("should keep a folder of any other kind"):
            expect(self.other.exists()).to(be_true)

        # Card e16432afb63d: a restart's new server swept while the server it replaced was still ending, so that
        # server's answers folders, 840 MB, stayed until the next restart.
        with context("and the process still running at the sweep ending since"):
            with before.each:
                self.processes.running.discard(_RUNNING)

            with it("should remove its folder when it looks again a while later"):
                self.later.pass_time()
                expect(self.running.exists()).to(be_false)

            with it("should look no more once no folder's process is left running"):
                self.later.pass_time()
                expect(self.later.asked).to(equal([]))

        with context("and the process still running at the sweep running still"):
            with it("should keep its folder when it looks again"):
                self.later.pass_time()
                expect(self.running.exists()).to(be_true)

            with it("should look again a while later"):
                self.later.pass_time()
                expect(len(self.later.asked)).to(equal(1))

        with context("and swept again while it waits to look"):
            with it("should wait to look once"):
                self.folders.sweep()
                expect(len(self.later.asked)).to(equal(1))

        with context("and folders left again since the first it made"):
            with it("should answer each folder a later sweep removes, with the bytes it held"):
                again = _folder(self.root, f"{BUILD_PREFIX}{_ENDED}-tuv654")
                expect(self.folders.sweep()).to(equal([RemovedFolder(again, 2)]))

            with it("should leave them to the next process, sweeping once"):
                again = _folder(self.root, f"{BUILD_PREFIX}{_ENDED}-qrs321")
                self.folders.made(ANSWERS_PREFIX)
                expect(again.exists()).to(be_true)


with description("a cdd server's start clearing what ended processes left behind"):
    with before.each:
        self.left = _folder(Path(tempfile.gettempdir()), f"{ANSWERS_PREFIX}{_ENDED_PROCESS}-wxy987")

    with after.each:
        shutil.rmtree(self.left, ignore_errors=True)

    with it("should remove the graph answers folder of a process that has ended"):
        LEFT_BEHIND_CLEARING.clear()
        expect(self.left.exists()).to(be_false)
