"""A class's declaration rendered again by its language's adapter for one edit of its class, as a node edit writes it
over the declaration's own lines: the declaration read into the one class it declares, the edit made on that class, and
the declaration rendered before and after it; and the lines a declaration spans in its file (card f2d570bfcb78)."""

from difflib import SequenceMatcher
from pathlib import Path
from types import SimpleNamespace

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotOnClass, UnreadableSource
from cdd_guidance.practices.clean_engineering.model.code_class_model import FieldBehindPropertyUnknown
from cdd_guidance.practices.clean_engineering.model.markdown.class_card import member_declared
from cdd_guidance.practices.clean_engineering.model.member_declaration import MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines
from cdd_guidance.practices.clean_engineering.model.member_place import MemberPlace
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel, MarkdownOoadClass
from harness.graph.file_texts import FileTexts
from harness.markdown.format import Format
from space.session.spec_support.spec_folders import SPEC_FOLDERS

PYTHON = [
    "@dataclass",
    "class ChangeLog(Journal):",
    '    """The session\'s record of every edit."""',
    "",
    "    def append(self, change: NodeChange) -> NodeChange:",
    "        return change",
]
TYPESCRIPT = [
    "/**",
    " * The session's record of every edit.",
    " */",
    "export class ChangeLog extends Journal {",
    "  append(change: NodeChange): NodeChange {",
    "    return change;",
    "  }",
    "}",
]

# A class whose doc comment runs over several lines, as DddReading's does.
PYTHON_DOCUMENTED = [
    "class ChangeLog(Journal):",
    '    """The session\'s record of every edit, in the order the session made them, kept with',
    "    the formats each edit is written in, so a format switched off writes it later.\"\"\"",
    "",
    "    def append(self, change: NodeChange) -> NodeChange:",
    "        return change",
]

# A class that writes each of its properties as a getter, as SessionFilter does.
PYTHON_GETTERS = [
    "class SessionFilter:",
    '    """The areas one session narrows its graph to."""',
    "",
    "    def __init__(self, session: Session) -> None:",
    "        self._session = session",
    "",
    "    @property",
    "    def areas(self) -> dict[str, Area]:",
    "        return {}",
]

# A dataclass whose fields are annotations, beside a getter of its own.
PYTHON_ANNOTATED = [
    "@dataclass",
    "class ChangeLog:",
    "    file: Path",
    "",
    "    @property",
    "    def name(self) -> str:",
    "        return self.file.name",
]

# A class whose fields are class attributes written without an annotation, beside a getter of its own, as Pattern
# writes `pattern = ""` beside graph_overlay.
PYTHON_CLASS_ATTRIBUTES = [
    "class ChangeLog:",
    '    kind = ""',
    "",
    "    @property",
    "    def name(self) -> str:",
    "        return self.kind",
]

