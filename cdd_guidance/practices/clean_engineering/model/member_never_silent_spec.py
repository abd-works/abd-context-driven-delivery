"""A member renamed where code reaches an object of its class in many ways. Each line that uses the member on one gets the
new name, or is named in the answer when the code does not prove whose object it is: a line left with the old name and
told to nobody breaks as it runs, with nothing to say so (card e8ba6f4fecb3). The lines that use a member of the same name
on an object proved to be another class's are neither written nor named."""


from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_PYTHON_CLASS = "class {name}:\n    count: int = 0\n\n    def check(self) -> bool:\n        return True\n"
_PYTHON_IMPORTS = """from typing import Any, Callable, Iterator, Protocol, TypeVar, cast
from contextlib import contextmanager
from unittest.mock import Mock
import json, re
from a.line import Line
from a.other import Other


"""
# Each way Python code reaches an object, its line marked by whose member it names.
_PYTHON = {
    "with generator": """@contextmanager
def opened() -> Iterator[Line]:
    yield Line()

def go():
    with opened() as x:
        x.check()  # ours
""",
    "with untyped generator": """@contextmanager
def opened():
    yield Line()

def go():
    with opened() as x:
        x.check()  # ours
""",
    "with class": """class Opened:
    def __enter__(self) -> Line:
        return Line()
    def __exit__(self, *a): pass

def go():
    with Opened() as x:
        x.check()  # ours
""",
    "union": """def go(x: Line | Other):
    x.check()  # ours
""",
    "Union[]": """from typing import Union
def go(x: Union[Other, Line]):
    x.check()  # ours
""",
    "union field": """class Desk:
    def __init__(self, x: Other | Line):
        self.x = x
    def go(self):
        self.x.check()  # ours
""",
    "union answer": """def made() -> Other | Line: ...

def go():
    made().check()  # ours
""",
    "union alias": """Any_ = Other | Line

def go(x: Any_):
    x.check()  # ours
""",
    "list of union": """def go(xs: list[Other | Line]):
    for x in xs:
        x.check()  # ours
""",
    "mock spec": """def go():
    x = Mock(spec=Line)
    x.check()  # ours
""",
    "lazy other method": """class Desk:
    def __init__(self):
        self._x = None
    def open(self):
        self._x = Line()
    def go(self):
        self._x.check()  # ours
""",
    "lazy property": """class Desk:
    def __init__(self):
        self._x = None
    @property
    def x(self) -> Line:
        if self._x is None:
            self._x = Line()
        return self._x
    def go(self):
        return self._x is None or self._x.check()  # ours
""",
    "lazy or": """class Desk:
    def __init__(self):
        self._x = None
    def go(self):
        self._x = self._x or Line()
        self._x.check()  # ours
""",
    "lazy in another object": """class Desk:
    x = None

def go(desk: Desk):
    desk.x = Line()
    desk.x.check()  # ours
""",
    "cast": """def go(y):
    x = cast(Line, y)
    x.check()  # ours
""",
    "typevar": """T = TypeVar('T', bound=Line)

def go(x: T) -> T:
    x.check()  # ours
    return x
""",
    "typevar answer": """T = TypeVar('T')

def same(x: T) -> T:
    return x

def go():
    same(Line()).check()  # ours
""",
    "callable": """def go(make: Callable[[], Line]):
    make().check()  # ours
""",
    "walrus": """def found() -> Line | None: ...

def go():
    if (x := found()) is not None:
        x.check()  # ours
""",
    "class handed": """def go(of: type[Line]):
    of().check()  # ours
""",
    "class in a map": """OF = {'a': Line, 'b': Other}

def go(k):
    OF[k]().check()  # ours
""",
    "lambda": """def go(xs: list[Line]):
    return sorted(xs, key=lambda x: x.check())  # ours
""",
    "comprehension": """def go(xs: list[Line]):
    return [x.check() for x in xs]  # ours
""",
    "dataclass field": """from dataclasses import dataclass, field
@dataclass
class Desk:
    x: Line = field(default_factory=Line)

def go():
    Desk().x.check()  # ours
""",
    "default argument": """def go(x=Line()):
    x.check()  # ours
""",
    "a shape class": """class Checks(Protocol):
    def check(self) -> bool: ...  # ours

def go(x: Checks):
    x.check()  # ours
""",
    "class with no such member": """class Holder:
    def __getattr__(self, name): return getattr(Line(), name)

def go(x: Holder):
    x.check()  # ours
""",
    "iter protocol": """class Lines:
    def __iter__(self) -> Iterator[Line]: ...

def go(xs: Lines):
    for x in xs:
        x.check()  # ours
""",
    "getitem": """class Lines:
    def __getitem__(self, k) -> Line: ...

def go(xs: Lines):
    xs[0].check()  # ours
""",
    "call": """class Maker:
    def __call__(self) -> Line: ...

def go(make: Maker):
    make().check()  # ours
""",
    "nested fn": """def go():
    x = Line()
    def inner():
        x.check()  # ours
    inner()
""",
    "global": """X = None

def open_():
    global X
    X = Line()

def go():
    X.check()  # ours
""",
    "another's hint": """def go(x: Other):
    x.check()  # another's
""",
    "another's made": """def go():
    Other().check()  # another's
    x = Other()
    x.check()  # another's
""",
    "another's optional": """def go(x: Other | None):
    x.check()  # another's
""",
    "another's field": """class Desk:
    def __init__(self, x: Other):
        self.x = x
    def go(self, l: Line):
        self.x.check()  # another's
""",
    "outside module": """def go(l: Line):
    json.check()  # another's
""",
    "outside class": """def go(l: Line):
    x = re.Pattern()
    x.check()  # another's
    Mock().check()  # another's
""",
    "plain": """def go(x: str, l: Line):
    x.check()  # another's
    'a'.check()  # another's
""",
    "another's with": """class Opened:
    def __enter__(self) -> Other: ...
    def __exit__(self, *a): pass

def go(l: Line):
    with Opened() as x:
        x.check()  # another's
""",
    "another's lazy": """class Desk:
    def __init__(self):
        self._other = None
    def open(self):
        self._other = Other()
    def go(self, l: Line):
        self._other.check()  # another's
""",
    "another's union": """class Third:
    def check(self): ...

def go(x: Other | Third, l: Line):
    x.check()  # another's
""",
    "another's list": """def go(xs: list[Other], l: Line):
    for x in xs:
        x.check()  # another's
""",
}
_SCRIPT_CLASS = "export class {name} {{\n  check(): boolean {{\n    return true;\n  }}\n}}\n"
_SCRIPT_IMPORTS = "import { Line } from '../a/line';\nimport { Other } from '../a/other';\n\n"
_SCRIPT = {
    "ternary": """export function go(is: boolean) {
  const x = is ? new Line() : undefined;
  x?.check(); // ours
}
""",
    "union": """export function go(x: Line | Other) {
  x.check(); // ours
}
""",
    "union type": """type One = Line | Other;
export function go(x: One) {
  x.check(); // ours
}
""",
    "??": """export function go(y?: Line) {
  const x = y ?? new Line();
  x.check(); // ours
}
""",
    "let later": """export function go() {
  let x = null;
  x = new Line();
  x.check(); // ours
}
""",
    "lazy": """class Desk {
  private x = null;
  open() { this.x = new Line(); }
  go() { this.x.check(); } // ours
}
""",
    "generic": """export function go() {
  const x = useRef<Line>(null);
  x.current.check(); // ours
}
""",
    "as": """export function go(y: any) {
  const x = y as Line;
  x.check(); // ours
}
""",
    "destructured": """export function go({ x }: { x: Line }) {
  x.check(); // ours
}
""",
    "forEach": """export function go(xs: Line[]) {
  xs.forEach(x => x.check()); // ours
}
""",
    "map get": """const xs = new Map<string, Line>();
export function go() {
  xs.get('a')?.check(); // ours
}
""",
    "another's": """export function go(x: Other, l: Line) {
  x.check(); // another
}
""",
    "another's ternary": """export function go(is: boolean, l: Line) {
  const x = is ? new Other() : undefined;
  x?.check(); // another
}
""",
    "another's union": """export function go(x: Other | null, l: Line) {
  x?.check(); // another
}
""",
}


