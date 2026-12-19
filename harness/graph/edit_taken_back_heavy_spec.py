"""A cdd server killed for real between two files of one edit, as the system kills one out of memory: the next server
finishes the edit from the change log as it reads the graph, writing it in each file it never reached (GitHub #303;
edit_taken_back_spec.py has each case, with the kill made of a copy of the project)."""

import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from space.session.session_graph import SessionGraph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
_FILES = {
    "work/job.py": "class Job:\n    def run(self) -> None:\n        pass\n",
    "use/first.py": "from work.job import Job\n\n\ndef first(job: Job) -> None:\n    job.run()\n",
    "use/second.py": "from work.job import Job\n\n\ndef second(job: Job) -> None:\n    job.run()\n",
    "work/.context/work-model.md": "# work\n\n## Job\n\n------\n----\n+ run(): None\n",
}
_RENAMED = {file: text.replace("Job", "Task") for file, text in _FILES.items()}
# The server: it renames the class in the project at the folder it is given, and stops before the third file of the
# project it puts on disk. Code files are held for the end of the edit and put on disk together, so the stop is where a
# file's text is swapped in (FileTexts._swapped_in), never where the edit first writes it.
_SERVER = """
import sys, time
from pathlib import Path
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject

project = EditedProject(FILES).copied(Path(sys.argv[1]))
texts = project.graph.file_texts
swapped_in, on_disk = texts._swapped_in, []

def stopped_at_the_third(path, text, tried_once):
    if ".sessions" not in Path(path).parts:
        if len(on_disk) == 2:
            print("halfway", flush=True)
            time.sleep(60)
        on_disk.append(path)
    swapped_in(path, text, tried_once)

texts._swapped_in = stopped_at_the_third
project.call("ooad-class.rename", file="work/job.py", read_path="work/job", name="Task")
"""


with description("a cdd server killed between two files of one edit"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        server = subprocess.Popen([sys.executable, "-c", _SERVER.replace("FILES)", f"{_FILES!r})"), str(self.root)], cwd=_REPOSITORY, stdout=subprocess.PIPE, text=True)
        self.said = server.stdout.readline().strip()
        server.kill()
        server.wait()
        self.left = [file for file, text in _FILES.items() if (self.root / file).read_text(encoding="utf-8") != text]
        next_server, self.told = EditedProject.opened_at(self.root, list(_FILES)), []
        with patch.object(SessionGraph, "_told", lambda _, said, context, chat="": self.told.append(said)):
            next_server.call("ooad-class.show", file="work/job.py", read_path="work/task")
        self.logged = next_server.operations_logged
        self.texts = next_server.texts

    with after.all:
        projects_closed()

    with it("should have left two of its files written"):
        expect((self.said, len(self.left))).to(equal(("halfway", 2)))

    with it("should finish the edit in every file once the next server read the graph"):
        expect(self.texts).to(equal(_RENAMED))

    with it("should keep its change in the change log"):
        expect(self.logged).to(equal(["rename"]))

    with it("should tell the chat, in one line, that it is finished from the change log"):
        expect((len(self.told), self.told[0].count("\n") if self.told else -1)).to(equal((1, 0)))
        expect(self.told[0]).to(contain("finished from the change log"))
