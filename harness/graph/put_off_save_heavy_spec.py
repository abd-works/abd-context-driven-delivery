"""A graph's changes are written to its JSON file once they stop, not with every refresh (CDR 0005, the saving
amendment): another process that opens the file, as a restarted cdd server does, holds what the graph held, with the
files it read again kept in the file's manifest. These examples run real builds, a real build for a chat's call, and a
real second process that opens the file."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.spec_support import saved_by_names
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
_CLASSES = 4

# Another process that opens the graph saved in a folder the one way, by names, and opens every file, answering what
# it built to do so, each step's kind and the files its refreshes read, why it did not hold the saved graph (none when it
# did), and whether the graph it holds names the operation the last refresh read. A saved graph it cannot hold is opened
# by names (a names step), and opening every file then reads them all.
_OPENED_ELSEWHERE = r"""
import json, sys
from pathlib import Path
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices
folder = Path(sys.argv[1])
graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
steps, refreshed = [], []
build = graph.build.run
def counted(task, state=None):
    steps.append(task.step.value)
    if task.step.value == "refresh":
        refreshed.extend(Path(path).name for path in graph.scope.named or [])
    return build(task, state)
graph.build.run = counted
rebuilt = graph.load_json(folder)
graph.reads.open_files(sorted(path for path in folder.rglob("*.py")))
names = [node.name for node in graph.practices.named("clean_engineering").reading.in_graph.nodes()]
print(json.dumps({"rebuilt": None if rebuilt is None else str(rebuilt), "steps": steps, "refreshed": sorted(refreshed), "names": names}))
"""

# A process that opens a folder by names with every file opened, refreshes one file, and exits without asking for a
# save.
_EXITS_UNSAVED = r"""
import sys
from pathlib import Path
from harness.graph.graph import Graph
from harness.graph.spec_support import opened_whole
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices
folder = Path(sys.argv[1])
graph = opened_whole(Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"]), folder)
(folder / "src" / "item_3.py").write_text("class Item3:\n    def sold_at_exit(self):\n        return 3\n", encoding="utf-8")
graph.refresh([str(folder / "src" / "item_3.py")])
"""


def _working_copy() -> Path:
    folder = Path(SPEC_FOLDERS.made(prefix="put-off-save-"))
    (folder / "src").mkdir()
    for number in range(_CLASSES):
        _write(folder, f"src/item_{number}.py", f"class Item{number}:\n    pass\n")
    return folder


def _write(folder: Path, name: str, text: str) -> None:
    (folder / name).write_text(text, encoding="utf-8")


def _read_whole(folder: Path) -> Graph:
    """The Clean Engineering graph of folder opened by names with every file opened, then saved, as a server holds it."""
    return saved_by_names(folder, rules=False, practices=["clean_engineering"])


def _run(script: str, folder: Path) -> str:
    done = subprocess.run([sys.executable, "-c", script, str(folder)], capture_output=True, text=True, cwd=_REPOSITORY, check=True)
    return done.stdout.strip()


def _opened_elsewhere(folder: Path) -> dict:
    return json.loads(_run(_OPENED_ELSEWHERE, folder).splitlines()[-1])


def _saved_at(folder: Path) -> int:
    return (folder / ".context" / "graph.json").stat().st_mtime_ns


with description("a graph whose changes are written to its file once they stop"):

    with before.each:
        self.folder = _working_copy()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("refreshed three times in process, for no chat"):

        with before.each:
            self.graph = _read_whole(self.folder)
            self.written_at = _saved_at(self.folder)
            for number in range(3):
                _write(self.folder, "src/item_1.py", f"class Item1:\n    def sold_{number}(self):\n        return {number}\n")
                self.graph.refresh([str(self.folder / "src" / "item_1.py")])

        with it("should leave the file as the first save wrote it"):
            expect(_saved_at(self.folder)).to(equal(self.written_at))

        with context("then opened by another process before the save"):

            with before.each:
                self.opened = _opened_elsewhere(self.folder)

            with it("should read again the file the older graph's manifest keeps as it was"):
                expect(self.opened["steps"]).to(equal(["refresh"]))

        with context("then saved, and opened by another process"):

            with before.each:
                self.graph.reads.saving.wait_until_saved()
                self.opened = _opened_elsewhere(self.folder)

            with it("should hold the last refresh, reading nothing again"):
                expect((self.opened["steps"], "sold_2" in self.opened["names"])).to(equal(([], True)))

    with context("refreshed for a chat's call"):

        with before.each:
            self.graph = _read_whole(self.folder)
            self.written_at = _saved_at(self.folder)
            _write(self.folder, "src/item_2.py", "class Item2:\n    def sold(self):\n        return 2\n")
            with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                self.graph.refresh([str(self.folder / "src" / "item_2.py")])
            self.right_after = _saved_at(self.folder)
            self.opened = _opened_elsewhere(self.folder)

        with it("should answer the call without writing the file"):
            expect(self.right_after).to(equal(self.written_at))

        with it("should leave the file to another process, which opens the saved graph and reads only the changed file again"):
            opened = self.opened
            expect((opened["steps"], opened["refreshed"], opened["rebuilt"], "sold" in opened["names"])).to(equal((["refresh"], ["item_2.py"], None, True)))

    with context("refreshed by a process that exits without saving"):

        with before.each:
            _run(_EXITS_UNSAVED, self.folder)
            self.opened = _opened_elsewhere(self.folder)

        with it("should have written the refresh as the process exited"):
            expect((self.opened["steps"], "sold_at_exit" in self.opened["names"])).to(equal(([], True)))

        with it("should open the saved graph, opening no graph by names and saying no reason to drop it"):
            expect(("names" in self.opened["steps"], self.opened["rebuilt"])).to(equal((False, None)))
