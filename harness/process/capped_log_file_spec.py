"""Specs for a log file kept under a size, so a log that is written to all day cannot fill the disk."""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.process.capped_log_file import CappedLogFile
from harness.process.log_timestamp import LogTimestamp
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_LIMIT = 100

with description("a log file kept under a size"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.path = Path(SPEC_FOLDERS.made()) / "server.log"
        self.log = CappedLogFile(self.path, _LIMIT)

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that is under its size"):
        with before.each:
            self.path.write_text("first line\n", encoding="utf-8")
            self.rolled = self.log.roll_when_full()

        with it("should keep its lines where they are"):
            expect(self.path.read_text(encoding="utf-8")).to(equal("first line\n"))

        with it("should say it did not roll"):
            expect(self.rolled).to(equal(False))

    with context("that reached its size"):
        with before.each:
            self.path.write_text("x" * _LIMIT, encoding="utf-8")
            self.rolled = self.log.roll_when_full()

        with it("should move its lines to the previous file beside it"):
            expect(self.log.previous.read_text(encoding="utf-8")).to(equal("x" * _LIMIT))

        with it("should leave no file in its place, so the next line starts a new one"):
            expect(self.path.exists()).to(equal(False))

        with it("should say it rolled"):
            expect(self.rolled).to(equal(True))

        with context("with a previous file from an earlier roll"):
            with before.each:
                self.path.write_text("y" * _LIMIT, encoding="utf-8")
                self.log.roll_when_full()

            with it("should replace it, so the log never takes more than twice its size"):
                expect(self.log.previous.read_text(encoding="utf-8")).to(equal("y" * _LIMIT))

    with context("that is not there yet"):
        with it("should say it did not roll"):
            expect(self.log.roll_when_full()).to(equal(False))

    with context("with a line written to it"):
        with before.each:
            self.path.write_text("first line\n", encoding="utf-8")
            self.log.write_line("stopping the cdd server, pid 4242 on port 47801: restarting it")
            self.written = self.path.read_text(encoding="utf-8").splitlines()

        with it("should add it after the lines already there"):
            expect(self.written[0]).to(equal("first line"))

        with it("should end it with the words it was given"):
            expect(self.written[1].endswith(" stopping the cdd server, pid 4242 on port 47801: restarting it")).to(equal(True))

        # The time a stop or start happened, so a server that stopped answering can be traced in its log.
        with it("should start it with the time it was written"):
            expect(str(LogTimestamp.read(self.written[1].split(" ")[0]))).to(equal(self.written[1].split(" ")[0]))

    with context("with a line written to it while its folder is not there"):
        with before.each:
            self.missing = CappedLogFile(self.path.parent / "gone" / "server.log")
            self.missing.write_line("stopping the hook daemon, pid 4242 on port 47900: its checkout closed")

        # A stop as a worktree closes must not make a folder inside the worktree being removed.
        with it("should make no folder for it"):
            expect(self.missing.path.parent.exists()).to(equal(False))
