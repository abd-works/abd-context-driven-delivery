"""The board's tools as specs call them: a project with a sessions folder whose board tools run on a ProjectToolsets,
and the examples the board tools specs share."""
from __future__ import annotations

import json
import os
import shutil
import time
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar
from unittest.mock import PropertyMock, patch


from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

from harness.installation.data_class import data_of  # noqa: E402
from space.kanban.session_board_examples import saved_graph, saved_practice  # noqa: E402
from space.kanban.progress_cache import PROGRESS_CACHES  # noqa: E402
from space.kanban.story_test import progress_in  # noqa: E402
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest  # noqa: E402
from harness.apps.app import AppServer  # noqa: E402
from harness.graph.put_off_reads import PutOffReads  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.files.working_copy_files import WORKING_COPY_FILES  # noqa: E402
from space.session.sessions import SERVED_SESSIONS  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402
from space.work_state import WorkState  # noqa: E402

T = TypeVar("T")

TOOLSETS = (
    "space.kanban.board:Board",
    "space.kanban.board:Stage",
    "space.kanban.ticket:Ticket",
    "space.kanban.ticket:FidelityProgress",
    "space.kanban.backlog_item:BacklogItem",
    "space.session.session:Session",
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:PracticeSessionOutput",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
)


def session_file_of(ticket: str) -> str:
    """The session.json of ticket, as a path from the project: how the session tools name a ticket's session."""
    return f".sessions/{ticket}/session.json"


def reports_of(ticket: dict) -> dict[str, str]:
    """Each fidelity's latest report on a ticket's JSON, by its slug, leaving out the fidelities with none."""
    return {progress["fidelity"]["slug"]: progress["report_file"] for progress in ticket["progress"] if progress["report_file"]}


def violation_counts_of(ticket: dict) -> dict[str, int]:
    """How many violations each fidelity's latest report names on a ticket's JSON, leaving out the ones with none."""
    return {progress["fidelity"]["slug"]: progress["violation_count"] for progress in ticket["progress"] if progress["violation_count"]}


def next_action_of(ticket: dict) -> str:
    """The action Run next sends on a ticket's JSON: its next fidelity's next action, none when it has no next fidelity."""
    return progress_in(ticket, ticket["next"]["fidelity"]["slug"])["next_action"] if ticket["next"] else ""
STAGE_COLUMNS = {"Discovery": 1, "Specification": 2, "Implementation": 3}

DISCOVERY_DONE = [
    line
    for practice, practice_class, fidelity in (
        ("stories", "Stories", "story_map"), ("ddd", "Ddd", "bounded_context"), ("ux", "Ux", "ia"),
        ("clean_engineering", "CleanEngineering", "modules"), ("bdd", "Bdd", "behavior"),
    )
    for line in (
        f"2026-10-31T01:00:00Z generate /work {practice} {fidelity} markdown {practice} no-chat",
        f"2026-10-31T01:00:01Z validate {practice_class} {fidelity} no-chat",
    )
]
CHECKED_GRAPH = saved_graph(
    saved_practice("clean_engineering", "node-1", "docs/map.md", 12, ("domain-nouns-only", "Name the story with a verb"), ("domain-nouns-only", "Name the epic with a verb")),
    saved_practice("stories", "node-2", "docs/other.md", 3, ("actor-named-in-step", "Name the actor")),
)
STORY_MAP_GRAPH = saved_graph(saved_practice("stories", "node-1", "docs/map.md", 12, ("verb-noun-format", "Name the story with a verb"), ("verb-noun-format", "Name the epic with a verb")))
# A report as validate saves it, with the judgment the validating agent added: a rule the graph already hit, a failed rule
# with two findings in the map and one in its drawio, and a rule with one finding followed by a list of passing rules.
JUDGED_REPORT = """# Graph rule validation

## Judgment — `docs/map.md`

| Rule | Verdict |
|---|---|
| verb-noun-format | **Fail** (graph rule) |

### `verb-noun-format` — Fail
Graph rule: the story at line 12 opens with a noun.

### `do-not-invent-requirements` — Fail
- map.md:7 `Open Board`: no source names the board command.
- map.md:9 `Close Board`: invented.

### `story-name-captures-system-mechanic` — Fail
- map.md:3 `Do Stuff` does not say what it does.

**Passes:**
- verb-noun-format: every name is a verb and a noun.

## Judgment — `docs/map.drawio`

### `do-not-invent-requirements` — Fail
- map.drawio:2 `Open Board`: no source names the board command.

### Passes
Everything else.
"""

# The files JUDGED_REPORT's judgment reads, which a project holding that report holds: a finding in a file deleted since
# is no longer counted.
JUDGED_FILES = ("docs/map.md", "docs/map.drawio")


def write_judged_files(root: Path) -> None:
    """Each of JUDGED_FILES under root that is not there yet, twenty lines long, so every finding's line is in it."""
    for name in JUDGED_FILES:
        judged = root / name
        if not judged.exists():
            judged.parent.mkdir(parents=True, exist_ok=True)
            judged.write_text("".join(f"line {number}\n" for number in range(1, 21)), encoding="utf-8")


