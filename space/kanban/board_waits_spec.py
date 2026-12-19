"""A board a page waits on: Board.show_after answers as soon as what the board is read from changes, in place of the
CDD Kanban reading board.show every two seconds (card 3950cfa1e48b; model: space/kanban/.context/kanban-model.md)."""
import json
import os
import threading
import time
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.actions  # noqa: E402,F401 - registers the actions each stage's steps come from, as the cdd server does
from space.kanban.board import Board  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402


def _project_with_a_ticket() -> Path:
    """A project whose board holds one work session, pet-visits, and one idea in its Backlog."""
    project = ThrowawayProject()
    patch.dict(os.environ, {"CDD_CHATS_FOLDER": str(project.folder / "no-chats")}).start()
    folder = project.root / ".sessions" / "pet-visits"
    folder.mkdir(parents=True)
    (folder / "session.json").write_text(json.dumps({"name": "pet-visits"}), encoding="utf-8")
    (folder / "session.log").write_text("2026-10-31T01:00:00Z generate story_map\n", encoding="utf-8")
    backlog = project.root / ".sessions" / "_backlog"
    backlog.mkdir()
    (backlog / "pet-photos.md").write_text("# Pet photos\n\nAn idea.\n", encoding="utf-8")
    return project.root


with description("a board a page waits on") as self:
    with before.all:
        self.project = _project_with_a_ticket()
        self.read = Board.load(self.project).show().version

    with after.all:
        OPEN_PROJECTS.close_all()
        patch.stopall()

    with it("should say what it reads as"):
        expect(self.read != 0).to(equal(True))

    with it("should read as it did while nothing it is read from changed"):
        expect(Board.load(self.project).version).to(equal(self.read))

    with context("unchanged since the page read it"):
        with it("should answer it unchanged once the wait ends"):
            started = time.monotonic()
            answered = Board.load(self.project).show_after(self.read, wait_seconds=0.05)
            expect([answered.version, time.monotonic() - started >= 0.05]).to(equal([self.read, True]))

    with context("with a ticket's log written since the page read it"):
        with it("should answer at once"):
            read = Board.load(self.project).version
            with open(self.project / ".sessions" / "pet-visits" / "session.log", "a", encoding="utf-8") as log:
                log.write("2026-10-31T02:00:00Z validate story_map\n")
            started = time.monotonic()
            answered = Board.load(self.project).show_after(read, wait_seconds=5)
            expect([time.monotonic() - started < 1, answered.version != read]).to(equal([True, True]))

    with context("with an idea added to the Backlog since the page read it"):
        with it("should answer at once with that idea on the board"):
            read = Board.load(self.project).version
            (self.project / ".sessions" / "_backlog" / "pet-names.md").write_text("# Pet names\n\nAn idea.\n", encoding="utf-8")
            started = time.monotonic()
            answered = Board.load(self.project).show_after(read, wait_seconds=5)
            expect([time.monotonic() - started < 1, "Pet names" in [item.title for item in answered.backlog_items]]).to(equal([True, True]))

    # Every Kanban tool that writes wakes the waits at once, rather than leaving them to the next look a second on.
    with context("with a stage's limit set by a tool while the page waits"):
        with it("should answer as soon as the tool has written it"):
            read = Board.load(self.project).version
            answers: list = []
            waiting = threading.Thread(target=lambda: answers.append(Board.load(self.project).show_after(read, wait_seconds=5)))
            started = time.monotonic()
            waiting.start()
            time.sleep(0.02)
            Board.load(self.project).stage("Discovery").set_wip_limit(7)
            waiting.join(5)
            expect([time.monotonic() - started < 0.5, bool(answers) and answers[0].version != read]).to(equal([True, True]))
