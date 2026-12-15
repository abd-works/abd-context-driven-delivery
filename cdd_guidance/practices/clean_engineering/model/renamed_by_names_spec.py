"""An operation renamed by the first call of a session the cdd server just opened, whose graph holds only the names each
file declares. Every file the answer depends on is read first, so the call that reads nothing beforehand writes and names
the same lines as one on a graph that has read every file: each example here was renamed on an object of another class,
or left for a person to look at, because the file of that other class was not read yet (card e8ba6f4fecb3)."""

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_RUNS = "    def run(self) -> None:\n        pass\n"
_HEAD = "from work.job import Job\nfrom {folder}.trip import Trip\n\n\n"
# How a file uses an object of each class, in a folder of its own whose `trip.py` no other example has read.
_USES = {
    "given/use.py": "def used() -> None:\n    x = Job()\n    x.run()  # job\n    x = Trip()\n    x.run()\n",
    "checked/use.py": "def used(x) -> None:\n    if isinstance(x, Trip):\n        x.run()\n",
    "kept/use.py": "class Holder:\n    def __init__(self) -> None:\n        self.held = Job()\n\n    def swap(self) -> None:\n        self.held = Trip()\n\n    def go(self) -> None:\n        self.held.run()  # left\n",
    "setups/use_spec.py": """from mamba import before, context, description, it

with description("a job"):
    with before.all:
        self.kept = Job()
        self.kept.run()  # job

    with context("then a trip"):
        with before.all:
            self.kept = Trip()

        with it("should run"):
            self.kept.run()

    with context("then what the code does not say"):
        with before.all:
            self.kept = odd()

        with it("should run"):
            self.kept.run()  # left
""",
}
_PROTOCOL = "from typing import Protocol\n\n\nclass Runs(Protocol):\n    def run(self) -> None: ...  # left\n\n    def stop(self) -> None: ...\n"
_FILES = {
    "work/job.py": f"class Job:\n{_RUNS.replace(':', ':  # job', 1)}\n{_RUNS.replace('run', 'stop')}",
    "work/runs.py": _PROTOCOL,
    **{f"{use.split('/')[0]}/trip.py": f"class Trip:\n{_RUNS}" for use in _USES},
    **{use: _HEAD.format(folder=use.split("/")[0]) + text for use, text in _USES.items()},
}


def _renamed(is_read: bool) -> tuple[dict[str, str], list[str]]:
    """Every file once Job's `run` is renamed `go`, and the lines the answer names for a person to look at."""
    project = EditedProject(_FILES, is_read=is_read)
    answer = project.call("ooad-class.rename_member", file="work/job.py", read_path="work/job", member="work/job/run", name="go")
    return project.texts, answer["calls_left_alone"]


with description("an operation renamed where the code may name one of its name on an object of another class"):
    with before.all:
        self.texts = {file: "\n".join(line.replace("run(", "go(") if line.endswith("# job") else line for line in text.split("\n")) for file, text in _FILES.items()}
        self.renamed = {is_read: _renamed(is_read) for is_read in (True, False)}
        self.left = [f"{file} line {at}: {line.strip()}" for file, text in sorted(_FILES.items()) for at, line in enumerate(text.split("\n"), 1) if line.endswith("# left")]

    with after.all:
        projects_closed()

    with context("on a graph that has read every file"):
        with it("should be renamed on an object of its class, and each line the code does not tell named"):
            expect(self.renamed[True]).to(equal((self.texts, self.left)))

    with context("as the first call on a graph that has read only names"):
        with it("should be renamed on an object of its class, and each line the code does not tell named"):
            expect(self.renamed[False]).to(equal((self.texts, self.left)))
