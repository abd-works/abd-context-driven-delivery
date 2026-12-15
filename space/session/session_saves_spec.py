"""The saves that keep every ticket's record on main: queued, made on their own thread, and shown when git refuses."""

import shutil
import sys
import time
from pathlib import Path

from expects import contain, equal, expect, have_key, raise_error
from mamba import after, before, context, description, it

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from harness.git.git import RepoConnectError
from space.repo.mock_repo import MockGit, MockOrigin, MockRepo
from space.session.session_saves import DefaultBranchNotCheckedOut, SessionFileTooLarge, SessionSaves
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_WAIT_SECONDS = 20
# No settle: every example queues its one change before it waits, so nothing is left to gather into the commit.
_SETTLE_SECONDS = 0
# A limit every file a session folder holds of itself, such as its .gitignore, is well under.
_LARGEST_FILE_BYTES = 4096


def _until(condition, poll: float = 0.01) -> bool:
    deadline = time.monotonic() + _WAIT_SECONDS
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(poll)
    return False


def _ticket_folder(clone: Path) -> Path:
    folder = clone / ".sessions"
    (folder / "checkout-flow").mkdir(parents=True)
    (folder / "checkout-flow" / "session.json").write_text('{"stage": "Specification"}\n', encoding="utf-8")
    return folder


class _OriginThatMayRefuse(MockRepo):
    """A mocked clone whose origin refuses every push while ``refuses`` is set, as git does when origin is unreachable."""

    refuses = False

    def __init__(self, root: Path, held: MockGit) -> None:
        super().__init__(root, held)
        self.origin = _RefusingOrigin(self)


class _RefusingOrigin(MockOrigin):
    def push_upstream(self) -> None:
        if self._repo.refuses:
            raise RepoConnectError(f"Cannot connect git: git push -u origin main failed in {self._repo.root}: origin does not answer.")
        super().push_upstream()


