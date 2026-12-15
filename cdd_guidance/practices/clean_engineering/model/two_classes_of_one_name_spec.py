"""An operation renamed on one of two classes of one name, in code that imports both: through a path alias of its
tsconfig, or as a module imported whole. Only the calls of the one renamed are written, and a call whose class the code
does not say is left and named; the calls of the other were written in their place (card e8ba6f4fecb3)."""

from expects import equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_PY_JOB = "class Job:\n    def run(self) -> None:\n        pass\n"
_TS_JOB = "export class Job {\n  run(): void {}\n}\n"
_TS_USE = """
export function used(one: Job, two: VJob): void {
  one.run(); // w
  two.run(); // v
  new Job().run(); // w
  new VJob().run(); // v
}

export class Late extends VJob {
  held: Job;
  run(): void { // v
    super.run(); // v
    this.held.run(); // w
  }
}
"""
# Each call, by a comment after it, is of w's Job, of v's, or one the code does not say: the rename writes its own alone.
_MODULE_WHOLE = """from w.job import Job
import v.job as vj
import v.job
import vpack
from vpack import Job as Passed


def used(one: Job, two: vj.Job, three: v.job.Job, many: list[vj.Job], any_one) -> None:
    one.run()  # w
    two.run()  # v
    three.run()  # v
    for each in many:
        each.run()  # v
    vj.Job().run()  # v
    v.job.Job().run()  # v
    vj.Job.run(two)  # v
    Job.run(one)  # w
    any_one.run()  # left
    if isinstance(any_one, vj.Job):
        any_one.run()  # v
    vpack.Job().run()  # v
    Passed().run()  # v


class Late(vj.Job):
    def run(self) -> None:  # v
        super().run()  # v


def late(one: Late) -> None:
    one.run()  # v
"""
_NAMESPACE = """import * as vj from '../v/job';
import * as pack from '../vpack/index';
import { Job } from '../w/job';

export function used(one: Job, two: vj.Job, rest: any): void {
  one.run(); // w
  two.run(); // v
  new vj.Job().run(); // v
  new pack.Job().run(); // v
  new Job().run(); // w
  rest.run(); // left
}
"""
_TSCONFIG = '{"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["./*"]}}}'
_PROJECTS = {
    "a Python module imported whole": {"w/job.py": _PY_JOB, "v/job.py": _PY_JOB, "vpack/__init__.py": "from v.job import Job\n", "use/both.py": _MODULE_WHOLE},
    "a TypeScript module imported whole": {"w/job.ts": _TS_JOB, "v/job.ts": _TS_JOB, "vpack/index.ts": "export { Job } from '../v/job';\n", "use/both.ts": _NAMESPACE},
    "imports through an alias of the tsconfig": {"tsconfig.json": _TSCONFIG, "w/job.ts": _TS_JOB, "v/job.ts": _TS_JOB, "use/both.ts": f"import {{ Job }} from '@/w/job';\nimport {{ Job as VJob }} from '@/v/job';\n{_TS_USE}"},
}


def _renamed(files: dict[str, str], module: str, is_read: bool) -> tuple[dict[str, str], list[str], set[str]]:
    """Each of files once `run` of module's Job is renamed `go`, the lines the answer names, and what the graph then
    holds that the files do not say."""
    declaring = next(file for file in files if file.startswith(f"{module}/"))
    project = EditedProject(files, ("markdown", "python" if declaring.endswith(".py") else "typescript"), is_read)
    answer = project.call("ooad-class.rename_member", file=declaring, read_path=f"{module}/job", member=f"{module}/job/run", name="go")
    return project.texts, answer["calls_left_alone"], project.differences if is_read else set()


def _expected(files: dict[str, str], module: str) -> tuple[dict[str, str], list[str], set[str]]:
    """Each line marked with module, and module's own declaration, with the new name; the lines marked `left` named."""
    texts, left = {}, []
    for file, text in files.items():
        lines = text.split("\n")
        own = file.startswith(f"{module}/")
        texts[file] = "\n".join(line.replace("run(", "go(") if own or line.endswith((f"# {module}", f"// {module}")) else line for line in lines)
        left += [f"{file} line {at}: {line.strip()}" for at, line in enumerate(lines, 1) if line.endswith((" # left", " // left"))]
    return texts, left, set()


# Each project, the class renamed, and whether the graph has read the files, or only the names each declares.
_RENAMES = [(named, module, is_read) for named in _PROJECTS for module in ("w", "v") for is_read in (True, False)]


with description("an operation renamed on one of two classes of one name that a file imports"):
    with before.all:
        self.renamed = {each: _renamed(_PROJECTS[each[0]], *each[1:]) for each in _RENAMES}
        self.expected = {each: _expected(_PROJECTS[each[0]], each[1]) for each in _RENAMES}

    with after.all:
        projects_closed()

    with it("should be renamed with its own calls alone"):
        expect({each: texts for each, (texts, _left, _differences) in self.renamed.items()}).to(equal({each: texts for each, (texts, _left, _differences) in self.expected.items()}))

    with it("should name each call whose class the code does not say"):
        expect({each: left for each, (_texts, left, _differences) in self.renamed.items()}).to(equal({each: left for each, (_texts, left, _differences) in self.expected.items()}))

    with it("should leave the graph holding the calls a fresh read gives"):
        expect([each for each, (_texts, _left, differences) in self.renamed.items() if differences]).to(equal([]))
