"""The names that say of what class an object is in a Python file, each file a few lines."""

import ast

from expects import equal, expect
from mamba import description, it

from cdd_guidance.practices.clean_engineering.model.python.typing_names import TypingNames

# What an object's last line uses it on, each with the names that type it.
_USED = {
    "found = PATTERN.match(text)\nfound.run()": {"match"},
    "render.format.run()": {"format"},
    "made().run()": {"made"},
    "def a(job: Job):\n    job.run()": {"Job"},
    "def a(jobs: list[Job]):\n    for job in jobs:\n        job.run()": {"list", "Job"},
    "def a(jobs: 'dict[str, Job]'):\n    jobs.get(1).run()": {"get", "dict", "str", "Job"},
    "def a(job):\n    other = Job()\n\ndef b(job):\n    job.run()": set(),
    "job = Job()\n\ndef b():\n    job.run()": {"Job"},
    "from work import Job as Task\nTask().run()": {"Task", "Job"},
    "next(iter(queue.jobs)).run()": {"next", "iter", "jobs"},
    "(first or second.job).run()": {"first", "job"},
    "def a(job):\n    if isinstance(job, Job):\n        job.run()": {"Job"},
    "with opened() as job:\n    job.run()": {"opened"},
    "class A:\n    def a(self):\n        self.run()": {"self"},
    "class A:\n    def __init__(self, job: Job):\n        self.job = job\n\n    def a(self):\n        self.job.run()": {"job", "Job"},
    "match event:\n    case Job():\n        event.run()": {"Job"},
}
_DECLARING = """
from work import Job

FIRST = Job()
SECOND = FIRST
COUNT = 3

class Desk:
    open: Job
    closed: int

    def __init__(self, job: Job, jobs: list[Job]):
        local = Job()
        self.kept, self.all = job, jobs

    def newest(self) -> Job:
        return self.open

    def guessed(self):
        return self.newest()

    def size(self) -> int:
        return len(self.all)
"""


def _typing(source: str) -> set[str]:
    tree = ast.parse(source)
    used = next(node.value for node in ast.walk(tree) if isinstance(node, ast.Attribute) and node.attr == "run")
    return TypingNames(tree).of(used)


with description("the names that type an object"):
    with it("should be those its function, its field or its type hint says it by, and no argument's"):
        expect({source: typing for source in _USED if (typing := _typing(source)) != _USED[source]}).to(equal({}))


with description("the names a file gives an object of a class"):
    with it("should be each another file may reach, and no local"):
        expect(TypingNames(ast.parse(_DECLARING)).naming({"Job"})).to(equal({"FIRST", "SECOND", "open", "kept", "all", "newest", "guessed"}))