# A class whose constructor sets each property it declares from the parameter of that name, as a rendered
# constructor sets it.
PYTHON_FIELDS = [
    "class ChangeLog:",
    "    file: Path",
    "    count: int",
    "",
    "    def __init__(self, file: Path, count: int) -> None:",
    "        self.file = file",
    "        self.count = count",
]
# A TypeScript class whose constructor sets its fields.
TYPESCRIPT_CONSTRUCTED = [
    "export class ChangeLog {",
    "  file: string;",
    "",
    "  constructor(file: string) {",
    "    this.file = file;",
    "  }",
    "}",
]
# A class whose constructor assigns its fields and declares none of them.
PYTHON_FIELDS_ASSIGNED = [
    "class ChangeLog:",
    "    def __init__(self, file: Path, count: int) -> None:",
    "        self.file = file",
    "        self.count = count",
]
# A class whose field owner is declared as an annotation.
PYTHON_OWNER_FIELD = [
    "class ChangeLog:",
    "    owner: str",
]
# A class whose read-only property owner answers a private field of another name, _held_by.
PYTHON_HELD_BY = [
    "class ChangeLog:",
    "    @property",
    "    def owner(self) -> str:",
    "        return self._held_by",
]
# A class whose property owner has a setter, so its constructor sets owner through the setter.
PYTHON_OWNER_SET = [
    "class ChangeLog:",
    "    @property",
    "    def owner(self) -> str:",
    "        return self._held_by",
    "",
    "    @owner.setter",
    "    def owner(self, value: str) -> None:",
    "        self._held_by = value",
]
# A class whose read-only property label joins two fields and answers no one of them.
PYTHON_JOINED_LABEL = [
    "class ChangeLog:",
    "    @property",
    "    def label(self) -> str:",
    '        return f"{self._owner}: {self._note}"',
]
# A class that declares nothing of its own, and the class it extends, whose read-only property owner answers _owner.
PYTHON_EXTENDING = [
    "class ChangeLog(Journal):",
    "    pass",
]
PYTHON_JOURNAL = [
    "class Journal:",
    "    @property",
    "    def owner(self) -> str:",
    "        return self._owner",
]
# A TypeScript class whose getter owner answers the private field _heldBy.
TYPESCRIPT_HELD_BY = [
    "export class ChangeLog {",
    "  get owner(): string {",
    "    return this._heldBy;",
    "  }",
    "}",
]
TYPESCRIPT_OWNER_AND_NOTE = [
    "export class ChangeLog {",
    "  owner: string;",
    "  note: string;",
    "}",
]
JAVASCRIPT_OWNER_AND_NOTE = [
    "export class ChangeLog {",
    "  owner;",
    "  note;",
    "}",
]
TYPESCRIPT_FIELDS = [
    "export class ChangeLog {",
    "  file: string;",
    "  count: number;",
    "",
    "  constructor(file: string, count: number) {",
    "    this.file = file;",
    "    this.count = count;",
    "  }",
    "}",
]


def _edited(language: str, lines: list[str], operation: str, **arguments: str) -> tuple[list[str], list[str]]:
    """The declaration as its language's adapter renders it before operation's edit of its class and after it."""
    adapter = CleanEngineering().formats.adapter_class(language)
    kind = adapter().class_type
    read = kind("ChangeLog", 1).span_read(lines, adapter)
    before = read.declared_in.render_class(read, [], read.declared_in)
    kind("ChangeLog", 1).span_edited(read, operation, arguments)
    return before, read.declared_in.render_class(read, [], read.declared_in)


def _member_added(lines: list[str], declaration: str, language: str = "python", inherited: list[str] | None = None) -> list[str]:
    """The declaration's own lines with the member declaration writes put in among them, as a node edit writes a member
    added through the code (*MemberLines* ``added``); inherited, the lines of a class it extends, gives the getters and
    setters it inherits."""
    adapter = CleanEngineering().formats.adapter_class(language)
    read = adapter().class_type("ChangeLog", 1).span_read(lines, adapter)
    accessors = _read_alone(language, inherited).accessors() if inherited else []
    return MemberLines(read, lines).added(read.member_of(declaration), inherited=accessors)


def _redeclared(lines: list[str], name: str, declaration: str, language: str = "python") -> list[str]:
    """The lines of the declaration that change when the member called name is declared again as declaration says, as a
    class card declares it, each without its indent."""
    adapter = CleanEngineering().formats.adapter_class(language)
    read = adapter().class_type("ChangeLog", 1).span_read(lines, adapter)
    return _changed(lines, MemberLines(read, lines).redeclared(name, MemberDeclaration.read(declaration)))


def _card_member_added(lines: list[str], declaration: str) -> list[str]:
    """The declaration's own lines with the member a class card's declaration writes put in among them, as a node edit
    made on the class's card writes it in the code."""
    adapter = CleanEngineering().formats.adapter_class("python")
    read = adapter().class_type("ChangeLog", 1).span_read(lines, adapter)
    return MemberLines(read, lines).added(member_declared(f"+ {declaration}"))


