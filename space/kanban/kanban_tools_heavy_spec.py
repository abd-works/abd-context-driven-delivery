"""Heavy spec: the board's file listing on a workpath of a few thousand files, timed against the budget that keeps other
chats' calls on the cdd server from waiting behind it. Kept apart from kanban_tools_spec.py, which lists ten files the
same way, because writing the files alone takes seconds."""
from pathlib import Path
from unittest.mock import patch

from expects import be_above_or_equal, be_below, expect
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

from space.kanban.board_tools_examples import files_listed_under_workpath  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

# A session folder of a few thousand files: modules of code, each part with its spec, and a module card.
WORKPATH_FILES_MODULES = 40
WORKPATH_FILES_PER_MODULE = 25
# How long files_under_workpath asked again may hold the server over those files: every fidelity asked the disk for each code
# file's real path, and its project's, again for each file, which took some 12 seconds here on a quiet machine; finding
# each once takes under 2 there, and about 7 under the unit tier's eight parallel processes.
WORKPATH_FILES_BUDGET_SECONDS = 10.0


with description("the board tools") as self:
    with after.each:
        OPEN_PROJECTS.close_all()
        patch.stopall()

    with context("with a ticket in Discovery"):
        # Reported 2026-12-02 (#116): files_under_workpath on a session working on the whole repository, some 6,000 files, held the
        # cdd server's one interpreter for half a minute, so other chats' calls, such as board.overview, timed out. Every
        # fidelity asked the file system for each code file's real path, and for its project's, again for each file.
        with context("with a few thousand files under its workpath"):
            with before.all:
                self.listed, self.first_seconds, self.seconds, self.put_off = files_listed_under_workpath(WORKPATH_FILES_MODULES, WORKPATH_FILES_PER_MODULE)

            with it("should list every file"):
                expect(self.listed).to(be_above_or_equal(WORKPATH_FILES_MODULES * (2 * WORKPATH_FILES_PER_MODULE + 1)))

            # Reported 2026-12-03 (card 153e13a46102): a chat's first listing read every code file the graph had not
            # read into it before answering, holding the chat's call for half a minute.
            with it("should answer the first listing within its time budget, never waiting on a read of the graph"):
                expect(self.first_seconds).to(be_below(WORKPATH_FILES_BUDGET_SECONDS))

            with it("should put off reading the code the graph has not read, to decide after answering which is a domain's"):
                expect(self.put_off).to(be_above_or_equal(WORKPATH_FILES_MODULES * WORKPATH_FILES_PER_MODULE))

            # The chat bar asks again on every change of the selection, so it is the answer asked again that is timed.
            with it("should answer again within its time budget, so other chats' calls on the server do not wait behind it"):
                expect(self.seconds).to(be_below(WORKPATH_FILES_BUDGET_SECONDS))
