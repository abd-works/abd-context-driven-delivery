"""A class or a member renamed where people write its name every other way: in a file of another ending, through an alias a
tsconfig writes its own way, in a string, under a card's other forms, and in prose. Each place that means it is written,
and each other line that still names it is told with the answer (card e8ba6f4fecb3)."""

import re
from typing import Any

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

# A place the rename writes stands between « and »; every other place keeps the name.
_MARKED = re.compile(r"«[^»]*»")
_CLASS, _MEMBER = "ooad-class.rename", "ooad-class.rename_member"
_LINE = "class Line:\n    price: int = 0\n\n    def «total»(self) -> int:\n        return self.price\n"
_LINE_CARD = "# a\n\n## Line\n\nA *Line* is one.\n\n------\n+ price: int\n----\n+ «total»(): int\n"
_TS_LINE = "export class Line {\n  price = 0;\n  «total»(): number { return this.price; }\n}\n"
_TOTAL = (_MEMBER, {"member": "a/line/total", "name": "amount"})
_WORDS = (_MEMBER, {"member": "a/line/words", "name": "_heads"})
_PRICE = (_MEMBER, {"member": "a/line/price", "name": "cents"})


def _tsconfig(text: str) -> dict[str, str]:
    """A project whose file imports the class through an alias text, its tsconfig.json, declares."""
    return {
        "tsconfig.json": text,
        "src/a/line.ts": _TS_LINE,
        "src/a/index.ts": "export { Line } from './line';\n",
        "src/use.ts": "import { Line } from '@/a/line';\n\nexport function used(one: Line): number {\n  return one.«total»();\n}\n",
    }


_SRC = (_MEMBER, {"member": "src/a/line/total", "name": "amount"})

