"""ClassReferences. Where other code names a class or one of its members, which a rename of either writes the new name
on: each import of the class, by the file it is declared in and every file that imports it from there, specs included,
with each use the import gives the name to; each place that calls or reads a member on an object of the class, found
again by the reading that linked the call, on the lines the knowledge graph's edges to the member keep (``named_on``),
and outside every class and function (*CodeScopes*); and each argument that gives a field its value by name
(cards 971e99fb3a85, 41d08e1e8288, f0c75b025be9 and e8ba6f4fecb3)."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, Iterable

from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames, CodePlace, CopiedObject, placed_in
from cdd_guidance.practices.clean_engineering.reading.folder_facts import folders_of
from cdd_guidance.practices.source_code import STAR, ClassReference, ScriptImports
from harness.graph.graph_sources import GraphSources
from harness.markdown.format import Format

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.code_scopes import CodeScopes
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex
    from harness.graph.edge import Edge
    from harness.graph.graph import Node
    from harness.graph.location import Location

_CLEAN_ENGINEERING = "clean_engineering"
_IS_A = "isA"
# The kinds of node whose own code the practice reads for what it calls.
_MEMBERS = ("Operation", "Property")
# The kinds of edge a read of a member's own declaration records from it: its parameters, and the classes its types name.
_DECLARED = frozenset({"hasParameter", "hasType", "returns"})
# BDD's node for a spec file, and the fact of what the file imports, which no folder keeps, since a spec is no production
# code.
_SPEC = "Spec"
_IMPORTED_BY_SPEC = "imported_classes"
# The facts a read of the code keeps of what each production file imports: on each folder, by file, and on the
# practice's root, for a file in no folder read, by file with the module that holds it.
_IMPORTED_BY_FILE = "imported_classes_by_file"
_IMPORTED_OUTSIDE = "imported_classes_outside"


class CallNotTold(ValueError):
    """A line names a member on an object, or gives it as an argument, and the code does not say whether the object is
    of the class, so a rename would break one line or another; nothing is written. It names the line and the member."""

    def __init__(self, file: str, line: int, says: str, owner: str) -> None:
        super().__init__(f"{file} line {line} {says}, and the code does not say which object is of {owner}; give the object a type, or put the calls on lines of their own")


class KeptCalls:
    """The edges between members, a class's members, and the code that calls them or that they call, every practice's,
    which a read of the members again from their file would drop with them (``MovedInGraph.parts_read_again``), so a
    member renamed after any other edit of its class would leave its callers naming the old one. The edges a member's
    own declaration gives it are not kept: the read records them as the declaration now reads, and the old ones led to
    a parameter or a type the edit took away (card e8ba6f4fecb3)."""

    def __init__(self, persisted_on: Any, members: "list[Node]") -> None:
        held = {id(member): member.name for member in members}
        self._edges: list[tuple[Any, Edge, str, str]] = []
        for practice in persisted_on.practices.opened.values():
            index = practice.reading.in_graph.edge_index
            for edge in dict.fromkeys(edge for member in members for edge in (*index.reaching(member), *index.leaving(member))):
                # A direct edge hangs a node under another, which the read of the members records again.
                if edge.display == "relationship" and not (edge.kind in _DECLARED and id(edge.parent) in held):
                    self._edges.append((practice.reading.graph.edges, edge, held.get(id(edge.parent), ""), held.get(id(edge.child), "")))

    def given_to(self, members: "list[Node]", renamed: dict[str, str]) -> None:
        """Record each edge again on the one of members that stands in the place of the member it joined, under the name
        renamed gives that member; an edge of a member that is gone is dropped."""
        by_name = {member.name: member for member in members}
        for edges, edge, parent, child in self._edges:
            ends = [by_name.get(renamed.get(name, name)) if name else node for node, name in ((edge.parent, parent), (edge.child, child))]
            if None not in ends:
                edges.relate(edge.kind, *ends, dict(edge.facts))


class ClassReferences:
    """The places in other code that name the class node is, or one of its members: root is the project's folder, and
    persisted_on what an edit of the class works on, its files' texts, the graph's practices and its reads."""

    def __init__(self, node: "Node", root: Path, persisted_on: Any) -> None:
        self._node = node
        self._root = Path(root)
        self._persisted_on = persisted_on
        self._texts = persisted_on.file_texts
        # The nodes of every practice written in each file, found once an edit asks for those of one.
        self._nodes_by_file: dict[str, list[Node]] | None = None

    @property
    def code_formats(self) -> list[str]:
        """The code formats the class is declared in."""
        return [format for format in self._places if Format(format).is_code]

    ## the class's name

    def renamed(self, format: str, old: str, new: str, named: dict[Path, set[int]]) -> None:
        """Write new in place of old, the class's name, wherever format's code names the class (``lines_renamed``);
        then have the graph read again each other file written (``_written``)."""
        self._written(self.lines_renamed(format, old, new, named))

    def lines_renamed(self, format: str, old: str, new: str, named: dict[Path, set[int]]) -> dict[Path, list[str]]:
        """The lines of each file of format's code that may name the class, with new in place of old wherever it does
        (*CodeNames* ``class_renamed``): the file that declares it, every file that imports it from there, or from a
        file that imports it in turn, as the read of the code keeps each production file's imports, and each of named,
        the lines the graph's edges to the class keep, by file, for a file that names it by no import. Nothing is
        written, so a file that does not parse refuses the rename (*UnreadableSource*) with every file as it was."""
        self._files_naming_read(_imports_naming(old))
        declared = self._declared_in(format)
        importers, passing = self._importers(old, declared, named) if declared is not None else ([], set())
        files = dict.fromkeys([*named, *(self._root / file for file in importers), *([self._root / declared] if declared else [])])
        return {file: self.names_in(file).class_renamed(old, new, passing, named.get(file, ())) for file in files}

    def _declared_in(self, format: str) -> str | None:
        """The file of format's code that declares the class, by its path from the project; none when none does."""
        place = self._places.get(format)
        return place.file if place is not None and Format(format).is_code else None

    @property
    def _places(self) -> dict[str, "Location"]:
        """Where the class is written, by format: for a node of another practice a class of the code is (``isA``), such
        as a DDD building block, where the class is too."""
        classes = [edge.child for edge in self._persisted_on.edges.from_parent(_IS_A, self._node)]
        return {format: place for each in (*classes, self._node) for format, place in each.places.items()}

    def _importers(self, old: str, declared: str, named: dict[Path, set[int]]) -> tuple[list[str], set[str]]:
        """Each file whose imports bring in old from declared, or from another such file that passes it on under that
        name; and declared with every file that passes it on. They are those the read kept the imports of, and of the
        files named, those whose text imports it."""
        kept = self._kept_imports(old)
        for file in named:
            relative = file.relative_to(self._root).as_posix()
            if relative not in kept:
                kept[relative] = _called(ScriptImports("".join(self._texts.of(file))).class_references(file, self._root), old)
        suffix = PurePosixPath(declared).suffix
        # By each file imported from, the files still to be found to import it.
        waiting = {file: {each for reference in references for each in reference.files()} for file, references in kept.items() if PurePosixPath(file).suffix == suffix}
        importers, passing, asked = [], {declared}, [declared]
        while asked:
            imported = asked.pop()
            for file in [file for file, sources in waiting.items() if imported in sources and file != declared]:
                importers.append(file)
                if file not in passing and self.names_in(self._root / file).passes_on(old, {imported}):
                    passing.add(file)
                    asked.append(file)
        return sorted(set(importers)), passing

    def _kept_imports(self, old: str) -> dict[str, list[ClassReference]]:
        """The imports called old, and the star imports, each production file and each spec writes, as the reads of the
        code and of the specs keep them, by file."""
        if self._clean_engineering is None:
            return {}
        in_graph = self._clean_engineering.reading.in_graph
        kept: dict[str, list[ClassReference]] = {}
        for folder in folders_of(in_graph):
            by_file = folder.get_fact(_IMPORTED_BY_FILE) if folder.has_fact(_IMPORTED_BY_FILE) else {}
            for file, references in (by_file or {}).items():
                kept[file] = _called(references, old)
        root = in_graph.root
        outside = root.get_fact(_IMPORTED_OUTSIDE) if root is not None and root.has_fact(_IMPORTED_OUTSIDE) else {}
        for file, held in (outside or {}).items():
            kept.setdefault(file, _called(held.get("classes", []), old))
        for practice in self._persisted_on.practices.opened.values():
            for spec in practice.reading.in_graph.nodes(_SPEC):
                if spec.has_fact(_IMPORTED_BY_SPEC):
                    kept.setdefault(spec.source.file, _called(spec.get_fact(_IMPORTED_BY_SPEC), old))
        return {file: references for file, references in kept.items() if references}

    ## a member's callers

    def callers_of(self, member: "Node") -> dict[Path, set[CodePlace]]:
        """Where code calls or reads member, one of the class's members, on an object of the class, by file: for each
        node a graph's edge to it, from any practice, leaves, in a file of a language that declares the class, the
        places the code index reads the node's code to reach it at (``_reached_by``), and the one place each line the
        edge keeps (``named_on``) names it at; the places outside every class and function of a file, such as a spec's
        setups and observations (``_outside_declared``); and each argument that gives a field its value as an object of
        the class is built or copied (``_arguments_naming``). A line that names it on several objects, none of which the
        code says is of the class, is refused (*CallNotTold*)."""
        self._files_naming_read(_imports_naming(self._node.name))
        self._files_naming_read(re.compile(rf"\.\s*{re.escape(member.name)}\b|\b{re.escape(member.name)}\s*="))
        suffixes = {Format(format).extension for format in self.code_formats}
        if self._code_index is not None:
            # An edit of a member before this one changed the members the index holds, with no read to renew it.
            self._code_index.forget()
        found: dict[Path, set[CodePlace]] = {}
        names: dict[Path, set[CodePlace]] = {}
        for practice in self._persisted_on.practices.opened.values():
            for edge in practice.reading.in_graph.edge_index.reaching(member):
                source = edge.parent.source
                if not edge.named_on or source is None or PurePosixPath(source.file).suffix not in suffixes:
                    continue
                file = self._root / source.file
                if file not in names:
                    names[file] = self.names_in(file).members_named(member.name)
                found.setdefault(file, set()).update(self._named_by(edge, member, names[file]))
        for read in (self._outside_declared, self._arguments_naming):
            for file, places in read(member).items():
                found.setdefault(file, set()).update(places)
        return found

    def _outside_declared(self, member: "Node") -> dict[Path, set[CodePlace]]:
        """Where the code outside every class and function names member on an object the code says is of the class, by
        file (*CodeScopes*): of each file that imports the class, and each a node of another practice reaches the class
        or a member of it from, such as a spec's observation, whose link keeps no line."""
        found: dict[Path, set[CodePlace]] = {}
        for file in self._linked_files() | self.importing_files() if self._code_index is not None else ():
            named = self.names_in(file).members_named(member.name)
            if named:
                scopes = self._scopes(file)
                found[file] = {place for place in named if scopes.holds(place.line) and place in scopes.around(place.line).places_of(member)}
        return found

    def _linked_files(self) -> set[Path]:
        """Each file of the class's languages a node of another practice reaches the class or a member of it from."""
        suffixes = {Format(format).extension for format in self.code_formats}
        linked = [self._node, *(edge.child for edge in self._persisted_on.edges.from_parent("owns", self._node))]
        indexes = [practice.reading.in_graph.edge_index for practice in self._persisted_on.practices.opened.values() if practice is not self._clean_engineering]
        sources = [edge.parent.source for index in indexes for each in linked for edge in index.reaching(each) if edge.parent.practice is not self._clean_engineering]
        return {self._root / source.file for source in sources if source is not None and PurePosixPath(source.file).suffix in suffixes}

    ## the arguments that give a field its value

    def _arguments_naming(self, member: "Node") -> dict[Path, set[CodePlace]]:
        """Where code gives member, a field of a class that writes no constructor, such as a dataclass, its value by
        name, by file: as an object of the class, or of one extending it, is built, and as an object of one is copied
        with other values. A copy of an object whose class the code does not say is refused (*CallNotTold*)."""
        index = self._code_index
        declaring = index.class_declaring(member) if index is not None and member.type == "Property" and not member.get_fact("is_property") else None
        if declaring is None or self._is_constructed(declaring):
            return {}
        found: dict[Path, set[CodePlace]] = {}
        copied: dict[Path, set[CopiedObject]] = {}
        for built in (declaring, *index.subclasses_of(declaring)):
            importers, passing = self._importers(built.name, built.source.file, {})
            for file in {built.source.file, *importers}:
                names = self.names_in(self._root / file)
                found.setdefault(self._root / file, set()).update(names.arguments_building(built.name, passing, member.name, self._is_constructed(built)))
                copied.setdefault(self._root / file, set()).update(names.copies_giving(member.name))
        for file, copies in copied.items():
            found[file] |= {each.place for each in copies if self._is_copy_of_class(file, each, member)}
        return found

    def _is_constructed(self, declared: "Node") -> bool:
        """Whether declared, a class of the code, writes a constructor or extends a class that does."""
        waiting, seen = [declared], set()
        while waiting:
            each = waiting.pop()
            if id(each) in seen:
                continue
            seen.add(id(each))
            if self._code_index.constructors_of(each):
                return True
            waiting.extend(edge.child for edge in self._persisted_on.edges.from_parent("baseClass", each))
        return False

    def _is_copy_of_class(self, file: Path, copied: CopiedObject, member: "Node") -> bool:
        """Whether the object copied is one member is read on, as the code around the copy says; refused when it says
        nothing of the object (*CallNotTold*)."""
        relative, line = self._relative(file), copied.place.line
        callers = [node for node in self._nodes_of(relative) if node.practice is self._clean_engineering and node.type in _MEMBERS and node.source.start_line <= line <= node.source.end_line]
        if callers:
            caller = max(callers, key=lambda node: node.source.start_line)
            held = self._texts.of(file)[caller.source.start_line - 1: caller.source.end_line]
            span = self._code_index.span_of(caller, [*held, f"\n{copied.object}.{member.name}"])
            reached = self._code_index.file(relative).reach_of(span)
            read = [each for each in reached.members if any(at > span.text.rindex("\n") for at in reached.places_of(each))]
        else:
            read = self._scopes(file).read_on(copied.object, member.name, line)
        if not read:
            raise CallNotTold(relative, line, f"gives {member.name} to a copy of {copied.object}", self._node.name)
        return any(each is member for each in read)

    ## the files that may name a member

    def _files_naming_read(self, naming: re.Pattern[str]) -> None:
        """Have a graph opened by names read each file of the class's languages that naming finds in its text and it has
        not read: such a graph holds only the files its calls opened, so a rename left every other file that imports the
        class, or calls the member, with the old name (card e8ba6f4fecb3). Any other graph has read every file."""
        self._files_read(naming, {Format(format).extension for format in self.code_formats}, self._root)

    def declaring_files_read(self, folder: str) -> None:
        """Have a graph opened by names read each code file under folder, by its path from the project, whose text
        declares a class of this one's name and which it has not read, so a card added for that class finds it."""
        declaring = re.compile(rf"\b(?:class|interface|enum|struct|record)\s+{re.escape(self._node.name)}\b")
        self._files_read(declaring, {Format(format).extension for format in self._node.practice.formats if Format(format).is_code}, self._root / folder)

    def _files_read(self, naming: re.Pattern[str], suffixes: set[str], under: Path) -> None:
        reads = self._persisted_on.reads
        if not reads.opened_by_names:
            return
        unread = [path for path in GraphSources(self._persisted_on).files if path.suffix in suffixes and path.is_relative_to(under) and not reads.has_read(path)]
        reads.open_files([path for path in unread if naming.search(path.read_text(encoding="utf-8", errors="replace"))])

    def importing_files(self) -> set[Path]:
        """Each file that imports the class, or one passing it on, from a file of its languages that declares it."""
        self._files_naming_read(_imports_naming(self._node.name))
        declared = [self._places[format].file for format in self.code_formats]
        return {self._root / importer for file in declared for importer in self._importers(self._node.name, file, {})[0]}

    def _nodes_of(self, relative: str) -> "list[Node]":
        """Every practice's nodes written in the file at relative, from the project's folder."""
        if self._nodes_by_file is None:
            self._nodes_by_file = {}
            for practice in self._persisted_on.practices.opened.values():
                for node in practice.reading.in_graph.nodes():
                    if node.source is not None and node.source.start_line:
                        self._nodes_by_file.setdefault(node.source.file, []).append(node)
        return self._nodes_by_file.get(relative, [])

    def _scopes(self, file: Path) -> CodeScopes:
        """The code of file outside every class and function it declares."""
        # Reading code imports this practice's model, so it is imported once the model is.
        from cdd_guidance.practices.clean_engineering.model.code_scopes import CodeScopes

        relative = self._relative(file)
        return CodeScopes(self._texts.of(file), self._code_index.file(relative), self._nodes_of(relative))

    def _named_by(self, edge: "Edge", member: "Node", named: set[CodePlace]) -> set[CodePlace]:
        """Of named, the places of one file that name member's name on an object, those edge's parent names member at."""
        places = named & self._reached_by(edge, member)
        told = {place.line for place in places}
        for line in set(edge.named_on) - told:
            on_line = {place for place in named if place.line == line}
            if len(on_line) > 1:
                raise CallNotTold(edge.parent.source.file, line, f"reaches .{member.name} on more than one object", self._node.name)
            places |= on_line
        return places

    def _reached_by(self, edge: "Edge", member: "Node") -> set[CodePlace]:
        """Where the code of edge's parent, as its file now writes it, reaches member, as the code index reads it: all
        of it, for a member of a class or a function; for a node of another practice, such as a step of a story test,
        each line the edge keeps, read after the code above it."""
        caller, index = edge.parent, self._code_index
        if index is None:
            return set()
        held = self._texts.of(self._root / caller.source.file)
        if caller.practice is self._clean_engineering and caller.type in _MEMBERS:
            first = caller.source.start_line
            spans = [(first, index.span_of(caller, held[first - 1: caller.source.end_line]))]
        else:
            spans = [(line, index.span_after(held[: line - 1], held[line - 1])) for line in edge.named_on if line <= len(held)]
        file = index.file(caller.source.file)
        return {placed_in(held, first, span.text, at) for first, span in spans for at in file.reach_of(span).places_of(member)}

    def callers_renamed(self, callers: dict[Path, set[CodePlace]], old: str, new: str) -> None:
        """Write new in place of old at each of callers, every other character of every file as it was; then have the
        graph read again each other file written (``_read_again``). A place on the line that declares the member, whose
        own name is written by now, is as many characters on as the new name is longer."""
        shift = len(new) - len(old)
        written = {}
        for file, places in callers.items():
            held = self._texts.of(file)
            now = [place if held[place.line - 1].startswith(old, place.column) else CodePlace(place.line, place.column + shift) for place in places]
            written[file] = CodeNames(held, self._relative(file), self._root).written(now, old, new)
        self._written(written)

    ## the files written and read again

    def names_in(self, file: Path) -> CodeNames:
        """The names file's code writes, as its language reads them."""
        from cdd_guidance.practices.clean_engineering.model.python.python_names import PythonNames

        read = PythonNames if file.suffix == ".py" else CodeNames
        return read(self._texts.of(file), self._relative(file), self._root)

    def _written(self, written: dict[Path, list[str]]) -> None:
        """Write each file whose lines changed, then have the graph read again those that do not declare the class,
        which it takes the edit of itself, so it holds what a read of each gives."""
        own = {self._root / place.file for place in self._places.values()}
        changed = [file for file, lines in written.items() if lines != self._texts.of(file)]
        for file in changed:
            self._texts.write(file, written[file])
        if others := [str(file) for file in changed if file not in own]:
            self._texts.write_held()
            self._persisted_on.reads.refresh(others, apart=False, checks=False)

    def _relative(self, file: Path) -> str:
        return file.relative_to(self._root).as_posix()

    @property
    def _clean_engineering(self) -> Any:
        """Clean Engineering's practice on the graph, whose reading links the calls; none when it is not open."""
        return self._persisted_on.practices.opened.get(_CLEAN_ENGINEERING)

    @property
    def _code_index(self) -> "CodeIndex | None":
        return self._clean_engineering.reading.code_index if self._clean_engineering is not None else None


def _called(references: Iterable, name: str) -> list[ClassReference]:
    """The references, each kept as a pair of the module and the name, that bring in name, or every name by a star."""
    return [reference for reference in (ClassReference(*each) for each in references) if reference.name in (name, STAR)]


def _imports_naming(name: str) -> re.Pattern[str]:
    """What a file that may import the class called name writes: its name, or an import of everything a file holds."""
    return re.compile(rf"\b{re.escape(name)}\b|\bimport\s*\*")
