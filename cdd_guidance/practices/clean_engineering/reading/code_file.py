"""One file of the code read, as the code written in it names things, and the members a span of that code calls.

*CodeIndex.file* answers a *CodeFile*, the one seam every practice asks to resolve a name its code writes: the class or
module function the file declares, imports, or finds beside itself in its own folder and language, and each member a
span of its code calls and reads (*CodeSpan*: the code, the class it is written in, and the type of each local it knows).
Clean Engineering asks it for each operation's and property's own body, and BDD for each observation and the setups
around it, so an `invokes` edge means the same member whichever practice draws it. A name is joined to the node the
file's own declarations and imports name, never to every node of that name: two classes may both have a `total`, and a
call on an order runs only the order's.

A receiver's class is what the code says it is: a parameter's or a member's type hint, the class a local is built from,
the class the operation that answered it returns, or, where the code writes no hint, what the operation's `return`
statements answer, what the constructor assigns to a field, and what a module assigns to a module variable
(*MemberAnswers*). A chain is followed through every call's answer and every item it takes, so
`self.board.column("Backlog").cards[0].title` reaches the card's title."""

from __future__ import annotations

import keyword
import re
from bisect import bisect_right
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, NamedTuple

from harness.graph.edge import NAMED_ON_FACT, EdgeFacts

from cdd_guidance.practices.clean_engineering.model import CONSTRUCTOR_NAMES, MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.reading.answer_groups import AnswerGroups
from cdd_guidance.practices.clean_engineering.reading.function_text import closing_bracket, declared_functions, python_function, script_function
from cdd_guidance.practices.clean_engineering.reading.receiver_causes import (
    ON_OUTSIDE_OBJECTS,
    ON_PLAIN_VALUES,
    OTHERWISE,
    OUTSIDE_CAUSES,
    ReceiverCauses,
    UnjoinedCalls,
    given_by,
    unread_by,
)
from cdd_guidance.practices.source_code import STAR, ClassReference, ScriptImports

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex

# What is no code: a doc string, a block comment, and a line comment to the end of its line. A string on one line is
# matched too, and kept, so a `#` or `//` written inside it is no comment.
_NOT_CODE = re.compile(
    r'(?s)""".*?"""|\'\'\'.*?\'\'\'|/\*.*?\*/'
    r'|("(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\')'
    r"|(?:#|//)[^\n]*"
)
# Where an expression may start: a name that no dot, name, or closing bracket comes before.
_HEAD = re.compile(r"(?:(?<![\w.$)\]])|(?<=\.\.\.))[A-Za-z_$][\w$]*")
_IDENTIFIER = re.compile(r"[A-Za-z_$][\w$]*")
# What may open an expression without being part of its value: `await order.paid()`, `new Order()`.
_PREFIX = re.compile(r"(?:await|new|yield)\s+")
# Python's built-ins that answer a new collection of the same elements as the one they are handed.
_COPIES = re.compile(r"\b(?:list|tuple|sorted|reversed|set|frozenset|iter)\(")
# A function called by its name alone, and a brace language's call of its base constructor.
_BARE_CALL = re.compile(r"(?:(?<![\w.$])|(?<=\.\.\.))([A-Za-z_$][\w$]*)\s*\(")
# A script's element that renders a component, `<Boundary>` or `<Banner />`: a capitalised name after an opening angle
# bracket no name comes before, which a generic's `Array<Line>` has.
_ELEMENT = re.compile(r"(?<![\w$.])<([A-Z][\w$]*)(?=[\s/>])")
# A local the code assigns: `order = `, `const order = `, `order: Order = `, `root, board = `, `(root, board) = `; and a
# field it assigns on an object, `world.order = `, kept as a local by its holder's name and its own.
_ASSIGNMENT = re.compile(
    r"(?:^|(?<=[;{]))[ \t]*(?:(?:const|let|var)\s+)?(\(?[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)?(?:[ \t]*,[ \t]*[A-Za-z_$][\w$]*)*\)?)"
    r"[ \t]*(?::[ \t]*([^=\n]+?))?[ \t]*=(?![=>])[ \t]*",
    re.MULTILINE,
)
# The locals a script takes out of an object by its fields' names: `const { page, stop } = `.
_DESTRUCTURED = re.compile(r"\b(?:const|let|var)\s*\{([^{}]*)\}\s*(?::[^=\n]+)?=(?![=>])\s*")
# A local a script declares as one class without assigning it: `let order: Order`.
_DECLARED_LOCAL = re.compile(r"\b(?:let|const|var)\s+([A-Za-z_$][\w$]*)\s*:\s*([A-Z][\w$]*)")
# A loop's local and where the collection it walks starts: `for line in `, `for (const line of `.
_LOOP = re.compile(r"\bfor\s*\(?\s*(?:const\s+|let\s+|var\s+)?(\(?[A-Za-z_$][\w$]*(?:\s*,\s*[A-Za-z_$][\w$]*)*\)?)\s+(?:in|of)\s+")
# The loop of a comprehension, after the expression each item is: `[driver.licence for driver in drivers]`.
_COMPREHENSION = re.compile(r"\s*(?:async\s+)?for\s+([A-Za-z_]\w*)\s+in\s+")
# What a mapping answers that a loop walks: its values, or its items, each a key and a value.
_MAPPING_VIEWS = frozenset({"items", "values"})
# A mapping's calls that answer one of its values by its key.
_MAPPING_LOOKUPS = frozenset({"get", "pop", "setdefault"})
# A Python block's object and its local: `with Order() as order`, and each further `, Cart() as cart` of one with.
_WITH = re.compile(r"(?<![\w$.])with\s+")
# A check that a local is an object of one class, `isinstance(found, Brakes)` or `found instanceof Brakes`.
_CHECKED = re.compile(
    r"\bisinstance\(\s*([A-Za-z_]\w*)\s*,\s*([A-Za-z_][\w.]*)\s*\)|([A-Za-z_$][\w$]*)\s+instanceof\s+([A-Za-z_$][\w$.]*)"
)
_AS_LOCAL = re.compile(r"\s+as\s+([A-Za-z_$][\w$]*)")
# A script's cast of an expression to one class: `foo() as Order`.
_CAST = re.compile(r"\s+as\s+([A-Z][\w$]*)\b")
# A `return` and what it answers.
_RETURN = re.compile(r"(?<![\w$.])return\s+")
# A module's own assignment of a module variable, at the start of a line, with the type it writes.
_MODULE_ASSIGNMENT = re.compile(
    r"(?m)^(?:export\s+)?(?:(?:const|let|var)\s+)?(?P<name>[A-Za-z_$][\w$]*)[ \t]*(?::[ \t]*(?P<hint>[^=\n]+?))?[ \t]*=(?![=>])[ \t]*"
)
# A script's module variable declared as one class and assigned later: `let board: BoardOnProject`.
_MODULE_DECLARATION = re.compile(r"(?m)^(?:export\s+)?(?:let|var)\s+(?P<name>[A-Za-z_$][\w$]*)\s*:\s*(?P<hint>[^=\n;]+?)\s*;?\s*$")
# A script's interface or object type alias, up to the brace its fields open with: `interface LoadState {`,
# `type LoadState = {`.
_INTERFACE = re.compile(r"(?<![\w$])interface\s+(?P<name>[A-Za-z_$][\w$]*)\b[^{]*\{")
_OBJECT_TYPE_ALIAS = re.compile(r"(?<![\w$])type\s+(?P<name>[A-Za-z_$][\w$]*)\s*=\s*\{")
# A bracket, which opens or closes a group of code, and an angle bracket, which opens a generic's arguments.
_BRACKET = re.compile(r"[()\[\]{}<]")
# What a name may be written with after its first character, a dotted name's dots included.
_NAME_CHARACTERS = re.compile(r"[\w$.]")
# A field a class declares with the value it starts with: `readonly fileBar = new FileBar(this)`, `lines: list = []`.
_INITIALIZED = r"(?<![\w$.]){name}[ \t]*[?!]?[ \t]*(?::[ \t]*([^=\n]+?))?[ \t]*=(?![=>])[ \t]*"
# An operation's assignment to a field of its object, `self.lines: list[Line] = []` or `this.lines = []`: the field's
# name, and the type it writes.
_FIELD_ASSIGNED = re.compile(r"(?<![\w$.])(?:self|this)\.(?P<name>[A-Za-z_$][\w$]*)(?![\w$])[ \t]*(?::[ \t]*(?P<hint>[^=\n]+?))?[ \t]*=(?![=>])[ \t]*")
# A function a file declares, the end of a Python signature with the return type it writes, and a script function.
_OPTIONAL = re.compile(r"^(?:Optional\[(.+)\]|(.+?)\s*\|\s*(?:None|null|undefined)|(?:None|null|undefined)\s*\|\s*(.+))$")
_GENERIC = re.compile(r"^([A-Za-z_][\w.]*)\s*[\[<](.*)[\]>]$")
_ARRAY = re.compile(r"^([A-Za-z_]\w*)\s*\[\]$")
_NAME = re.compile(r"^[A-Za-z_]\w*$")
# A name, or one reached through a module the file imports whole, `job.Job`.
_QUALIFIED_NAME = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*$")
_INTEGER = re.compile(r"^-?\d+$")
# The generic types that hold many of one kind, that one kind is the last they name, and those that hold one of it.
_SEQUENCES = frozenset({
    "list", "List", "Sequence", "MutableSequence", "Iterable", "Iterator", "Generator", "AsyncIterator", "AsyncIterable",
    "set", "Set", "frozenset", "FrozenSet", "Collection", "deque", "Array", "ReadonlyArray",
})
_MAPPINGS = frozenset({"dict", "Dict", "Mapping", "MutableMapping", "defaultdict", "OrderedDict", "Record", "Map", "ReadonlyMap"})
_WRAPPERS = frozenset({"Optional", "Promise", "Awaitable", "Final", "ClassVar", "Readonly", "type", "Type"})
_TUPLES = frozenset({"tuple", "Tuple"})
_SELF_TYPES = frozenset({"Self", "this"})
# A base a class names with type arguments, `Shelving["Spanner"]`; the bases that list a generic class's parameters;
# and a name a hint writes as a whole word.
_SPECIALISED = re.compile(r"^\s*([\w.]+)\s*\[(.*)\]\s*$")
_GENERIC_BASES = frozenset({"Generic", "Protocol"})
_WORD_OF = r"(?<![\w.]){name}(?![\w])"
# An expression an f-string interpolates: what its braces hold, a doubled brace aside.
_INTERPOLATED = re.compile(r"(?<!\{)\{([^{}]+)\}(?!\})")
# The parts of a union that say a value may be missing, which say nothing of its class.
_NO_VALUE = frozenset({"None", "null", "undefined"})
_OWN_OBJECT = frozenset({"self", "this", "cls"})
# What joins a field's name to its holder's in the name a field assigned on an object of no known class is kept by.
_FIELD_MARK = "."
# The names that always mean the object itself; `cls` means its class only where no parameter's hint says otherwise.
_THE_OBJECT = frozenset({"self", "this"})
_BASE_OBJECT = frozenset({"super"})
_SCRIPT_SUFFIXES = frozenset({".ts", ".tsx", ".js", ".jsx", ".mjs"})
# Where an expression a local is assigned, a loop walks, or a `return` answers, has ended: the end of its statement, of a
# tuple part, or of a loop's or block's header.
_ENDS = frozenset("\n;,:)]}")
# What may follow an expression and still leave it the value, when it holds: `opener = Chat.load(id) if id else None`,
# `chat = found or Chat()`, `const chat = found ?? fresh()`.
_ALTERNATIVE = re.compile(r"(?:if|or|for|async\s+for)\b|\?\?|\|\|")
# One field of a script's object literal, written alone or with its value after a colon.
_OBJECT_FIELD = re.compile(r"\s*([A-Za-z_$][\w$]*)\s*(:\s*)?")
# The comma before a tuple's next part, when a part follows it on its line.
# The choice a script's `is ? one : other` makes: what is between the chain it starts with and one, and one and other;
# and the choice of no object.
_CHOICE = re.compile(r"(?:[^;\n?:]*[ \t]|\s*)\?(?![.?:])\s*")
_OTHERWISE_GIVEN = re.compile(r"\s*:\s*")
_NO_OBJECT = re.compile(r"(?:null|undefined)\b")
_NEXT_PART = re.compile(r"[ \t]*,[ \t]*(?=[A-Za-z_$])")
# The space before a list's first item, and the comma, on any line, before its next.
_SPACE = re.compile(r"\s*")
_NEXT_ITEM = re.compile(r"\s*,\s*(?=[^\s\])])")
# The comma after a field of a script's object literal.
_NEXT_FIELD = re.compile(r"\s*,")
# A call's arguments that look an object up rather than hand it one: a string, or a name, path, key, or slug.
_LOOKUP_ARGUMENTS = re.compile(r"[\"'`]|(?i:\b\w*(?:name|path|key|slug)s?\b)")

