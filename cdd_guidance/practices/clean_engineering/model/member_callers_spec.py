"""Where code names a renamed member: on an object of the class, of another class with a member of that name, or of a class
the code does not say, which the rename leaves alone and names (card e8ba6f4fecb3)."""

from unittest.mock import patch

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import ShopOnGraph
from cdd_guidance.practices.clean_engineering.model import member_callers
from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_JOB = "class Job:\n    price: int = 0\n\n    def run(self) -> None:\n        pass\n"
_TRIP = "class Trip:\n    def run(self) -> None:\n        pass\n"
_CARD = "# work\n\n## Job\n\n------\n+ price: int\n----\n+ run(): None\n\n## Trip\n\n----\n+ run(): None\n"
_HEAD = "from work.job import Job\nfrom work.trip import Trip\n\n\n"
# A call on what a function of a file not read yet answers, and one on a parameter with no type hint, which imports nothing.
_FOLLOWED = {
    "work/job.py": _JOB,
    "work/far.py": "def made():\n    return None\n",
    "work/other.py": "from work.far import made\n\n\ndef used() -> None:\n    made().run()\n",
    "work/use.py": "def used(job) -> None:\n    job.run()\n",
}


def _function(body: str, parameters: str = "flag: bool") -> str:
    return _HEAD + f"def used({parameters}) -> None:\n" + "".join(f"    {line}\n" for line in body.split("\n"))