def _told(marked: str, project: EditedProject, answer: dict, uses: dict[str, str], suffix: str) -> dict[str, list[str]]:
    """Each line of uses marked with marked, as whether the rename wrote it, named it, or did neither, by the use."""
    named = [*answer["calls_left_alone"], *answer["mentions_left"]]
    texts = project.texts
    found: dict[str, list[str]] = {}
    for at, (says, code) in enumerate(uses.items()):
        file = f"use/use_{at}{suffix}"
        for line, written in enumerate(texts[file].split("\n"), start=1):
            if written.endswith(marked):
                is_named = any(each.startswith(f"{file} line {line}:") for each in named)
                found.setdefault(says, []).append("written" if "verify" in written else "named" if is_named else "silent")
    return found


def _renamed(uses: dict[str, str], imports: str, declared: str, suffix: str, format: str) -> tuple[EditedProject, dict]:
    files = {f"a/line{suffix}": declared.format(name="Line"), f"a/other{suffix}": declared.format(name="Other")}
    files |= {f"use/use_{at}{suffix}": f"{imports}{code}" for at, code in enumerate(uses.values())}
    project = EditedProject(files, formats=(format,), is_read=False)
    return project, project.call("ooad-class.rename_member", file=f"a/line{suffix}", read_path="a/line", member="a/line/check", name="verify")


with description("a member renamed whose object code reaches in many ways"):
    with before.all:
        self.python = _renamed(_PYTHON, _PYTHON_IMPORTS, _PYTHON_CLASS, ".py", "python")
        self.script = _renamed(_SCRIPT, _SCRIPT_IMPORTS, _SCRIPT_CLASS, ".ts", "typescript")

    with after.all:
        projects_closed()

    with it("should be written or named on every line of Python that may reach its class"):
        told = _told("# ours", *self.python, _PYTHON, ".py")
        expect({says: each for says, each in told.items() if "silent" in each}).to(equal({}))

    with it("should be written or named on every line of a script that may"):
        told = _told("// ours", *self.script, _SCRIPT, ".ts")
        expect({says: each for says, each in told.items() if "silent" in each}).to(equal({}))

    with it("should be neither on a line of an object proved to be another class's"):
        told = {**_told("# another's", *self.python, _PYTHON, ".py"), **_told("// another's", *self.script, _SCRIPT, ".ts")}
        expect({says: each for says, each in told.items() if set(each) != {"silent"}}).to(equal({}))
