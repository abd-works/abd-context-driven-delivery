"""A class renamed, then one of its operations, in a session that writes its model as Python and as TypeScript: the
graph reads what either rename wrote once every format has written it, so the operation of a class that extends the one
renamed is an override still and takes the new name. A second code format written after the edit's own read nothing again,
so the class extending it extended none (card e8ba6f4fecb3)."""

from expects import be_empty, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_FILES = {
    "work/job.py": "class Job:\n    def run(self) -> None:\n        pass\n",
    "late/late.py": "from work.job import Job\n\n\nclass Late(Job):\n    def run(self) -> None:\n        super().run()\n",
    "web/trip.ts": "export class Trip {\n  run(): void {}\n}\n",
    "web/slow.ts": "import { Trip } from './trip';\n\nexport class Slow extends Trip {\n  run(): void {\n    super.run();\n  }\n}\n",
}
_WRITTEN = {name: text.replace("Job", "Task").replace("Trip", "Tour").replace("run", "go") for name, text in _FILES.items()}


with description("a class and its operation renamed in a session that writes two code formats"):
    with before.all:
        project = EditedProject(_FILES, ("markdown", "python", "typescript"))
        for file, old, new in (("work/job.py", "work/job", "Task"), ("web/trip.ts", "web/trip", "Tour")):
            project.call("ooad-class.rename", file=file, read_path=old, name=new)
            renamed = f"{old.split('/')[0]}/{new.lower()}"
            project.call("ooad-class.rename_member", file=file, read_path=renamed, member=f"{renamed}/run", name="go")
        self.texts, self.differences = project.texts, project.differences

    with after.all:
        projects_closed()

    with it("should be renamed in the class that extends it too, in either language"):
        expect(self.texts).to(equal(_WRITTEN))

    with it("should be held as a fresh read of the code holds them"):
        expect(self.differences).to(be_empty)
