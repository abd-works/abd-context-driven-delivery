"""MemberOverrides. The operation or property of one name that a class shares with the classes it extends and those that
extend it, which a rename renames together: an override left with the old name overrides nothing, so the program calls
the base's operation in its place and no error says so (card e8ba6f4fecb3)."""

from __future__ import annotations

import builtins
import functools
import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from cdd_guidance.practices.clean_engineering.model.kept_of_text import KeptOfText
from cdd_guidance.practices.clean_engineering.model.source_facts import CONSTRUCTOR_NAMES
from cdd_guidance.practices.source_code import files_importing
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED
from harness.graph.file_texts import FileChangedOutside
from harness.graph.files_of_edit import FilesOfEdit

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex
    from harness.graph.graph import Node

_MEMBERS = ("Operation", "Property")
# A class's heading in code: its name, and what it extends, `(Base, Other[T])` or `extends Base implements Other`.
# A class's heading starts its line in Python, and in another language stands on no line a comment starts, so a sentence
# such as "the class that extends it" is taken for none, nor for one that runs on over the heading below it.
_PYTHON_HEADING = re.compile(r"^[ \t]*(?P<kind>class)\s+(?P<name>\w+)\s*(?:\[[^\]]*\])?\s*(?:\((?P<bases>(?:[^()]|\([^()]*\))*)\))?(?P<extends>(?!))?", re.MULTILINE)
_HEADING = re.compile(
    r"^(?![ \t]*(?:\*|/\*|//))(?:(?!//)[^\n])*?\b(?P<kind>class|interface)\s+(?P<name>[\w$]+)(?:\s*<[^{(]*?>)?\s*"
    r"(?:\((?P<bases>(?:[^()]|\([^()]*\))*)\)|(?P<extends>(?:extends|implements)\b(?:(?!\*/)[^{;])*))?",
    re.MULTILINE,
)
_ALIAS = re.compile(r"\b(?P<name>[\w$]+)\s+as\s+(?P<alias>[\w$]+)")
_WORD = re.compile(r"[A-Za-z_$][\w$]*")
# An argument by name, `metaclass=Synced`, which is no base: its members are not on the class's objects.
_METACLASS = re.compile(r",?\s*\b\w+\s*=\s*[\w.]+")
# What a heading writes beside its bases: the types a generic is of, and the words of a script's heading.
_BESIDE_BASES = re.compile(r"\[(?:[^\[\]]|\[[^\[\]]*\])*\]|<(?:[^<>]|<[^<>]*>)*>|\b(?:extends|implements)\b")
# The bases from outside the code that declare no member a class may override.
_PROTOCOL = "Protocol"
_DECLARE_NOTHING = frozenset({"object", "ABC", _PROTOCOL, "Generic", "Enum", "NamedTuple", "TypedDict"})


def with_overrides(renamed: "Callable[..., OoadClass]") -> "Callable[..., OoadClass]":
    """renamed, a class's edit that gives one of its members another name and is kept in the change log, followed by the
    same edit of each member that overrides it or that it overrides, on its own class and kept as a change of its own
    (``OoadClass.overrides_renamed``), while no other edit of the graph is made; when one of them fails, all are put back
    (*FilesOfEdit*). The call is answered by the class it named."""

    @functools.wraps(renamed)
    def together(oclass: "OoadClass", member: str, name: str) -> "OoadClass":
        graph = oclass.persisted_on
        with graph.reads.unchanging([oclass.practice_key]), FilesOfEdit(graph).or_taken_back(but_for=(FileChangedOutside,)):
            answer = renamed(oclass, member, name)
            call = CALLS_BEING_ANSWERED.current
            edited = call.edited if call is not None else None
            answer.overrides_renamed(name)
            answer.names_left_found()
            if call is not None:
                call.edited = edited
            return answer

    return together