# Each way code names `run`: the code, with {job} where the rename of Job's writes the new name, {trip} where Trip's does,
# and {left} where neither does and both name the line.
_PYTHON = {
    "a parameter with no type hint": _function("job.{left}()", "job"),
    "a parameter of each class": _function("one.{job}()\nother.{trip}()", "one: Job, other: Trip"),
    "a local given an object of one class, then of the other": _function("x = Job()\nx.{job}()\nx = Trip()\nx.{trip}()"),
    "the same on one line": _function("x = Job(); x.{job}(); x = Trip(); x.{trip}()"),
    "a local given one of the two by a condition": _function("x = Job() if flag else Trip()\nx.{left}()"),
    "a local given one in each branch, used in the branches and after": _function("if flag:\n    x = Job()\n    x.{job}()\nelse:\n    x = Trip()\n    x.{trip}()\nx.{left}()"),
    "a local given the other in a loop that ran before": _function("x = Job()\nfor _at in range(2):\n    x.{left}()\n    x = Trip()"),
    "a local given nothing first": _function("x = None\nx = Trip()\nx.{trip}()"),
    "a local checked to be of one class": _function("if isinstance(x, Job):\n    x.{job}()", "x"),
    "a local copied from one given both": _function("x = Job()\ny = x\nx = Trip()\ny.{job}()\nx.{trip}()"),
    "two locals given a pair at once": _function("one, other = Job(), Trip()\none.{job}()\nother.{trip}()"),
    "two locals that swap what they were given": _function("one, other = Job(), Trip()\none, other = other, one\none.{trip}()\nother.{job}()"),
    "locals given a pair in a pair": _function("(one, at), other = (Job(), 1), Trip()\none.{job}()\nother.{trip}()"),
    "a local given one of the two in a pair": _function("one, at = Job() if flag else Trip(), 1\none.{left}()"),
    "a local that takes the rest of what is given": _function("one, *others = Job(), Trip(), Trip()\none.{job}()\nothers[0].{left}()"),
    "a pair given through two names": _function("both = one, other = Job(), Trip()\none.{job}()\nother.{trip}()"),
    "a field given its object in a pair": _HEAD + "class Holder:\n    def __init__(self) -> None:\n        self.held, self.at = Job(), 1\n\n    def go(self) -> None:\n        self.held.{left}()\n",
    "locals given the fields of an object in a pair": _HEAD + "class Holder:\n    def __init__(self) -> None:\n        self.held = Job()\n        self.other = Trip()\n\n\ndef used(holder: Holder) -> None:\n    one, other = holder.held, holder.other\n    one.{job}()\n    other.{trip}()\n",
    "names of a module given a pair": _HEAD + "top, under = Job(), Trip()\ntop.{job}()\nunder.{trip}()\n",
    "what a function with no return type answers": _HEAD + "def made(of):\n    return of()\n\n\ndef used() -> None:\n    thing = made(Job)\n    thing.{left}()\n",
    "what a function that answers an object it is handed does": _HEAD + "from copy import copy\nfrom pathlib import Path\n\n\ndef used(jobs, trip: Trip) -> None:\n    next(iter(jobs)).{left}()\n    max(jobs, key=id).{left}()\n    one = copy(trip)\n    one.{trip}()\n    for each in sorted(Path('.').glob('*')):\n        each.run()\n    for each in [one, Job()]:\n        each.{left}()\n",
    "an object of no class of the code": _HEAD + "import subprocess\nfrom pathlib import Path\n\n\ndef used(path: Path, word: str) -> None:\n    subprocess.run()\n    path.run()\n    Path(word).run()\n    made = Path(word)\n    made.run()\n    [].run()\n    word.run()\n",
    "each of a tuple's, some of them answered by a call": _HEAD + "class Holder:\n    def __init__(self) -> None:\n        self.held = Job()\n\n    def others(self):\n        return []\n\n    def go(self) -> list:\n        return [each.{left}() for each in (self.held, *self.others())]\n",
    "a member of a chain": _HEAD + "def made() -> Job:\n    return Job()\n\n\ndef used(jobs: list[Job], by_name: dict[str, Trip], odd) -> None:\n    made().{job}()\n    jobs[0].{job}()\n    by_name['a'].{trip}()\n    for each in jobs:\n        each.{job}()\n    odd.job.{left}()\n    odd[0].{left}()\n    [each.{trip}() for each in by_name.values()]\n",
    "an item of a collection that does not say what it holds": _HEAD + "class Holder:\n    def __init__(self, by_key: dict, several: list) -> None:\n        self.jobs = []\n        self.by_name = {}\n        self.by_key = by_key\n        self.several = several\n\n    def go(self, name: str) -> None:\n        self.jobs.append(Job())\n        self.jobs[0].{left}()\n        self.by_name[name].{left}()\n        self.by_key.get(name).{left}()\n        for job in self.several:\n            job.{left}()\n        for _key, kept in self.by_key.items():\n            kept.{left}()\n",
    "an item of a parameter typed only a collection": _HEAD + "from collections import deque\nfrom typing import Any, Iterable\n\n\ndef used(jobs: list, pair: tuple, waiting: deque, each: Iterable, data: dict[str, Any], either: str | Job) -> None:\n    jobs[0].{left}()\n    pair[1].{left}()\n    waiting.popleft().{left}()\n    [job.{left}() for job in each]\n    data['a'].{left}()\n    either.{left}()\n",
    "what an outside object that holds nothing of the code gives": _HEAD + "from pathlib import Path\n\n\ndef used(path: Path, words: list[str]) -> None:\n    path.resolve().parent.run()\n    words[0].run()\n    for word in words:\n        word.strip().run()\n",
    "the names of a module": _HEAD + "top = Job()\ntop.{job}()\ntop = Trip()\ntop.{trip}()\n",
    "a field given a parameter with no type hint": _HEAD + "class Holder:\n    def __init__(self, job) -> None:\n        self.job = job\n\n    def go(self) -> None:\n        self.job.{left}()\n",
    "a field given an object of each class": _HEAD + "class Holder:\n    def __init__(self) -> None:\n        self.held = Job()\n\n    def swap(self) -> None:\n        self.held = Trip()\n\n    def go(self) -> None:\n        self.held.{left}()\n",
    "a field its type hint declares": _HEAD + "class Holder:\n    def __init__(self, job) -> None:\n        self.job: Job = job\n\n    def go(self) -> None:\n        self.job.{job}()\n",
}
_SPEC = _HEAD + '''from mamba import before, context, description, it

with description("a job"):
    with before.all:
        self.kept = Job()
        self.kept.{job}()

    with context("then a trip"):
        with before.all:
            self.kept = Trip()

        with it("should run"):
            self.kept.{trip}()

    with context("then one of the two"):
        with before.all:
            self.kept = Job()
            self.kept = Trip()

        with it("should run"):
            self.kept.{left}()
'''
_TS_JOB = "export class Job {\n  run(): void {}\n}\n"
_TS_TRIP = "export class Trip {\n  run(): void {}\n}\n"
_TS_HEAD = "import { Job } from './job';\nimport { Trip } from './trip';\n\n"
_SCRIPT = {
    "a parameter with no type": _TS_HEAD + "export function used(job) {\n  job.{left}();\n}\n",
    "a parameter of each class": _TS_HEAD + "export function used(one: Job, other: Trip) {\n  one.{job}();\n  other.{trip}();\n}\n",
    "a local of each block": _TS_HEAD + "export function used(flag: boolean) {\n  if (flag) {\n    const x = new Job();\n    x.{job}();\n  } else {\n    const x = new Trip();\n    x.{trip}();\n  }\n}\n",
    "an item of a collection": _TS_HEAD + "export class Holder {\n  jobs = [];\n  byName = new Map<string, Job[]>();\n  part: Partial<Job> = {};\n\n  go(name: string, words: string[]) {\n    this.jobs[0].{left}();\n    this.byName.get(name)![0].{left}();\n    this.part.{left}?.();\n    words[0].trim().run();\n  }\n}\n",
    # A script's local given both is read with each value alone, not in the order the code runs.
    "a local given an object of one class, then of the other": _TS_HEAD + "export function used() {\n  let x = new Job();\n  x.{left}();\n  x = new Trip();\n  x.{left}();\n}\n",
}


