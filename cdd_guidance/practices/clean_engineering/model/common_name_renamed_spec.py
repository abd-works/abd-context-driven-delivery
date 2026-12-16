"""A member renamed that shares its name with one half the project calls, as `Format.group` does with a match of a regular
expression: the files that may call it are read, and the others are told, not read (card e8ba6f4fecb3)."""

from expects import be_empty, contain, equal, expect, have_len
from mamba import after, before, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_MATCHING = 'import re\n\n\ndef first_{at}(text: str) -> str:\n    return re.match("a+", text).group()\n'
_OFTEN = {f"text/first_{at}.py": _MATCHING.format(at=at) for at in range(70)}
# Each way an object of the class reaches a file that does not name the class: a function's answer, a field, a constant
# and what a list holds.
_CALLING = {
    "shop/use_answer.py": "from shop.format import made\n\nprint(made().group())\n",
    "shop/use_field.py": "from shop.page import Page\n\n\ndef grouped(page: Page) -> str:\n    return page.format.group()\n",
    "shop/use_constant.py": "from shop.page import PLAIN\n\n\ndef grouped() -> str:\n    return PLAIN.group()\n",
    "shop/use_items.py": "from shop.page import Page\n\n\ndef grouped(page: Page) -> list[str]:\n    return [each.group() for each in page.others]\n",
}
_FORMAT = {
    "shop/format.py": "class Format:\n    def group(self) -> str:\n        return \"code\"\n\n    def named(self) -> str:\n        return self.group()\n\n\ndef made() -> Format:\n    return Format()\n",
    "shop/narrow.py": "from shop.format import Format\n\n\nclass Narrow(Format):\n    def said(self) -> str:\n        return self.group()\n",
    "shop/page.py": "from shop.format import Format\n\nPLAIN = Format()\n\n\nclass Page:\n    def __init__(self, format: Format, others: list[Format]) -> None:\n        self.format = format\n        self.others = others\n",
}


with description("a member renamed whose name half the project calls on other objects"):
    with before.all:
        self.files = {**_FORMAT, **_CALLING, **_OFTEN}
        self.project = EditedProject(self.files, formats=("python",), is_read=False)
        self.answer = self.project.call("ooad-class.rename_member", file="shop/format.py", read_path="shop/format", member="shop/format/group", name="family")
        self.texts = self.project.texts

    with after.all:
        projects_closed()

    with it("should have its new name wherever an object of the class is called by it"):
        ours = {**_FORMAT, **_CALLING}
        expect({file: self.texts[file] for file in ours}).to(equal({file: text.replace("group(", "family(") for file, text in ours.items()}))

    with it("should leave every other call of the name as it was"):
        expect({file: self.texts[file] for file in _OFTEN}).to(equal(_OFTEN))

    with it("should name each of those, since no file read says whose it is"):
        expect(self.answer["calls_left_alone"]).to(have_len(len(_OFTEN)))
        expect(self.answer["calls_left_alone"]).to(contain('text/first_7.py line 5: return re.match("a+", text).group()'))

    with it("should have read none of those files into the graph"):
        reads = self.project.graph.reads
        expect([file for file in _OFTEN if reads.has_read(self.project.root / file)]).to(be_empty)


_QUEUE = {
    "shop/queue.py": "class Queue:\n    def size(self) -> int:\n        return 0\n",
    "shop/use.py": 'from shop.queue import Queue\n\nTOOLSETS = ("Queue", "Bot")\n\n\ndef made() -> Queue:\n    return Queue()\n',
    "shop/through.py": "import shop.queue as queues\n\n\ndef made() -> int:\n    return queues.Queue().size()\n",
}
# Files that write the class's name only in their strings, and import nothing of it, as a spec names the toolsets it serves.
_IN_STRINGS = {f"shop/served_{at}.py": f'TOOLSETS = tuple(f"shop.queue:{{each}}" for each in ("Queue", "Bot"))  # {at}\n' for at in range(3)}


with description("a class renamed on a graph opened by names, whose name some files write only in their strings"):
    with before.all:
        self.project = EditedProject({**_QUEUE, **_IN_STRINGS}, formats=("python", "typescript"), is_read=False)
        self.answer = self.project.call("ooad-class.rename", file="shop/queue.py", read_path="shop/queue", name="ChatQueue")
        self.texts = self.project.texts

    with after.all:
        projects_closed()

    with it("should have its new name wherever the code names the class, through an import or through its module"):
        expect(self.texts["shop/use.py"]).to(equal(_QUEUE["shop/use.py"].replace("Queue()", "ChatQueue()").replace("-> Queue", "-> ChatQueue").replace("import Queue", "import ChatQueue")))
        expect(self.texts["shop/through.py"]).to(contain("queues.ChatQueue()"))

    with it("should leave the strings as they were"):
        expect({file: self.texts[file] for file in _IN_STRINGS}).to(equal(_IN_STRINGS))

    with it("should have read none of the files that write the name only in their strings into the graph"):
        reads = self.project.graph.reads
        expect([file for file in [*_IN_STRINGS, "shop/use.py"] if reads.has_read(self.project.root / file)]).to(be_empty)
