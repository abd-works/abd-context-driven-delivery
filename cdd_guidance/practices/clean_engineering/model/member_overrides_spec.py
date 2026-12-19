"""An operation renamed together with its overrides, so none of them stops overriding without a word (card
e8ba6f4fecb3)."""

from unittest.mock import patch

from expects import be_empty, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model import member_overrides
from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotRenamable, OoadClass
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import ShopOnGraph, refused_with
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_JOB = "class Job:\n    def run(self) -> None:\n        pass\n"
_HELD = "from work.job import Job as Work\n\n\nclass Held(Work):\n    pass\n"
_LATE = "from work.held import Held\n\n\nclass Late(Held):\n    def run(self) -> None:\n        super().run()\n\n\nclass Soon(Held):\n    def run(self) -> None:\n        pass\n"
_USE = "from work.held import Held\nfrom work.job import Job\nfrom work.late import Late, Soon\n\n\ndef used(job: Job, held: Held, late: Late, soon: Soon) -> None:\n    job.run()\n    held.run()\n    late.run()\n    soon.run()\n"
_CARD = "# work\n\n## Job\n\n------\n+ name: str\n----\n+ run(): None\n\n## Late : Held\n\n------\n+ day: str\n----\n+ run(): None\n"
_CARDED = "work/.context/work-model.md"
_FILES = {"work/job.py": _JOB, "work/held.py": _HELD, "work/late.py": _LATE, "work/use.py": _USE, _CARDED: _CARD}
# The class the rename is made on and the file it is named by: Job's operation, or Late's, which overrides it.
_NAMED_BY = [("work/job", "work/job.py"), ("work/job", _CARDED), ("work/late", "work/late.py"), ("work/late", _CARDED)]
_TRIP = "class Base:\n    pass\n\n\nclass Trip(Base, Exception):\n    def run(self) -> None:\n        pass\n"
_LATE_GOING = {"work/job.py": _JOB, "work/late.py": "from work.job import Job\n\n\nclass Late(Job):\n    def go(self) -> None:\n        pass\n"}
# Another class called Job, which a class of its own folder extends with an operation of the name renamed.
_OTHER_JOB = {
    "work/job.py": _JOB,
    "other/job.py": "class Job:\n    pass\n",
    "other/late.py": "from other.job import Job\n\n\nclass Late(Job):\n    def run(self) -> None:\n        pass\n",
}
_TS = {
    "work/job.ts": "export class Job {\n  run(): void {}\n}\n",
    "work/late.ts": "import { Job } from './job';\n\nexport class Late extends Job {\n  run(): void {\n    super.run();\n  }\n}\n",
}


def _renamed(files: dict[str, str], path: str, by: str) -> tuple[dict[str, str], list[str]]:
    """Each of files once `run` of the class at path is renamed by the file by, and the lines the answer names."""
    shop = ShopOnGraph(files)
    try:
        answer = shop.edited(OoadClass, path, by, "rename_member", {"member": f"{path}/run", "name": "go"})
        return {file: shop.text_of(file) for file in files}, answer.calls_left_alone
    finally:
        shop.removed()


def _with_every_name_new(files: dict[str, str]) -> dict[str, str]:
    return {file: text.replace("run(", "go(") for file, text in files.items()}


with description("an operation renamed that other classes override"):
    with context("by the code or the card of its class, or of an override"):
        with before.all:
            self.renamed = {by: _renamed(_FILES, *by) for by in _NAMED_BY}

        with it("should be renamed with each override, their cards and their callers"):
            expect({by: files for by, (files, _left) in self.renamed.items()}).to(equal(dict.fromkeys(_NAMED_BY, _with_every_name_new(_FILES))))

        with it("should leave no call to look at"):
            expect({by: left for by, (_files, left) in self.renamed.items()}).to(equal(dict.fromkeys(_NAMED_BY, [])))

    with context("in TypeScript"):
        with before.all:
            self.files, self.left = _renamed(_TS, "work/late", "work/late.ts")

        with it("should be renamed with each override"):
            expect((self.files, self.left)).to(equal((_with_every_name_new(_TS), [])))

    # Card 5ccdc8d8fc57, review of b0935af8c9d9: the classes extending one were found by its name in the text of every
    # heading, so a class extending another of that name was read, and walked, as one of its own.
    with context("on a graph opened by names, beside another class of its class's name that a class extends"):
        with before.all:
            self.project = EditedProject(_OTHER_JOB, is_read=False)
            self.project.call("ooad-class.rename_member", file="work/job.py", read_path="work/job", member="work/job/run", name="go")

        with after.all:
            projects_closed()

        with it("should not read the file of the class that extends the other"):
            expect(self.project.graph.reads.has_read(self.project.root / "other/late.py")).to(equal(False))

        with it("should rename it in its own class alone"):
            expect({file: text for file, text in self.project.texts.items() if text != _OTHER_JOB.get(file)}).to(equal({"work/job.py": _JOB.replace("run(", "go(")}))

    # Card 6016e7e26b03: the class headings of every code file were read to find an override the code does not tell,
    # 1.6 s of a rename on this repository's 2,562 code files.
    with context("on a graph opened by names, beside a class whose file names neither the operation nor its new name"):
        with before.all:
            self.headed = []
            read = member_overrides._headings_in

            def counted(file, text):
                self.headed.append(file.name)
                return read(file, text)

            with patch.object(member_overrides, "_headings_in", counted):
                EditedProject({"work/job.py": _JOB, "work/parcel.py": "class Parcel:\n    weight: int = 0\n"}, is_read=False).call(
                    "ooad-class.rename_member", file="work/job.py", read_path="work/job", member="work/job/run", name="go")
                projects_closed()

        with it("should not read that class's heading"):
            expect(self.headed).not_to(contain("parcel.py"))