# Each project with the rename made in it, and what its answer still tells: the calls and the mentions.
_WRITTEN: dict[str, tuple[dict[str, str], tuple[str, dict]]] = {
    "scripts of other endings that use a TypeScript class": (
        {
            "a/line.ts": _TS_LINE,
            "a/view.tsx": "import { Line } from './line';\n\nexport function View(one: Line) {\n  return <b>{one.«total»()}</b>;\n}\n",
            "a/plain.js": "import { Line } from './line.js';\n\nexport const made = new Line().«total»();\n",
        },
        _TOTAL,
    ),
    "scripts of other endings that import the class": (
        {
            "a/line.ts": "export class «Line» {}\n",
            "a/view.tsx": "import { «Line» } from './line';\n\nexport const View = ({ one }: { one: «Line» }) => <b>{String(one)}</b>;\n",
            "a/list.jsx": "import { «Line» } from './line.js';\n\nexport const List = () => <b>{String(new «Line»())}</b>;\n",
            "a/plain.js": "import { «Line» } from './line.js';\n\nexport const made = new «Line»();\n",
        },
        (_CLASS, {"name": "Row"}),
    ),
    "a class a .tsx file declares": ({"a/line.tsx": _TS_LINE}, _TOTAL),
    "an alias in a tsconfig with comments and trailing commas": (_tsconfig('{\n  /* the\n     paths */\n  "compilerOptions": { "baseUrl": ".", "paths": { "@/*": ["src/*"], }, }, // here\n}\n'), _SRC),
    "an alias from a base url of its own": (_tsconfig('{"compilerOptions": {"baseUrl": "./src", "paths": {"@/*": ["*"]}}}'), _SRC),
    "an alias in the config a tsconfig extends": ({**_tsconfig('{"extends": "./tsconfig.base.json"}'), "tsconfig.base.json": '{"compilerOptions": {"paths": {"@/*": ["./src/*"]}}}'}, _SRC),
    "an alias with no star, of a folder's index": (
        {
            **_tsconfig('{"compilerOptions": {"paths": {"@shop": ["./src/a/index.ts"], "@/*": ["./src/*"]}}}'),
            "src/use.ts": "import { Line } from '@shop';\nimport { Line as Passed } from '@/a';\n\nexport const used = (one: Line, two: Passed) => one.«total»() + two.«total»();\n",
        },
        _SRC,
    ),
    "a subclass that imports its base through the package": (
        {
            "a/__init__.py": "from a.line import Line\n",
            "a/line.py": _LINE,
            "b/half.py": "from a import Line\n\n\nclass Half(Line):\n    def «total»(self) -> int:\n        return super().«total»() // 2\n",
        },
        _TOTAL,
    ),
    "two subclasses of one name, each in a file of its own": (
        {
            "a/line.py": _LINE,
            "b/half.py": "from a.line import Line\n\n\nclass Part(Line):\n    def «total»(self) -> int:\n        return 1\n",
            "c/third.py": "from a.line import Line\n\n\nclass Part(Line):\n    def «total»(self) -> int:\n        return 2\n",
            "c/use.py": "from b import half\nfrom c import third\n\nprint(half.Part().«total»(), third.Part().«total»())\n",
        },
        _TOTAL,
    ),
    "a field that subclasses give another value": (
        {
            "a/line.py": _LINE.replace("price", "«price»").replace("«total»", "total"),
            "b/flat.py": "from a.line import Line\n\n\nclass Flat(Line):\n    «price» = 4\n\n\nclass Pair(Flat):\n    «price», count = 4, 2\n",
            "b/kept.py": "from a.line import Line\n\n\nclass Kept(Line):\n    def __init__(self) -> None:\n        super().__init__()\n        self.«price» = 4\n",
            "c/made.py": "from b.kept import Kept\n\n\nclass Made(Kept):\n    def grow(self) -> None:\n        self.«price» = 5\n",
        },
        _PRICE,
    ),
    "a subclass and a docstring that reads like one": (
        {
            "a/line.py": _LINE,
            "b/half.py": '"""Holds the class that extends Line, such as\na class Half(Line) of b."""\n\nfrom a.line import Line\n\n\nclass Half(Line):\n    def «total»(self) -> int:\n        return super().«total»() // 2\n',
        },
        _TOTAL,
    ),
    "a script's subclass below a comment that reads like one": (
        {"a/line.ts": _TS_LINE, "b/half.ts": "import { Line } from '../a/line';\n\n/* The\n * class that extends Line */\nexport class Half extends Line {\n  «total»(): number { return super.«total»() / 2; }\n}\n"},
        _TOTAL,
    ),
    "strings that name a member of the class": (
        {
            "a/line.py": _LINE,
            "t/line_use.py": 'from unittest.mock import patch\n\nfrom a.line import Line\n\n\ndef used(monkeypatch) -> None:\n    with patch.object(Line, "«total»"), patch("a.line.Line.«total»"):\n        monkeypatch.setattr(Line, "«total»", 3)\n',
            "t/far_use.py": 'from unittest.mock import patch\n\n\n@patch("a.line.Line.«total»")\ndef used(one) -> None:\n    pass\n',
        },
        _TOTAL,
    ),
    "strings that name the class by its path": (
        {"a/line.py": "class «Line»:\n    pass\n", "t/far_use.py": 'from unittest.mock import patch\n\n\n@patch("a.line.«Line»")\n@patch("a.line.«Line».total")\ndef used(one, two) -> None:\n    pass\n'},
        (_CLASS, {"name": "Row"}),
    ),
    "a property with a setter and a deleter": (
        {
            "a/line.py": "class Line:\n    def __init__(self) -> None:\n        self._price = 0\n\n    @property\n    def «price»(self) -> int:\n        return self._price\n\n    @«price».setter\n    def «price»(self, to: int) -> None:\n        self._price = to\n\n    @«price».deleter\n    def «price»(self) -> None:\n        self._price = 0\n"
        },
        _PRICE,
    ),
    "a property beside a private field the class declares": (
        {"a/line.py": "class Line:\n    LIMIT: int = 3\n    _price: int = 0\n\n    @property\n    def «price»(self) -> int:\n        return self._price\n"},
        _PRICE,
    ),
    "a script's class whose constructor declares its fields on one line": (
        {"a/line.ts": "export class Line {\n  constructor(private price: number, readonly label: string) {}\n\n  «total»(): number {\n    return this.price;\n  }\n}\n"},
        _TOTAL,
    ),
    "a constructor's parameter called as a function beside it": (
        {
            "a/line.py": "class Line:\n    «price»: int = 0\n",
            "b/other.py": "def line() -> int:\n    return 1\n",
            "b/till.py": "from a.line import Line\n\n\nclass Till:\n    def __init__(self, line: Line) -> None:\n        self.price = line.«price»\n",
        },
        _PRICE,
    ),
    "a card that lists its operations under its properties": ({"a/line.py": _LINE, "a/.context/a-model.md": _LINE_CARD.replace("----\n+ «", "+ «")}, _TOTAL),
    "a card that writes a private member without its underscore": (
        {
            "a/line.py": "class Line:\n    def «_words»(self) -> int:\n        return 1\n\n    def all(self) -> int:\n        return self.«_words»()\n",
            "a/.context/a-model.md": "# a\n\n## Line\n\nA *Line* is one.\n\n------\n----\n+ all(): int\n\t-> «words»()\n+ «words»(): int\n",
        },
        _WORDS,
    ),
    "a card that marks a private member by its stroke alone": (
        {
            "a/line.py": "class Line:\n    def «_words»(self) -> int:\n        return 1\n\n    def all(self) -> int:\n        return self.«_words»()\n",
            "a/.context/a-model.md": "# a\n\n## Line\n\nA *Line* is one.\n\n------\n----\n+ all(): int\n\t-> «words»()\n- «words»(): int\n",
        },
        _WORDS,
    ),
}