# What the saves do with a change, on a repository held in memory: no example here depends on what git itself does.
with description("the saves of a repository's session folders on main"):
    with before.each:
        self.clone = Path(SPEC_FOLDERS.made(prefix="session-saves-")).resolve()
        (self.clone / "README.md").write_text("project\n", encoding="utf-8")
        self.held = MockGit(self.clone)
        self.held.make_clone()
        self.held.origin.add()
        self.folder = _ticket_folder(self.clone)
        self.repository = _OriginThatMayRefuse(self.clone, self.held)
        self.saves = SessionSaves(self.repository, self.folder, settle_seconds=_SETTLE_SECONDS)

    with after.each:
        shutil.rmtree(self.clone, ignore_errors=True)

    with context("that a ticket's change is queued"):
        with before.each:
            self.saves.later("sessions: checkout-flow move Specification")

        with it("should be committed on main"):
            expect(_until(lambda: self.held.branches.logs["main"][-1] == "sessions: checkout-flow move Specification")).to(equal(True))

    with context("that origin refuses the push"):
        with before.each:
            self.repository.refuses = True
            self.saves.later("sessions: checkout-flow move Specification")

        with it("should keep the failure, naming the change not saved"):
            _until(lambda: self.saves.failure is not None)
            expect(self.saves.failure.changes).to(equal(["sessions: checkout-flow move Specification"]))

        with context("that is saved again once origin answers"):
            with before.each:
                _until(lambda: self.saves.failure is not None)
                self.repository.refuses = False
                self.saves.retry()

            with it("should push the change"):
                expect(_until(lambda: self.held.origin.logs["main"][-1] == "sessions: checkout-flow move Specification")).to(equal(True))

            with it("should clear the failure"):
                expect(_until(lambda: self.saves.failure is None)).to(equal(True))

    with context("that the repository's own folder has another branch checked out"):
        with before.each:
            self.held.check_out(self.clone, "spike")
            self.saves.later("sessions: checkout-flow move Specification")
            _until(lambda: self.saves.failure is not None)

        # The saving thread looks again after each settle, which is none here, until main is checked out: left waiting,
        # it ran for the rest of the spec process and held the interpreter from every spec file after this one.
        with after.each:
            self.held.check_out(self.clone, "main")
            _until(lambda: self.saves.failure is None)

        with it("should say the change waits for main, naming the branch checked out"):
            expect(self.saves.failure.error).to(contain("spike"))

        with it("should name the change still waiting"):
            expect(self.saves.failure.changes).to(equal(["sessions: checkout-flow move Specification"]))

        with it("should refuse work that needs main saved before it goes on, naming the branch checked out"):
            expect(lambda: self.saves.now("sessions: open checkout-flow")).to(raise_error(DefaultBranchNotCheckedOut, contain("spike")))

        with context("that main is checked out there again"):
            with before.each:
                self.held.check_out(self.clone, "main")

            with it("should commit the change on main"):
                expect(_until(lambda: self.held.branches.logs["main"][-1] == "sessions: checkout-flow move Specification")).to(equal(True))

            with it("should clear what it said"):
                expect(_until(lambda: self.saves.failure is None)).to(equal(True))

    with context("that work needs main saved before it goes on"):
        with it("should be committed before the save returns"):
            self.saves.now("sessions: open checkout-flow")
            expect(self.held.branches.logs["main"][-1]).to(equal("sessions: open checkout-flow"))

    # A JSON file is written by staging its text beside it and renaming that over it, and a change holds a lock file
    # beside it; git must never add either, since the staged text is renamed away while git may be reading it.
    with context("that a JSON file in a session folder is being written as the save runs"):
        with before.each:
            ticket = self.folder / "checkout-flow"
            (ticket / "progress-cache.json.4242.17.tmp").write_text("{}\n", encoding="utf-8")
            (ticket / "notes.json.lock").write_text("", encoding="utf-8")
            self.saves.now("sessions: open checkout-flow")

        with it("should commit neither the staged text nor the lock file"):
            committed = [path for path in self.held.branches.trees["main"] if path.startswith(".sessions/checkout-flow/")]
            expect(committed).to(equal([".sessions/checkout-flow/session.json"]))

    # Card 2661a62a720f: a save committed main's 111 MB violation history, which GitHub refused, holding back every push
    # of main. Validate writes the history again on every run and only that machine's next validate reads it.
    with context("that a validate has written the session's violation history"):
        with before.each:
            (self.folder / "checkout-flow" / "violation-history.jsonl").write_text('{"event": "run"}\n', encoding="utf-8")
            self.saves.now("sessions: open checkout-flow")

        with it("should leave the history out of the commit"):
            expect(self.held.branches.trees["main"]).not_to(have_key(".sessions/checkout-flow/violation-history.jsonl"))

    with context("that a session folder holds a file larger than a save commits"):
        with before.each:
            self.saves = SessionSaves(self.repository, self.folder, settle_seconds=_SETTLE_SECONDS, largest_file_bytes=_LARGEST_FILE_BYTES)
            (self.folder / "checkout-flow" / "notes.md").write_text("n" * (_LARGEST_FILE_BYTES + 1), encoding="utf-8")

        with it("should refuse work that needs main saved, naming the file"):
            expect(lambda: self.saves.now("sessions: open checkout-flow")).to(raise_error(SessionFileTooLarge, contain(".sessions/checkout-flow/notes.md")))

        with context("that a ticket's change is queued"):
            with before.each:
                self.saves.later("sessions: checkout-flow move Specification")
                _until(lambda: self.saves.failure is not None)

            with it("should keep the failure, naming the file"):
                expect(self.saves.failure.error).to(contain(".sessions/checkout-flow/notes.md"))

            with it("should commit nothing on main"):
                expect(self.held.branches.logs["main"]).not_to(contain("sessions: checkout-flow move Specification"))

