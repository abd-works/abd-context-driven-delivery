"""How long a graph's kept worker runs, counted as processes this process started (card 8cb4fcca706d): a run of the
story test write_node_edit_to_markdown kept 53 ``graph_worker --kept`` processes at once, about 2.6 GB, one for each
example's throwaway project, since a session let go of stopped its graph's put-off reads and left its worker running
until the collector reached the graph or the process ended. A session let go of ends its graph's worker, a server
stopping ends every worker it started, and one graph never has two workers at once."""

import json
import os
import subprocess
import sys
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import ToolCall
from harness.agent_tools.worker_process import KEPT_WORKER_FLAG, WORKER_PROCESSES
from harness.graph.graph import Graph
from space.session import Sessions
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

_SESSION = "kept-workers"
_CODE = "shop/cart.py"
_PROJECTS = 3
_REFRESHES = 3


def _kept_workers() -> int:
    """How many kept graph workers this process started that still run: its own child processes whose command line
    runs ``harness.graph.graph_worker --kept``. A venv's python.exe on Windows starts the interpreter as a child of its
    own, which a stop ends with it, so only this process's own children are counted, one for each worker."""
    own = os.getpid()
    if sys.platform == "win32":
        listed = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"Get-CimInstance Win32_Process -Filter 'ParentProcessId={own}' | Select-Object ProcessId, CommandLine | ConvertTo-Json -Compress"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        found = json.loads(listed) if listed else []
        commands = [entry.get("CommandLine") or "" for entry in (found if isinstance(found, list) else [found])]
    else:
        listed = subprocess.run(["ps", "-o", "ppid=,args=", "-e"], capture_output=True, text=True, check=True).stdout
        commands = [line.split(None, 1)[1] for line in listed.splitlines() if line.split() and line.split()[0] == str(own)]
    return sum(1 for command in commands if "harness.graph.graph_worker" in command and KEPT_WORKER_FLAG in command)


def _project() -> ThrowawayProject:
    """A throwaway project holding one class, whose open session works on Clean Engineering alone."""
    project = ThrowawayProject()
    (project.root / ".git").mkdir()
    session = project.root / ".sessions" / _SESSION
    session.mkdir(parents=True)
    (session / "session.json").write_text(json.dumps({"name": _SESSION}), encoding="utf-8")
    (project.root / _CODE).parent.mkdir(parents=True)
    (project.root / _CODE).write_text("class Cart:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    sessions = Sessions.of_project(project.root)
    sessions.switch(_SESSION, project.root, create=True)
    for key, practice in sessions.current().own_practices.items():
        if key != "clean_engineering":
            practice.enable(False)
    return project


def _built_apart(project: ThrowawayProject) -> Graph:
    """The project's session graph, refreshed in its kept worker as a call the cdd server answers for a chat is."""
    graph = ToolCall({}, project.root).session.graph
    graph.reads.refresh([str(project.root / _CODE)], apart=True)
    return graph


with description("the kept worker of a graph's builds") as self:
    with context("for each example of a run, a throwaway project whose session's graph was built in its kept worker"):
        with before.all:
            self.while_open = []
            for _ in range(_PROJECTS):
                project = _project()
                _built_apart(project)
                self.while_open.append(_kept_workers())
                project.close()
            self.after_run = _kept_workers()

        with it("runs only while the example's project is open, one worker at a time"):
            expect(self.while_open).to(equal([1] * _PROJECTS))

        with it("leaves no kept worker running once every project is closed"):
            expect(self.after_run).to(equal(0))

    with context("for one graph built in its worker again and again"):
        with before.all:
            self.project = _project()
            graph = _built_apart(self.project)
            self.counts = []
            for number in range(_REFRESHES):
                (self.project.root / _CODE).write_text(f"class Cart{number}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
                graph.reads.refresh([str(self.project.root / _CODE)], apart=True)
                self.counts.append(_kept_workers())
            self.generation = graph.build._worker.generation

        with after.all:
            OPEN_PROJECTS.close_all()

        with it("runs one kept worker for the graph"):
            expect(self.counts).to(equal([1] * _REFRESHES))

        with it("starts that worker once"):
            expect(self.generation).to(equal(1))

    with context("when the cdd server stops, with projects still open whose graphs were built in their workers"):
        with before.all:
            self.projects = [_project() for _ in range(2)]
            for project in self.projects:
                _built_apart(project)
            self.before_stop = _kept_workers()
            WORKER_PROCESSES.stop_every()
            self.after_stop = _kept_workers()

        with after.all:
            OPEN_PROJECTS.close_all()

        with it("ran a kept worker for each open project's graph"):
            expect(self.before_stop).to(equal(2))

        with it("leaves no kept worker running"):
            expect(self.after_stop).to(equal(0))