def _before(files: dict[str, str]) -> dict[str, str]:
    return {file: text.replace("«", "").replace("»", "") for file, text in files.items()}


def _after(files: dict[str, str], name: str) -> dict[str, str]:
    """files as the rename leaves them: name at each marked place, without its underscore where the place has none."""

    def written(place: re.Match) -> str:
        return name if not name.startswith("_") or place.group().startswith("«_") else name.lstrip("_")

    return {file: _MARKED.sub(written, text) for file, text in files.items()}


def _renamed(files: dict[str, str], rename: tuple[str, dict], is_read: bool = True) -> tuple[EditedProject, dict[str, Any]]:
    """The project of files once rename is made in it, and the answer. The class is the one the first code file but the
    configs declares."""
    tool, arguments = rename
    declaring = next(file for file in files if not file.endswith((".json", ".md", "__init__.py")))
    language = "python" if declaring.endswith(".py") else "typescript"
    project = EditedProject(_before(files), ("markdown", language), is_read)
    read_path = arguments["member"].rsplit("/", 1)[0] if "member" in arguments else declaring.rsplit(".", 1)[0]
    return project, project.call(tool, file=declaring, read_path=read_path, **arguments)


def _told(answer: dict[str, Any]) -> list[str]:
    return [*answer["calls_left_alone"], *answer["cards_left_alone"], *answer["mentions_left"]]


_WAYS = [(says, is_read) for says in _WRITTEN for is_read in (True, False)]

_READS_BY_TEXT = '''from operator import attrgetter

from a.line import Line
from b.receipt import Receipt


def used(line, rows: list[Line], receipt: Receipt) -> list:
    total = sum(getattr(row, "total")() for row in rows)
    receipt.add(total=receipt.total)
    # each gives its total
    return [total, attrgetter("total"), built(total=3)]
'''
_RECEIPT = 'class Receipt:\n    """Its `total` is kept."""\n\n    total: int = 0\n\n    def add(self, total: int) -> None:\n        self.total = total\n'
_VUE = "<script>\nimport { Line } from '../a/line';\n</script>\n<template><b>{{ line.total }}</b></template>\n"
_NOTES = "# Notes\n\nCall `Line.total()` for what a Line gives.\n\nEach Line has a total.\n"
_PROSE_CARD = _LINE_CARD.replace("A *Line* is one.", "A *Line* is one, whose sum `total` gives.")


with description("a member or a class renamed where its name is written in a way of its own"):
    with before.all:
        self.renamed = {(says, is_read): _renamed(*_WRITTEN[says], is_read) for says, is_read in _WAYS}

    with after.all:
        projects_closed()

    with it("should be renamed there, by a graph that read the files and as the first call of a fresh server alike"):
        texts = {each: project.texts for each, (project, _answer) in self.renamed.items()}
        wanted = {(says, is_read): _after(_WRITTEN[says][0], _WRITTEN[says][1][1]["name"]) for says, is_read in _WAYS}
        expect({each: held for each, held in texts.items() if held != wanted[each]}).to(equal({}))

    with it("should have nothing left to tell"):
        expect({each: _told(answer) for each, (_project, answer) in self.renamed.items() if _told(answer)}).to(equal({}))

    with context("and the graph compared with a fresh read"):
        with before.all:
            self.differing = [says for says, is_read in _WAYS if is_read and self.renamed[says, True][0].differences]

        with it("should hold what the files now say"):
            expect(self.differing).to(equal([]))

    with context("and a change of the document waited for"):
        with before.all:
            self.waiting = {each: project.call("graph.synch")["waiting"] for each, (project, _answer) in self.renamed.items() if "card" in each[0]}

        with it("should leave none waiting, so the next edit reaches the card"):
            expect([waiting for waiting in self.waiting.values() if waiting]).to(equal([]))


