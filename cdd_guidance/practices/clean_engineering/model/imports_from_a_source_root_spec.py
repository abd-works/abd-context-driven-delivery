"""A class renamed, moved or given another member in a project that keeps its code in `src/`, whose files import it as
`shop.ledger`: each file that imports it, a test outside `src/` too, is found, as the project's read finds it, and an
import none can follow is told (card e8ba6f4fecb3)."""

import re
from typing import Any

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

# A place an edit writes stands between « and », called what it names.
_CLASS, _MODULE, _MEMBER = "«Ledger»", "«shop.ledger»", "«record»"
_FILE, _TEST = "src/shop/ledger.py", "tests/test_ledger.py"
# The class's path on the graph, which leaves the source root out.
_READ_PATH = "shop/ledger"
_LEDGER = f"class {_CLASS}:\n    def {_MEMBER}(self, n: int) -> int:\n        return n\n"
_DESK = f"from {_MODULE} import {_CLASS}\n\n\ndef used(ledger: {_CLASS}) -> int:\n    return ledger.{_MEMBER}(1)\n"
_TESTED = f"from unittest.mock import patch\n\nfrom {_MODULE} import {_CLASS}\n\n\ndef test_it() -> None:\n    assert {_CLASS}().{_MEMBER}(1)\n"
_PYTHON = {_FILE: _LEDGER, "src/shop/desk.py": _DESK, _TEST: _TESTED}
_TS_LEDGER = f"export class {_CLASS} {{\n  {_MEMBER}(n: number): number {{ return n; }}\n}}\n"
_TS_DESK = f"import {{ {_CLASS} }} from 'shop/ledger';\n\nexport function used(ledger: {_CLASS}): number {{\n  return ledger.{_MEMBER}(1);\n}}\n"
_TYPESCRIPT = {"src/shop/ledger.ts": _TS_LEDGER, "src/shop/desk.ts": _TS_DESK, "tests/ledger.test.ts": _TS_DESK}

_PROJECTS: dict[str, dict[str, str]] = {
    "a package in src": _PYTHON,
    "a package in src with a file of its own": {**_PYTHON, "src/shop/__init__.py": f"from {_MODULE} import {_CLASS}\n"},
    "a project of several packages": {"src/till/till.py": "class Till:\n    pass\n", **{f"b/{file}": text.replace("«", "").replace("»", "") for file, text in _PYTHON.items()}, **_PYTHON},
    "scripts read through a base url": {"tsconfig.json": '{"compilerOptions": {"baseUrl": "src"}}', **_TYPESCRIPT},
    "scripts read through a path alias of every folder": {"tsconfig.json": '{"compilerOptions": {"baseUrl": ".", "paths": {"*": ["./src/*"]}}}', **_TYPESCRIPT},
}
_RENAMES: dict[str, tuple[dict[str, str], dict[str, str]]] = {
    "ooad-class.rename": ({"name": "Journal"}, {_CLASS: "Journal"}),
    "ooad-class.rename_member": ({"member": "record", "name": "keep"}, {_MEMBER: "keep"}),
}


def _written(files: dict[str, str], named: dict[str, str]) -> dict[str, str]:
    """files with each marked name as named calls it, or as it was."""
    return {file: re.sub("«([^»]*)»", lambda found: named.get(found.group(), found.group(1)), text) for file, text in files.items()}


def _edited(files: dict[str, str], tool: str, is_read: bool, **arguments: str) -> tuple[EditedProject, dict[str, Any]]:
    """The project of files once tool is called on its class, and the answer."""
    declaring = next(file for file in files if file.startswith("src/shop/ledger."))
    project = EditedProject(_written(files, {}), ("markdown", "python" if declaring.endswith(".py") else "typescript"), is_read)
    if "member" in arguments:
        arguments["member"] = f"{_READ_PATH}/{arguments['member']}"
    return project, project.call(tool, file=declaring, read_path=_READ_PATH, **arguments)


_CASES = [(project, tool, is_read) for project in _PROJECTS for tool in _RENAMES for is_read in (True, False)]