with description("a call of an operation renamed with an override, on an object of its class"):
    with before.all:
        files = {"work/job.py": _JOB, "late/late.py": "from work.job import Job\n\n\nclass Late(Job):\n    def run(self) -> None:\n        pass\n", "use/use.py": "import work.job as jobs\n\n\ndef used(job: jobs.Job) -> None:\n    job.run()\n"}
        project = EditedProject(files)
        project.call("ooad-class.rename_member", file="work/job.py", read_path="work/job", member="work/job/run", name="go")
        self.differences = project.differences

    with after.all:
        projects_closed()

    with it("should lead to the override by its new name too, as a fresh read links it"):
        expect(self.differences).to(be_empty)


with description("an operation renamed where the code does not tell what overrides it"):
    with context("as a class extends what a call answers"):
        with before.all:
            files = {"work/job.py": _JOB, "work/odd.py": "def made():\n    return object\n\n\nclass Odd(made()):\n    def run(self) -> None:\n        pass\n"}
            self.files, self.left = _renamed(files, "work/job", "work/job.py")

        with it("should leave that class's alone and name it"):
            expect((self.files["work/odd.py"].count("run"), self.left)).to(equal((1, ["work/odd.py line 6: def run(self) -> None:"])))

    with context("as its class extends one from outside the code"):
        with before.all:
            _files, self.left = _renamed({"work/job.py": "from threading import Thread\n\n\nclass Job(Thread):\n    def run(self) -> None:\n        pass\n"}, "work/job", "work/job.py")

        with it("should name the class, whose base may call the old name"):
            expect(self.left).to(equal(["work/job.py line 4: class Job(Thread):"]))

    with context("as its class extends one of the code that declares no such operation, imported under another name"):
        with before.all:
            files = {"kept/base.py": "class Base:\n    def stop(self) -> None:\n        pass\n", "work/job.py": _JOB.replace("Job:", "Job(Root):").replace("class", "from kept.base import Base as Root\n\n\nclass", 1)}
            self.left = {is_read: EditedProject(files, is_read=is_read).call("ooad-class.rename_member", file="work/job.py", read_path="work/job", member="work/job/run", name="go")["calls_left_alone"] for is_read in (True, False)}

        with after.all:
            projects_closed()

        with it("should name nothing, whether or not the file of that class was read"):
            expect(self.left).to(equal({True: [], False: []}))

    with context("as its class extends one of the code that extends one from outside it"):
        with before.all:
            files = {"kept/base.py": "from threading import Thread\n\n\nclass Base(Thread):\n    pass\n", "work/job.py": "from kept.base import Base\n\n\n" + _JOB.replace("Job:", "Job(Base):")}
            self.left = {is_read: EditedProject(files, is_read=is_read).call("ooad-class.rename_member", file="work/job.py", read_path="work/job", member="work/job/run", name="go")["calls_left_alone"] for is_read in (True, False)}

        with after.all:
            projects_closed()

        with it("should name the class that does, whether or not its file was read"):
            expect(self.left).to(equal(dict.fromkeys((True, False), ["kept/base.py line 4: class Base(Thread):"])))

    with context("as its class satisfies a protocol without extending it"):
        with before.all:
            protocol = "from typing import Protocol\n\n\nclass Runs(Protocol):\n    def run(self) -> None: ...\n\n    def stop(self) -> None: ...\n"
            job = _JOB + "\n    def stop(self) -> None:\n        pass\n"
            self.files, self.left = _renamed({"work/runs.py": protocol, "work/job.py": job}, "work/job", "work/job.py")

        with it("should name the protocol's"):
            expect(self.left).to(equal(["work/runs.py line 5: def run(self) -> None: ..."]))

    with context("as another class of one name extends something else"):
        with before.all:
            self.files, self.left = _renamed({"work/job.py": _JOB, "work/trip.py": _TRIP}, "work/job", "work/job.py")

        with it("should neither be renamed there nor named"):
            expect((self.files["work/trip.py"], self.left)).to(equal((_TRIP, [])))

# Card b0935af8c9d9: the refusal named how the classes are related by walking the classes a second time; the walk that
# found the class holding the name says it.
with description("an operation renamed to a name a class its own extends has"):
    with before.all:
        self.refused, _ = refused_with("rename_member", "work/late", "work/late.py", _LATE_GOING, member="work/late/go", name="run")

    with it("should be refused, naming the class that holds the name as one its own extends"):
        expect((type(self.refused), str(self.refused))).to(equal((MemberNotRenamable, "cannot rename go of Late to run: Job, which Late extends, holds run already, at work/job.py:2, and a name is held once among a class's members; rename one of them to a name of its own")))

with description("an operation renamed to a name a class that extends its own has"):
    with before.all:
        self.refused, self.is_as_it_was = refused_with("rename_member", "work/job", "work/job.py", _LATE_GOING, member="work/job/run", name="go")

    with it("should be refused, naming the line that would override it"):
        expect((type(self.refused), "work/late.py:5" in str(self.refused))).to(equal((MemberNotRenamable, True)))

    with it("should name the class that holds the name as one that extends its own"):
        expect(str(self.refused)).to(contain("Late, which extends Job, holds go already"))

    with it("should leave every file as it was"):
        expect(self.is_as_it_was).to(be_true)