class MemberOverrides:
    """The members of member's name that override one another with it: ``members``, member first, then that of each class
    it overrides or is overridden in, at any depth, and their other overrides. ``lines_not_told`` are those the code
    does not say it of, by file: a member of that name in a class whose base the code does not tell, one of a class that
    satisfies a protocol without extending it, and a class of ``members`` that extends one from outside the code, which
    may declare the member."""

    def __init__(self, references: "ClassReferences", member: "Node", name: str = "") -> None:
        self._references = references
        self._member = member
        # The name the rename gives the members, which no class they are extended by or extend may declare already.
        self._name = name
        self.members: list["Node"] = [member]
        self.lines_not_told: dict[Path, set[int]] = {}
        # The members on those lines.
        self.not_told: list["Node"] = []
        # The files of the classes that extend the member's and write its name, read to tell what each declares.
        self.files_extending: list[Path] = []
        self._classes: list["Node"] = []
        # The classes the member's extends whose files declare neither name, left unread.
        self._declaring_neither: set[str] = set()
        # An edit of a class before this one changed the classes the index holds, with no read to renew it.
        self._index.forget()
        declaring = self._index.class_declaring(member)
        if declaring is None or not self._is_overridable:
            return
        self._extending_read(declaring.name)
        self._index.forget()
        declaring = self._index.class_declaring(member) or declaring
        self._find_from(declaring)
        self._find_not_told()

    @property
    def _index(self) -> "CodeIndex":
        return self._references.code_index

    @property
    def _is_overridable(self) -> bool:
        """Whether a class that extends the member's may override it: a constructor and a name the language keeps to one
        class, `__total`, are each class's own."""
        name = self._member.name
        own = name in CONSTRUCTOR_NAMES or name.startswith("__") and not name.endswith("__")
        return not own and name != self._member.get_fact("owner")

    @property
    def classes(self) -> set[str]:
        """The names of the classes the members may be reached on: each that declares one and each whose heading extends
        one of these, at any depth."""
        found = {declaring.name for declaring in map(self._index.class_declaring, self.members) if declaring is not None}
        extending: dict[str, set[str]] = {}
        for each in self._headings:
            for base in each.bases:
                extending.setdefault(base, set()).add(each.name)
        waiting = list(found)
        while waiting:
            added = extending.get(waiting.pop(), set()) - found
            found |= added
            waiting += added
        return found

    def declaring(self, member: "Node") -> "Node":
        """The class that declares member, one of ``members``."""
        return self._index.class_declaring(member)

    def taken(self) -> "tuple[Node, Node, Node] | None":
        """The first of ``members`` whose class extends, or is extended by, one that declares a member of the name they
        are renamed to, which would then override or be overridden by it: the member, that class and its member; none
        when none does."""
        for member, declaring in zip(self.members, self._classes):
            for related in (*self._extended_by(declaring), *self._extending(declaring)):
                if (held := self._declared_on(related, self._name)) is not None:
                    return member, related, held
        return None

    ## the files read

    def _extending_read(self, name: str) -> None:
        """Have a graph opened by names read the files that may declare an override: those of the classes the class called
        name extends, at any depth, and of each class that extends one of these and declares a member of either name, with
        the classes between them, unless none above declares either; and of each protocol it may satisfy, or class that may satisfy it. The files are found
        by their text; the graph's links then say which classes they are."""
        if not self._references.is_opened_by_names:
            return
        headings = self._headings
        bases: dict[str, list[str]] = {}
        for each in headings:
            bases.setdefault(each.name, []).extend(each.bases)
        above, waiting = {name}, [name]
        while waiting:
            for base in bases.get(waiting.pop(), ()):
                if base in bases and base not in above:
                    above.add(base)
                    waiting.append(base)
        # A class above that declares neither name has no override of its own, so what else extends it is not asked.
        declared = re.compile(rf"(?:(?<![\w$.])|\b(?:self|this)\.)(?:{'|'.join(map(re.escape, filter(None, (self._member.name, self._name))))})\s*[(:=?!]")

        def declares(each: ClassHeading) -> bool:
            return declared.search(self._references.text_of(each.file), *each.lines) is not None

        from_class = {name, *(each.name for each in headings if each.name in above and declares(each))}
        # The files from the member's class to each class that extends it, by the class: two files may each declare one of
        # the same name.
        path_to: dict[str, dict[Path | None, set[Path]]] = {each: {None: set()} for each in from_class}
        # Where none above declares either name, nor extends one outside the code that may, no class above is renamed,
        # refuses the rename or is named, so none is read: linking again every file that reaches them took a third of a
        # rename.
        extending = [each for each in headings if each.name in above]
        if from_class == {name} and not any(each.name != name and each.extends_outside(bases, self._may_declare) for each in extending):
            self._declaring_neither = {written for each in extending for written, base in each.written.items() if base in above and base != name}
        files = {each.file for each in headings if each.name in above and not self._declaring_neither or each.is_base_not_told(bases) and declares(each)}
        found = True
        while found:
            found = False
            for each in headings:
                reached = [path for base in each.bases for path in path_to.get(base, {}).values()]
                if reached and each.name not in from_class and each.file not in path_to.get(each.name, {}):
                    path_to.setdefault(each.name, {})[each.file] = path = set().union({each.file}, *reached)
                    found = True
                    if declares(each):
                        files |= path
        files |= {each.file for each in headings if _PROTOCOL in each.bases and declares(each)}
        if _PROTOCOL in bases.get(name, ()):
            files |= self._files_satisfying(name)
        self.files_extending = sorted(files | self._passing_on(files))
        self._references.read(self.files_extending)

    def _passing_on(self, files: set[Path]) -> set[Path]:
        """Each file not read yet that one of files imports a class its headings extend through, such as a package's
        `__init__.py`, up to the one that declares it, which is not itself among them: what that one imports, and what it
        extends in turn, is read only where it may declare an override."""
        declared: dict[Path, set[str]] = {}
        for each in self._headings:
            declared.setdefault(each.file, set()).add(each.name)
        asked = [(each.file, set(each.bases)) for each in self._headings if each.file in files and each.bases]
        found: set[Path] = set()
        for file, names in asked:
            passing = [path for path in self._references.files_followed(file, names) if path not in found and not names <= declared.get(path, set())]
            passing = [path for path in passing if any(re.search(rf"(?<![\w$]){re.escape(each)}(?![\w$])|(?:im|ex)port\s+\*", self._references.text_of(path)) for each in names)]
            found.update(passing)
            asked += [(path, names - declared.get(path, set())) for path in passing]
        return found

    def _files_satisfying(self, protocol: str) -> set[Path]:
        """Each file whose text declares every member of the protocol called protocol, which declares the member."""
        asked = [node.name for node in self._index.members_named(self._member.name) if node is self._member]
        asked += [node.name for node in self._references.nodes_of(self._member.source.file) if node.type in _MEMBERS and node.get_fact("owner") == protocol]
        declaring = [re.compile(rf"(?<![\w$.]){re.escape(each)}\s*[(:=?!]") for each in dict.fromkeys(asked) if not each.startswith("__")]
        return {file for file, text in self._references.code_texts() if "class " in text and all(each.search(text) for each in declaring)}

    @cached_property
    def _headings(self) -> "list[ClassHeading]":
        """Each class heading the code of the class's languages writes."""
        root = self._references.root
        return [heading for file, text in self._references.code_texts() for heading in _HEADINGS.of(file, root, text, lambda file=file, text=text: _headings_in(file, text))]

    @cached_property
    def _interfaces(self) -> set[str]:
        """Each interface a script declares, which the graph holds no class for and which extends no class of it."""
        return {each.name for each in self._headings if each.is_interface}

    ## the classes

    def _find_from(self, declaring: "Node") -> None:
        """Keep the member each class declares that overrides, or is overridden by, one found before it."""
        self._classes = [declaring]
        for each in self._classes:
            for related in (*self._extended_by(each), *self._extending(each)):
                held = self._declared_on(related, self._member.name)
                if held is not None and related not in self._classes:
                    self._classes.append(related)
                    self.members.append(held)

    def _extended_by(self, declaring: "Node") -> "list[Node]":
        """Each class declaring extends, at any depth."""
        found = [declaring]
        for each in found:
            found += [base for base in self._references.extended_by(each) if base not in found]
        return found[1:]

    def _extending(self, declaring: "Node") -> "list[Node]":
        """Each class that extends declaring, at any depth, by its name in code."""
        found = [declaring]
        for each in found:
            found += [edge.parent for edge in self._references.edges_to(each) if edge.kind == "baseClass" and edge.parent not in found]
        return found[1:]

    def _declared_on(self, declaring: "Node", name: str) -> "Node | None":
        """The member called name declaring's own code declares: its property before the operation that reads it."""
        held = [node for node in self._index.members_named(name) if node.type in _MEMBERS and node.source.file == declaring.source.file and self._index.class_declaring(node) is declaring] if name else []
        return next(iter(held), None)

    ## what the code does not tell

    def _find_not_told(self) -> None:
        for declaring in dict.fromkeys(each for held in self._classes for each in (held, *self._extended_by(held))):
            if any(self._may_declare(base) for base in self._bases_not_held(declaring)):
                self._keep(declaring)
        for declaring in self._classes:
            for protocol in (edge.child for edge in self._references.edges_from(declaring) if edge.kind == "realizes"):
                self._keep_member(protocol)
            for satisfying in (edge.parent for edge in self._references.edges_to(declaring) if edge.kind == "realizes"):
                self._keep_member(satisfying)
        for member in self._index.members_named(self._member.name):
            declaring = self._index.class_declaring(member) if member.type in _MEMBERS else None
            # A class of another language extends none of these.
            if declaring is None or declaring in self._classes or Path(declaring.source.file).suffix not in files_importing(Path(self._member.source.file).suffix):
                continue
            if self._index.is_protocol(declaring) and any(self._satisfies(each, declaring) for each in self._classes):
                self._keep_member(declaring)
                continue
            causes = self._index.file(declaring.source.file).receiver_causes
            if any(not causes.is_outside(base) and base not in self._interfaces for base in self._bases_not_held(declaring)):
                self._keep(member)

    def _bases_not_held(self, declaring: "Node") -> list[str]:
        """Each base declaring's heading writes that the graph holds no class for, as it writes it."""
        file = self._index.file(declaring.source.file)
        written = (str(base).split("[")[0].split("<")[0].strip() for base in declaring.get_fact("bases") or [])
        return [base for base in written if base and "=" not in base and base.rsplit(".", 1)[-1] not in self._declaring_neither and file.class_named(base) is None]

    def _may_declare(self, base: str) -> bool:
        """Whether base, a class the graph does not hold, may declare the member: a built-in one is asked."""
        called = base.rsplit(".", 1)[-1]
        built_in = getattr(builtins, called, None)
        return called not in _DECLARE_NOTHING and (not isinstance(built_in, type) or hasattr(built_in, self._member.name))

    def _keep_member(self, declaring: "Node") -> None:
        held = self._declared_on(declaring, self._member.name)
        if held is not None and held not in self.members:
            self.not_told.append(held)
            self._keep(held)

    def _satisfies(self, declaring: "Node", protocol: "Node") -> bool:
        """Whether declaring declares, or inherits, every member protocol does, so an object of it may be handed where
        the protocol is asked for; the graph links no class to a protocol of one member."""
        asked = {node.name for node in self._references.nodes_of(protocol.source.file) if node.type in _MEMBERS and self._index.class_declaring(node) is protocol and not node.name.startswith("__")}
        return all(any(self._declared_on(each, name) is not None for each in (declaring, *self._extended_by(declaring))) for name in asked)

    def _keep(self, node: "Node") -> None:
        self.lines_not_told.setdefault(self._references.file_at(node.source.file), set()).add(node.source.start_line)


