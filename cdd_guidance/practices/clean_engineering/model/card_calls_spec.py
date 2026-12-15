"""The calls that cards write under their operations, `-> [Job](work-model.md#job).run()`, once the operation they name is
renamed: each on an object whose class the link or the card says is written with the new name, and each other is named in
the answer for a person to look at, where every one was left with the old name and nothing said so (card
e8ba6f4fecb3). In each card here, a call marked `(job)` is of the class renamed, and one marked `(left)` of a class
nothing says."""

from expects import be_empty, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_WORK = "work/.context/work-model.md"
_DESK = """# desk

## Desk

------
+ last: Job
+ trip: [Trip](../../work/.context/work-model.md#trip)
+ jobs: list[Job]
+ names: list[str]
----
+ open(job: Job, found: Job | None, odd, name: str): None
	-> job.run() (job)
	-> found.run(1) (job)
	-> last.run(trip.run()) (job)
	-> trip.run()
	-> names.run(), self.last.run (job)
	-> name.run
	-> made(job).run() | trip.run() (job)
	-> Job.run (job)
	-> Trip.run
	-> [Job](../../work/.context/work-model.md#job).run(odd) (job)
	-> [Late](../../work/.context/work-model.md#late--job).run() (job)
	-> [Trip](../../work/.context/work-model.md#trip).run()
	-> run()
	-> tell("job.run()")
	-> odd.run() (left)
	-> jobs.run() (left)
	-> Gone.run() (left)
+ made(job: Job): Job
	-> job.trip().run()
"""
_FILES = {
    "work/job.py": "class Job:\n    def run(self) -> None:\n        pass\n\n    def stop(self) -> None:\n        self.run()\n\n    def trip(self) -> 'Trip':\n        pass\n\n\nclass Late(Job):\n    def late(self) -> None:\n        pass\n\n\nclass Trip:\n    def run(self) -> None:\n        pass\n",
    _WORK: "# work\n\n## Job\n\n------\n----\n+ run(): None\n+ stop(): None\n\t-> run() (job)\n\t-> run the job (left)\n+ trip(): Trip\n\n## Late : Job\n\n------\n----\n+ late(): None\n\t-> run (job)\n\t-> super().run() (job)\n\n## Trip\n\n------\n----\n+ run(): None\n\t-> run()\n",
    "desk/desk.py": "from work.job import Job, Trip\n\n\nclass Desk:\n    last: Job\n    trip: Trip\n    jobs: list[Job]\n    names: list[str]\n\n    def open(self, job: Job, found: Job | None, odd, name: str) -> None:\n        pass\n\n    def made(self, job: Job) -> Job:\n        pass\n",
    "desk/.context/desk-model.md": _DESK,
    "lone/.context/lone-model.md": _DESK.replace("Desk", "Lone").replace("desk", "lone"),
}


class _RenamedRun:
    """The project of _FILES once Job's `run` is renamed `go`, its tools naming it by file."""

    def __init__(self, file: str, is_read: bool = True) -> None:
        self.project = EditedProject(_FILES, is_read=is_read)
        answer = self.project.call("ooad-class.rename_member", file=file, read_path="work/job", member="work/job/run", name="go")
        self.left = answer["cards_left_alone"]
        self.call_lines = _call_lines(self.project.texts)


def _call_lines(texts: dict[str, str]) -> list[str]:
    return [f"{file} line {at}: {line.strip()}" for file, text in sorted(texts.items()) for at, line in enumerate(text.split("\n"), 1) if line.startswith("\t->")]


def _as_renamed(line: str) -> str:
    """A call line once `run` of Job is called `go`: each call before a `(job)`, but Trip's."""
    if not line.endswith("(job)"):
        return line
    return line.replace("run", "go").replace("trip.go()", "trip.run()").replace("names.go()", "names.run()")


with description("the calls cards write of an operation that is renamed"):
    with before.all:
        before_it = _call_lines(_FILES)
        self.written = [_as_renamed(line) for line in before_it]
        self.named = [line for line in before_it if line.endswith("(left)")]

    with after.all:
        projects_closed()

    with context("that is named by its code"):
        with before.all:
            self.renamed = _RenamedRun("work/job.py")
            self.differences = self.renamed.project.differences

        with it("should name it by its new name on each object of its class, and of no other"):
            expect(self.renamed.call_lines).to(equal(self.written))

        with it("should be named in the answer where nothing says the object's class"):
            expect(sorted(self.renamed.left)).to(equal(self.named))

        with it("should be held by the graph as a fresh read of the cards holds them"):
            expect(self.differences).to(be_empty)

    with context("that is named by its card"):
        with before.all:
            self.renamed = _RenamedRun(_WORK)
            self.differences = self.renamed.project.differences

        with it("should name it by its new name, and be named in the answer, as when it is named by its code"):
            expect((self.renamed.call_lines, sorted(self.renamed.left))).to(equal((self.written, self.named)))

        with it("should be held by the graph as a fresh read of the cards holds them"):
            expect(self.differences).to(be_empty)

    with context("as the first call on a graph that has read only names"):
        with before.all:
            self.renamed = [_RenamedRun(file, is_read=False) for file in ("work/job.py", _WORK)]

        with it("should be written and named as on a graph that has read every file"):
            expect([(each.call_lines, sorted(each.left)) for each in self.renamed]).to(equal([(self.written, self.named)] * 2))