# How the code of one class reaches another class it depends on, which its dependency edge keeps (``reached``): the
# class is built on each call, or in the constructor or a field's initializer; found through a class operation, a call
# with a name, path, or key, or a mapping's item; held in a field of its own; handed in as a parameter; reached through
# another object it calls or reads; a module's own object, such as a registry a module assigns; named as a value, as an
# isinstance check, a list, a call it is handed to, or a metaclass names the class itself; or created with the class, as
# a class attribute's initializer builds it once for every object of the class.
CREATED_ON_EACH_CALL = "created on each call"
CREATED_IN_THE_CONSTRUCTOR = "created in the constructor"
LOOKED_UP_BY_NAME = "looked up by name"
HELD_AS_A_FIELD = "held as a field"
HANDED_IN_AS_A_PARAMETER = "handed in as a parameter"
REACHED_THROUGH_ANOTHER_OBJECT = "reached through another object"
A_MODULES_OBJECT = "a module's object"
NAMED_AS_A_VALUE = "named as a value"
CREATED_WITH_THE_CLASS = "created with the class"
# A receiver that is the object itself or the class it extends, which no dependency reaches, and a class named outright,
# whose operation a call reaches through the class.
_ITSELF = ""
_THE_CLASS = "the class itself"
_CREATED = frozenset({CREATED_ON_EACH_CALL, CREATED_IN_THE_CONSTRUCTOR, CREATED_WITH_THE_CLASS})
# The facts a dependency edge keeps: how the class reaches the class it depends on, and the members it reaches it
# through.
REACHED_FACT = "reached"
THROUGH_FACT = "through"
# Where a class named as a value is a type, or an element's tag, instead: after these, or as the subject of a generic or
# a subscript.
_TYPE_MARKS = ("->", "|", "&", "<", "</", "@")
_AS_CAST = re.compile(r"\bas$")
# The name a subscript is taken on, `list` in `list[Line]`, and the words after which a bracket opens a list instead.
_SUBSCRIPTED = re.compile(r"[A-Za-z_$][\w$.]*$")
_VALUE_WORDS = frozenset({*keyword.kwlist, "return", "yield", "await", "in", "of", "typeof", "new", "case", "throw"})
# A string written on one line, which a span's bare class names are not read inside.
_STRING = re.compile(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`")


class CodeSpan(NamedTuple):
    """A span of code to read for what it calls: its text, the class it is written in (none outside a class, such as
    a spec's block), the type hint of each parameter it takes, by the parameter's name, the code that runs before
    it, such as a spec's setups, read only for the locals it makes, and how an object it builds is reached (``creates``):
    on each call, in the constructor, as a constructor and a field's initializer build it, or with the class, as a class
    attribute's initializer does. A parameter with no hint is a name whose class the code does not say."""

    text: str
    owner: "Node | None" = None
    typed: dict[str, str] = {}
    before: str = ""
    creates: str = CREATED_ON_EACH_CALL

    @staticmethod
    def code_of(text: str) -> str:
        """The code of text: without doc strings or comments, each line where it was."""
        return _NOT_CODE.sub(_code_kept, text)


class Typed(NamedTuple):
    """What a value of the code is, as far as the code says: one object of a class (``of``), a tuple of values by
    position (``items``), a collection whose every element is one value (``each``), a mapping whose every value is one
    (``by_key``), or a script's object of named fields, each with its value (``fields``)."""

    of: "Node | None" = None
    items: tuple = ()
    each: "Typed | None" = None
    by_key: "Typed | None" = None
    fields: tuple = ()
    # For an item a collection holds: the classes the items are, when the code wrote them (``kinds``), else whether an
    # item may be any class that extends ``of`` (``family``), so a call on it reaches the operation each overrides.
    kinds: tuple = ()
    family: bool = False
    # For `super()`: the classes after the calling class in the method resolution order of each class that is or
    # extends it; a call reaches the first class in each order that declares the member, and no override of it.
    orders: tuple = ()
    # For an object of a generic class a hint specialises, `Shelving[Wrench]`: the type arguments the hint passes, as
    # written, and the file that writes them, which names their classes.
    arguments: tuple = ()
    written_in: str = ""

    @property
    def class_held(self) -> "Node | None":
        """The class of the object this value is, or of each element or each value it holds; none for a tuple or a
        script's object of fields."""
        inner = self.each or self.by_key
        return self.of if self.of is not None else inner.class_held if inner is not None else None

    @property
    def is_many(self) -> bool:
        """Whether this value holds many objects: a collection or a mapping."""
        return self.each is not None or self.by_key is not None


class _Read(NamedTuple):
    """What an expression of the code is, where it ends, how the code reaches the object it is, when the read cannot
    tell its class, why (a cause of ``receiver_causes``)."""

    value: "Typed | None"
    end: int
    reach: str = REACHED_THROUGH_ANOTHER_OBJECT
    cause: str = OTHERWISE


class ReadOn(NamedTuple):
    """What a member the code names is read on, where it names it: the class of the object (holder), none when the code
    does not say it, with why (a cause of ``receiver_causes``), empty for an object that is of no class of the code; the
    member that class declares or inherits, none when it has none; and the member of each other class the object may be
    of."""

    holder: "Node | None"
    cause: str = ""
    member: "Node | None" = None
    others: "tuple[Node, ...]" = ()


class SpanReach:
    """What one span of code reaches: each member it calls or reads on a receiver whose class the code says, in the
    order its code names them; each class of the code it creates, calls, reads, or names as a value, with how it reaches that class; and, by the
    name called and the cause, how many of its calls are made on a receiver whose class the read cannot tell, which are
    joined to nothing, so a rule can tell a call the read cannot see from one the code does not make.
    It keeps where its code names each member it reaches, so an edge to the member keeps the lines that call it
    (``named_on``)."""

    def __init__(self, code: str = "") -> None:
        self.members: list["Node"] = []
        self.classes: list[tuple["Node", str]] = []
        self.unjoined_calls: dict[str, dict[str, int]] = {}
        # Each member the span's code looked up on a class, as the class, the name, and the member found, if any.
        self.looked_up: list[tuple["Node", str, "Node | None"]] = []
        # Each member the span's code names on an object of a class no file read so far declares, as `Class.name`.
        self.looked_up_unread: set[str] = set()
        # What each member the span's code names after a dot is read on, by where it names it.
        self.read_on: dict[int, ReadOn] = {}
        self._code = code
        # Where the code names each of members, by its place there; a member not yet placed has none.
        self._named_at: list[int] = []

    def place_named(self, start: int, end: int) -> None:
        """Place each member found since the last one placed where the code from start to end first names it, else at
        start, as a constructor its class's name calls is."""
        for member in self.members[len(self._named_at):]:
            named = _named(member.name).search(self._code, start, max(start, end))
            self._named_at.append(named.start() if named is not None else start)

    def place_at(self, at: int) -> None:
        """Place each member found since the last one placed at at, where its code names it."""
        self._named_at.extend([at] * (len(self.members) - len(self._named_at)))

    def places_of(self, member: "Node") -> list[int]:
        """Each place in the span's code that names member, the object it reaches it on being of member's class."""
        return [at for found, at in zip(self.members, self._named_at) if found is member]

    def named_on(self, member: "Node", first_line: int) -> EdgeFacts:
        """The fact of the lines the code names member on, numbered from first_line, the line the code starts on."""
        return _lines_fact(self._code, self.places_of(member), first_line)

    def looked_up_unreached(self, reached: "list[Node]") -> list[str]:
        """Each member the span's code looked up on a class and reached none of reached by, as `Class.name`: one no
        class declares, or one it found but does not call or read, as an operation handed on uncalled or a class's own
        `__iter__` a loop runs. A member the span reaches is joined by an edge, which tells a refresh the span reaches
        it; a lookup that reached none of reached is kept so, since a class declaring that member later changes what
        the span reaches with no edge to say so (``RelinkedFiles``); and so is one named on an object of a class no file
        read so far declares, and the constructor of each class the code reaches whose file is not read yet
        (``Node.is_named_only``)."""
        joined = {id(member) for member in reached}
        unread = {f"{cls.name}.{constructor}" for cls, _reach in self.classes if cls.is_named_only for constructor in CONSTRUCTOR_NAMES}
        return sorted(self.looked_up_unread | unread | {f"{holder.name}.{name}" for holder, name, member in self.looked_up if member is None or id(member) not in joined})

    def class_named_on(self, reached: "Node", first_line: int) -> EdgeFacts:
        """The fact of the lines the code names the class reached on, numbered from first_line; none when its name is
        written nowhere, as for a class reached only through what a call answers."""
        named = _named(reached.name).finditer(self._code)
        return _lines_fact(self._code, (found.start() for found in named), first_line)

    def reach_class(self, reached: "Node", reach: str) -> None:
        """Keep that the span reaches the class reached the way reach says; a class named outright is looked up."""
        self.classes.append((reached, LOOKED_UP_BY_NAME if reach == _THE_CLASS else reach))


class _HintTypes:
    """What a type hint one file's code writes says a value is, as that file names classes: one object of a class, a
    tuple, a collection or mapping of one, or a script's object of fields. The file makes it once and keeps it
    (``CodeFile.hints``)."""

    def __init__(self, file: "CodeFile", index: "CodeIndex") -> None:
        self._file = file
        self._index = index
        self._answers = index.answers
        # The interfaces and object types being read now, which a field of one may name again.
        self._reading: set[str] = set()

    def typed(self, hint: str | None, owner: "Node | None" = None) -> "Typed | None":
        """What a type hint written in this file says a value is: one object of the class it names, an optional one
        included; a tuple of such by position; a collection or mapping of one; one of a union of classes; a script's
        object of fields; owner itself for `Self`. None for a built-in or a name this file does not reach."""
        written = (hint or "").strip().strip("\"'").strip()
        if written.startswith("{") and written.endswith("}"):
            return self._typed_object(written[1:-1], owner)
        optional = _OPTIONAL.match(written)
        if optional:
            written = next(group for group in optional.groups() if group).strip().strip("\"'").strip()
        if written in _SELF_TYPES:
            return Typed(owner) if owner is not None else None
        return self._shaped(written, owner)

    def _shaped(self, written: str, owner: "Node | None") -> "Typed | None":
        """What a hint that is no longer optional says: a union, a generic, an array, or one name."""
        parts = _top_level_parts(written, "|")
        if len(parts) > 1:
            return self._union(parts, owner)
        generic = _GENERIC.match(written)
        if generic:
            return self._typed_generic(generic.group(1).rsplit(".", 1)[-1], _top_level_parts(generic.group(2)), owner)
        array = _ARRAY.match(written)
        if array:
            each = self.typed(array.group(1), owner)
            return Typed(each=each) if each is not None else None
        return self._named(written, owner) if _QUALIFIED_NAME.match(written) else None

    def _named(self, name: str, owner: "Node | None") -> "Typed | None":
        """What one name a hint writes says: an object of the class this file means by it, else, in a script, of the
        interface or object type it declares or imports."""
        found = self._file.class_named(name)
        if found is not None:
            return Typed(found)
        return self._declared_object(name, owner) if self._file.is_script else None

    def _declared_object(self, name: str, owner: "Node | None") -> "Typed | None":
        """What a script's interface or object type alias the file declares or imports says each field is:
        `interface LoadState { status: LoadStatus }`. A type read while it is being read answers nothing."""
        if name in self._reading:
            return None
        texts = [self._file.relative, *sorted(self._file.imported_files_of(name))]
        for relative in texts:
            declarations = self._answers.declarations_of(relative)
            text, match = declarations.text, declarations.object_type(name)
            closing = closing_bracket(text, match.end() - 1) if match is not None else None
            if closing is not None:
                self._reading.add(name)
                try:
                    return self._typed_object(text[match.end():closing], owner)
                finally:
                    self._reading.discard(name)
        return None

    def _union(self, parts: list[str], owner: "Node | None") -> "Typed | None":
        """What a union of classes says a value is, `Brakes | Lights`: one of them, typed as the nearest class they all
        are or extend; none when a part names no class of the code."""
        typed = [self.typed(part, owner) for part in parts if part not in _NO_VALUE]
        classes = [value.of for value in typed if value is not None and value.of is not None]
        if not classes or len(classes) != len(typed):
            return None
        return Typed(self._index.common_base(classes), kinds=tuple(dict.fromkeys(classes)))

    def _typed_object(self, written: str, owner: "Node | None") -> "Typed | None":
        """What a script's object type says each of its fields is: `{ page: FilesPage; stop: () => void }`."""
        fields = []
        for part in _top_level_parts(written, ",;\n"):
            name, _colon, hint = part.partition(":")
            name = name.strip().removeprefix("readonly ").rstrip("?").strip()
            if _NAME.match(name):
                fields.append((name, self.typed(hint, owner)))
        return Typed(fields=tuple(fields)) if any(value is not None for _name, value in fields) else None

    def _typed_generic(self, generic: str, parts: list[str], owner: "Node | None") -> "Typed | None":
        """What a generic hint says: the one value a wrapper holds, a tuple's values, or a collection's or a mapping's."""
        if not parts:
            return None
        if generic in _WRAPPERS:
            return self.typed(parts[0], owner)
        if generic in _TUPLES:
            return self._typed_tuple(parts, owner)
        if generic not in _SEQUENCES and generic not in _MAPPINGS:
            return self._specialised(generic, parts)
        held = self.typed(parts[0] if generic in _SEQUENCES else parts[-1], owner)
        if held is None:
            return None
        return Typed(each=held) if generic in _SEQUENCES else Typed(by_key=held)

    def _specialised(self, generic: str, parts: list[str]) -> "Typed | None":
        """An object of a generic class of the code a hint passes type arguments, `Shelving[Wrench]`, carrying them."""
        named = self._file.class_named(generic)
        arguments = tuple(part.strip().strip("\"'").strip() for part in parts)
        return Typed(named, arguments=arguments, written_in=self._file.relative) if named is not None else None

    def _typed_tuple(self, parts: list[str], owner: "Node | None") -> "Typed | None":
        """What a tuple hint says: many of one value (`tuple[Line, ...]`), else each value by its position."""
        if len(parts) == 2 and parts[1].strip() == "...":
            each = self.typed(parts[0], owner)
            return Typed(each=each) if each is not None else None
        items = tuple(self.typed(part, owner) for part in parts)
        return Typed(items=items) if any(item is not None for item in items) else None


class CodeFile:
    """One file of the code read, as the code in it can name things: the classes and module functions it declares,
    then those its imports name, then, with no import, the one declared beside it in its own folder and language."""

    def __init__(self, index: "CodeIndex", relative: str, imports: list[ClassReference]) -> None:
        self._index = index
        self.relative = relative
        self._imports = imports
        self._causes: ReceiverCauses | None = None
        # Each import with the names it may name and the files it leads to in this file's language, followed once.
        self._followed: "list[tuple[frozenset[str], frozenset[str]]] | None" = None
        # What the type hints this file writes say a value is.
        self.hints = _HintTypes(self, index)
        # The class and the module function this file means by each name, and the member each class it reaches declares
        # or inherits under each name with the classes it extends, each worked out once for the read: linking a refresh
        # that relinked 905 files asked for them millions of times (card 2f5349326f11).
        self._classes_meant: dict[str, "Node | None"] = {}
        self._renamed_on_import: dict[str, ClassReference] | None = None
        self._modules_named: dict[str, str] | None = None
        self._functions_meant: dict[str, "Node | None"] = {}
        self.members_meant: dict[tuple[int, str], tuple["Node", "Node | None"]] = {}
        self.bases_meant: dict[int, tuple["Node", "list[Node]"]] = {}
        # The lines of this file's imports that bring in each class its code reaches, read once for the read: each
        # member reaching the class asked again, scanning every import statement each time, 37% of a check of one
        # file after an edit (card 33c0429ed024).
        self._lines_importing: dict["Node", list[int]] = {}

    @property
    def receiver_causes(self) -> ReceiverCauses:
        """Why a receiver of this file's code has no class the read can tell, as the file's text says, read once."""
        if self._causes is None:
            self._causes = ReceiverCauses(self._index.outside_imports.names_of(self.relative, self._index.answers.text_of(self.relative), self.is_script))
        return self._causes

    def class_named(self, name: str) -> "Node | None":
        """The class this file means by name: the one it declares, else the one it imports, by that name or as it
        (`import Job as Work`), or the one a module it imports whole declares or passes on (`job.Job`, ``_of_module``);
        none when it names none of them."""
        if name not in self._classes_meant:
            holder, _dot, last = name.rpartition(".")
            imported = self._import_bringing(name) if not holder else None
            if holder:
                self._classes_meant[name] = self._of_module(holder, last)
            else:
                self._classes_meant[name] = self._in_reach(self._index.classes_named(name), name) if imported is None else self._brought_in(name, imported)
        return self._classes_meant[name]

    @property
    def imports(self) -> list[ClassReference]:
        """Each name this file imports, with the module it names it from, in the order the file imports them."""
        return list(self._imports)

    def module_named(self, name: str) -> str | None:
        """The module this file imports whole and reaches through name, as a path from the source root or as the import
        spells one outside it (`functools`); none when it reaches no module through name."""
        return self._modules_named[name] if self.names_module(name) else None

    def names_module(self, name: str) -> bool:
        """Whether this file imports a module whole and reaches it through name, `job` for `import work.job as job`."""
        if self._modules_named is None:
            self._modules_named = self._imports_of_text("modules_named")
        return name in self._modules_named

    def _of_module(self, holder: str, name: str) -> "Node | None":
        """The class called name the module this file reaches through holder declares or passes on; of two classes of
        one name, the other module's is never it. None when this file imports no such module."""
        if not self.names_module(holder):
            return None
        reference = ClassReference(self._modules_named[holder], name)
        files = {path for path in self._files_of(reference) if reference.through_adapter() or _language_of(path) == _language_of(self.relative)}
        return self._passed_on_from(files, self._index.classes_named(name), name, frozenset({self.relative}))

    def _brought_in(self, name: str, imported: ClassReference) -> "Node | None":
        """The class that imported, the import of name in a file that renames one, brings in: of two of one name, `from
        work.job import Job` beside `from other.job import Job as Other`, the one its own module declares or passes
        on."""
        candidates = self._index.classes_named(imported.name)
        sources = {reference.source for reference in self._imports if reference.name == imported.name}
        files = self.imported_files_of(imported.name) & set(self._files_of(imported))
        if len(sources) > 1 and files:
            return self._passed_on_from(files, candidates, imported.name, frozenset({self.relative}))
        return self._in_reach(candidates, name) if imported.name == name else self._passed_on(candidates, imported.name, frozenset({self.relative}))

    def _import_bringing(self, name: str) -> ClassReference | None:
        """The import that brings name in, in a file that renames a class it imports; none in any other."""
        if self._renamed_on_import is None:
            self._renamed_on_import = self._imports_of_text("renamed_on_import")
        return self._renamed_on_import.get(name)

    def _imports_of_text(self, asked: str) -> dict:
        """What the imports this file's text writes answer to asked, an operation of *ScriptImports*."""
        root = Path(self._index.source_root)
        return getattr(ScriptImports(self._index.answers.text_of(self.relative)), asked)(root / self.relative, root)

    def function_named(self, name: str) -> "Node | None":
        """The module function this file means by name: its own, else the one it imports."""
        if name not in self._functions_meant:
            self._functions_meant[name] = self._in_reach(self._index.functions_named(name), name)
        return self._functions_meant[name]

    def constructors_of(self, class_name: str) -> "list[Node]":
        """The constructor the class this file names class_name writes; none when the class writes none."""
        found = self.class_named(class_name)
        return self._index.constructors_of(found) if found is not None else []

    @property
    def imported_classes(self) -> "list[Node]":
        """The classes this file's imports name, in the order it imports them."""
        found = (self.class_named(name) for reference in self._imports for name in reference.names())
        return list(dict.fromkeys(node for node in found if node is not None and node.source.file != self.relative))

    def members_called_in(self, span: CodeSpan) -> "list[Node]":
        """The members span calls and the properties it reads, in the order its code names them, each once."""
        return list(dict.fromkeys(self.reach_of(span).members))

    def reach_of(self, span: CodeSpan) -> SpanReach:
        """What span reaches: the members it calls and reads, the classes it reaches and how, and the calls it makes on
        a receiver whose class its code does not say."""
        return _SpanCalls(self, self._index, span).reach()

    def function_of_module(self, module: str, name: str) -> "Node | None":
        """The function called name the module this file imports under the name module declares, `polish.shine` after
        `from garage import polish`; none when the file imports no such module or it declares no such function."""
        files = {
            path for reference in self._imports if module in reference.names()
            for path in [*self._files_of(ClassReference(f"{reference.source}/{module}", name)), *self._files_of(reference)]
        }
        found = [member for member in self._index.members_named(name) if member.get_fact("owner") == MODULE_FUNCTION_HOLDER and member.source.file in files]
        return found[0] if len(found) == 1 else None

    def module_value(self, name: str) -> "Typed | None":
        """What a module variable this file names is: the one this file assigns, else the one a file its imports name
        assigns, as that file's assignment types it (`PRACTICES = PracticeCatalogue()`); none when no such file assigns
        name at the start of a line."""
        for relative in [self.relative, *sorted(self.imported_files_of(name))]:
            found = self._index.answers.module_value(relative, name)
            if found is not None:
                return found
        return None

    def module_cause(self, name: str) -> "str | None":
        """Why a module variable this file names has no class, as the file that assigns it says (``module_value``); none
        when no such file assigns name."""
        for relative in [self.relative, *sorted(self.imported_files_of(name))]:
            found = self._index.answers.module_cause(relative, name)
            if found is not None:
                return found
        return None

    def getter_of(self, prop: "Node") -> "Node | None":
        """The operation that reads prop, when its class declares it as a getter: the member that runs."""
        return next(
            (member for member in self._index.members_named(prop.name)
             if member.type == "Operation" and member.get_fact("owner") == prop.get_fact("owner") and member.source.file == prop.source.file),
            None,
        )

    def import_named_on(self, reached: "Node") -> EdgeFacts:
        """The fact of the lines this file's import statements name the class reached on, when an import brings it in
        from another file; none otherwise, as for a class declared beside it."""
        if reached not in self._lines_importing:
            imported = reached in self.imported_classes
            self._lines_importing[reached] = ScriptImports(self._index.answers.text_of(self.relative)).lines_importing(reached.name, Path(self.relative)) if imported else []
        lines = self._lines_importing[reached]
        return {NAMED_ON_FACT: [str(line) for line in lines]} if lines else {}

    def imports_class_from_a_file_left_unread(self, name: str) -> bool:
        """Whether an import of this file names name from a file the read left out, whose text declares a class of that
        name: a read of some files follows such an import to the class it names without holding the class's node."""
        declared = re.compile(rf"\bclass\s+{re.escape(name)}\b")
        unread = (path for path in self.imported_files_of(name) if not self._index.has_imports(path))
        return any(declared.search(self._index.answers.text_of(path) or "") for path in unread)

    def may_mean_one_of(self, name: str, files: set[str]) -> bool:
        """Whether name, written in this file, may mean a class or a function one of files declares (``_in_reach``): one
        of them is beside this file, is imported here, or is a file an import here leads to that passes name on in turn."""
        if any(self._beside(file) for file in files):
            return True
        imported = self.imported_files_of() | self._files_of_members()
        return not imported.isdisjoint(files) or self._passes_on_from(imported, name, files, frozenset({self.relative}))

    def _passes_on_from(self, imported: set[str], name: str, files: set[str], seen: frozenset) -> bool:
        """Whether one of the files imported passes name on from one of files, followed as ``_passed_on`` follows it."""
        for path in imported - seen:
            if self._index.follows_imports_of(path):
                passing = self._index.file(path)
                onward = passing.imported_files_of(name) | passing.imported_files_of(STAR)
                if not onward.isdisjoint(files) or passing._passes_on_from(onward, name, files, seen | {path}):
                    return True
        return False

    def _files_of_members(self) -> set[str]:
        """The files of each module an import of this file may name as a member of its package, `garage/polish.py` for
        `from garage import polish` (``function_of_module``)."""
        return {path for reference in self._imports for path in self._files_of(ClassReference(f"{reference.source}/{reference.name}", reference.name))}

    def imported_files_of(self, name: str | None = None) -> set[str]:
        """The files this file's imports name, those naming name alone when given, in this file's own language; an
        import of a generated language adapter names the Python module it is generated from."""
        return {path for names, paths in self._followed_imports() if name is None or name in names for path in paths}

    def _files_of(self, reference: ClassReference) -> list[str]:
        """The files reference, an import of this file, may name its class from."""
        return self._index.import_roots.files_of(reference, self.relative)

    def _followed_imports(self) -> "list[tuple[frozenset[str], frozenset[str]]]":
        """Each import of this file, as the names it may name and the files it leads to in this file's own language,
        followed the first time it is asked: a file is asked which files it imports for each member it looks for, and
        its imports do not change."""
        if self._followed is None:
            own = _language_of(self.relative)
            self._followed = [
                (frozenset(reference.names()), frozenset(path for path in self._files_of(reference) if reference.through_adapter() or _language_of(path) == own))
                for reference in self._imports
            ]
        return self._followed

    def _in_reach(self, candidates: "list[Node]", name: str) -> "Node | None":
        own = next((node for node in candidates if node.source.file == self.relative), None)
        if own is not None or not candidates:
            return own
        return self._passed_on(candidates, name, frozenset({self.relative})) or self._in_same_package(candidates)

    def _passed_on(self, candidates: "list[Node]", name: str, seen: frozenset) -> "Node | None":
        """The one of candidates a file this file imports name from declares, or passes on in turn: a package's
        `__init__.py` or a script's `index.ts` that re-exports it, by its name or with a star. Each file is followed
        once, so a cycle of re-exports ends."""
        # A star import brings every name its module declares, so a class declared there is passed on too.
        return self._passed_on_from(self.imported_files_of(name) | self.imported_files_of(STAR), candidates, name, seen)

    def _passed_on_from(self, imported: set[str], candidates: "list[Node]", name: str, seen: frozenset) -> "Node | None":
        """The one of candidates one of the files imported declares, or passes on in turn."""
        found = next((node for node in candidates if node.source.file in imported), None)
        if found is not None:
            return found
        for path in sorted(imported):
            if path not in seen and self._index.follows_imports_of(path):
                found = self._index.file(path)._passed_on(candidates, name, seen | {path})
                if found is not None:
                    return found
        return None

    def _in_same_package(self, candidates: "list[Node]") -> "Node | None":
        """The class a file names with no import, when exactly one file of its own folder, in its own language,
        declares it: a Python or script file whose annotation names a class it does not import means the one beside
        it, never a class of that name in another package."""
        beside = [node for node in candidates if self._beside(node.source.file)]
        return beside[0] if len(beside) == 1 else None

    def _beside(self, other: str) -> bool:
        """Whether other is another file of this file's folder written in its language."""
        return other != self.relative and other.rsplit("/", 1)[0] == self.relative.rsplit("/", 1)[0] and _language_of(other) == _language_of(self.relative)

    @property
    def is_script(self) -> bool:
        return _language_of(self.relative) == "script"


class ModuleDeclarations:
    """What one file declares at its top, each by its name, found in one read of the file: the module variables its
    code assigns at the start of a line, those a script declares as one class to assign later, a script's interfaces
    and object type aliases, and its functions. Looking up every name of a big file reads it once, not once for each
    name."""

    def __init__(self, text: str, is_script: bool) -> None:
        self.text = text
        self.is_script = is_script
        self.code = CodeSpan.code_of(text)
        self._assigned = _first_by_name(_MODULE_ASSIGNMENT.finditer(self.code))
        self._declared = _first_by_name(_MODULE_DECLARATION.finditer(self.code))
        self._object_types = _first_by_name(sorted([*_INTERFACE.finditer(text), *_OBJECT_TYPE_ALIAS.finditer(text)], key=lambda found: found.start()))

    def assigned(self, name: str) -> "re.Match | None":
        """Where the code first assigns name at the start of a line, with the type the assignment writes (``hint``)."""
        return self._assigned.get(name)

    def names_assigned(self) -> list[str]:
        """Each name the code assigns at the start of a line, in the order it first assigns them."""
        return list(self._assigned)

    def declared(self, name: str) -> "re.Match | None":
        """Where a script first declares name as one class without assigning it, with that class (``hint``)."""
        return self._declared.get(name)

    def object_type(self, name: str) -> "re.Match | None":
        """Where the file's text first declares name as an interface or an object type alias, up to the brace that
        opens its fields."""
        return self._object_types.get(name)

    def function(self, name: str) -> "tuple[str, str] | None":
        """The return type the function the file first declares as name writes, and its body."""
        declared = self._functions.get(name)
        if declared is None:
            return None
        return script_function(self.text, declared) if self.is_script else python_function(self.text, declared)

    @cached_property
    def _functions(self) -> "dict[str, re.Match]":
        return declared_functions(self.text, self.is_script)


class MemberAnswers:
    """What each member of the code read answers, and what each module variable is, where the code writes no type hint
    for it: an operation by what its `return` statements answer, a field by what its class's constructor assigns it,
    and a module variable by what its module assigns it. Each is read once per index; members whose answers need each
    other are read together until none changes (*AnswerGroups*), so each answer is the same whichever is asked first."""

    def __init__(self, index: "CodeIndex") -> None:
        self._index = index
        self._groups = AnswerGroups(self._forget_causes)
        self._answers: dict[str, object] = {}
        self._fields: dict[tuple[str, str], object] = {}
        self._modules: dict[tuple[str, str], object] = {}
        self._declared: dict[tuple[str, str], object] = {}
        self._texts: dict[str, str] = {}
        self._declarations: dict[str, ModuleDeclarations] = {}
        # Why a field or a module variable the code assigns has no class, when what it assigns has none, by its key.
        self._field_causes: dict[tuple[str, str], str] = {}
        self._module_causes: dict[tuple[str, str], str] = {}
        # Each assignment to a field of a class its operations write, by the class's id, then by the field's name, in
        # the order they are written (``_assignments_in``): each operation's code is read once per index, not once for
        # every field asked of its class and every round of a group (card 525fa4fadece).
        self._assignments: dict[str, dict[str, list[tuple["Node", CodeSpan, re.Match]]]] = {}

    def answer_of(self, operation: "Node") -> "Typed | None":
        """What calling operation answers: what its return type names, else what every `return` it writes that the code
        types answers, when they agree."""
        return self._once(self._answers, operation.node_id, lambda: self._answer_of(operation))

    def field_of(self, holder: "Node", name: str) -> "Typed | None":
        """What the field name of holder is when no hint types it: what holder's constructor assigns it."""
        return self._once(self._fields, (holder.node_id, name), lambda: self._field_of(holder, name))

    def held_in(self, holder: "Node", name: str) -> "Typed | None":
        """What holder's own field name holds, private or public: what the type hint holder keeps for it names
        (``held_fields``), else what its constructor or its initializer assigns it."""
        hint = (holder.get_fact("held_fields") or {}).get(name)
        typed = self._index.file(holder.source.file).hints.typed(str(hint), holder) if hint else None
        return typed if typed is not None else self.field_of(holder, name)

    def module_value(self, relative: str, name: str) -> "Typed | None":
        """What the module variable name the file at relative assigns at the start of a line is."""
        return self._once(self._modules, (relative, name), lambda: self._module_value(relative, name))

    def field_cause(self, holder: "Node", name: str) -> "str | None":
        """Why the field name of holder has no class, as what its constructor or initializer assigns it says; none when
        nothing assigns it."""
        self.field_of(holder, name)
        return self._field_causes.get((holder.node_id, name))

    def module_cause(self, relative: str, name: str) -> "str | None":
        """Why the module variable name the file at relative assigns has no class, as what it assigns says; none when
        the file assigns no such variable."""
        self.module_value(relative, name)
        return self._module_causes.get((relative, name))

    def declared_function(self, relative: str, name: str) -> "Typed | None":
        """What a function the file at relative declares answers, read from the file's text: what the hint its signature
        writes names, else what its `return` statements answer. It reads a function the class model leaves out, such as
        a helper a spec declares in its describe block (`def version(self) -> CddVersion:`), and a script function's
        return type the class model does not keep (`Promise<{ page: FilesPage }>`)."""
        return self._once(self._declared, (relative, name), lambda: self._declared_function(relative, name))

    def _once(self, kept: dict, key, read) -> "Typed | None":
        return self._groups.once(kept, key, read)  # type: ignore[return-value]

    def _forget_causes(self, kept: dict, key) -> None:
        """Drop why the field or module variable kept under key has no class, before it is read again."""
        if kept is self._fields:
            self._field_causes.pop(key, None)
        elif kept is self._modules:
            self._module_causes.pop(key, None)

    def _answer_of(self, operation: "Node") -> "Typed | None":
        owner = self._index.class_declaring(operation)
        file = self._index.file(operation.source.file)
        written = str(operation.get_fact("return_type") or "").strip()
        if written or not operation.source.file:
            return file.hints.typed(written, owner)
        declared = self.declared_function(operation.source.file, operation.name) if owner is None and file.is_script else None
        return declared if declared is not None else self._returned(file, operation)

    def _returned(self, file: CodeFile, operation: "Node") -> "Typed | None":
        """What every `return` operation writes that the code types answers, when they agree."""
        span = self._index.span_of(operation)
        calls = _SpanCalls(file, self._index, span).expressions
        answers = [calls.typed_at(match.end()).value for match in _RETURN.finditer(span.text)]
        typed = [answer for answer in answers if answer is not None]
        return typed[0] if typed and all(answer == typed[0] for answer in typed) else None

    def _field_of(self, holder: "Node", name: str) -> "Typed | None":
        """What the field's initializer assigns it, else what an operation of holder assigns it."""
        initialized = self._initialized(holder, name)
        return initialized if initialized is not None else self._assigned_in_operations(holder, name)

    def _initialized(self, holder: "Node", name: str) -> "Typed | None":
        """What the field holder declares with an initial value starts as: `readonly fileBar = new FileBar(this)`."""
        file = self._index.file(holder.source.file)
        for declared in self._index.members_named(name):
            if declared.type != "Property" or declared.get_fact("is_property") or declared.get_fact("owner") != holder.name or declared.source.file != holder.source.file:
                continue
            code = CodeSpan.code_of(self._index.code_of(declared))
            initialized = re.search(_INITIALIZED.format(name=re.escape(name)), code)
            if initialized is not None:
                read = _SpanCalls(file, self._index, CodeSpan(code, holder)).expressions.typed_at(initialized.end())
                self._field_causes.setdefault((holder.node_id, name), read.cause)
                if read.value is not None:
                    return read.value
        return None

    def _assigned_in_operations(self, holder: "Node", name: str) -> "Typed | None":
        """What an operation of holder assigns the field: the type the assignment writes, else what it assigns."""
        for assigning, span, match in self._assignments_in(holder).get(name, []):
            file = self._index.file(assigning.source.file)
            hint = match.group("hint")
            found = file.hints.typed(hint, holder) if hint else None
            read = _SpanCalls(file, self._index, span).expressions.typed_at(match.end()) if found is None else None
            if read is not None:
                self._field_causes.setdefault((holder.node_id, name), read.cause)
                found = read.value
            if found is not None:
                return found
        return None

    def _assignments_in(self, holder: "Node") -> "dict[str, list[tuple[Node, CodeSpan, re.Match]]]":
        """Each assignment to a field of holder its operations write (``_assigning_operations``), by the field's name, in
        the order the operations and their lines write them, with the operation and its code; worked out once per index."""
        kept = self._assignments.get(holder.node_id)
        if kept is None:
            kept = {}
            for assigning in self._assigning_operations(holder):
                span = self._index.span_of(assigning)
                for match in _FIELD_ASSIGNED.finditer(span.text):
                    kept.setdefault(match.group("name"), []).append((assigning, span, match))
            self._assignments[holder.node_id] = kept
        return kept

    def _assigning_operations(self, holder: "Node") -> "list[Node]":
        """The operations of holder that may assign its fields: its constructor first, then each other operation it
        declares, such as a helper the constructor calls (`self._start_declaration()`)."""
        constructors = self._index.constructors_of(holder)
        return [*constructors, *(operation for operation in self._index.operations_of(holder) if operation not in constructors)]

    def _module_value(self, relative: str, name: str) -> "Typed | None":
        declarations = self.declarations_of(relative)
        match = declarations.assigned(name)
        file = self._index.file(relative)
        if match is None:
            declared = declarations.declared(name) if file.is_script else None
            return file.hints.typed(declared.group("hint")) if declared is not None else None
        if match.group("hint"):
            self._module_causes[(relative, name)] = file.receiver_causes.of_hint(match.group("hint"))
            return file.hints.typed(match.group("hint"))
        read = _SpanCalls(file, self._index, CodeSpan("")).expressions.typed_at(match.end(), declarations.code)
        self._module_causes[(relative, name)] = read.cause
        return read.value

    def _declared_function(self, relative: str, name: str) -> "Typed | None":
        file = self._index.file(relative)
        found = self.declarations_of(relative).function(name)
        if found is None:
            return None
        hint, body = found
        if hint:
            return file.hints.typed(hint)
        code = CodeSpan.code_of(body)
        calls = _SpanCalls(file, self._index, CodeSpan(code)).expressions
        answers = [answer for answer in (calls.typed_at(match.end()).value for match in _RETURN.finditer(code)) if answer is not None]
        return answers[0] if answers and all(answer == answers[0] for answer in answers) else None

    def declarations_of(self, relative: str) -> ModuleDeclarations:
        """What the file at relative declares at its top, read from its text once while the text stays the same, which
        the index keeps from one read to the next (``CodeIndex.declarations``)."""
        if relative not in self._declarations:
            self._declarations[relative] = self._index.declarations(relative, self.text_of(relative), self._index.file(relative).is_script)
        return self._declarations[relative]

    def text_of(self, relative: str) -> str:
        """The text of the file at relative, read once, to work out the types its declarations answer: a byte that is
        not UTF-8 is read as a replacement character, since the read of the code reports such a file (``source-parses``);
        empty for a file gone since, or no file named. The index keeps each file's text from one read to the next, so a
        file is read from disk again only when it changed since (*KeptCodeFiles*)."""
        if relative not in self._texts:
            parsed = self._index.parsed_text(relative)
            kept = self._index.kept_files.file(Path(self._index.source_root) / relative) if relative and parsed is None else None
            self._texts[relative] = parsed if parsed is not None else kept.text if kept is not None else ""
        return self._texts[relative]

    def value_of(self, member: "Node") -> "Typed | None":
        """What member answers or holds: what a call of it, an operation, answers (``answer_of``), else what it, a
        property, holds, by the type it writes or what its class assigns it (``held_in``); none for a module's own
        variable. A call chained after member reaches a member of the class this names (card 155125af8de0)."""
        if member.type == "Operation":
            return self.answer_of(member)
        owner = self._index.class_declaring(member)
        if owner is None:
            return None
        written = str(member.get_fact("value_type") or "").strip()
        return self._index.file(member.source.file).hints.typed(written, owner) if written else self.held_in(owner, member.name)


class _Step(NamedTuple):
    """One step of a chain after its first name: a member it names, a call, or an item it takes, with what it writes."""

    kind: str
    text: str
    # Where the code writes the member's name; unused for a call or an item.
    at: int = -1


class _Chain(NamedTuple):
    """An expression that starts with a name and follows it through members, calls, and items, where it ends, and
    where it starts."""

    head: str
    steps: list
    end: int
    start: int = 0


class _TypeArguments:
    """What each type parameter of a generic base stands for in a class that specialises it: `Item` is `Spanner` in
    `class ToolShelf(Shelving["Spanner"])`, so an operation `Shelving` declares answering `Iterator[Item]` answers
    spanners on a tool shelf. The class members of a span make one and keep it."""

    def __init__(self, members: "_ClassMembers", index: "CodeIndex") -> None:
        self._members = members
        self._index = index

    def answer_on(self, value: Typed, operation: "Node") -> "Typed | None":
        """What operation answers called on value: its return type with each type parameter value binds put in; else
        what it answers wherever it is declared."""
        bound = self.typed_in(value, str(operation.get_fact("return_type") or ""))
        return bound if bound is not None else self._index.answers.answer_of(operation)

    def typed_in(self, value: Typed, written: str) -> "Typed | None":
        """What a hint a member of value's class writes says, with each type parameter value binds put in, typed in the
        file that writes the binding; none when the hint names no parameter value binds."""
        bound = self._bound(value) if written else {}
        used = [parameter for parameter in bound if _names_word(written, parameter)]
        for parameter in used:
            written = re.sub(_WORD_OF.format(name=re.escape(parameter)), bound[parameter][0], written)
        return self._index.file(bound[used[0]][1]).hints.typed(written, value.of) if used else None

    def _bound(self, value: Typed) -> "dict[str, tuple[str, str]]":
        """Each type parameter value binds, with the hint it stands for and the file that writes that hint: those the
        hint that typed value passes its class, then those its class's lineage passes, nearest class first; a parameter
        bound to a parameter a nearer class binds takes that binding."""
        own = zip(self._parameters(value.of), value.arguments) if value.arguments else []
        bound: dict[str, tuple[str, str]] = {parameter: (argument, value.written_in) for parameter, argument in own}
        for declared in self._members.lineage_of(value.of):
            file = self._index.file(declared.source.file)
            for base, arguments in _specialised_bases(declared):
                generic = file.class_named(base)
                for parameter, argument in zip(self._parameters(generic) if generic is not None else [], arguments):
                    bound.setdefault(parameter, bound.get(argument, (argument, declared.source.file)))
        return bound

    def _parameters(self, generic: "Node") -> "list[str]":
        """The type parameters a generic class declares: those its `Generic[...]` or `Protocol[...]` base lists, else
        each name its specialised bases pass that names no class."""
        specialised = _specialised_bases(generic)
        listed = next((arguments for base, arguments in specialised if base in _GENERIC_BASES), None)
        if listed is not None:
            return listed
        file = self._index.file(generic.source.file)
        return [argument for _base, arguments in specialised for argument in arguments if file.class_named(argument) is None]


class _ClassMembers:
    """What the classes of the code declare and answer, as one file's code reaches them: the member a class declares or
    inherits, the classes it extends, what a member answers or holds, what an item of a collection is, and the operation
    each class an item may be overrides. A span makes one for the file it is written in and keeps it."""

    def __init__(self, file: CodeFile, index: "CodeIndex") -> None:
        self._file = file
        self._index = index
        self._answers = index.answers
        # What the type parameters of a generic base stand for in the class that specialises it.
        self._arguments = _TypeArguments(self, index)
        # Each member asked of a class, with the class, the name, and the member found, in the order asked.
        self.looked_up: list[tuple["Node", str, "Node | None"]] = []

    def member_of(self, holder: "Node", name: str, seen: frozenset = frozenset()) -> "Node | None":
        """The member called name that holder declares, an operation before a property, else the one a class it
        extends declares; asked from no class below, worked out once for the file (``CodeFile.members_meant``)."""
        if seen:
            found = self._member_of(holder, name, seen)
        else:
            kept = self._file.members_meant.get((id(holder), name))
            if kept is None or kept[0] is not holder:
                kept = self._file.members_meant[(id(holder), name)] = (holder, self._member_of(holder, name, seen))
            found = kept[1]
        self.looked_up.append((holder, name, found))
        return found

    def _member_of(self, holder: "Node", name: str, seen: frozenset) -> "Node | None":
        declared = self._index.member_declared(holder, name)
        if declared is not None or holder.node_id in seen:
            return declared
        inherited = (self._member_of(base, name, seen | {holder.node_id}) for base in self.bases_of(holder))
        return next((member for member in inherited if member is not None), None)

    def bases_of(self, holder: "Node") -> "list[Node]":
        """The classes holder extends that the code reads, as the file holder is written in names them: this span's
        file as it reads it, whose imports may be its text's own, for a class written in it; worked out once for the
        file (``CodeFile.bases_meant``)."""
        kept = self._file.bases_meant.get(id(holder))
        if kept is None or kept[0] is not holder:
            kept = self._file.bases_meant[id(holder)] = (holder, self._index.bases_of(holder, self._file if holder.source.file == self._file.relative else None))
        return kept[1]

    def lineage_of(self, holder: "Node") -> "list[Node]":
        """holder, then each class it extends, nearest first, at any depth."""
        line = [holder]
        for current in line:
            line.extend(base for base in self.bases_of(current) if base not in line)
        return line

    def following(self, declared: "Node") -> "tuple[tuple[Node, ...], ...]":
        """The classes after declared in the method resolution order of declared and of each class extending it, as
        Python's C3 linearisation orders them; the classes `super()` in declared may reach."""
        found: list[tuple] = []
        for extending in [declared, *self._index.subclasses_of(declared)]:
            order = self._resolution_order(extending)
            after = tuple(order[order.index(declared) + 1:]) if declared in order else ()
            if after and after not in found:
                found.append(after)
        return tuple(found)

    def _resolution_order(self, declared: "Node", seen: frozenset = frozenset()) -> "list[Node]":
        """declared, then the classes it extends, in C3 order: each base's own order merged, keeping every class
        before the classes it extends and the bases in the order the class names them."""
        bases = [base for base in self.bases_of(declared) if base.node_id not in seen]
        orders = [self._resolution_order(base, seen | {declared.node_id}) for base in bases] + [bases]
        return [declared, *_merged(orders)]

    def base_of(self, owner: "Node | None") -> "Node | None":
        """The first class owner extends, which `super` names; none outside a class."""
        return next(iter(self.bases_of(owner)), None) if owner is not None else None

    def answer_of(self, value: Typed, name: str, member: "Node | None", called: bool) -> "Typed | None":
        """What the member called name of value's class answers: a call's return, else the member's or field's value,
        each with the type parameters value binds put in. A call of a field answers what the field holds, as a field
        holding a class, `formats_type: type[PracticeFormats]`, builds an object of it."""
        if called and member is not None and member.type == "Operation":
            return self._arguments.answer_on(value, member)
        return self._value_of(value, name, member)

    def _value_of(self, value: Typed, name: str, member: "Node | None") -> "Typed | None":
        """What the member or field called name of value's class holds, read without a call: its type, what its getter
        answers, or what the field holds in that class or a class it extends."""
        if member is not None and member.get_fact("value_type"):
            return self._hinted(value, member)
        getter = self._file.getter_of(member) if member is not None else None
        if getter is not None:
            return self._arguments.answer_on(value, getter)
        if member is not None and member.type == "Operation":
            return None
        held = (self._answers.held_in(owner, name) for owner in self.lineage_of(value.of))
        return next((found for found in held if found is not None), None)

    def _hinted(self, value: Typed, member: "Node") -> "Typed | None":
        """What member's type hint says it holds, with each type parameter value binds put in, else as the class that
        declares it writes the hint."""
        written = str(member.get_fact("value_type"))
        bound = self._arguments.typed_in(value, written)
        if bound is not None:
            return bound
        declaring = self._declaring(value.of, member)
        return self._index.file(declaring.source.file).hints.typed(written, declaring)

    def held_by_extending(self, holder: "Node", name: str) -> "Typed | None":
        """What the field called name holds in the first class extending holder that holds it: a mixin reads a field
        the class mixing it in keeps."""
        held = (self._answers.held_in(extending, name) for extending in self._index.subclasses_of(holder))
        return next((found for found in held if found is not None), None)

    def as_receiver(self, answer: "Typed | None", holder: "Node", member: "Node | None") -> "Typed | None":
        """A member a class extends that answers the class declaring it answers the receiver's own class, as `Self` and
        `return self` do: `markdown_map.copy_of(source)` is a markdown map."""
        if answer is None or answer.of is None or member is None:
            return answer
        declaring = self._index.class_declaring(member)
        return Typed(holder) if declaring is not None and answer.of is declaring and holder is not declaring else answer

    def _declaring(self, holder: "Node", member: "Node | None") -> "Node":
        """The class that declares member, holder itself or a class it extends."""
        if member is None or member.get_fact("owner") == holder.name and member.source.file == holder.source.file:
            return holder
        return self._index.class_declaring(member) or holder

    def item_of(self, value: Typed, written: str) -> "Typed | None":
        """What an item value takes is: a tuple's part by its position, a collection's element, a mapping's value, or
        what its class's `__getitem__` answers."""
        if value.items and _INTEGER.match(written.strip()):
            position = int(written.strip())
            return value.items[position] if -len(value.items) <= position < len(value.items) else None
        if (value.each or value.by_key) is not None:
            return _one_of_many(value.each or value.by_key)
        if value.of is not None:
            getitem = self.member_of(value.of, "__getitem__")
            return self._arguments.answer_on(value, getitem) if getitem is not None else None
        return None

    def element_of(self, value: "Typed | None") -> "Typed | None":
        """What each element a loop over value takes is: a collection's element, or what its class's `__iter__` yields."""
        if value is None:
            return None
        if value.each is not None:
            return _one_of_many(value.each)
        if value.of is not None:
            iterate = self.member_of(value.of, "__iter__")
            walked = self._arguments.answer_on(value, iterate) if iterate is not None else None
            return walked.each if walked is not None else None
        return None

    def entered_on(self, value: "Typed | None") -> "Typed | None":
        """What a `with` that opens value gives its local: what its class's `__enter__` answers, value itself for a
        class that inherits it from outside the code, and, of what a function a `contextmanager` makes one of says it
        yields, `Iterator[Order]`, each of it."""
        if value is None or value.of is None:
            return value.each if value is not None and value.each is not None else value
        entering = self.member_of(value.of, "__enter__") or self.member_of(value.of, "__aenter__")
        if entering is None:
            return value
        return self.as_receiver(self._arguments.answer_on(value, entering), value.of, entering)

    def overrides(self, value: Typed, name: str) -> "list[Node]":
        """The operation called name each class value may be declares: each class the code wrote a collection's items
        as, else each class extending the one a collection's type names, or each class satisfying a protocol."""
        if value.orders:
            return self._first_declared(value.orders, name)
        if not value.kinds and value.of is None:
            return []
        classes = value.kinds or tuple(self._index.subclasses_of(value.of))
        return [override for override in (self.member_of(each, name) for each in classes) if override is not None]


    def _first_declared(self, orders: tuple, name: str) -> "list[Node]":
        """The operation called name that the first class declaring it in each order declares."""
        found: list[Node] = []
        for order in orders:
            # A holder already seen answers only the member it declares itself.
            declared = (self.member_of(each, name, frozenset({each.node_id})) for each in order)
            member = next((each for each in declared if each is not None), None)
            if member is not None and member not in found:
                found.append(member)
        return found


class _Locals:
    """What each local a span names is, by its name, from its first assignment the code types, and how the code reaches
    it. A local the read cannot type is kept with why on the span's calls the read cannot join."""

    def __init__(self, unjoined: UnjoinedCalls) -> None:
        self._unjoined = unjoined
        self._types: dict[str, Typed] = {}
        self._reaches: dict[str, str] = {}
        # What a comprehension's own local is within its brackets, by where they open and close in the span's code.
        self._scoped: list[tuple[int, int, str, _Read]] = []

    def __contains__(self, name: str) -> bool:
        return name in self._types

    def scope(self, name: str, read: _Read, start: int, end: int) -> None:
        """Keep what read says the local name is between start and end of the span's code, as a comprehension's own
        local is within its brackets."""
        if read.value is not None:
            self._scoped.append((start, end, name, read))

    def at(self, name: str, position: int) -> "_Read | None":
        """What the local name is at position of the span's code, when a comprehension there has its own; the
        innermost one."""
        found = [read for start, end, scoped, read in self._scoped if scoped == name and start <= position <= end]
        return found[-1] if found else None

    def keep(self, name: str, read: _Read) -> None:
        """Keep what read says the local name is, the first time the code types it."""
        if name in _THE_OBJECT or name in self._types:
            return
        if read.value is None and _FIELD_MARK in name:
            return
        if read.value is None:
            self._unjoined.keep_local(name, read.cause)
            return
        self._types[name] = read.value
        self._reaches[name] = read.reach

    def narrow(self, name: str, read: _Read) -> None:
        """Keep what read says the local name is in place of what it was, as a check that it is of a class narrows it."""
        if name not in _THE_OBJECT:
            self._types[name] = read.value
            self._reaches[name] = read.reach

    def typed(self, name: str) -> "Typed | None":
        return self._types.get(name)

    def reach(self, name: str) -> str:
        return self._reaches[name]


class _Expressions:
    """What each expression a span's code writes is, where it ends, and how the code reaches it: one chain, a tuple, a
    list, a script's object or cast; and what each local the code declares, assigns, loops over, or opens a block on
    is. The span makes it once and keeps it, and it asks the span to walk each chain."""

    def __init__(self, span: "_SpanCalls", members: _ClassMembers, local: _Locals) -> None:
        self._span = span
        self._file = span.file
        self._index = span.index
        self._owner = span.owner
        self._members = members
        self._locals = local

    def typed_at(self, start: int, code: str | None = None) -> _Read:
        """What the expression that starts at start in code (the span's own by default) is, where it ends, and how the
        code reaches it: one chain, a tuple of chains separated by commas, or a script's chain cast `as` a class. None
        when it is anything else, such as a sum or a condition."""
        code = self._span.code if code is None else code
        parts: list[_Read] = []
        position = start
        while True:
            read = self._typed_chain_at(code, position)
            parts.append(read)
            comma = _NEXT_PART.match(code, read.end)
            if comma is None:
                break
            position = comma.end()
        if len(parts) > 1:
            values = tuple(part.value for part in parts)
            return _Read(Typed(items=values) if any(value is not None for value in values) else None, parts[-1].end, parts[0].reach)
        return parts[0]

    def name_locals_in(self, code: str) -> None:
        """Type each local code declares, assigns, loops over, or opens a block on, in the order the code writes them:
        by its hint, else by what the expression assigned to it is, with how the code reaches it."""
        readers = (
            (_DECLARED_LOCAL, lambda match: [(match.group(1), self._hinted(match.group(2), _Read(None, 0)))]),
            (_ASSIGNMENT, lambda match: self._assigned(code, match)),
            (_DESTRUCTURED, lambda match: self._destructured(code, match)),
            (_LOOP, lambda match: self._looped(code, match)),
            (_WITH, lambda match: self._opened(code, match.end())),
            (_CHECKED, self._checked),
        )
        # Each is typed after the ones written before it, which its expression may use.
        found = sorted(((match.start(), read, match) for pattern, read in readers for match in pattern.finditer(code)), key=lambda item: item[0])
        for _position, read, match in found:
            for name, value in read(match):
                self._locals.keep(name, value)

    def _typed_chain_at(self, code: str, start: int) -> _Read:
        """What the one chain at start is, when the statement or tuple part ends with it."""
        read = self._chain_value(code, start)
        chosen = _CHOICE.match(code, read.end) if self._file.is_script else None
        if chosen is not None:
            return self._chosen(code, chosen.end())
        rest = code[read.end:].lstrip(" \t")
        if rest and rest[0] not in _ENDS and _ALTERNATIVE.match(rest) is None:
            # An expression that opens with a literal, `[1, 2]` or `"".join(parts)`, is a built-in object, and so is an
            # operator on an object from outside the code read, `root / "hooks.json"`.
            outside = read.end == start or (read.value is None and read.cause in OUTSIDE_CAUSES)
            return _Read(None, read.end, cause=read.cause if outside else OTHERWISE)
        return read

    def _chosen(self, code: str, start: int) -> _Read:
        """What a script's `is ? one : other` gives, start being where one starts: the class both are of, or the one
        that is something is of."""
        one = self._chain_value(code, start)
        colon = _OTHERWISE_GIVEN.match(code, one.end)
        if colon is None:
            return _Read(None, one.end, cause=OTHERWISE)
        other = self._chain_value(code, colon.end())
        given = [each for each, at in ((one, start), (other, colon.end())) if _NO_OBJECT.match(code, at) is None]
        if given and all(each.value is not None and each.value.of is given[0].value.of for each in given):
            return given[0]._replace(end=other.end)
        is_plain = all(each.value is None and each.cause == ON_PLAIN_VALUES for each in given)
        return _Read(None, other.end, cause=ON_PLAIN_VALUES if given and is_plain else OTHERWISE)

    def _chain_value(self, code: str, start: int) -> _Read:
        """What the chain at start is, after an `await` or `new`, and cast `as` a class in a script, and where it ends."""
        prefix = _PREFIX.match(code, start)
        position = prefix.end() if prefix else start
        built = self._built_at(code, position)
        if built is not None:
            return built
        chain = _chain_at(code, position)
        if chain is None:
            return _Read(None, start, cause=ReceiverCauses.of_literal(code, position))
        walked = self._span.walk(chain, None)
        cast = _CAST.match(code, chain.end) if self._file.is_script else None
        if cast is not None:
            return _Read(self._file.hints.typed(cast.group(1), self._owner), cast.end(), walked.reach, self._file.receiver_causes.of_hint(cast.group(1)))
        return walked

    def _built_at(self, code: str, position: int) -> "_Read | None":
        """What a value the code builds at position is: a script's object, a list or a tuple, or a copy of a collection
        `list(...)` makes; none for any other expression."""
        if code[position:position + 1] == "{" and self._file.is_script:
            return self._object_at(code, position)
        if code[position:position + 1] in ("(", "["):
            return self._collection_at(code, position)
        copies = _COPIES.match(code, position) if not self._file.is_script else None
        return self._copied_at(code, copies.end()) if copies is not None else None

    def _copied_at(self, code: str, start: int) -> _Read:
        """What `list(...)`, `sorted(...)` and the other built-ins that copy a collection answer: a collection of the
        elements of the one they are handed, `list(self._parts.items())`."""
        closing = closing_bracket(code, start - 1)
        copied = self._typed_chain_at(code, _SPACE.match(code, start).end())
        element = self._members.element_of(copied.value)
        end = closing + 1 if closing is not None else copied.end
        return _Read(Typed(each=element) if element is not None else None, end, copied.reach, copied.cause)

    def _collection_at(self, code: str, opening: int) -> _Read:
        """What a list or a tuple the code writes at opening holds, `(Brakes(), Lights())`: each item one of the classes
        its items are, typed as the nearest class they all are or extend; a parenthesised expression with no comma is
        that expression. A list whose items the read cannot all type is a built-in object."""
        closing = closing_bracket(code, opening)
        if closing is None:
            return _Read(None, opening, cause=ON_OUTSIDE_OBJECTS)
        first = _SPACE.match(code, opening + 1).end()
        items = self._items_at(code, first, closing)
        comprehension = _COMPREHENSION.match(code, items[0].end) if items else None
        if comprehension is not None:
            return self._comprehended(code, first, comprehension, closing)
        if code[opening] == "(" and len(items) == 1 and _NEXT_ITEM.match(code, items[0].end) is None:
            return _Read(items[0].value, closing + 1, items[0].reach, items[0].cause)
        return self._of_classes(items, closing)

    def _of_classes(self, items: "list[_Read]", closing: int) -> _Read:
        """A list whose every item is an object of a class of the code: each item one of those classes, typed as the
        nearest class they all are or extend; any other list is a built-in object."""
        classes = [read.value.of for read in items if read.value is not None and read.value.of is not None]
        if not classes or len(classes) != len(items):
            is_plain = bool(items) and all(read.value is None and read.cause == ON_PLAIN_VALUES for read in items)
            return _Read(None, closing + 1, cause=ON_PLAIN_VALUES if is_plain else ON_OUTSIDE_OBJECTS)
        each = Typed(self._index.common_base(classes), kinds=tuple(dict.fromkeys(classes)))
        return _Read(Typed(each=each), closing + 1, items[0].reach)

    def _items_at(self, code: str, position: int, closing: int) -> "list[_Read]":
        """Each item a list or a tuple the code writes holds, from position up to its closing bracket."""
        items: list[_Read] = []
        while position < closing:
            read = self._typed_chain_at(code, position)
            items.append(read)
            following = _NEXT_ITEM.match(code, read.end)
            if following is None or read.end == position:
                break
            position = following.end()
        return items

    def _comprehended(self, code: str, start: int, comprehension: re.Match, closing: int) -> _Read:
        """What a comprehension builds, `[driver.licence for driver in drivers]`: each item is what the expression
        before its `for` is, once the loop's local is typed by what the loop walks; within the comprehension's brackets
        its local is that, whatever an earlier one of the same name was."""
        walked = self._element_read(self._typed_chain_at(code, comprehension.end()))
        self._locals.keep(comprehension.group(1), walked)
        if code is self._span.code:
            self._locals.scope(comprehension.group(1), walked, start, closing)
        item = self._typed_chain_at(code, start)
        if item.value is None:
            return _Read(None, closing + 1, item.reach, ON_PLAIN_VALUES if item.cause == ON_PLAIN_VALUES else ON_OUTSIDE_OBJECTS if item.cause in OUTSIDE_CAUSES else item.cause)
        return _Read(Typed(each=item.value), closing + 1, item.reach)

    def _object_at(self, code: str, opening: int) -> _Read:
        """What a script's object literal at opening holds, field by field: `{ page, opened: board.openedChats() }`."""
        closing = closing_bracket(code, opening)
        if closing is None:
            return _Read(None, opening)
        fields = []
        position = opening + 1
        while position < closing:
            named = _OBJECT_FIELD.match(code, position)
            if named is None:
                break
            if named.group(2):
                read = self._typed_chain_at(code, named.end())
                value, end = read.value, read.end
            else:
                value, end = self._locals.typed(named.group(1)), named.end()
            fields.append((named.group(1), value))
            following = _NEXT_FIELD.match(code, end)
            if following is None:
                break
            position = following.end()
        found = Typed(fields=tuple(fields)) if any(value is not None for _name, value in fields) else None
        return _Read(found, closing + 1)

    def _hinted(self, hint: str, read: _Read) -> _Read:
        """What a value a type hint types is, reached as read says, with why it has no class when the hint names none."""
        return _Read(self._file.hints.typed(hint, self._owner), read.end, read.reach, self._file.receiver_causes.of_hint(hint))

    def _assigned(self, code: str, match: re.Match) -> "list[tuple[str, _Read]]":
        names = [name.strip() for name in match.group(1).strip("()").split(",")]
        read = self.typed_at(match.end(), code)
        if match.group(2) and len(names) == 1:
            return [(names[0], self._hinted(match.group(2), read))]
        if len(names) == 1:
            return [(names[0], read)]
        items = read.value.items if read.value is not None else ()
        return [(name, _Read(items[position] if position < len(items) else None, read.end, read.reach, given_by(read.cause))) for position, name in enumerate(names)]

    def _destructured(self, code: str, match: re.Match) -> "list[tuple[str, _Read]]":
        """Each local a script takes out of an object by its field's name: `const { page, stop } = await opened()`."""
        read = self.typed_at(match.end(), code)
        fields = dict(read.value.fields) if read.value is not None else {}
        found = []
        for part in _top_level_parts(match.group(1)):
            field, _colon, local = part.split("=")[0].partition(":")
            local = (local or field).strip()
            if _NAME.match(local):
                found.append((local, _Read(fields.get(field.strip()), read.end, read.reach, given_by(read.cause))))
        return found

    def _checked(self, match: re.Match) -> "list[tuple[str, _Read]]":
        """Narrow a local a check names to the one class the check names, as the code that runs once the check holds
        sees it: a local the code typed no other way, or typed as a class the named one extends. It keeps no new local."""
        name, written = (match.group(1), match.group(2)) if match.group(1) else (match.group(3), match.group(4))
        holder, _dot, last = written.rpartition(".")
        named = self._file.class_named(written if self._file.names_module(holder) else last)
        if named is None:
            return []
        held = self._locals.typed(name)
        if held is None or (held.of is not None and held.of in self._members.lineage_of(named)):
            self._locals.narrow(name, _Read(Typed(named), match.end(), self._locals.reach(name) if held else REACHED_THROUGH_ANOTHER_OBJECT))
        return []

    def _opened(self, code: str, start: int) -> "list[tuple[str, _Read]]":
        """Each local a Python `with` opens, as what entering the object it opens gives."""
        opened = []
        position = start
        while True:
            read = self._chain_value(code, position)
            local = _AS_LOCAL.match(code, read.end)
            if local is None:
                return opened
            opened.append((local.group(1), read._replace(value=self._members.entered_on(read.value), cause=given_by(read.cause) or OTHERWISE)))
            following = _NEXT_PART.match(code, local.end())
            if following is None:
                return opened
            position = following.end()

    def _looped(self, code: str, match: re.Match) -> "list[tuple[str, _Read]]":
        """Each local a loop takes: the element of what it walks, or, for a loop that takes two names or more
        (`for key, kind in kinds.items()`), each part of that element by its position."""
        read = self._element_read(self._typed_chain_at(code, match.end()))
        names = [name.strip() for name in match.group(1).strip("()").split(",")]
        if len(names) == 1:
            self._scope_comprehension(code, match.start(), names[0], read)
            return [(names[0], read)]
        items = read.value.items if read.value is not None else ()
        return [(name, _Read(items[position] if position < len(items) else None, read.end, read.reach, given_by(read.cause))) for position, name in enumerate(names)]

    def _scope_comprehension(self, code: str, start: int, name: str, read: _Read) -> None:
        """Keep what a comprehension's loop takes as its local within the comprehension's brackets, when the loop at
        start is a comprehension's, inside a bracket of the span's own code."""
        opening = self._span.openings.around(start) if code is self._span.code else None
        closing = closing_bracket(code, opening) if opening is not None and code[opening] in "([{" else None
        if closing is not None:
            self._locals.scope(name, read, opening, closing)

    def _element_read(self, read: _Read) -> _Read:
        """Each element a loop over what read is takes, reached as the collection is."""
        return _Read(self._members.element_of(read.value), read.end, read.reach, given_by(read.cause))


class _Heads:
    """What the first name of a chain a span's code writes is, the step its walk goes on from, and how the code reaches
    it: the object itself or the class it extends, a local, a class named outright, a module's object, a class built by
    a call, or what a function answers. The span makes it once and keeps it."""

    def __init__(self, span: "_SpanCalls") -> None:
        self._span = span
        self._file = span.file
        self._owner = span.owner
        self._members = span.members
        self._locals = span.locals

    def typed(self, head: str, steps: list, found: SpanReach | None, position: int = -1) -> "tuple[Typed | None, int, str]":
        """What head is, the step the walk goes on from, and how the code reaches it; a class or a function a module the
        file imports declares, `prompt_log.LoggedFile(path)` or `name_facts.opening_of(text)`, when head is that module."""
        scoped = self._locals.at(head, position)
        if scoped is not None:
            return scoped.value, 0, scoped.reach
        value, at, reach = self._typed(head, steps)
        field = f"{head}{_FIELD_MARK}{steps[0].text}" if value is None and at == 0 and steps and steps[0].kind == "member" else ""
        if field in self._locals:
            # A field the code before assigned on an object of no class the code says, `world.order = Order()`.
            return self._locals.typed(field), 1, self._locals.reach(field)
        if value is None and at == 0 and steps and steps[0].kind == "member" and head not in self._locals and head not in _OWN_OBJECT:
            return self._function_reached(head, steps, found) or self._through_module(head, steps, found)
        return value, at, reach

    def _function_reached(self, head: str, steps: list, found: SpanReach | None) -> "tuple[Typed | None, int, str] | None":
        """A module function the chain opens with and reaches a member of, `foldAt.bind(null, editor)`: the function is
        used, and what its member answers is not read; none when head names no such function."""
        function = self._file.function_named(head) if not self._span.unjoined.names_a_local(head) else None
        if function is None:
            return None
        if found is not None:
            found.members.append(function)
        return None, len(steps), _ITSELF

    def _typed(self, head: str, steps: list) -> "tuple[Typed | None, int, str]":
        called = bool(steps) and steps[0].kind == "call"
        if head in _BASE_OBJECT:
            return self._based(), (1 if called else 0), _ITSELF
        if called:
            return self._called(head, steps[0].text)
        if head in self._locals:
            return self._locals.typed(head), 0, self._locals.reach(head)
        if head in _OWN_OBJECT:
            # The object itself may be of any class that extends its own, whose override a call or a read on it reaches.
            return (Typed(self._owner, family=True) if self._owner is not None else None), 0, _ITSELF
        return self._named(head)

    def _based(self) -> "Typed | None":
        """What `super()` is in a class: the class that follows it in the method resolution order of each class that
        is or extends it, so a mixin's `super()` reaches the class each class mixing it in puts after it."""
        if self._owner is None:
            return None
        orders = self._members.following(self._owner)
        return Typed(orders[0][0], orders=orders) if orders else None

    def _named(self, head: str) -> "tuple[Typed | None, int, str]":
        """What a name that is no local is: a class named outright, else a module's object."""
        named = self._file.class_named(head) if _is_class_name(head) else None
        if named is not None:
            return Typed(named), 0, _THE_CLASS
        return self._file.module_value(head), 0, A_MODULES_OBJECT

    def _called(self, head: str, arguments: str) -> "tuple[Typed | None, int, str]":
        """What a chain that opens with a call is: an object of the class it builds, or what the function answers."""
        if head in self._locals:
            # A local that holds a class builds an object of it when called.
            return self._locals.typed(head), 1, self._locals.reach(head)
        if head == "cls":
            return (Typed(self._owner) if self._owner is not None else None), 1, _ITSELF
        built = self._file.class_named(head) if _is_class_name(head) else None
        if built is not None:
            return Typed(built), 1, self._span.creates
        function = self._file.function_named(head)
        answers = self._span.index.answers
        answer = answers.declared_function(self._file.relative, head) if function is None else answers.answer_of(function)
        return answer, 1, _reach_after(REACHED_THROUGH_ANOTHER_OBJECT, arguments)

    def _through_module(self, head: str, steps: list, found: SpanReach | None) -> "tuple[Typed | None, int, str]":
        """A class the file reaches through a module it imports: built when called, which runs its constructor, else
        the class itself; or a function that module declares, called or read and passed on."""
        named, past = self._class_of_module(head, steps)
        if named is None:
            return self._module_function(head, steps, found)
        if len(steps) > past and steps[past].kind == "call":
            if found is not None:
                found.members.extend(self._span.index.constructors_of(named))
            return Typed(named), past + 1, self._span.creates
        return Typed(named), past, _THE_CLASS

    def _class_of_module(self, head: str, steps: list) -> "tuple[Node | None, int]":
        """The class the chain names through the module it opens with, `job.Job` or `work.job.Job`, and the step after
        it. On a name the file imports no module by, the one class of the file's language called that, since of two the
        code does not say which."""
        holder = head
        for at, step in enumerate(steps):
            if step.kind != "member":
                break
            if _is_class_name(step.text):
                if self._file.names_module(holder):
                    return self._file.class_named(f"{holder}.{step.text}"), at + 1
                alike = [each for each in self._span.index.classes_named(step.text) if _language_of(each.source.file) == _language_of(self._file.relative)]
                return (self._file.class_named(step.text) if len(alike) == 1 else None), at + 1
            holder = f"{holder}.{step.text}"
        return None, 0

    def _module_function(self, head: str, steps: list, found: SpanReach | None) -> "tuple[Typed | None, int, str]":
        """The function the module head names declares, `polish.shine()`: joined whether it is called or read and passed
        on, and what it answers when called."""
        function = self._file.function_of_module(head, steps[0].text)
        if function is None:
            return None, 0, _ITSELF
        if found is not None:
            found.members.append(function)
        if len(steps) > 1 and steps[1].kind == "call":
            return self._span.index.answers.answer_of(function), 2, _reach_after(REACHED_THROUGH_ANOTHER_OBJECT, steps[1].text)
        return None, 1, _ITSELF


class _ChainWalk:
    """One walk along one chain of a span's code: what each part of it is and how the code reaches it, from its first
    name through each member, call, and item, adding to found, when given, each member it calls or reads, each class it
    reaches, and each call it cannot join. The span makes one for each chain it reads."""

    def __init__(self, span: "_SpanCalls", chain: _Chain, found: SpanReach | None) -> None:
        self._span = span
        self._members = span.members
        self._unjoined = span.unjoined
        self._head = chain.head
        self._steps = chain.steps
        self._end = chain.end
        self._found = found
        self._value, self._at, self._reach = span.heads.typed(chain.head, chain.steps, found, chain.start)
        if found is not None:
            # What the chain's first name reaches is named before any member a step reaches.
            found.place_named(chain.start, chain.end)
        called = bool(self._steps) and self._steps[0].kind == "call"
        self._cause = self._unjoined.of_head(chain.head, called) if self._value is None else OTHERWISE
        # The steps the first name's own read took: a function or a class of a module, or a field of an unknown object.
        self._read_on_unknown(self._steps[:self._at], OTHERWISE if self._unjoined.names_a_local(chain.head) else "")

    def run(self) -> _Read:
        """What the chain is, where it ends, how the code reaches it, and, when the read cannot tell its class, why. A
        chain whose first name's class the code does not say reaches nothing, whatever class in reach declares the
        member it names."""
        value = self._value
        if self._found is not None and value is not None and value.of is not None and self._reach in _CREATED:
            self._found.reach_class(value.of, self._reach)
        return self._walk()

    def _walk(self) -> _Read:
        """Take each step left; what the chain is at its end, how the code reaches it, and why its class is unknown."""
        while self._at < len(self._steps):
            at = self._at
            if not self._take(self._steps[at]):
                return _Read(None, self._end, self._reach, self._read_on_unknown(self._steps[at:], self._cause, at == 0 and self._value is None))
        return _Read(self._value, self._end, self._reach, self._cause)

    def _read_on_unknown(self, steps: "list[_Step]", cause: str, is_from_head: bool = False) -> str:
        """Keep that each member steps name is read on an object whose class the code does not say, for cause, unless
        it is kept already; answer why what the last step gives has none. What an outside object gives may be one of the
        code's (``given_by``), but for what a module or a class the chain opens with declares, `os.path.join`, when the
        steps are those from its head."""
        called = [step.kind == "call" for step in steps]
        is_declared = is_from_head and not self._unjoined.names_a_local(self._head) and self._span.file.receiver_causes.is_outside(self._head)
        for at, step in enumerate(steps):
            if step.kind == "member" and self._found is not None:
                self._found.read_on.setdefault(step.at, ReadOn(None, cause))
            if is_declared and at == 0 and called[0]:
                # The cause of a head that is called says what the call answers.
                is_declared = False
            elif is_declared and step.kind == "member":
                if called[at + 1 : at + 2] == [True]:
                    cause = self._span.file.receiver_causes.of_outside_name(step.text, True)
            elif is_declared:
                is_declared = False
                cause = cause if step.kind == "call" else given_by(cause)
            else:
                cause = given_by(cause)
        return cause

    def _take(self, step: _Step) -> bool:
        """Take one step along the chain; whether the walk goes on."""
        value = self._value
        calls = self._at + 1 < len(self._steps) and self._steps[self._at + 1].kind == "call"
        if value is None:
            if self._found is not None and step.kind == "member":
                self._found.looked_up_unread.update(f"{name}.{step.text}" for name in unread_by(self._cause))
            self._count_unjoined(step, calls)
            return False
        if self._took_part(value, step, calls):
            return True
        if step.kind == "call" and value.of is not None and not value.is_many:
            # A call of a value of one class builds it, as calling the class a call answers, `practice_class(name)()`.
            self._value = Typed(value.of)
            self._at += 1
            return True
        if step.kind == "call" or value.of is None:
            self._end_on(value, step, calls)
            return False
        self._member_step(value, step, calls)
        return True

    def _took_from_mapping(self, held: Typed, name: str, calls: bool) -> bool:
        """Go on with what a mapping's member name gives, when it gives its values: its values or items, or one value
        `get` looks up by its key; whether it did."""
        if name in _MAPPING_VIEWS:
            self._take_view(held, name, calls)
            return True
        if name not in _MAPPING_LOOKUPS or not calls:
            return False
        self._reach, self._value = LOOKED_UP_BY_NAME, held
        self._at += 2
        return True

    def _take_view(self, held: Typed, view: str, calls: bool) -> None:
        """Go on with a mapping's values, or its items, each a key and a value: what a loop over it takes."""
        value = _one_of_many(held)
        self._value = Typed(each=Typed(items=(None, value)) if view == "items" else value)
        self._at += 2 if calls else 1

    def _count_unjoined(self, step: _Step, calls: bool) -> None:
        """Count a call on a receiver the read could not type as one it cannot join."""
        if self._found is not None and step.kind == "member" and calls:
            self._unjoined.count(self._found.unjoined_calls, step.text, self._cause)

    def _took_part(self, value: Typed, step: _Step, calls: bool) -> bool:
        """Go on with a part of value, when step takes one: an item value takes, a mapping's looked up by its key, a
        field of a script's object, or a mapping's values or items; whether it did."""
        if step.kind == "member" and value.by_key is not None and self._took_from_mapping(value.by_key, step.text, calls):
            self._read_on_unknown([step], "")
            return True
        if step.kind == "item":
            self._reach = LOOKED_UP_BY_NAME if value.by_key is not None else self._reach
            self._value = self._members.item_of(value, step.text)
        elif step.kind == "member" and value.fields:
            self._read_on_unknown([step], "")
            self._value = dict(value.fields).get(step.text)
        else:
            return False
        self._at += 1
        return True

    def _end_on(self, value: Typed, step: _Step, calls: bool) -> None:
        """End the walk on a value of no class: a collection, a call of a call's answer, or an item of a list of classes
        that share no base, whose member each of those classes declares is still reached."""
        if self._found is not None and step.kind == "member" and value.kinds:
            self._span.reach_member(self._found, value, step, None, self._reach, calls)
        self._cause = ON_OUTSIDE_OBJECTS if value.is_many else OTHERWISE

    def _member_step(self, value: Typed, step: _Step, calls: bool) -> None:
        """Reach the member step names on value's class, where the code names it, and go on with what it answers."""
        name = step.text
        member = self._members.member_of(value.of, name)
        if self._found is not None:
            self._span.reach_member(self._found, value, step, member, self._reach, calls)
        answer = self._members.answer_of(value, name, member, calls)
        if answer is None and value.family and member is None and not calls:
            answer = self._members.held_by_extending(value.of, name)
        if answer is None:
            self._cause = self._unjoined.of_member([value.of, *self._members.bases_of(value.of)], name, member, calls)
        self._value = self._members.as_receiver(answer, value.of, member)
        self._reach = _reach_after(self._reach, self._steps[self._at + 1].text if calls else None)
        self._at += 2 if calls else 1


class _SpanCalls:
    """One span of a file's code read for what it calls and reads: it knows the class it is written in, holds what each
    local it names is (*_Locals*), how its expressions read (*_Expressions*), what the first name of each chain is
    (*_Heads*), and what the classes it reaches declare (*_ClassMembers*), and walks each chain of its code
    (*_ChainWalk*) to the members it reaches."""

    def __init__(self, file: CodeFile, index: "CodeIndex", span: CodeSpan) -> None:
        self.file = file
        self.index = index
        self.code = span.text
        self.owner = span.owner
        # How the span reaches an object it builds: while its object is built, or on each call.
        self.creates = span.creates
        # The calls the span makes that the read cannot join, with why each name it writes has no class.
        self.unjoined = UnjoinedCalls(file, index)
        self.members = _ClassMembers(file, index)
        self.locals = _Locals(self.unjoined)
        self.expressions = _Expressions(self, self.members, self.locals)
        self.heads = _Heads(self)
        for name, hint in span.typed.items():
            self.locals.keep(name, _Read(file.hints.typed(hint, self.owner), 0, HANDED_IN_AS_A_PARAMETER, file.receiver_causes.of_hint(hint)))
        for code in (span.before, self.code):
            self.expressions.name_locals_in(code)

    @cached_property
    def openings(self) -> "_Openings":
        """Where the bracket open around each place of the span's code opens."""
        return _Openings(self.code)

    def reach(self) -> SpanReach:
        """The members its code calls and the properties it reads, in the order the code names them, each placed where
        the code names it, the classes it reaches and how, and the calls it could not join."""
        found = SpanReach(self.code)
        self._reach_through_receivers(found)
        self._reach_called_by_name(found)
        found.looked_up = self.members.looked_up
        return found

    def walk(self, chain: _Chain, found: SpanReach | None) -> _Read:
        """What chain is, where it ends, how the code reaches it, and, when the read cannot tell its class, why; adding
        to found, when given, what it reaches on the way."""
        return _ChainWalk(self, chain, found).run()

    def reach_member(self, found: SpanReach, value: Typed, step: _Step, member: "Node | None", reach: str, called: bool) -> None:
        """Keep the member step names, where the code names it, that it reaches on value's class, the operation each class
        an item of a collection may be overrides, and value's class when the code reaches another object."""
        others = self.members.overrides(value, step.text)
        found.read_on[step.at] = ReadOn(value.of, member=member, others=tuple(others))
        found.members.extend(each for each in [*([member] if member is not None else []), *others] if self._is_reached(each, called))
        found.place_at(step.at)
        if reach != _ITSELF and value.of is not None:
            found.reach_class(value.of, reach)

    def _is_reached(self, member: "Node", called: bool) -> bool:
        """Whether a step reaches member: a call reaches an operation, and a read a property or the getter that reads it."""
        return called or member.type == "Property" or self.file.getter_of(member) is member

    def _reach_through_receivers(self, found: SpanReach) -> None:
        """Each member a chain reaches: every member it names after its first name is a member of what the part before
        it is, and a call's answer or an item it takes is what the next member is found on. A member with a call after
        it may be an operation; any other is a property read. A name of no known class followed by one member reaches
        the member the file's reach declares once. A class the code names alone, as a value, is reached that way."""
        bare = _BareNames(self.code)
        for head in _HEAD.finditer(self.code):
            chain = _chain_at(self.code, head.start())
            if chain is not None and chain.steps:
                self.walk(chain, found)
            elif chain is not None and bare.is_code_at(head.start()):
                self._name_value(found, chain.head, bare, head.start())
            found.place_named(head.start(), chain.end if chain is not None else head.end())

    def _name_value(self, found: SpanReach, head: str, bare: "_BareNames", start: int) -> None:
        """Keep the class or the module function a bare name names, when it names it as a value and not as a type: a
        class an isinstance check or a list names, a function handed to a call, `ThrottledReporter(_report_line)`."""
        if head in self.locals or bare.names_a_type(start):
            return
        named = self.file.class_named(head) if _is_class_name(head) else None
        if named is not None and named is not self.owner:
            found.reach_class(named, NAMED_AS_A_VALUE)
        function = self.file.function_named(head) if named is None else None
        if function is not None:
            found.members.append(function)

    def _reach_called_by_name(self, found: SpanReach) -> None:
        """Keep each module function its code calls by name alone, the constructor of each class it builds by its name,
        and the constructor of the class it extends for a brace language's `super(...)`, each where the code calls it. A
        script's element names a component it renders, `<Boundary>`: a function component is called, and a class
        component is built on each render and its `render` called."""
        if self.file.is_script:
            for element in _ELEMENT.finditer(self.code):
                found.members.extend(self._rendered(found, element.group(1)))
                found.place_named(element.start(1), element.end(1))
        for call in _BARE_CALL.finditer(self.code):
            found.members.extend(self._called_by(call.group(1)))
            found.place_named(call.start(1), call.end(1))

    def _called_by(self, name: str) -> "list[Node]":
        """What a call by name alone reaches: the constructor of the class it extends for `super`, the module function of
        that name, else the constructor of the class of that name."""
        if name == "super":
            base = self.members.base_of(self.owner)
            constructor = self.members.member_of(base, "constructor") if base is not None else None
            return [constructor] if constructor is not None else []
        function = self.file.function_named(name)
        if function is not None:
            return [function]
        return list(self.file.constructors_of(name)) if _is_class_name(name) else []

    def _rendered(self, found: SpanReach, name: str) -> "list[Node]":
        """What the element called name renders: a function component, or a class component's `render`, the class built
        on each render."""
        component = self.file.class_named(name)
        if component is not None:
            found.reach_class(component, self.creates)
        rendered = self.members.member_of(component, "render") if component is not None else self.file.function_named(name)
        return [rendered] if rendered is not None else []


def _chain_at(code: str, start: int) -> "_Chain | None":
    """The chain that starts with the name at start: each member, call, and item written straight after it."""
    head = _IDENTIFIER.match(code, start)
    if head is None:
        return None
    steps: list = []
    position = head.end()
    while position < len(code):
        character = code[position]
        if character == "." or (character in "?!" and code[position + 1:position + 2] == "."):
            dot = position + (1 if character == "." else 2)
            member = _IDENTIFIER.match(code, dot)
            if member is None:
                break
            steps.append(_Step("member", member.group(0), member.start()))
            position = member.end()
        elif character == "!" and code[position + 1:position + 2] in ("[", "("):
            position += 1
        elif character in "([":
            closing = closing_bracket(code, position)
            if closing is None:
                break
            steps.append(_Step("call" if character == "(" else "item", code[position + 1:closing]))
            position = closing + 1
        else:
            break
    return _Chain(head.group(0), steps, position, start)


def _top_level_parts(written: str, separators: str = ",") -> list[str]:
    """written split at each separator no bracket encloses."""
    parts, depth, current = [], 0, ""
    for character in written:
        if character in "[<({":
            depth += 1
        elif character in "]>)}":
            depth -= 1
        if character in separators and depth == 0:
            parts.append(current.strip())
            current = ""
        else:
            current += character
    if current.strip():
        parts.append(current.strip())
    return parts


def _named(name: str) -> re.Pattern:
    """Where code writes name whole, no other name running on from it."""
    return re.compile(rf"(?<![\w$]){re.escape(name)}(?![\w$])")


def _lines_fact(code: str, positions: "Iterable[int]", first_line: int) -> EdgeFacts:
    """The fact of the lines of code the positions sit on, numbered from first_line, the line code starts on; none when
    no position is given."""
    lines = sorted({first_line + code.count("\n", 0, at) for at in positions})
    return {NAMED_ON_FACT: [str(line) for line in lines]} if lines else {}


def _code_kept(found: re.Match) -> str:
    """What of a string or a comment is code: a string on one line, kept whole; each expression a triple-quoted
    f-string interpolates (`self.title` in a page's template); nothing of a doc string or a comment. Each line break
    what is dropped held stays, so every line of the code stays the line of the text it was. The expressions are kept
    apart from the `f` before the string, so its `{self.title}` reads `self.title`, not a name `fself`."""
    if found.group(1):
        return found.group(1)
    text = found.group(0)
    breaks = "\n" * text.count("\n")
    if text[:3] in ('"' * 3, "'" * 3) and found.string[found.start() - 1:found.start()].lower() == "f":
        return " " + " ".join(_INTERPOLATED.findall(text)) + breaks
    return breaks


def _blanked(written: re.Match) -> str:
    """A string the code writes, blanked so no name in it is read as code, but for each `${...}` a script's template
    string holds, which is code."""
    text = written.group(0)
    if not text.startswith("`"):
        return " " * len(text)
    kept, depth = [], 0
    for position, character in enumerate(text):
        opens = character == "{" and text[position - 1:position] == "$"
        depth += 1 if opens or (character == "{" and depth) else 0
        depth -= 1 if character == "}" and depth else 0
        kept.append(character if depth and not opens else " ")
    return "".join(kept)


def _first_by_name(found: "Iterable[re.Match]") -> "dict[str, re.Match]":
    """The first of found for each name its ``name`` group holds."""
    first: dict[str, re.Match] = {}
    for match in found:
        first.setdefault(match.group("name"), match)
    return first


def _merged(orders: "list[list[Node]]") -> "list[Node]":
    """C3's merge: take, again and again, the first head of an order that is in no other order's tail; when none is,
    as for bases the code orders inconsistently, take the first head left."""
    orders = [list(order) for order in orders if order]
    merged: list[Node] = []
    while orders:
        head = next((order[0] for order in orders if not any(order[0] in other[1:] for other in orders)), orders[0][0])
        merged.append(head)
        orders = [[node for node in order if node is not head] for order in orders]
        orders = [order for order in orders if order]
    return merged


def _specialised_bases(declared: "Node") -> "list[tuple[str, list[str]]]":
    """Each base declared names with type arguments, `Shelving["Spanner"]`, as the base's name and each argument."""
    found = []
    for base in declared.get_fact("bases") or []:
        written = _SPECIALISED.match(str(base))
        if written is not None:
            arguments = [part.strip().strip("\"'").strip() for part in _top_level_parts(written.group(2))]
            found.append((written.group(1).rsplit(".", 1)[-1], arguments))
    return found


def _names_word(written: str, name: str) -> bool:
    """Whether a hint names name as a whole word."""
    return re.search(_WORD_OF.format(name=re.escape(name)), written) is not None


def _one_of_many(held: Typed) -> Typed:
    """An item a collection holds: one of the classes the code wrote its items as, else any class extending the class
    its type names."""
    return held if held.kinds or held.of is None else held._replace(family=True)


class _Openings:
    """Where the bracket open around each place of one code opens: the nearest one before it that no bracket between
    them closes. An angle bracket opens a generic's arguments, and only a bracket that closes a group around it closes
    it. The code is read once, in order, keeping which bracket is open after each bracket, so each place is answered
    without reading back over the code before it."""

    def __init__(self, code: str) -> None:
        self._places: list[int] = []
        self._open_after: list["int | None"] = []
        open_now: list[int] = []
        for bracket in _BRACKET.finditer(code):
            if bracket.group() in ")]}":
                while open_now and code[open_now[-1]] == "<":
                    open_now.pop()
                if open_now:
                    open_now.pop()
            else:
                open_now.append(bracket.start())
            self._places.append(bracket.start())
            self._open_after.append(open_now[-1] if open_now else None)

    def around(self, start: int) -> "int | None":
        """Where the bracket open around start opens; none outside every bracket."""
        before = bisect_right(self._places, start - 1) - 1
        return self._open_after[before] if before >= 0 else None


class _BareNames:
    """A span's code with each string blanked, read for whether a bare name it writes names a type or a value. Each name
    is read from the few characters before it and the bracket open around it, never from all the code before it, so a
    big file's names are read in time that grows with its size."""

    def __init__(self, code: str) -> None:
        self._code = _STRING.sub(_blanked, code)
        self._openings = _Openings(self._code)

    def is_code_at(self, start: int) -> bool:
        """Whether start is outside every string."""
        return self._code[start] != " "

    def names_a_type(self, start: int) -> bool:
        """Whether the bare name at start names a type rather than a value: a hint after a colon outside a mapping's
        braces, a return type, a part of a union, a generic's argument, the subject of a subscript (`list[Line]`), a
        cast, or a decorator."""
        code, end = self._code, self._written_before(start)
        if code.endswith(_TYPE_MARKS, 0, end) or _AS_CAST.search(code, max(end - 2, 0), end):
            return True
        opening = self._openings.around(start)
        opener = code[opening] if opening is not None else None
        if code.endswith(":", 0, end):
            return opener != "{"
        if code.endswith(("[", ","), 0, end) and opening is not None:
            subject = self._name_before(opening)
            return opener == "<" or (opener == "[" and subject is not None and subject not in _VALUE_WORDS)
        return False

    def _written_before(self, start: int) -> int:
        """Where the code written before start ends, the spaces just before start left out."""
        end = start
        while end > 0 and self._code[end - 1].isspace():
            end -= 1
        return end

    def _name_before(self, opening: int) -> "str | None":
        """The name written just before the bracket at opening, `list` in `list[Line]`, dots and all; none when none is."""
        end = self._written_before(opening)
        begin = end
        while begin > 0 and _NAME_CHARACTERS.match(self._code, begin - 1):
            begin -= 1
        subject = _SUBSCRIPTED.search(self._code, begin, end)
        return subject.group(0) if subject is not None else None


def _reach_after(reach: str, arguments: str | None) -> str:
    """How the code reaches what one step of a chain answers, from how it reached the object the step is taken on and
    the arguments of the step's call (none for a member read): an object a call with a string, name, path, or key
    answers, or one a class named outright answers, is looked up by name; a field of the object itself is held; any
    other is reached through another object."""
    if (arguments is not None and _LOOKUP_ARGUMENTS.search(arguments)) or reach == _THE_CLASS:
        return LOOKED_UP_BY_NAME
    if reach == _ITSELF and arguments is None:
        return HELD_AS_A_FIELD
    return REACHED_THROUGH_ANOTHER_OBJECT


def _language_of(file: str) -> str:
    """The language family a file is written in, by its extension: every script extension is one family."""
    suffix = "." + file.rsplit(".", 1)[-1].lower()
    return "script" if suffix in _SCRIPT_SUFFIXES else suffix


def _is_class_name(name: str) -> bool:
    """Whether a name is written as a class's is: capitalised, after any underscores that mark it private
    (`Order`, `_StoryMapFolder`)."""
    return name.lstrip("_")[:1].isupper()