def _renamed(example: str, file: str, job: tuple[str, str], trip: tuple[str, str], renamed: str, **more: str) -> tuple[str, list[str]]:
    """The text of file, example with every name as it was, once Job's or Trip's `run` is renamed, and the calls the
    rename says it left alone."""
    shop = ShopOnGraph({job[0]: job[1], trip[0]: trip[1], file: _written(example), **more})
    named, declaring = ("job", job[0]) if renamed == "job" else ("trip", trip[0])
    try:
        answer = shop.edited(OoadClass, f"work/{named}", declaring, "rename_member", {"member": f"work/{named}/run", "name": "run_all"})
        return shop.text_of(file), answer.calls_left_alone
    finally:
        shop.removed()


def _written(example: str, renamed: str = "") -> str:
    """example with the new name where the rename of renamed's member writes it."""
    for each in ("job", "trip", "left"):
        example = example.replace("{" + each + "}", "run_all" if each == renamed else "run")
    return example


def _left_in(example: str, file: str) -> list[str]:
    """The answer's line for each line of example left alone."""
    return [f"{file} line {at}: {_written(line).strip()}" for at, line in enumerate(example.split("\n"), 1) if "{left}" in line]


def _told_wrongly(examples: dict[str, str], file: str, job: tuple[str, str], trip: tuple[str, str]) -> dict:
    """Each example whose code or answer after the rename of either member is not what it should be, with both."""
    wrong = {}
    for says, example in examples.items():
        for renamed in ("job", "trip"):
            made, wanted = _renamed(example, file, job, trip, renamed), (_written(example, renamed), _left_in(example, file))
            if made != wanted:
                wrong[says, renamed] = made
    return wrong


