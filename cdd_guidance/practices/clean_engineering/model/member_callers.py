"""MemberCallers. Where code calls or reads one member of a class, which a rename of the member writes the new name on,
and where it may, which the rename leaves alone and names, file and line, since writing the new name on another class's
member breaks that call and refusing the rename for it would leave a common name, such as `run`, never renamed (cards
971e99fb3a85 and e8ba6f4fecb3)."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import MODULE_FUNCTION_HOLDER, UnreadableSource
from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames, CodePlace
from cdd_guidance.practices.clean_engineering.model.member_overrides import MemberOverrides
from cdd_guidance.practices.clean_engineering.model.member_reach import MemberReach
from cdd_guidance.practices.clean_engineering.model.member_reads import MemberReads, Whose

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex
    from harness.graph.graph import Node

# The most places left alone a rename names one by one, so the answer of a common name's rename stays short to read.
_MOST_NAMED = 100
# A test or a spec, whose steps Stories and whose blocks BDD reads.
_TEST = re.compile(r"[._](?:test|spec|story|scenario)\b")
# The most files read, whatever they name the member on, to tell whose it is.
_MOST_READ = 60
# How many files deep a type is followed: an object's class, the class of what it holds, and so on.
_MOST_DEEP = 4
# What a class calls the operations the code has an object give another by without naming them: entered, called, walked,
# and asked for an item.
_GIVING_UNNAMED = frozenset({"__enter__", "__aenter__", "__call__", "__iter__", "__getitem__"})


class MemberCallers:
    """The places in code that name member, one of the members of the class references finds the code of: ``places``, by
    file, name it, or an override renamed with it (``overrides``), on an object of the class or give it its value, and
    ``left_alone`` may, but the code does not say. The rename calls it name."""

    def __init__(self, references: "ClassReferences", member: "Node", name: str = "") -> None:
        self._references = references
        self._member = member
        self.overrides = MemberOverrides(references, member, name)
        self.places: dict[Path, set[CodePlace]] = {}
        self._left: dict[Path, set[CodePlace]] = {}
        self._others: dict[Path, set[CodePlace]] = {}
        # The lines that declare a member no rename of this one can be told to reach, by file.
        self._left_lines: dict[Path, set[int]] = {}
        # Why a file that may name the member could not be read, by file.
        self._unread: dict[Path, str] = {}
        # The files that write none of those.
        self._passed: set[Path] = set()
        self._names: dict[Path, CodeNames] = {}
        self._reads: dict[Path, MemberReads] = {}
        files = references.files_naming_member(member.name, self.overrides.members)
        self._code = references.code
        self._code.read([*self._worth_reading(files), *self.overrides.files_extending, *(references.files_giving_argument(member.name, self.overrides.classes) if self._is_field else ())])
        # An edit of a member before this one changed the members the index holds, with no read to renew it.
        references.code_index.forget()
        self._linked = self._linked_lines()
        for file in files:
            self._find_named(file)
        self._follow_types()
        self._follow_steps()
        self._find_given_again()
        self._find_arguments()
        self._find_texts()
        for file, lines in self.overrides.lines_not_told.items():
            self._left_lines.setdefault(file, set()).update(lines)

    def is_of(self, member: "Node") -> bool:
        """Whether member is the one these are the callers of, as its code declares it."""
        return member is self._member or (member.name, member.source.file) == (self._member.name, self._member.source.file)

    @property
    def code_index(self) -> "CodeIndex":
        """The classes and members of the code read to find the callers."""
        return self._code.index

    @property
    def _is_field(self) -> bool:
        return self._member.type == "Property" and not self._member.get_fact("is_property")

    @cached_property
    def _reach(self) -> MemberReach:
        """What tells which uses of the name may be on an object of the class by their text alone."""
        return MemberReach(self._references, self._member.name, self.overrides.classes, self._names_in)

    def _worth_reading(self, files: list[Path]) -> list[Path]:
        """Those of files to read for whose member each names. All of a few; of more, those that may name it on an object
        of the class (*MemberReach*), since reading each file a common name is in holds the edit for minutes."""
        classes = self.overrides.classes
        unread = [file for file in files if not self._code.has_read(file)]
        # A function of a module is named on the module, by whatever name a file imports it.
        if len(unread) <= _MOST_READ or not classes or MODULE_FUNCTION_HOLDER in classes:
            return files
        self._passed = {file for file in unread if not self._reach.is_in(file)}
        return [file for file in files if file not in self._passed]

    def _follow_types(self) -> None:
        """Read where the types an object not told names are declared, and what they name in turn, then each place of a
        file that led to one again. A file whose imports lead to no file not read yet is not read again: what it names is
        declared where it was already read, and reading again a spec's setups took 4.3 s of a 12 s rename (card
        6016e7e26b03)."""
        waiting = {file: reads.names_not_told for file, reads in self._reads.items() if reads.names_not_told}
        followed: dict[Path, None] = {}
        leading: list[Path] = []
        for file, names in waiting.items():
            asked = [file]
            for _deep in range(_MOST_DEEP):
                asked = [path for each in asked for path in self._references.files_followed(each, names | _GIVING_UNNAMED, self._code.has_read)]
                if asked and file not in leading:
                    leading.append(file)
                followed.update(dict.fromkeys(asked))
        if not self._code.read(followed):
            return
        for file in leading:
            del self._reads[file]
            self._find_again(file)

    def _follow_steps(self) -> None:
        """Have the graph read each test with a place not told, whose steps it links to what they call and whose blocks
        say which of the setups before it a line has run."""
        steps = [file for file in self._left if _TEST.search(file.name) and file not in self._passed]
        if self._references.read(steps):
            self._references.code_index.forget()
            self._linked = self._linked_lines()
            for file in steps:
                self._reads.pop(file, None)
                self._find_again(file)

    def _find_again(self, file: Path) -> None:
        for kept in (self.places, self._left, self._others):
            kept.pop(file, None)
        self._find_named(file)

    @property
    def left_alone(self) -> list[str]:
        """Each line that names the member on an object the code does not say the class of, `work/use.py line 6:
        job.run()`, or declares it where the code does not say whether it overrides the member, the first hundred, then how many more
        there are; then each file that could not be read."""
        held = {file: {place.line for place in self._left.get(file, ())} | self._left_lines.get(file, set()) for file in (*self._left, *self._left_lines)}
        # Those of a file read for it come first, since one of them is likelier to be the class's.
        lines = [(file, line) for file in sorted(held, key=lambda file: (file in self._passed, file)) for line in sorted(held[file])]
        named = [f"{self._references.relative(file)} line {line}: {self._references.texts.of(file)[line - 1].strip()}" for file, line in lines[:_MOST_NAMED]]
        if rest := lines[_MOST_NAMED:]:
            named.append(f"and {len(rest)} more lines, in {len({file for file, _line in rest})} files")
        return [*named, *(f"{self._references.relative(file)}: {why}" for file, why in sorted(self._unread.items()))]

    @property
    def settled(self) -> dict[Path, set[int]]:
        """The lines, by file, that name another class's member, or that ``left_alone`` tells or counts already."""
        lines: dict[Path, set[int]] = {file: set(each) for file, each in self._left_lines.items()}
        for file, places in (*self._others.items(), *self._left.items()):
            lines.setdefault(file, set()).update(place.line for place in places)
        return lines

    @property
    def owners(self) -> list[str]:
        """The names of the classes whose member this is: the one that declares it, each that overrides it or that it
        overrides, and each that inherits it."""
        declaring = [each for each in map(self.code_index.class_declaring, self.overrides.members) if each is not None]
        return list(dict.fromkeys(each.name for declared in declaring for each in (declared, *self.code_index.subclasses_of(declared))))

    def _find_named(self, file: Path) -> None:
        """Keep each place of file that names the member on an object. A file no link of the graph's leads to that
        cannot be read is named, and one a link leads to refuses the rename."""
        linked = self._linked.get(file, set())
        try:
            named = self._names_in(file).members_named(self._member.name)
        except UnreadableSource as unread:
            if linked:
                raise
            self._unread[file] = str(unread)
            return
        for place in named:
            if file in self._passed:
                self._keep(file, place, Whose.NOT_TOLD)
                continue
            whose = self._whose(file, place)
            alone = sum(each.line == place.line for each in named) == 1
            # A step of a story test says itself which code it calls, where the reading does not follow its fixtures.
            self._keep(file, place, Whose.ITS_CLASS if whose is Whose.NOT_TOLD and alone and place.line in linked else whose)

    def _whose(self, file: Path, place: CodePlace) -> Whose:
        """Whose member file names at place. The types it names that no file read declares are followed later, but for one
        no object of the class is given."""
        reads = self._reads_of(file)
        followed = set(reads.names_not_told)
        whose = reads.whose(place)
        # What the reading finds no class for is another's only when no name it is reached by gives an object of the class.
        if whose is Whose.OF_NO_CLASS:
            whose = Whose.NOT_TOLD if self._reach.is_at(file, place) else Whose.ANOTHERS
        if self._passed and not self._reach.is_at(file, place):
            reads.names_not_told = followed
        return whose

    def _keep(self, file: Path, place: CodePlace, whose: Whose) -> None:
        kept = {Whose.ITS_CLASS: self.places, Whose.ANOTHERS: self._others}.get(whose, self._left)
        kept.setdefault(file, set()).add(place)

    def _linked_lines(self) -> dict[Path, set[int]]:
        """The files the graph's links to the member lead from, every practice's, each with the lines of its story
        steps that call it. The line of a link code makes says no more than the code does, read for a whole operation at
        once: of `x.run()` before a check that x is a `Job` as well as after it."""
        linked: dict[Path, set[int]] = {}
        for edge in (edge for member in self.overrides.members for edge in self._references.edges_to(member)):
            if edge.named_on and edge.parent.source is not None:
                lines = linked.setdefault(self._references.file_at(edge.parent.source.file), set())
                lines.update(edge.named_on if edge.parent.type == "Step" else ())
        return linked

    def _names_in(self, file: Path) -> CodeNames:
        if file not in self._names:
            self._names[file] = self._references.names_in(file)
        return self._names[file]

    def _reads_of(self, file: Path) -> MemberReads:
        if file not in self._reads:
            relative = self._references.relative(file)
            self._reads[file] = MemberReads(self._names_in(file), relative, self._code.nodes_of(relative), self.code_index, self.overrides.members, self.overrides.not_told)
        return self._reads[file]

    ## where a field gets its value

    def _find_given_again(self) -> None:
        """Keep where a class that extends one of the member's gives the member, a field, another value with no type,
        `sides = 4`, which the graph holds no property for."""
        for declared in self._inheriting if self._is_field else ():
            file = self._references.file_at(declared.source.file)
            given = self._names_in(file).given_in_class(range(declared.source.start_line, declared.source.end_line + 1), self._member.name)
            if given:
                self.places.setdefault(file, set()).update(given)

    @property
    def _inheriting(self) -> "list[Node]":
        """Each class that extends one that declares the member, at any depth, and declares none of its own."""
        declaring = [each for each in map(self.code_index.class_declaring, self.overrides.members) if each is not None]
        extending = dict.fromkeys(each for declared in declaring for each in self.code_index.subclasses_of(declared))
        return [each for each in extending if each not in declaring]

    def _find_arguments(self) -> None:
        """Keep where code gives the member, a field of a class that writes no constructor, such as a dataclass, its
        value by name: as an object of the class, or of one extending it, is built, and as an object is copied with
        other values."""
        member = self._member
        declaring = [each for each in map(self.code_index.class_declaring, self.overrides.members if self._is_field else ()) if each is not None and not self._is_constructed(each)]
        copying: dict[Path, set] = {}
        for built in dict.fromkeys(each for declared in declaring for each in (declared, *self.code_index.subclasses_of(declared))):
            importers, passing = self._references.importers_of(built.name, built.source.file)
            for file in (self._references.file_at(each) for each in {built.source.file, *importers}):
                names = self._names_in(file)
                self.places.setdefault(file, set()).update(names.arguments_building(built.name, passing, member.name, self._is_constructed(built)))
                copying.setdefault(file, set()).update(names.copies_giving(member.name))
        for file, copies in copying.items():
            for copied in copies:
                self._keep(file, copied.place, self._reads_of(file).whose_copy(copied))

    def _find_texts(self) -> None:
        """Keep where a string names the member beside its class, `patch.object(Line, "total")`, or by its path through
        the module that declares the class, `patch("billing.line.Line.total")`."""
        declaring = [each for each in map(self.code_index.class_declaring, self.overrides.members) if each is not None]
        built = dict.fromkeys(each for declared in declaring for each in (declared, *self.code_index.subclasses_of(declared)))
        named = re.compile(rf"""["'.]{re.escape(self._member.name)}["'.]""")
        for declared in built:
            naming = re.compile(rf"\b{re.escape(declared.name)}\b")
            # The files the graph's names say name the class, a capitalized name, of which those naming the member too.
            asked = (path for path in self._references.files_using(declared.name) if path.suffix == ".py" and path not in self._unread)
            beside = [file for file in asked if self._member.name in (text := self._references.text_of(file)) and named.search(text) and naming.search(text)]
            if not beside:
                continue
            _importers, passing = self._references.importers_of(declared.name, declared.source.file)
            for file in beside:
                self.places.setdefault(file, set()).update(self._names_in(file).members_as_text(declared.name, passing, self._member.name))

    def _is_constructed(self, declared: "Node") -> bool:
        """Whether declared, a class of the code, writes a constructor or extends a class that does."""
        waiting, seen = [declared], set()
        while waiting:
            each = waiting.pop()
            if id(each) in seen:
                continue
            seen.add(id(each))
            if self.code_index.constructors_of(each):
                return True
            waiting.extend(self._references.extended_by(each))
        return False