with description("a member renamed that other files name where no rename can write it"):
    with before.all:
        files = {"a/line.py": _LINE, "a/.context/a-model.md": _PROSE_CARD, "b/receipt.py": _RECEIPT, "c/use.py": _READS_BY_TEXT, "web/line.vue": _VUE, "docs/notes.md": _NOTES}
        self.files = files
        self.told = {is_read: _renamed(files, _TOTAL, is_read) for is_read in (True, False)}

    with after.all:
        projects_closed()

    with it("should tell each line that still names it, by file, and not another class's"):
        expect(self.told[True][1]["mentions_left"]).to(equal([
            'c/use.py lines 8, 11: total = sum(getattr(row, "total")() for row in rows)',
            "web/line.vue line 4: <template><b>{{ line.total }}</b></template>",
            "a/.context/a-model.md line 5: A *Line* is one, whose sum `total` gives.",
            "docs/notes.md line 3: Call `Line.total()` for what a Line gives.",
            'the word "total" in a sentence: c/use.py line 10; docs/notes.md line 5',
        ]))

    with it("should tell the same as the first call of a fresh server"):
        expect(self.told[False][1]["mentions_left"]).to(equal(self.told[True][1]["mentions_left"]))

    with it("should leave those lines as they were"):
        expect(self.told[True][0].texts).to(equal(_after(self.files, "amount")))


with description("a member renamed once another hand changed its class's file"):
    with before.all:
        files = {"a/line.py": _LINE, "c/use.py": "from a.line import Line\n\n\ndef used(line: Line) -> list:\n    return [line.«total»(), getattr(line, \"total\")]\n"}
        self.files = {**files, "a/line.py": f"# By hand.\n{_LINE}"}
        self.project = EditedProject(_before(files))
        (self.project.root / "a/line.py").write_text(_before(self.files)["a/line.py"], encoding="utf-8", newline="\n")
        tool, arguments = _TOTAL
        self.answer = self.project.call(tool, file="a/line.py", read_path="a/line", **arguments)
        self.differences = self.project.differences

    with after.all:
        projects_closed()

    with it("should be renamed on the file as that hand left it"):
        expect(self.project.texts).to(equal(_after(self.files, "amount")))

    with it("should tell what still names it"):
        expect(self.answer["mentions_left"]).to(equal(['c/use.py line 5: return [line.amount(), getattr(line, "total")]']))

    with it("should leave the graph holding what the files now say"):
        expect(self.differences).to(equal(set()))


with description("a member declared again under another name"):
    with before.all:
        files = {"a/line.py": _LINE, "c/use.py": "from a.line import Line\n\n\ndef used(line: Line) -> int:\n    return line.total()\n"}
        self.answer = _renamed(files, ("ooad-class.edit_member", {"member": "a/line/total", "declaration": "amount(): int"}))[1]

    with after.all:
        projects_closed()

    with it("should tell each line that still calls it by the old name, which this edit leaves as it was"):
        expect(self.answer["mentions_left"]).to(equal(["c/use.py line 5: return line.total()"]))


with description("a class renamed that its card's prose and other documents name"):
    with before.all:
        files = {
            "a/line.py": "class «Line»:\n    pass\n",
            "a/.context/a-model.md": "# a\n\n## «Line»\n\nOne, as a Line of a shop is.\n\n------\n",
            "web/line.vue": _VUE,
            "v/line.py": "class Line:\n    pass\n",
            "v/.context/v-model.md": "# v\n\n## Line\n\nA `Line` of v.\n\n------\n",
            "docs/notes.md": _NOTES,
        }
        self.files = files
        self.project, self.answer = _renamed(files, (_CLASS, {"name": "Row"}))

    with after.all:
        projects_closed()

    with it("should tell each line that keeps its old name, and none of another class of that name"):
        expect(self.answer["mentions_left"]).to(equal([
            "web/line.vue line 2: import { Line } from '../a/line';",
            "a/.context/a-model.md line 5: One, as a Line of a shop is.",
            "docs/notes.md line 3: Call `Line.total()` for what a Line gives.",
            'the word "Line" in a sentence: docs/notes.md line 5',
        ]))

    with it("should write the class's own code and card alone"):
        expect(self.project.texts).to(equal(_after(self.files, "Row")))