with description("a member renamed where code names one of its name"):
    with context("in Python"):
        with before.all:
            self.wrong = _told_wrongly(_PYTHON, "work/use.py", ("work/job.py", _JOB), ("work/trip.py", _TRIP))

        with it("should be renamed where the object is of its class, and each call the code does not tell named"):
            expect(self.wrong).to(equal({}))

    with context("in a spec's setups"):
        with before.all:
            self.wrong = _told_wrongly({"a spec": _SPEC}, "work/use_spec.py", ("work/job.py", _JOB), ("work/trip.py", _TRIP))

        with it("should be renamed where the innermost setup makes an object of its class"):
            expect(self.wrong).to(equal({}))

    with context("in TypeScript"):
        with before.all:
            self.wrong = _told_wrongly(_SCRIPT, "work/use.ts", ("work/job.ts", _TS_JOB), ("work/trip.ts", _TS_TRIP))

        with it("should be renamed where the object is of its class, and each call the code does not tell named"):
            expect(self.wrong).to(equal({}))

    with context("by its class's card"):
        with before.all:
            example = _PYTHON["a parameter with no type hint"]
            self.shop = ShopOnGraph({"work/job.py": _JOB, "work/trip.py": _TRIP, "work/use.py": _written(example), "work/.context/work-model.md": _CARD})
            self.left = self.shop.edited(OoadClass, "work/job", "work/.context/work-model.md", "rename_member", {"member": "work/job/run", "name": "run_all"}).calls_left_alone
            self.after = self.shop.edited(OoadClass, "work/job", "work/.context/work-model.md", "new_member", {"declaration": "stop(): None"}).calls_left_alone
            self.shop.removed()

        with it("should name the call in the answer of that rename only"):
            expect((self.left, self.after)).to(equal((_left_in(_PYTHON["a parameter with no type hint"], "work/use.py"), [])))

    # Card 6016e7e26b03: a rename by the card searched the code for the callers, then searched it again to write the
    # code, 6 s of a 13 s rename of EditsLeftHalfway.settled.
    with context("by its class's card, its code written once the card is"):
        with before.all:
            self.searched = []
            found = ClassReferences.callers_of

            def counted(references: ClassReferences, member, name: str = ""):
                self.searched.append(member.name)
                return found(references, member, name)

            with patch.object(ClassReferences, "callers_of", counted):
                shop = ShopOnGraph({"work/job.py": _JOB, "work/trip.py": _TRIP, "work/use.py": _written(_PYTHON["a parameter of each class"]), "work/.context/work-model.md": _CARD})
                self.text = shop.edited(OoadClass, "work/job", "work/.context/work-model.md", "rename_member", {"member": "work/job/run", "name": "run_all"}) and shop.text_of("work/use.py")
                shop.removed()

        with it("should search the code for the member's callers once"):
            expect(self.searched).to(equal(["run"]))

        with it("should write the new name where the code calls it"):
            expect(self.text).to(equal(_written(_PYTHON["a parameter of each class"], "job")))

    # Card 6016e7e26b03: once the types another file's calls name were read, every file with a call the code does not
    # tell was read for its calls again, a spec's setups among them, 4.3 s of a 12 s rename of EditsLeftHalfway.settled.
    with context("on a graph opened by names, beside a file whose calls name a type from a file not read yet"):
        with before.all:
            self.reads = []
            made = member_callers.MemberReads

            def counted(names, relative, *rest):
                self.reads.append(relative)
                return made(names, relative, *rest)

            with patch.object(member_callers, "MemberReads", counted):
                project = EditedProject(_FOLLOWED, is_read=False)
                self.left = project.call("ooad-class.rename_member", file="work/job.py", read_path="work/job", member="work/job/run", name="run_all")["calls_left_alone"]
                projects_closed()

        with it("should read the calls of a file whose imports lead to no file read for it once"):
            expect(self.reads.count("work/use.py")).to(equal(1))

        with it("should name the calls the code does not tell"):
            expect(self.left).to(equal(["work/other.py line 5: made().run()", "work/use.py line 2: job.run()"]))

    # Card bdf717056bba: every rename of a member read the text of every code file of the project from disk to find the
    # few that name it, 10,638 files and 6.3 s of an after-edit check on this repository.
    with context("on a graph opened by names, beside files whose code never names the member"):
        with before.all:
            self.listed = []
            every_file = ClassReferences.__dict__["_code_files"].func

            def counted(references):
                self.listed.append(references.relative(references.file_at(references.code_places["python"].file)))
                return every_file(references)

            with patch.object(ClassReferences, "_code_files", property(counted)):
                project = EditedProject({**_FOLLOWED, "work/apart.py": "def apart() -> int:\n    return 1\n", "work/aside.py": "class Aside:\n    def go(self) -> None:\n        pass\n"}, is_read=False)
                self.left = project.call("ooad-class.rename_member", file="work/job.py", read_path="work/job", member="work/job/run", name="run_all")["calls_left_alone"]
                projects_closed()

        with it("should list no file of the project to search its text"):
            expect(self.listed).to(equal([]))

        with it("should still name the calls the code does not tell"):
            expect(self.left).to(equal(["work/other.py line 5: made().run()", "work/use.py line 2: job.run()"]))

    with context("in a file that does not parse"):
        with before.all:
            self.held, self.left = _renamed("def used(job) -> None:\n    job.run(\n", "work/use.py", ("work/job.py", _JOB), ("work/trip.py", _TRIP), "job")

        with it("should leave the file as it was and say why it was not read"):
            expect((self.held, [each.split(" at line")[0] for each in self.left])).to(equal(("def used(job) -> None:\n    job.run(\n", ["work/use.py: work/use.py is not valid Python"])))

