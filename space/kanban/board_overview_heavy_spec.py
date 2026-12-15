"""Heavy spec: board.overview on this repository's own board, copied into a git project of its own, timed warm against
the budget that keeps the chat bar's and the kanban's reads from holding the cdd server's one interpreter (#208).
Kept apart from kanban_tools_spec.py because it copies every session's record and log, megabytes of them."""
import json
import shutil
import statistics
import subprocess
import time
from pathlib import Path

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

from harness.agent_tools.chat_pointer import ChatPointer  # noqa: E402
from harness.agent_tools.tool_call import ToolCall, ToolRequest  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from space.kanban.board_tools_examples import ProjectTools  # noqa: E402
from space.session.session_log import PARSED_LOGS  # noqa: E402

# This repository's sessions folder, whose board the spec copies.
REPOSITORY_SESSIONS = Path(__file__).resolve().parents[2] / ".sessions"
# What the board reads of each session: its record and its log, kept in its own folder or one level down, as a closed
# session's is in _complete.
BOARD_FILES = ("session.json", "session.log")
# How long a warm board.overview may take: the chat bar and the kanban read it, and every call waits behind it on the
# cdd server's one interpreter. It took 10 to 28 seconds on the live server (#208), and some 340 ms here, reading main's
# whole four-megabyte log again after each line appended to it.
OVERVIEW_BUDGET_SECONDS = 0.1
# How many warm reads are timed, each after a line was appended to main's log as every tool call appends one.
WARM_READS = 5
# The chat the overview is read for, as the chat bar reads it.
CHAT = "board-overview-heavy-spec"


def copy_of_this_board(project: ProjectTools) -> None:
    """This repository's board copied into project, made a git repository with one commit: every session's record, log
    and idea file, the Backlog, and the board's own file."""
    shutil.rmtree(project.root / ".git")
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project.root, check=True)
    (project.root / "README.md").write_text("A copy of a board.\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=project.root, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "start"], cwd=project.root, check=True)
    for path in REPOSITORY_SESSIONS.rglob("*"):
        if path.is_file() and is_read_by_the_board(path.relative_to(REPOSITORY_SESSIONS)):
            copied = project.sessions / path.relative_to(REPOSITORY_SESSIONS)
            copied.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copied)


def is_read_by_the_board(relative: Path) -> bool:
    """Whether the board reads the file at relative in a sessions folder: a session's record, log or idea file, the
    Backlog, or the board's own file."""
    if relative.parts[0] == "_backlog" or relative.as_posix() == "_board.json":
        return True
    if relative.name in BOARD_FILES:
        return len(relative.parts) <= 3
    return relative.suffix == ".md" and relative.parent.name == relative.stem


def overview(project: ProjectTools) -> str:
    """board.overview as the chat bar reads it for its chat, written out as the answer is sent."""
    call = ToolCall({}, project.root.resolve(), ToolRequest(tool="board.overview", chat=ChatPointer(CHAT)))
    return json.dumps(project.server.answer("board.overview", call), default=data_of)


def append_a_line(project: ProjectTools) -> None:
    """A line appended to main's log, as each tool call appends one."""
    log = project.sessions / "main" / "session.log"
    log.write_bytes(log.read_bytes() + b"2026-12-12T00:00:00Z note the board read again no-chat\n")


with description("the board's overview") as self:
    with context("of this repository's board"):
        with before.all:
            self.project = ProjectTools()
            copy_of_this_board(self.project)
            overview(self.project)
            seconds = []
            for _ in range(WARM_READS):
                append_a_line(self.project)
                started = time.perf_counter()
                self.warm = overview(self.project)
                seconds.append(time.perf_counter() - started)
            self.seconds = statistics.median(seconds)
            PARSED_LOGS.forget()
            self.afresh = overview(self.project)

        with after.all:
            self.project.close()

        with it("should answer warm within its budget, after main's log grew by a line"):
            expect(self.seconds).to(be_below(OVERVIEW_BUDGET_SECONDS))

        with it("should answer as a read of every log afresh does"):
            expect(json.loads(self.warm)).to(equal(json.loads(self.afresh)))