# One hit each on a story map rule and a scenarios rule.
WHOLE_STORIES_GRAPH = saved_graph(saved_practice("stories", "node-1", "docs/map.md", 12, ("verb-noun-format", "Name the story with a verb"), ("plain-english-gwt-steps", "Write the step in plain English")))


class ProjectTools:
    """A project with a sessions folder, and the board's tools called through the MCP server. The server's tools are
    enrolled once for every project a spec makes, as the cdd server enrols them once for its checkout: each call names
    its project, as a chat's request does, so no project's board is read for another's."""

    _started: ProjectToolsets | None = None

    @classmethod
    def started_server(cls) -> ProjectToolsets:
        """The MCP server with the board's toolsets enrolled, started the first time a project asks."""
        if cls._started is None:
            cls._started = ProjectToolsets()
            cls._started.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        return cls._started

    # The one project a spec file's examples share: made once, and put back to the files it was made with for each.
    _shared: ProjectTools | None = None

    @classmethod
    def fresh(cls) -> ProjectTools:
        """The file's shared project, holding only its empty sessions and git folders: making a project for each
        example, and building again the sessions and practices a first board read of a new project builds, took most
        of a board spec's time. ``close_shared`` in an ``after.all`` removes it."""
        if cls._shared is None:
            cls._shared = cls()
            # An ``after.each``'s ``OPEN_PROJECTS.close_all()`` closes each example's own projects, not the shared one.
            OPEN_PROJECTS.closed(cls._shared._project)
        else:
            cls._shared.put_back()
        return cls._shared

    @classmethod
    def close_shared(cls) -> None:
        """Remove the file's shared project, when its examples are done with it."""
        if cls._shared is not None:
            cls._shared.close()
            cls._shared = None

    def __init__(self) -> None:
        self._project = ThrowawayProject()
        self.root = self._project.root
        # No chat checks in from a spec's project: the board reads the chats folder named for it, which is not there,
        # rather than the person's own, whose every chat a board read would open. Nor does an app's server answer: the
        # board sends each practice's editor app, and a read probes no real port. ``close`` or ``patch.stopall`` undoes both.
        self._patches = [
            patch.dict(os.environ, {"CDD_CHATS_FOLDER": str(self._project.folder / "no-chats")}),
            patch.object(AppServer, "port", new_callable=PropertyMock, return_value=None),
        ]
        for each in self._patches:
            each.start()
        self.sessions = self.root / ".sessions"
        self.sessions.mkdir()
        (self.root / ".git").mkdir()
        self.server = self.started_server()

    def close(self) -> None:
        """Remove the project and undo its patches, for a project a spec made once in a ``before.all``."""
        for each in reversed(self._patches):
            try:
                each.stop()
            except RuntimeError:
                pass  # already stopped by ``patch.stopall``
        self._project.close()

    def put_back(self) -> None:
        """Put the project back as it was made, with empty sessions and git folders and no session open in it, and its
        patches started again, since an ``after.each``'s ``patch.stopall`` stopped them. The progress caches this
        process holds for it are let go first, so no write one left waiting lands in the next example's sessions, and
        every file listing is made again, since an example writes its files without telling the server. The sessions
        held for it stay held, as the cdd server keeps them while tickets come and go: each reads its files again on
        the next answer."""
        PROGRESS_CACHES.forget_under(self.root)
        for each in self.root.iterdir():
            if each.is_dir():
                shutil.rmtree(each)
            else:
                each.unlink()
        self.sessions.mkdir()
        (self.root / ".git").mkdir()
        WorkState(self.root).session = ""
        os.environ["CDD_PROJECT"] = str(self.root)
        WORKING_COPY_FILES.changed()
        for each in self._patches:
            each.stop()
            each.start()

    @classmethod
    def answer_of(cls, build: Callable[[ProjectTools], T]) -> T:
        """What build answers on the file's shared project, put back first: a ``before.all`` reads the board once for
        every example of a context that only looks at what came back."""
        return build(cls.fresh())

    @classmethod
    def answer_of_new(cls, build: Callable[[ProjectTools], T]) -> T:
        """What build answers on a new project of its own, made and removed at once, for a context that counts what the
        first calls in a project build."""
        project = cls()
        try:
            return build(project)
        finally:
            project.close()

    def read_into_graph(self, ticket: str, files: list[str]) -> None:
        """Have the graph of ticket's session read files, by their paths from the project."""
        SERVED_SESSIONS.of_project(self.root).named(ticket).graph.reads.refresh([str(self.root / file) for file in files], apart=False, checks=False)

    def put_off_reads(self, ticket: str) -> PutOffReads:
        """The reads the graph of ticket's session put off until a call was answered."""
        return SERVED_SESSIONS.of_project(self.root).named(ticket).graph.reads.put_off

    def ticket(self, name: str, *log_lines: str, **fields) -> Path:
        folder = self.sessions / name
        folder.mkdir()
        (folder / "session.json").write_text(json.dumps({"name": name, **fields}), encoding="utf-8")
        (folder / "session.log").write_text("".join(f"{line}\n" for line in log_lines), encoding="utf-8")
        return folder

    def report(self, ticket: str, name: str, graph: dict | None = None) -> None:
        """A validation report of ticket called name, with graph saved beside it, and each file the graph's violations
        name written under the project, as a validate finds them: a report's violations in a file deleted since are no
        longer counted."""
        reports = self.sessions / ticket / "validation-reports"
        reports.mkdir(exist_ok=True)
        (reports / f"{name}.md").write_text("# Graph rule validation\n", encoding="utf-8")
        if graph:
            self.save_graph(reports / f"{name}.json", graph)

    def save_graph(self, path: Path, graph: dict) -> None:
        """graph saved at path, beside its report, with each file its violations name written under the project when it
        is not there yet, as a validate finds them: a report's violations in a file deleted since are no longer counted."""
        path.write_text(json.dumps(graph), encoding="utf-8")
        for practice in graph.get("practices", {}).values():
            for violation in practice.get("violations", []):
                named = self.root / violation["location"]
                if not named.exists():
                    named.parent.mkdir(parents=True, exist_ok=True)
                    named.write_text("# Named by a validation report\n", encoding="utf-8")

    def backlog_item(self, file_name: str, heading: str) -> None:
        folder = self.sessions / "_backlog"
        folder.mkdir(exist_ok=True)
        (folder / file_name).write_text(f"# {heading}\n\nAn idea.\n", encoding="utf-8")

    def call(self, tool: str, **arguments):
        result = self.server.answer(tool, ToolCall(arguments, self.root.resolve(), ToolRequest(tool=tool)))
        return json.loads(json.dumps(result, default=data_of))

    def call_from_chat(self, tool: str, **arguments):
        """tool's answer to a call as a chat's page sends it, which the cdd server answers: a graph build it asks for
        runs in a worker process, and a read the graph can put off is put off until it has answered."""
        call = ToolCall(arguments, self.root.resolve(), ToolRequest(tool=tool, answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            result = self.server.answer(tool, call)
        return json.loads(json.dumps(result, default=data_of))

    def column(self, name: str) -> dict:
        return column_of(self.call("board.show"), name)

    def tickets_in(self, name: str) -> list:
        return ticket_names_in(self.call("board.show"), name)

    def ticket_json(self, name: str) -> dict:
        return ticket_of(self.call("board.show"), name)


def column_of(board: dict, name: str) -> dict:
    """The column called name on a board.show answer."""
    return next(column for column in board["columns"] if column["name"] == name)


def ticket_names_in(board: dict, name: str) -> list[str]:
    """The name of every ticket in the column called name on a board.show answer, in progress, done, or neither."""
    column = column_of(board, name)
    return [ticket["name"] for key in ("in_progress", "done", "tickets") for ticket in column.get(key, [])]


def ticket_of(board: dict, name: str) -> dict:
    """The ticket called name, sent whole, on a board.show answer."""
    return next(ticket for column in board["columns"] for key in ("in_progress", "done", "tickets")
                for ticket in column.get(key, []) if ticket["name"] == name)


def sign_up(project: ProjectTools, *log_lines: str) -> None:
    """A ticket called sign-up whose session log holds log_lines."""
    project.ticket("sign-up", *log_lines, title="Sign up")


def files_listed_under_workpath(modules: int, parts_per_module: int) -> tuple[int, float, float, int]:
    """ticket.files_under_workpath asked twice from sign-up's chat, on a workpath holding modules folders of code, each with
    parts_per_module parts, each part with its spec, and a module card: how many files the second listing named, the
    seconds each listing took, and how many reads of code the graph put off."""
    def listed(project: ProjectTools) -> tuple[int, float, float, int]:
        sign_up(project)
        for module in range(modules):
            folder = project.root / "src" / f"module_{module}"
            (folder / ".context").mkdir(parents=True)
            (folder / ".context" / "module-context.md").write_text("# Module\n", encoding="utf-8")
            for number in range(parts_per_module):
                (folder / f"part_{number}.py").write_text("class Part:\n    pass\n", encoding="utf-8")
                (folder / f"part_{number}_spec.py").write_text("from mamba import description\n", encoding="utf-8")
        # Listed as a chat's call, which the cdd server answers. A read the graph puts off, in a worker process, is stood
        # in for, so only the listings are timed and no process starts.
        with patch.object(PutOffReads, "_start", lambda reads: None):
            started = time.perf_counter()
            project.call_from_chat("ticket.files_under_workpath", ticket="sign-up")
            first = time.perf_counter() - started
            started = time.perf_counter()
            entries = project.call_from_chat("ticket.files_under_workpath", ticket="sign-up")
            again = time.perf_counter() - started
            put_off = len(project.put_off_reads("sign-up").waiting)
        return len(entries), first, again, put_off

    return ProjectTools.answer_of(listed)
