"""The reads the Graph app's page sends again, made against a real session's graph: building it takes seconds, so these
examples are heavy. Which reads the page sends again is written by the install from the @idempotent marks
(cdd-repeatable-routes.ts, language_adapter_spec.py)."""
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue, which a ticket's stage reads
import cdd_guidance.patterns  # noqa: F401 - registers the patterns a session overlays on its graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.installation.data_class import data_of
from harness.process.lock_file import LockFile
from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.guidance_presses import choose

DESK_FILE = "work/kanban/desk.py"
DESK_TEXT = "class Desk:\n    def open(self) -> None:\n        self.close()\n\n    def close(self) -> None:\n        return None\n"
# How long a writer of the session's graph waits for its lock after the page's read is answered: a save the read set
# going in the background lets go within it, and a read that kept the lock would keep the writer waiting past it.
WRITER_WAIT_SECONDS = 2.0


def _session_with_desk():
    """A session working in work/, whose kanban folder holds one code file, with only Clean Engineering on, at the
    Implementation stage, so a read of the file's rules and folds reads the session's graph."""
    repo = Path(SPEC_FOLDERS.made())
    (repo / ".git").mkdir()
    (repo / "work" / "kanban").mkdir(parents=True)
    (repo / DESK_FILE).write_text(DESK_TEXT, encoding="utf-8")
    Sessions(repo).switch("page-reads", repo / "work", create=True)
    session = Sessions(repo).current()
    for practice in session.practices.every:
        if practice.name != "clean_engineering":
            practice.enable(False)
    choose(session, ["implementation"], None)
    return session

with description("the reads the Graph app's page sends again when they get no answer") as self:
    # The page sends session.file again when it gets no answer, so each send must let go of the session's graph once it
    # is answered: a read that kept the graph's lock would hold every edit of the session back behind the page's resends.
    with context("with the file the page shows sent twice, with its rules and folds"):
        with before.all:
            self.home = ExampleHome()
            session = _session_with_desk()
            self.writer_took = []
            for _ in range(2):
                data_of(session.file(DESK_FILE, rules=True, folds=True))
                writer = LockFile(session.session_graph.saved_file.with_name(f"{session.session_graph.saved_file.name}.lock"), WRITER_WAIT_SECONDS)
                writer.claim()
                self.writer_took.append(writer.is_held)
                writer.release()

        with after.all:
            self.home.close()

        with it("should let a writer of the session's graph take its lock after each send"):
            expect(self.writer_took).to(equal([True, True]))