def _changed(before: list[str], after: list[str]) -> list[str]:
    """The lines after writes in place of before's, or puts in among them, each without its indent."""
    opcodes = SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
    return [line.strip() for tag, _start, _end, start, end in opcodes if tag != "equal" for line in after[start:end]]


def _spanned(language: str, lines: list[str], line: int) -> list[str]:
    """The lines the declaration of the class read at line spans in a file that holds lines under one blank line."""
    root = Path(SPEC_FOLDERS.made())
    (root / "change_log.code").write_text("\n".join(["", *lines]) + "\n", encoding="utf-8")
    node = SimpleNamespace(source=SimpleNamespace(file="change_log.code", start_line=line + 1, end_line=len(lines) + 1), practice=SimpleNamespace(reading=SimpleNamespace(in_graph=SimpleNamespace(source_root=str(root)))))
    kind = CleanEngineering().formats.adapter_class(language)().class_type
    return kind("ChangeLog", 1).standing_on(node).span_lines(FileTexts(), None).text


with description("a class's declaration rendered again for one edit of its class"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with description("in Python"):
        with description("that renames the class"):
            with it("should write the new name on the declaration's line, its bases kept"):
                expect(_changed(*_edited("python", PYTHON, "rename", name="ChangeJournal"))).to(equal(["class ChangeJournal(Journal):"]))

        with description("that describes the class anew"):
            with it("should write the description as the class's doc comment"):
                expect(_changed(*_edited("python", PYTHON, "edit_description", description="Every edit the session made."))).to(equal(['"""Every edit the session made."""']))

        with description("that adds a property"):
            with it("should declare the property in the class"):
                expect(_changed(*_edited("python", PYTHON, "new_member", declaration="position: int"))).to(contain("position: int"))

        # Card 1d714c1b67d9: ooad-class.new_member of `nodes` on SessionFilter, whose properties are all written with
        # @property, wrote it as a bare annotation.
        with context("that adds a property to a class whose properties are written with @property"):
            with it("should write the property with @property and a body still to write"):
                expect(_changed(PYTHON_GETTERS, _member_added(PYTHON_GETTERS, "nodes: dict[str, list[AreaNode]]"))).to(
                    equal(["", "@property", "def nodes(self) -> dict[str, list[AreaNode]]:", "raise NotImplementedError"])
                )

        with context("that adds a property to a dataclass whose fields are annotations"):
            with it("should declare the property as an annotation"):
                expect(_changed(PYTHON_ANNOTATED, _member_added(PYTHON_ANNOTATED, "position: int"))).to(equal(["position: int"]))

        # Card 0a1680370efc: ooad-class.new_member of `builds_on: tuple[str, ...] = ()` on Pattern, whose fields are
        # class attributes beside its getter graph_overlay, wrote a getter raising NotImplementedError, its default lost.
        with context("that adds a property to a class whose fields are class attributes beside a getter"):
            with it("should declare the property as a field, not a getter"):
                expect(_changed(PYTHON_CLASS_ATTRIBUTES, _card_member_added(PYTHON_CLASS_ATTRIBUTES, "names: tuple[str, ...]"))).to(equal(["", "names: tuple[str, ...]"]))

        with context("that adds a property with a default"):
            with it("should declare the property with its default"):
                expect(_changed(PYTHON_ANNOTATED, _card_member_added(PYTHON_ANNOTATED, "names: tuple[str, ...] = ()"))).to(equal(["names: tuple[str, ...] = ()"]))

        # Card 1d714c1b67d9: ooad-class.new_member of `default: str` on Parameter's card failed to write operation.py:
        # "AttributeError: 'Property' object has no attribute 'note_lines'", the card's own property handed to the
        # Python render; and Parameter's constructor already assigns self.default.
        with context("that adds a property its card declares"):
            with it("should declare the property in the class"):
                expect(_changed(PYTHON_ANNOTATED, _card_member_added(PYTHON_ANNOTATED, "position: int"))).to(equal(["position: int"]))

        with context("that adds a property its constructor already assigns"):
            with it("should leave the class as it is"):
                expect(_card_member_added(PYTHON_FIELDS_ASSIGNED, "count: int")).to(equal(PYTHON_FIELDS_ASSIGNED))

        with description("that adds an operation"):
            with it("should declare the operation with a body still to write"):
                expect(_changed(*_edited("python", PYTHON, "new_member", declaration="undo(change: NodeChange): bool"))).to(equal(["", "def undo(self, change: NodeChange) -> bool:", "raise NotImplementedError"]))

        # Card 1d714c1b67d9: ooad-class.new_member of area_nodes(call: ToolCall | None = None) on Session wrote the
        # parameter without its default.
        with context("that adds an operation whose parameter has a default"):
            with it("should declare the parameter with its default"):
                expect(_changed(*_edited("python", PYTHON, "new_member", declaration="area_nodes(call: ToolCall | None = None): dict[str, list[AreaNode]]"))).to(
                    contain("def area_nodes(self, call: ToolCall | None = None) -> dict[str, list[AreaNode]]:")
                )

        # Card 1d714c1b67d9: ooad-class.new_member on DddReading, whose doc comment runs over four lines, answered
        # "IndexError: list index out of range": the render wrote the doc comment as one line holding line breaks, so the
        # lines a member was read at stood past the end of the rendered lines.
        with description("whose doc comment runs over several lines"):
            with it("should render each line of the doc comment as a line of its own"):
                rendered, _after = _edited("python", PYTHON_DOCUMENTED, "new_member", declaration="undo(): bool")
                expect([line for line in rendered if "\n" in line]).to(equal([]))

            with it("should declare an operation added through its own lines after its members"):
                expect(_member_added(PYTHON_DOCUMENTED, "undo(): bool")[-2:]).to(equal(["    def undo(self) -> bool:", "        raise NotImplementedError"]))

        with description("that renames a member"):
            with it("should write the member's new name on its declaration"):
                expect(_changed(*_edited("python", PYTHON, "rename_member", member="change-log/append", name="add", named_before={"member": "append"}))).to(equal(["def add(self, change: NodeChange) -> NodeChange:"]))

        with description("that takes a member off"):
            with it("should declare the class without the member"):
                _before, after = _edited("python", PYTHON, "remove_member", member="change-log/append", named_before={"member": "append"})
                expect([line for line in after if "append" in line]).to(equal([]))

        with description("that names a member the declaration does not write"):
            with it("should refuse it"):
                expect(lambda: _edited("python", PYTHON, "remove_member", member="change-log/undo", named_before={"member": "undo"})).to(raise_error(MemberNotOnClass))

        with description("that renames a property its constructor sets"):
            with it("should set the field of the new name from the parameter of the new name"):
                expect(_changed(*_edited("python", PYTHON_FIELDS, "rename_member", member="change-log/count", name="size", named_before={"member": "count"}))).to(
                    equal(["size: int", "def __init__(self, file: Path, size: int) -> None:", "self.size = size"])
                )

        with description("that takes off a property its constructor sets"):
            with it("should take the parameter and the field it sets off the constructor"):
                _before, after = _edited("python", PYTHON_FIELDS, "remove_member", member="change-log/count", named_before={"member": "count"})
                expect([line for line in after if "count" in line]).to(equal([]))

        # Card 1d714c1b67d9: ooad-class.edit_member of Parameter's constructor, declared as its card writes it,
        # "Parameter(name: str, ..., default: str = \"\")", renamed the code's __init__ to Parameter.
        with context("that declares its constructor again as a card names it, after its class"):
            with it("should keep the constructor's own name, its parameters as declared"):
                expect(_redeclared(PYTHON_FIELDS, "__init__", "ChangeLog(file: Path, count: int = 0)")).to(
                    equal(["def __init__(self, file: Path, count: int = 0) -> None:"])
                )

        # Card cf0ed56c7b61: a constructor added guessed the field behind a read-only property as `_` and its name, and
        # missed a read-only property the class inherits, so it set a field nothing reads.
        with description("that adds a constructor"):
            with context("whose parameter is a plain field"):
                with it("should set the field of the parameter's name"):
                    expect(_member_added(PYTHON_OWNER_FIELD, "ChangeLog(owner: str)")).to(contain("        self.owner = owner"))

            with context("whose parameter is a read-only property answering a field of another name"):
                with it("should set the field the property's getter answers"):
                    expect(_member_added(PYTHON_HELD_BY, "ChangeLog(owner: str)")).to(contain("        self._held_by = owner"))

            with context("whose parameter is a property with a setter"):
                with it("should set the property through its setter"):
                    expect(_member_added(PYTHON_OWNER_SET, "ChangeLog(owner: str)")).to(contain("        self.owner = owner"))

                with it("should keep the getter and the setter, each written once"):
                    written = _member_added(PYTHON_OWNER_SET, "ChangeLog(owner: str)")
                    expect([line.strip() for line in written if line.strip().startswith("def owner(")]).to(
                        equal(["def owner(self) -> str:", "def owner(self, value: str) -> None:"])
                    )

            with context("whose parameter is a read-only property that answers no one field"):
                with it("should be refused, naming the class and the property"):
                    expect(lambda: _member_added(PYTHON_JOINED_LABEL, "ChangeLog(label: str)")).to(
                        raise_error(FieldBehindPropertyUnknown, "ChangeLog's read-only property label answers no one field a constructor could set, so nothing was written: write the constructor's body by hand")
                    )

            with context("whose parameter is a read-only property the class it extends declares"):
                with it("should set the field the inherited property's getter answers"):
                    expect(_member_added(PYTHON_EXTENDING, "ChangeLog(owner: str)", inherited=PYTHON_JOURNAL)).to(contain("        self._owner = owner"))

    with description("in TypeScript"):
        with description("that renames the class"):
            with it("should write the new name on the declaration's line, its export and base kept"):
                expect(_changed(*_edited("typescript", TYPESCRIPT, "rename", name="ChangeJournal"))).to(equal(["export class ChangeJournal extends Journal {"]))

        with description("that describes the class anew"):
            with it("should write the description in the doc comment above the class"):
                expect(_changed(*_edited("typescript", TYPESCRIPT, "edit_description", description="Every edit the session made."))).to(equal(["* Every edit the session made."]))

        with description("that adds an operation"):
            with it("should declare the operation with a body still to write"):
                expect(_changed(*_edited("typescript", TYPESCRIPT, "new_member", declaration="undo(change: NodeChange): bool"))).to(equal(["", "undo(change: NodeChange): boolean {", 'throw new Error("not implemented");', "}"]))

        with context("that adds an operation whose parameter has a default"):
            with it("should declare the parameter with its default"):
                expect(_changed(*_edited("typescript", TYPESCRIPT, "new_member", declaration="undo(change: NodeChange, quiet: bool = false): bool"))).to(
                    contain("undo(change: NodeChange, quiet: boolean = false): boolean {")
                )

        with description("that renames a property its constructor sets"):
            with it("should set the field of the new name from the parameter of the new name"):
                expect(_changed(*_edited("typescript", TYPESCRIPT_FIELDS, "rename_member", member="change-log/count", name="size", named_before={"member": "count"}))).to(
                    equal(["size: number;", "constructor(file: string, size: number) {", "this.size = size;"])
                )

        with description("that takes off a property its constructor sets"):
            with it("should take the parameter and the field it sets off the constructor"):
                _before, after = _edited("typescript", TYPESCRIPT_FIELDS, "remove_member", member="change-log/count", named_before={"member": "count"})
                expect([line for line in after if "count" in line]).to(equal([]))

        with context("that declares its constructor again as a card names it, after its class"):
            with it("should keep the constructor's own name, its parameters as declared"):
                expect(_redeclared(TYPESCRIPT_CONSTRUCTED, "constructor", "ChangeLog(file: string, count: number = 0)", "typescript")).to(
                    equal(["constructor(file: string, count: number = 0) {"])
                )

        with description("that adds a constructor"):
            with context("whose parameter has a default"):
                with it("should declare the parameter with its default"):
                    expect(_member_added(TYPESCRIPT_OWNER_AND_NOTE, 'ChangeLog(owner: string, note: string = "")', "typescript")).to(
                        contain('  constructor(owner: string, note: string = "") {')
                    )

            with context("whose parameter is a read-only property answering a field of another name"):
                with it("should set the field the getter answers, spelled as the getter spells it"):
                    expect(_member_added(TYPESCRIPT_HELD_BY, "ChangeLog(owner: string)", "typescript")).to(contain("    this._heldBy = owner;"))

    with description("in JavaScript"):
        with description("that adds a constructor"):
            with context("whose parameter has a default"):
                with it("should declare the parameter with its default"):
                    expect(_member_added(JAVASCRIPT_OWNER_AND_NOTE, 'ChangeLog(owner, note = "")', "javascript")).to(contain('  constructor(owner, note = "") {'))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

# Card 31664f1306fc: ooad-class.group_member moved a member's line on CheckoutGraph's card under its concept, and left the
# member where its code declared it, at the end of the class. The card of the class once refund() is grouped under Paying.
GROUPED_CARD = ["## Order", "", "What a buyer asks for.", "", "------", "// Lines", "+ add(line: Line): None", "// Paying", "+ pay(amount: int): None", "+ refund(): None", "// Sending", "+ send(): None"]
PYTHON_ORDER = [
    "class Order:",
    "    def add(self, line: Line) -> None:",
    "        pass",
    "",
    "    def pay(self, amount: int) -> None:",
    "        pass",
    "",
    "    def send(self) -> None:",
    "        pass",
]
TYPESCRIPT_ORDER = [
    "export class Order {",
    "  add(line: Line): void {",
    "  }",
    "",
    "  pay(amount: number): void {",
    "  }",
    "",
    "  send(): void {",
    "  }",
    "}",
]
PYTHON_REFUND_LAST = [*PYTHON_ORDER, "", "    def refund(self) -> None:", "        pass"]
TYPESCRIPT_REFUND_LAST = [*TYPESCRIPT_ORDER[:-1], "", "  refund(): void {", "  }", "}"]


def _grouped(lines: list[str], name: str, language: str = "python", card: list[str] = GROUPED_CARD) -> list[str]:
    """The declaration's own lines with the member called name after the last member of its kind its card groups it with,
    as a node edit writes a member grouped on the class's card (*MemberPlace*, *MemberLines* ``moved_after``); as they
    are when the code declares no other member of the group of its kind."""
    adapter = CleanEngineering().formats.adapter_class(language)
    members = MemberLines(adapter().class_type("Order", 1).span_read(lines, adapter), lines)
    on_card = MarkdownOoadClass("Order", 1).span_read(card, MarkdownCleanEngineeringModel)
    after = MemberPlace(on_card, members).after(name)
    return members.moved_after(name, after.name) if after is not None else lines


with description("a member grouped under a concept on its class's card, written in the code that declares the class"):
    with description("in Python"):
        with it("should declare the member after the last member of its group of its kind"):
            expect(_grouped(PYTHON_REFUND_LAST, "refund")).to(equal([*PYTHON_ORDER[:6], "", "    def refund(self) -> None:", "        pass", *PYTHON_ORDER[6:]]))

        with context("that was just added through the code"):
            with it("should declare the member added after the last member of its group of its kind"):
                added = _member_added([line.replace("Order", "ChangeLog") for line in PYTHON_ORDER], "refund(): None")
                expect(_grouped([line.replace("ChangeLog", "Order") for line in added], "refund")).to(equal([*PYTHON_ORDER[:6], "", "    def refund(self) -> None:", "        raise NotImplementedError", *PYTHON_ORDER[6:]]))

        with context("whose group the code declares no other member of"):
            with it("should leave the code as it is"):
                card = [line for line in GROUPED_CARD if line != "+ pay(amount: int): None"]
                lines = [line for line in PYTHON_REFUND_LAST if "pay" not in line]
                expect(_grouped(lines, "refund", card=card)).to(equal(lines))

    with description("in TypeScript"):
        with it("should declare the member after the last member of its group of its kind"):
            expect(_grouped(TYPESCRIPT_REFUND_LAST, "refund", "typescript")).to(equal([*TYPESCRIPT_ORDER[:6], "", "  refund(): void {", "  }", *TYPESCRIPT_ORDER[6:]]))

    with description("that already stands after the last member of its group of its kind"):
        with it("should name that member as the one it goes after"):
            adapter = CleanEngineering().formats.adapter_class("python")
            grouped = [*PYTHON_ORDER[:6], "", "    def refund(self) -> None:", "        pass", *PYTHON_ORDER[6:]]
            members = MemberLines(adapter().class_type("Order", 1).span_read(grouped, adapter), grouped)
            on_card = MarkdownOoadClass("Order", 1).span_read(GROUPED_CARD, MarkdownCleanEngineeringModel)
            expect(members.stands_before(MemberPlace(on_card, members).after("refund").name, "refund")).to(equal(True))


with description("the lines a class's declaration spans in its file"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with description("in TypeScript, with a doc comment above the class"):
        with it("should begin with the doc comment"):
            expect(_spanned("typescript", TYPESCRIPT, 4)).to(equal(TYPESCRIPT))

    with description("in Python, under a decorator"):
        with it("should begin with the decorator"):
            expect(_spanned("python", PYTHON, 2)).to(equal(PYTHON))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


def _read_alone(language: str, lines: list[str]) -> object:
    """The class lines declare, read by its language's adapter on their own."""
    adapter = CleanEngineering().formats.adapter_class(language)
    return adapter().class_type("ChangeLog", 1).span_read(lines, adapter)


with description("a class's declaration read on its own"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with description("that declares the class"):
        with it("should be read as the class it declares"):
            expect(_read_alone("python", PYTHON).name).to(equal("ChangeLog"))

    with context("that declares an operation whose parameter has a default"):
        with it("should read the default in Python"):
            read = _read_alone("python", [*PYTHON, "", "    def undo(self, change: NodeChange, quiet: bool = False) -> bool:", "        return quiet"])
            expect([(each.name, each.default) for each in read.operations[-1].parameters]).to(equal([("change", ""), ("quiet", "False")]))

        with it("should read the default in TypeScript"):
            read = _read_alone("typescript", [*TYPESCRIPT[:-1], "  undo(change: NodeChange, quiet: boolean = false): boolean {", "    return quiet;", "  }", "}"])
            expect([(each.name, each.default) for each in read.operations[-1].parameters]).to(equal([("change", ""), ("quiet", "false")]))

    with description("that declares no class"):
        with it("should be read as no class"):
            expect(_read_alone("python", ["position = 1"])).to(equal(None))

    with description("that does not parse"):
        with it("should be refused, naming where it does not parse"):
            expect(lambda: _read_alone("python", ["class ChangeLog(:", "    pass"])).to(raise_error(UnreadableSource, contain("line 1")))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


def _named_by(file: str) -> object:
    """The class ChangeLog of the format that reads file, its tools naming it by file."""
    adapter = CleanEngineering().formats.adapter_class(Format.from_extension(Path(file).suffix).name)
    named = adapter().class_type("ChangeLog", 1)
    named._loaded_from = file
    return named


with description("a class its tools name by the code that declares it"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with description("in Python"):
        with it("should take a new member"):
            expect(_named_by("harness/graph/change_log.py").takes_new_member).to(equal(True))

        with it("should write the new member on the code's own lines as the edit is made"):
            expect(_named_by("harness/graph/change_log.py")._writes_own_lines("new_member")).to(equal(True))

    with description("in TypeScript"):
        with it("should write the new member on the code's own lines as the edit is made"):
            expect(_named_by("harness/graph/change-log.ts")._writes_own_lines("new_member")).to(equal(True))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