_TWO_JOBS = {file: "class Job:\n    def run(self) -> None:\n        pass\n" for file in ("work/job.py", "other/job.py")}
_USED = "def used(one: Job, two: Other) -> None:\n    one.run()\n    two.run()\n    Job().run()\n    Other().run()\n"
_IMPORTING_BOTH = {
    "use/plain.py": f"from work.job import Job\nfrom other.job import Job as Other\n\n\n{_USED}",
    "use/other_first.py": f"from other.job import Job as Other\nfrom work.job import Job\n\n\n{_USED}",
}


with description("an operation renamed where a file imports two classes of its class's name, one of them under another name"):
    with before.all:
        self.written, self.left = {}, {}
        for module in ("work", "other"):
            shop = ShopOnGraph({**_TWO_JOBS, **_IMPORTING_BOTH})
            self.left[module] = shop.edited(OoadClass, f"{module}/job", f"{module}/job.py", "rename_member", {"member": f"{module}/job/run", "name": "go"}).calls_left_alone
            self.written[module] = {file: shop.text_of(file) for file in _IMPORTING_BOTH}
            shop.removed()

    with it("should be renamed on an object of its own class and left on the other's, with no call to look at"):
        wanted = {
            "work": {file: text.replace("one.run", "one.go").replace("Job().run", "Job().go") for file, text in _IMPORTING_BOTH.items()},
            "other": {file: text.replace("two.run", "two.go").replace("Other().run", "Other().go") for file, text in _IMPORTING_BOTH.items()},
        }
        expect((self.written, self.left)).to(equal((wanted, {"work": [], "other": []})))


with description("a dataclass's field renamed where a copy of an object gives it another value"):
    with before.all:
        line = "from dataclasses import dataclass\n\n\n@dataclass\nclass Line:\n    price: int = 0\n"
        use = "from dataclasses import replace\n\nfrom work.line import Line\n\n\ndef used(line, typed: Line) -> list:\n    return [replace(typed, price=1),\n            replace(line, price=9)]\n"
        shop = ShopOnGraph({"work/line.py": line, "work/use.py": use})
        self.left = shop.edited(OoadClass, "work/line", "work/line.py", "rename_member", {"member": "work/line/price", "name": "cost"}).calls_left_alone
        self.use, self.wanted = shop.text_of("work/use.py"), use.replace("typed, price", "typed, cost")
        shop.removed()

    with it("should be renamed in a copy of an object of the class, and the copy the code does not tell named"):
        expect((self.use, self.left)).to(equal((self.wanted, ["work/use.py line 8: replace(line, price=9)]"])))