with description("a class renamed in a script project whose tsconfig cannot be read"):
    with before.all:
        files = {"tsconfig.json": '{"compilerOptions": {"paths": \n', "a/line.ts": "export class «Line» {}\n", "b/use.ts": "import { Line } from '@/a/line';\n"}
        self.mentions = _renamed(files, (_CLASS, {"name": "Row"}))[1]["mentions_left"]

    with after.all:
        projects_closed()

    with it("should name the config"):
        expect(self.mentions[0].split(":")[0]).to(equal("tsconfig.json could not be read, so no import through its aliases was followed"))

    with it("should name the line that may import the class through it"):
        expect(self.mentions).to(contain("b/use.ts line 1: import { Line } from '@/a/line';"))


with description("a member of a common name renamed"):
    with before.all:
        uses = {f"c/use_{at}.py": "from a.line import Line\n\n" + "".join(f'made_{each} = getattr(Line(), "total")\n' for each in range(15)) for at in range(42)}
        self.mentions = _renamed({"a/line.py": _LINE, **uses}, _TOTAL)[1]["mentions_left"]

    with after.all:
        projects_closed()

    with it("should tell the first lines of a file and how many more there are"):
        expect(self.mentions[0]).to(equal('c/use_0.py lines 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 and 3 more: made_0 = getattr(Line(), "total")'))

    with it("should tell the first files and how many more there are"):
        expect((len(self.mentions), self.mentions[-1])).to(equal((41, "and 30 more lines, in 2 files")))


with description("a member renamed whose name files that never name its class write as text"):
    with before.all:
        counted = "class Line:\n    def line_count(self) -> int:\n        return 1\n"
        own = 'class Receipt:\n    total: int = 0\n\n    def said(self) -> str:\n        return getattr(self, "total")\n'
        files = {
            "a/line.py": _LINE,
            "b/receipt.py": own,
            "c/get.py": 'def shown(one, total) -> list:\n    return [total, one.get_fact("total")]\n',
            "web/tool.ts": "export const total = 3;\nexport const told = call('line.total');\n",
            "web/line.json": '{\n  "of": "the total",\n  "total": 3\n}\n',
            "web/package-lock.json": '{"total": 3}\n',
            "docs/far.md": "# Far\n\nThe total is read by `total`.\nSee the total.\n",
        }
        self.told = {is_read: _renamed(files, _TOTAL, is_read)[1]["mentions_left"] for is_read in (True, False)}
        script = "export const shown = (answer: any) => answer.line_count;\n"
        self.of_its_own = _renamed({"a/line.py": counted, "web/shown.ts": script}, (_MEMBER, {"member": "a/line/line-count", "name": "size"}))[1]["mentions_left"]
        many = {f"c/get_{at:02}.py": 'def shown(one) -> list:\n' + "".join(f'    one.get_fact("total", {each})\n' for each in range(6)) for at in range(15)}
        self.common = _renamed({"a/line.py": _LINE, **many}, _TOTAL)[1]["mentions_left"]

    with after.all:
        projects_closed()

    with it("should tell those files together, and none whose own class holds a member of that name"):
        expect(self.told[True]).to(equal(['"total" in files that never name Line: c/get.py line 2; web/tool.ts line 2; web/line.json line 3; docs/far.md line 3']))

    with it("should tell the same as the first call of a fresh server"):
        expect(self.told[False]).to(equal(self.told[True]))

    with it("should tell the code of another language that reads it, when the name is no word of a sentence"):
        expect(self.of_its_own).to(equal(['"line_count" in files that never name Line: web/shown.ts line 1']))

    with it("should tell the first files of a common word, the first lines of each, and how many more files there are"):
        expect(self.common[0].split("; ")[0]).to(equal('"total" in files that never name Line: c/get_00.py lines 2, 3, 4 and 3 more'))
        expect(self.common[0].endswith("c/get_11.py lines 2, 3, 4 and 3 more; and 3 more files")).to(equal(True))