class ClassHeading:
    """A class's heading in the text of file: its name, and each word of what it extends, written, a class imported
    under another name by the name its own file gives it."""

    def __init__(self, file: Path, text: str, found: re.Match[str], named: dict[str, str], end: int) -> None:
        self.file = file
        # Where the text of the class starts and ends in its file's.
        self.lines = (found.end(), end)
        self.name = found["name"]
        self.is_interface = found["kind"] == "interface"
        self._written = _METACLASS.sub("", found["bases"] or found["extends"] or "")
        # Each word of what it extends as the heading writes it, with the class's own name.
        self.written = {word: named.get(word, word) for word in _WORD.findall(self._written)}
        self.bases = list(self.written.values())
        # The text is not kept, since the headings of every file are from one edit to the next.
        self._imported = {base for base in self.bases if re.search(rf"\bimport\b[^\n]*\b{re.escape(base)}\b", text)}

    def extends_outside(self, declared: dict[str, list[str]], may_declare: Callable[[str], bool]) -> bool:
        """Whether it extends what a call answers, or a class that none of declared is and may_declare says yes to. What
        stands in a generic's brackets is no base."""
        outside = (each for each in _WORD.findall(_BESIDE_BASES.sub("", self._written)) if self.written.get(each, each) not in declared)
        return "(" in self._written or any(may_declare(each) for each in outside)

    def is_base_not_told(self, declared: dict[str, list[str]]) -> bool:
        """Whether what it extends is worked out as the code runs, `class Odd(made()):`, or a name that no class of
        declared has and its file does not import."""
        if not self.bases:
            return False
        return "(" in self._written or any(base not in declared and base not in self._imported and not hasattr(builtins, base) for base in self.bases)


def _headings_in(file: Path, text: str) -> list[ClassHeading]:
    """Each class heading text writes; none a sentence of a comment reads like, such as "a class that extends it"."""
    if "class " not in text and "interface " not in text:
        return []
    named = {found["alias"]: found["name"] for found in _ALIAS.finditer(text)}
    heading = _PYTHON_HEADING if file.suffix == ".py" else _HEADING
    headings = list(heading.finditer(text))
    return [ClassHeading(file, text, found, named, _end_of(text, found, headings[at:]) if file.suffix == ".py" else len(text)) for at, found in enumerate(headings, 1)]


def _end_of(text: str, heading: re.Match[str], below: list[re.Match[str]]) -> int:
    """Where the Python class of heading ends at the latest: where the next of below that is not inside it begins."""

    def column(found: re.Match[str]) -> int:
        return found.start("kind") - found.start()

    return next((found.start() for found in below if column(found) <= column(heading)), len(text))


# The headings of each file's text, from one edit to the next.
_HEADINGS: KeptOfText[list[ClassHeading]] = KeptOfText()
