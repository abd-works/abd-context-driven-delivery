"""A cdd server killed for real between two files of one edit, as the system kills one out of memory: the next server takes
the edit back as it opens the project (card 9e638dacde0f; edit_taken_back_spec.py has each case, with the kill made of a
copy of the project)."""

import subprocess
import sys
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
_FILES = {
    "work/job.py": "class Job:\n    def run(self) -> None:\n        pass\n",
    "use/first.py": "from work.job import Job\n\n\ndef first(job: Job) -> None:\n    job.run()\n",
    "use/second.py": "from work.job import Job\n\n\ndef second(job: Job) -> None:\n    job.run()\n",
    "work/.context/work-model.md": "# work\n\n## Job\n\n------\n----\n+ run(): None\n",
}
# The server: it renames the class in the project at the folder it is given, and stops before the third file it writes.
_SERVER = """
import sys, time
from pathlib import Path
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject

project = EditedProject(FILES).copied(Path(sys.argv[1]))
texts = project.graph.file_texts
write_once, written = texts._written_once, []

def stopped_at_the_third(path, lines):
    if len(written) == 2:
        print("halfway", flush=True)
        time.sleep(60)
    written.append(path)
    write_once(path, lines)

texts._written_once = stopped_at_the_third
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
        next_server = EditedProject.opened_at(self.root, list(_FILES))
        self.logged = next_server.operations_logged
        self.texts = next_server.texts

    with after.all:
        projects_closed()

    with it("should have left two of its files written"):
        expect((self.said, len(self.left))).to(equal(("halfway", 2)))

    with it("should have every file as before the edit, and no change of it, once the next server opened the project"):
        expect((self.texts, self.logged)).to(equal((_FILES, [])))