with description("a class renamed, or its member, that files import from a source root"):
    with before.all:
        self.renamed = {(project, tool, is_read): _edited(_PROJECTS[project], tool, is_read, **_RENAMES[tool][0]) for project, tool, is_read in _CASES}

    with after.all:
        projects_closed()

    with it("should be renamed in each of them, by a graph that read the files and as the first call of a fresh server"):
        wanted = {(project, tool, is_read): _written(_PROJECTS[project], _RENAMES[tool][1]) for project, tool, is_read in _CASES}
        expect({case: project.texts for case, (project, _answer) in self.renamed.items() if project.texts != wanted[case]}).to(equal({}))

    with it("should have nothing left to tell"):
        expect({case: answer["mentions_left"] for case, (_project, answer) in self.renamed.items() if answer["mentions_left"]}).to(equal({}))

    with context("and the graph compared with a fresh read"):
        with before.all:
            self.differing = {case: project.differences for case, (project, _answer) in self.renamed.items() if case[2]}

        with it("should hold what the files now say"):
            expect({case: differences for case, differences in self.differing.items() if differences}).to(equal({}))


with description("a class moved that files import from a source root"):
    with before.all:
        self.moved = {is_read: _edited(_PYTHON, "ooad-class.move_to", is_read, to="src/shop/books.py") for is_read in (True, False)}
        self.differences = self.moved[True][0].differences

    with after.all:
        projects_closed()

    with it("should be imported from its new file by each of them, as they spell its package"):
        wanted = _written({**{file: text for file, text in _PYTHON.items() if file != _FILE}, "src/shop/books.py": _LEDGER}, {_MODULE: "shop.books"})
        expect({is_read: project.texts for is_read, (project, _answer) in self.moved.items()}).to(equal({True: wanted, False: wanted}))

    with it("should leave the graph holding what the files now say"):
        expect(self.differences).to(equal(set()))


with description("a member declared again under another name, of a class files import from a source root"):
    with before.all:
        self.edited = {is_read: _edited(_PYTHON, "ooad-class.edit_member", is_read, member="record", declaration="keep(n: int): int") for is_read in (True, False)}
        self.differences = self.edited[True][0].differences

    with after.all:
        projects_closed()

    with it("should tell each call the edit leaves, in a test outside the source root too"):
        told = ["src/shop/desk.py line 5: return ledger.record(1)", "tests/test_ledger.py line 7: assert Ledger().record(1)"]
        expect({is_read: answer["mentions_left"] for is_read, (_project, answer) in self.edited.items()}).to(equal({True: told, False: told}))

    with it("should leave the graph holding no call of the old name"):
        expect(self.differences).to(equal(set()))


with description("a class given a base and a type that another package of the source root declares"):
    with before.all:
        self.project = EditedProject({**_written(_PYTHON, {}), "src/till/till.py": "class Till:\n    pass\n", "src/shop/money.py": "class Money:\n    pass\n"})
        self.project.call("ooad-class.set_bases", file="src/till/till.py", read_path="till/till", bases=["Ledger"])
        self.project.call("ooad-class.new_member", file="src/till/till.py", read_path="till/till", declaration="paid: Money")
        self.written = self.project.texts["src/till/till.py"]
        self.project.call("ooad-class.move_to", file=_FILE, read_path=_READ_PATH, to="src/shop/books.py")

    with after.all:
        projects_closed()

    with it("should import both as the project's files spell them"):
        expect(self.written.split("\n")[:2]).to(equal(["from shop.ledger import Ledger", "from shop.money import Money"]))

    with it("should import its base from the file a move takes the base to next"):
        expect(self.project.texts["src/till/till.py"]).to(contain("from shop.books import Ledger\n"))


with description("a class that a file imports by a path no search can follow"):
    with before.all:
        files = {**_PYTHON, "lib/shop/ledger.py": "class Ledger:\n    pass\n", "use.py": _DESK, "docs/notes.md": "Read `shop.ledger.Ledger` first.\n"}
        edits = {"ooad-class.rename": {"name": "Journal"}, "ooad-class.move_to": {"to": "src/shop/books.py"}, "ooad-class.rename_member": {"member": "record", "name": "keep"}}
        self.told = {tool: _edited(files, tool, True, **arguments)[1] for tool, arguments in edits.items()}

    with after.all:
        projects_closed()

    with it("should tell the lines of it a rename left"):
        expect(self.told["ooad-class.rename"]["mentions_left"]).to(contain("use.py lines 1, 4: from shop.ledger import Ledger"))

    with it("should tell the lines of it, and of a document, a move left"):
        expect(self.told["ooad-class.move_to"]["mentions_left"]).to(equal(["tests/test_ledger.py line 3: from shop.ledger import Ledger", "use.py line 1: from shop.ledger import Ledger", "docs/notes.md line 1: Read `shop.ledger.Ledger` first."]))

    with it("should tell the lines of it a rename of a member left"):
        answer = self.told["ooad-class.rename_member"]
        expect([*answer["calls_left_alone"], *answer["mentions_left"]]).to(contain("use.py line 5: return ledger.record(1)"))
