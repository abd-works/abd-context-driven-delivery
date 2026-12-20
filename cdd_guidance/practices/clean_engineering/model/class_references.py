"""ClassReferences. Where other code names a class or one of its members, which a rename of either writes the new name
on: each import of the class, by the file it is declared in and every file that imports it from there, specs included,
with each use the import gives the name to; and each place that names a member on an object of the class, or gives a
field its value by name (*MemberCallers*) (cards 971e99fb3a85, 41d08e1e8288, f0c75b025be9 and e8ba6f4fecb3)."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, Callable, Iterable, Iterator

from cdd_guidance.practices.clean_engineering.model.code_names import TYPED, WORD, CodeNames, CodePlace
from cdd_guidance.practices.clean_engineering.model.kept_of_text import KeptOfText
from cdd_guidance.practices.clean_engineering.model.names_left import python_code
from cdd_guidance.practices.clean_engineering.reading.folder_facts import folders_of
from cdd_guidance.practices.clean_engineering.reading.names_used import IMPORTED
from cdd_guidance.practices.source_code import STAR, ClassReference, ImportRoots, ScriptImports, files_importing, module_name
from harness.annotations.name import Name
from harness.graph.file_lines import searched_text
from harness.graph.file_texts import FileChangedOutside
from harness.graph.graph_sources import GraphSources
from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.graph.skipped_folders import WALKS, scanned_files
from harness.markdown.format import Format

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.member_callers import MemberCallers
    from cdd_guidance.practices.clean_engineering.reading.code_apart import CodeApart, CodeHeld
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex
    from harness.graph.edge import Edge
    from harness.graph.graph import Node
    from harness.graph.location import Location

_CLEAN_ENGINEERING = "clean_engineering"
# The scripts no read of the graph reads.
_READ_BY_NONE = frozenset({".mts", ".cts", ".mjs", ".cjs"})
# The file of a spec or a test, by its name without its ending.
_TEST_FILE = re.compile(r"(?:_spec|[._](?:spec|test))$")
# The line above a card's members, and a member's line.
_SECTIONS = re.compile(r"-{6}\s*$")
_LISTED = re.compile(r"\s*[+#~]\s*(?:<<[^>]*>>\s*)?(?P<name>[\w$]+)\s*[:(]")
_IS_A = "isA"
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
# An import of everything a file holds, which may bring in any class.
_IMPORTS_ALL = re.compile(r"import\s*\*")
# What each Python file's text imports, from one edit to the next. A script's is kept for one edit alone, since it
# depends on the aliases its project's config gives too.
_PYTHON_IMPORTS: KeptOfText[list[ClassReference]] = KeptOfText()


class ClassNotRenamable(ValueError):
    """A class was renamed to a name a file that names it uses for something else; nothing is written. It names the line
    that says the other, so the caller chooses another name, or gives the other one first."""

    def __init__(self, old: str, new: str, at: str, said: str) -> None:
        super().__init__(f"cannot rename {old} to {new}: {at} means something else by {new}, `{said}`, so each use of the class there would name the other; choose another name, or rename the other first")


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
    persisted_on what an edit of the class works on, its files' texts, the graph's practices and its reads; names_read,
    what each file's code names as the edit has read it so far."""

    def __init__(self, node: "Node", root: Path, persisted_on: Any, names_read: "dict[Path, CodeNames] | None" = None) -> None:
        self._node = node
        self._root = Path(root)
        self._persisted_on = persisted_on
        self._texts = persisted_on.file_texts
        # The text of each file an edit searches, read once for it, and the importers it finds, by what it asks.
        self._searched: dict[Path, str] = {}
        # What each file's code names, by the file, as long as its lines stay as they were read: those of one edit, which
        # asks them once to check a rename and again to write it, when it hands them over.
        self._names_read: dict[Path, CodeNames] = names_read if names_read is not None else {}
        self._importers_found: dict[tuple, tuple[list[str], set[str]]] = {}
        self._script_imports: KeptOfText[list[ClassReference]] = KeptOfText()
        # Each line its edits wrote, by the file's path from the project and the line's number, as it was and as it is.
        self.lines_written: dict[str, dict[int, tuple[str, str]]] = {}

    @property
    def code_formats(self) -> list[str]:
        """The code formats the class is declared in."""
        return list(self.code_places)

    @property
    def code_places(self) -> dict[str, "Location"]:
        """Where each code format declares the class."""
        return {format: place for format, place in self._places.items() if Format(format).is_code}

    def own_object_naming(self, member: str) -> str:
        """The first line of the class's code that names member on the class's own object (`self.member`,
        `this.member`), as `file:line`; empty when none does."""
        named = re.compile(rf"\b(?:self|this)\.{re.escape(member)}(?![\w$])")
        for place in self.code_places.values():
            lines = self.text_of(self._root / place.file).split("\n")
            first = place.line or 1
            at = next((number for number in range(first, (place.end_line or len(lines)) + 1) if number <= len(lines) and named.search(lines[number - 1])), None)
            if at is not None:
                return f"{place.file}:{at}"
        return ""

    ## the class's name

    def renamed(self, format: str, old: str, new: str, named: dict[Path, set[int]]) -> list[str]:
        """Write new in place of old, the class's name, wherever format's code names the class (``lines_renamed``);
        answer each file written that the graph has read, by its path from the project, with the one that declares the
        class, for it to read again once every format has written the rename: read before that, a class that extends this
        one would extend none."""
        declared = self._declared_in(format)
        # The file that declares the class is written by the class's own edit when nothing else in it names the class.
        return sorted({*(self.relative(file) for file in self._put(self._lines_renamed(format, old, new, named))), *([declared] if declared else [])})

    def lines_renamed(self, format: str, old: str, new: str, named: dict[Path, set[int]]) -> dict[Path, list[str]]:
        """The lines of each file of format's code that may name the class, with new in place of old wherever it does
        (*CodeNames* ``class_renamed``): the file that declares it, every file that imports it from there, or from a
        file that imports it in turn, as the read of the code keeps each production file's imports, and each of named,
        the lines the graph's edges to the class keep, by file, for a file that names it by no import. Nothing is
        written, so a file that does not parse refuses the rename (*UnreadableSource*) with every file as it was, and so
        does one that means something by new already (*ClassNotRenamable*): the class's uses there would mean the other,
        and no rename back could tell which each was."""
        return self._lines_renamed(format, old, new, named, is_checked=True)

    def _lines_renamed(self, format: str, old: str, new: str, named: dict[Path, set[int]], is_checked: bool = False) -> dict[Path, list[str]]:
        """``lines_renamed``, refused by a name in use only when it is_checked: once the class's own line has new, its
        file does use it."""
        self._unimported_read(old)
        declared = self._declared_in(format)
        importers, passing = self._importers(old, declared, named) if declared is not None else ([], set())
        files = dict.fromkeys([*named, *(self._root / file for file in importers), *([self._root / declared] if declared else []), *self._files_naming_path(old, passing)])
        if is_checked and new != old:
            self._refused_if_taken(old, new, passing, {file: named.get(file, set()) for file in files})
        return {file: self.names_in(file).class_renamed(old, new, passing, named.get(file, ())) for file in files}

    def _refused_if_taken(self, old: str, new: str, passing: set[str], files: dict[Path, set[int]]) -> None:
        """Refuse a rename to new (*ClassNotRenamable*) when one of files, each with the lines the graph says name the
        class, means something by new already."""
        declaring = set(self.files_declaring(new))
        for file, lines in files.items():
            taken = self.names_in(file).taken_at(new, old, passing, lines, declaring)
            if taken is not None:
                said = self.names_in(file).lines[taken.line - 1].strip()
                raise ClassNotRenamable(old, new, f"{self.relative(file)} line {taken.line}", said)

    def _files_naming_path(self, name: str, files: set[str]) -> list[Path]:
        """Each Python file whose text names the class name by its path through the module one of files is, as a patch
        in a spec that imports nothing of it does."""
        read = [file[len(folder):] for file in files if file.endswith(".py") for folder in {"", self.import_roots.own_root_of(file)}]
        paths = [f"{file.removesuffix('.py').removesuffix('/__init__').replace('/', '.')}.{name}" for file in read]
        return [path for path, text in self.code_texts() if path.suffix == ".py" and any(each in text for each in paths)] if paths else []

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
        """``_importers_read``, found once for one edit."""
        asked = (old, declared, frozenset(named))
        if asked not in self._importers_found:
            self._importers_found[asked] = self._importers_read(old, declared, named)
        return self._importers_found[asked]

    def _importers_read(self, old: str, declared: str, named: dict[Path, set[int]]) -> tuple[list[str], set[str]]:
        """Each file whose imports bring in old from declared, or from another such file that passes it on under that
        name; and declared with every file that passes it on. They are those the read kept the imports of, and of the
        files named, those whose text imports it."""
        kept = self.imports_called(old)
        for file in named:
            relative = file.relative_to(self._root).as_posix()
            if relative not in kept:
                kept[relative] = _called(self._imports_in(file, "".join(self._texts.of(file)).replace("\r\n", "\n")), old)
        importing = files_importing(PurePosixPath(declared).suffix)
        # By each file imported from, the files still to be found to import it.
        waiting = {file: {each for reference in references for each in self.import_roots.files_of(reference, file)} for file, references in kept.items() if PurePosixPath(file).suffix in importing}
        importers, passing, asked = [], {declared}, [declared]
        while asked:
            imported = asked.pop()
            for file in [file for file, sources in waiting.items() if imported in sources and file != declared]:
                importers.append(file)
                if file not in passing and self._passes_on(file, old, imported):
                    passing.add(file)
                    asked.append(file)
        return sorted(set(importers)), passing

    def _passes_on(self, file: str, name: str, imported: str) -> bool:
        """Whether file, one that imports the class called name from imported, has it under that name, so a file that
        imports it from this one gets the same class. The text of a Python file that imports one class of the name, by a
        `from` import and as no other name, says so; any other is read whole, which takes 10 ms a file."""
        path = self._root / file
        text = self.text_of(path)
        if path.suffix == ".py" and [each.name for each in _called(self.imports_in(path), name)] == [name] and not re.search(rf"\b{re.escape(name)}\s+as\b", text):
            importing = ScriptImports(text).lines_importing(name, path)
            before = "".join(text.splitlines(keepends=True)[: min(importing, default=0)])
            # One in a text of several lines, such as the code a spec writes to a file, is no import of this file.
            if not any(before.count(quotes) % 2 for quotes in ('"""', "'''")):
                return bool(importing)
        return self.names_in(path).passes_on(name, {imported})

    def files_declaring(self, name: str) -> list[str]:
        """Each code file of the class's languages, the specs and the tests left out, whose text declares a class or
        another type called name at its top level, by its path from the project: a graph opened by names holds no class
        of a file nothing opened, so the text says it (card 73f62b9364a9)."""
        if self.clean_engineering is None:
            return []
        declaring = re.compile(rf"^(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?(?:class|interface|enum|type)\s+{re.escape(name)}(?![\w$])", re.MULTILINE)
        reads = self.clean_engineering.reading.may_read
        return sorted(self.relative(path) for path, text in self.code_texts() if name in text and not _TEST_FILE.search(path.stem) and declaring.search(text) and reads([path]))

    def imports_called(self, old: str) -> dict[str, list[ClassReference]]:
        """The imports called old, and the star imports, each production file and each spec writes, as the reads of the
        code and of the specs keep them, by file."""
        if self.clean_engineering is None:
            return {}
        in_graph = self.clean_engineering.reading.in_graph
        kept: dict[str, list[ClassReference]] = {}
        for folder in folders_of(in_graph):
            by_file = folder.get_fact(_IMPORTED_BY_FILE) if folder.has_fact(_IMPORTED_BY_FILE) else {}
            for file, references in (by_file or {}).items():
                kept[file] = _called(references, old)
        root = in_graph.root
        outside = root.get_fact(_IMPORTED_OUTSIDE) if root is not None and root.has_fact(_IMPORTED_OUTSIDE) else {}
        for file, held in (outside or {}).items():
            kept.setdefault(file, _called(held.get("classes", []), old))
        # A graph opened by names keeps the imports of the files it has read alone: the others say theirs themselves.
        for file in self._unread_where(lambda text: old in text or _IMPORTS_ALL.search(text) is not None, old, f"{IMPORTED}{old}", f"{IMPORTED}*"):
            kept[self.relative(file)] = _called(self.imports_in(file), old)
        for practice in self._persisted_on.practices.opened.values():
            for spec in practice.reading.in_graph.nodes(_SPEC):
                if spec.has_fact(_IMPORTED_BY_SPEC):
                    kept.setdefault(spec.source.file, _called(spec.get_fact(_IMPORTED_BY_SPEC), old))
        return {file: references for file, references in kept.items() if references}

    def imports_in(self, file: Path) -> list[ClassReference]:
        """Each class file's code imports, as the text an edit searches says it."""
        return self._imports_in(file, self.text_of(file))

    def _imports_in(self, file: Path, text: str) -> list[ClassReference]:
        kept = _PYTHON_IMPORTS if file.suffix == ".py" else self._script_imports
        return kept.of(file, self._root, text, lambda: ScriptImports(text).class_references(file, self._root))

    def imports_written(self, file: str) -> None:
        """Keep what file, by its path from the project, imports once an edit wrote an import in it."""
        if self.clean_engineering is not None:
            self.clean_engineering.reading.code_index.imports_written(file, "".join(self._texts.of(self._root / file)))

    ## a member's callers

    def callers_of(self, member: "Node", name: str = "") -> "MemberCallers | None":
        """Where code calls or reads member, one of the class's members, or an override of it, on an object of the class,
        and where the code does not say whether it does (*MemberCallers*), found to call it name; none when the graph
        reads no code."""
        # Reading code imports this practice's model, so it is imported once the model is.
        from cdd_guidance.practices.clean_engineering.model.member_callers import MemberCallers

        return MemberCallers(self, member, name) if self.code_index is not None else None

    def files_naming_member(self, name: str, declaring: "Iterable[Node]") -> list[Path]:
        """Each file of the class's languages whose text names a member called name on an object, and those that declare
        the class, whose text an edit before this one may not have written yet, or one of declaring: of the files the
        graph's names say use name (``files_using``) and those its edges to one of declaring lead from."""
        named = re.compile(rf"\.\s*{re.escape(name)}(?![\w$])")
        declaring = list(declaring)
        own = {*(self._root / self._places[format].file for format in self.code_formats), *(self._root / each.source.file for each in declaring)}
        linked = {self.file_at(edge.parent.source.file) for each in declaring for edge in self.edges_to(each) if edge.parent.source is not None and edge.parent.source.file}
        asked = [*own, *linked, *self.files_using(name)]
        return [path for path in dict.fromkeys(asked) if path in own or path.is_file() and name in (text := self.text_of(path)) and named.search(text)]

    def files_giving_argument(self, field: str, classes: set[str]) -> list[Path]:
        """Each file that may give field, of one of classes, its value by name: one that writes `name=` and names one of
        the classes, or copies an object with other values (`replace(line, price=3)`)."""
        giving = re.compile(rf"\b{re.escape(field)}\s*=(?!=)")
        built = re.compile(rf"\b(?:{'|'.join(map(re.escape, sorted(classes)))}|_replace|(?:dataclasses|copy)\b[^\n]*\breplace)\b|\b(?:dataclasses|copy)\.replace\b")
        asked = self.files_using(*classes, "replace", "_replace")
        return [path for path in asked if field in (text := self.text_of(path)) and giving.search(text) and built.search(text)]

    def files_using(self, *names: str) -> list[Path]:
        """Each code file of the class's languages whose code uses one of names, as the graph keeps the names each file
        uses (``PracticeReading.names_in_text``): called, written after a dot, written with a capital, or imported. A
        graph opened by names lists them for every file it has not read once (``GraphReads.list_every_name``), as the
        session's warm read does, and for each file it read from the first ask on, a refresh searching again the files it
        reads (``GraphReading.refresh_begins``); one read whole searches again only the files changed since it asked.
        Searching the text of every file of the project for each rename read 10,638 files from disk, 6.3 s of an
        after-edit check on this repository (card bdf717056bba)."""
        practice = self.clean_engineering
        if practice is None or not names:
            return []
        reading, asked = practice.reading, frozenset(names)
        suffixes = self._suffixes
        if not self.is_opened_by_names:
            return [path for path in self._code_files if reading.names_in_text.uses(path, asked)]
        self._persisted_on.reads.list_every_name()
        manifest = self._persisted_on.manifest
        if manifest is not None:
            reading.names_in_text.keep_each(manifest.project / name for name in manifest.file_key.names if PurePosixPath(name).suffix in suffixes)
        return [path for path in reading.names_in_text.files_using(*asked) if path.suffix in suffixes and path.is_file()]

    @cached_property
    def _suffixes(self) -> set[str]:
        """The endings of the files that may import from one that declares the class."""
        return {suffix for place in self.code_places.values() for suffix in files_importing(PurePosixPath(place.file).suffix)}

    @property
    def code(self) -> "CodeApart | CodeHeld":
        """The code to ask whose member a line names: the graph's, or, of a graph opened by names, which holds only the
        files its calls opened, a graph of its own that reads the files asked of it."""
        # Reading code imports this practice's model, so it is imported once the model is.
        from cdd_guidance.practices.clean_engineering.reading.code_apart import CodeApart, CodeHeld

        if self.is_opened_by_names and self.clean_engineering is not None:
            self._persisted_on.file_texts.write_held()
            return CodeApart(self.clean_engineering.reading, self.nodes_of)
        return CodeHeld(self.code_index, self.nodes_of)

    def read(self, files: Iterable[Path]) -> bool:
        """Have a graph opened by names read each of files it has not read; whether there was one."""
        unread = [path for path in dict.fromkeys(files) if self._is_unread(path)]
        self._persisted_on.reads.open_files(unread)
        return any(not self._is_unread(path) for path in unread)

    def files_followed(self, file: Path, names: set[str], has_read: "Callable[[Path], bool] | None" = None) -> list[Path]:
        """Each file not read yet that file, one of the code, imports one of names from, which may pass it on from
        another (`from shop import Order`), or the type of one, as its code says it: in a type hint, in what the name
        is given, or in what an operation of that name answers. has_read says which files are read, the graph's own unless
        another reads them (``code``)."""
        if not self._persisted_on.reads.opened_by_names:
            return []
        typed = (next(filter(None, found.group("hint", "given", "answered")), "") for found in TYPED.finditer(self.text_of(file)) if found.group("name") in names)
        words = {*names, *(word for said in typed for word in WORD.findall(said))}
        imports = ScriptImports(self.text_of(file))
        # What one imported under another name is called where it is declared.
        words |= {imported.name for name, imported in imports.renamed_on_import(file, self._root).items() if name in words}
        references = self.imports_in(file)
        relative = self.relative(file)
        found = [self._root / each for reference in references if words & {reference.name, *reference.names()} for each in self.import_roots.files_of(reference, relative)]
        return [path for path in dict.fromkeys(found) if path.is_file() and (self._is_unread(path) if has_read is None else not has_read(path))]

    def edges_to(self, member: "Node") -> "Iterator[Edge]":
        """Each edge of a graph's, from any practice, that reaches member."""
        for practice in self._persisted_on.practices.opened.values():
            yield from practice.reading.in_graph.edge_index.reaching(member)

    def edges_from(self, declared: "Node") -> "Iterable[Edge]":
        """Each edge of its own practice's graph that leaves declared."""
        return declared.practice.reading.in_graph.edge_index.leaving(declared)

    def extended_by(self, declared: "Node") -> "list[Node]":
        """The classes declared, a class of the code, extends."""
        return [edge.child for edge in declared.graph.edges.from_parent("baseClass", declared)]

    def files_meaning(self, old: str, named: dict[Path, set[int]]) -> set[Path]:
        """Each code file in which old means the class: the one that declares it, each that imports it from there, and
        each of named."""
        declared = [self._places[format].file for format in self.code_formats]
        importers = (importer for file in declared for importer in self._importers(old, file, named)[0])
        return {*(self._root / file for file in (*declared, *importers)), *named}

    def brings_in(self, file: Path, name: str) -> bool:
        """Whether file's code declares a class called name, or imports one by that name, which the caller knows to be
        another's: an import from a module called as the class's own, which leads to no file of the project, may be
        this one's."""
        text = self.text_of(file)
        imported = self.imports_in(file)
        return re.search(rf"\b(?:class|interface|enum|struct|record|type)\s+{re.escape(name)}\b", text) is not None or any(reference.name == name and not self._may_be_own(reference, self.relative(file)) for reference in imported)

    def imports_another(self, file: Path, name: str) -> bool:
        """Whether file's code imports the class called name from a file of the project that neither declares this one
        nor passes it on."""
        text, relative = self.text_of(file), self.relative(file)
        if name not in text or not Format.from_extension(file.suffix).is_code:
            return False
        sources = [each for reference in self.imports_in(file) if reference.name == name for each in self.import_roots.files_of(reference, relative)]
        own = {place.file for place in self.code_places.values()}
        return any((self._root / each).is_file() for each in sources) and not any(each in own or self._passes_on_own(each, name) for each in sources)

    def _passes_on_own(self, file: str, name: str) -> bool:
        return any(file in self.importers_of(name, place.file)[1] for place in self.code_places.values())

    def _may_be_own(self, reference: ClassReference, importer: str) -> bool:
        """Whether reference, an import in importer, names a module called as one that declares the class, and no file
        of the project is found to be it."""
        own = {module_name(place.file) for place in self.code_places.values()}
        return module_name(f"{reference.source}.py") in own and not any((self._root / each).is_file() for each in self.import_roots.files_of(reference, importer))

    def importers_of(self, name: str, declared: str) -> tuple[list[str], set[str]]:
        """Each file whose imports bring in the class the file declared declares as name, and those passing it on: of a
        graph opened by names, the imports of the files it has not read are read from their text (``imports_called``)."""
        return self._importers(name, declared, {})

    ## the class's other cards

    def other_cards(self, name: str, member: str = "") -> list[str]:
        """Each line of a model document that cards the class called name besides the card the graph holds, which every
        edit of the class writes, as `work/.context/job-model.md line 8: + run(): None`: the line of member there, when
        one is asked for and the card lists it, else the card's heading. A module's documents may card a class twice."""
        heading = re.compile(rf"#+\s+\**{re.escape(name)}(?![\w$])")
        named = re.compile(rf"\s*(?:[-*]\s+)?[+#~-]?\s*(?:<<[^>]*>>\s*)?{re.escape(member)}\s*[:(]")
        found = []
        for path in self._model_documents:
            lines, is_card = self.document_lines(path), False
            for at, line in enumerate(lines, 1):
                if line.startswith("#"):
                    is_card = heading.match(line) is not None and self._is_another_card(path, at, name)
                if is_card and (named.match(line) if member else line.startswith("#")):
                    found.append(f"{self.relative(path)} line {at}: {line.strip()}")
        return found

    def listed_above_sections(self, member: str = "") -> list[str]:
        """Each line of the class's own card that writes member, or any member when none is asked for, with no `------`
        above it, as `work/.context/job-model.md line 4: + run(): None`: a card lists its members under that line, so
        these are read as none, and no edit writes them. The constructor is never one: a card writes it above that line."""
        place = self.card
        if place is None:
            return []
        found = []
        for at, line in enumerate(self.document_lines(self.file_at(place.file))[place.line : place.end_line or None], place.line + 1):
            listed = _LISTED.match(line)
            if line.startswith("#") or _SECTIONS.match(line):
                break
            if listed is not None and listed["name"] != self._node.name and listed["name"] == (member or listed["name"]):
                found.append(f"{place.file} line {at}: {line.strip()}")
        return found

    def _is_another_card(self, path: Path, at: int, name: str) -> bool:
        """Whether the card headed at that line of path, for a class called name, is the class's and not one the graph
        holds: a card it holds, any of a class's cards in its module's model documents (``Node.all_places``), is this
        class's own, or another class's of that name, and so is one in a module whose own code declares another class
        of that name."""
        relative, places = self.relative(path), [*self._places.values()]
        nodes = (node for practice in self._persisted_on.practices.opened.values() for node in practice.reading.in_graph.nodes())
        if any(place.file == relative and place.line == at for places in (places, *([place for _, place in node.all_places] for node in nodes)) for place in places):
            return False
        declaring = re.compile(rf"\b(?:class|interface|enum|struct|record)\s+{re.escape(name)}\b")
        own = {self._root / place.file for place in places}
        beside = [file for file in path.parent.parent.glob("*.*") if Format.from_extension(file.suffix).is_code and file not in own]
        return not any(declaring.search(self.text_of(file)) for file in beside)

    @property
    def _model_documents(self) -> list[Path]:
        """The model documents of each module the class is written in, the folder it is in and those around it."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import MODEL_DOCUMENT_ENDING

        around = dict.fromkeys(folder for place in self._places.values() for folder in (self._root / place.file).parents if folder.is_relative_to(self._root))
        return [path for folder in around for path in sorted((folder / ".context").glob(f"*{MODEL_DOCUMENT_ENDING}"))]

    @cached_property
    def every_model_document(self) -> list[Path]:
        """Every model document a whole read of the graph reads."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import MODEL_DOCUMENT_ENDING

        return [path for path in GraphSources(self._persisted_on).files if path.name.endswith(MODEL_DOCUMENT_ENDING)]

    def documents_writing(self, writing: re.Pattern[str]) -> list[Path]:
        """Every markdown document of the project, whether a practice reads it or not, whose text writing finds."""
        with WALKS.walked_once():
            documents = scanned_files(self._root, {".md"}, entering_context=True)
        return [path for path in documents if writing.search(self.text_of(path))]

    @property
    def nodes_named(self) -> "list[Node]":
        """The class's node, and for a node of another practice a class of the code is, that class's."""
        return [self._node, *(edge.child for edge in self._persisted_on.edges.from_parent(_IS_A, self._node))]

    def nodes_carded_at(self, document: str, line: int) -> "list[Node]":
        """Every practice's nodes the graph holds whose card is headed at that line of document, by its path. Only a node
        written in document is asked where its card is: asking every node, which works out the format of each one's
        file, took 0.04 s of the rename of the class with the most arrows (card 80a52d31028f)."""
        nodes = (node for practice in self._persisted_on.practices.opened.values() for node in practice.reading.in_graph.nodes())
        return [node for node in nodes if _is_written_in(node, document) and (place := node.places.get("markdown")) is not None and (place.file, place.line) == (document, line)]

    @property
    def card(self) -> "Location | None":
        """Where the class's own card is; none for a class with no card."""
        return self._places.get("markdown")

    def classes_named(self, name: str) -> "list[Node]":
        """Every class of the code or of a card called name."""
        return self.code_index.classes_named(name) if self.code_index is not None else []

    def classes_called(self, name: str) -> "list[Node]":
        """Every class of the code or of a card called name, a graph opened by names having read the files that declare
        one."""
        self.read(self.file_at(file) for file in self.files_declaring(name)) if self.is_opened_by_names else None
        return self.classes_named(name)

    def classes_it_is(self, node: "Node") -> "list[Node]":
        """The class of the code or of a card that node, of another practice, is."""
        return [edge.child for edge in self._persisted_on.edges.from_parent(_IS_A, node)]

    def cards_read(self, headed: "set[tuple[Path, int]]") -> None:
        """Have a graph opened by names read each document of headed, the headings of cards by document and line, with the
        code that declares the classes these card. They are read together, since each read renews the links of every file
        that reaches what it read."""
        documents = sorted({document for document, _line in headed})
        if self.clean_engineering is None:
            self.read(documents)
        if self.clean_engineering is None:
            return
        code: list[Path] = []
        for document in documents:
            lines = self.document_lines(document)
            carded = {word for at in (line for each, line in headed if each == document) for word in WORD.findall(lines[at - 1])[:1]}
            code += self.clean_engineering.reading.code_of_cards(document.parent.parent, {Name(each).kebab for each in carded})
        self.read([*documents, *code])

    def document_lines(self, path: Path) -> list[str]:
        """The lines of the document or other file at path, as the graph's edits leave them, a batch's still held among
        them; as the file holds them when another hand changed it since, or it is no text the graph reads."""
        try:
            return self._texts.of(path)
        except (FileChangedOutside, UnicodeDecodeError):
            return self.text_of(path).splitlines(keepends=True)

    ## the files that may name a member

    @cached_property
    def _code_files(self) -> list[Path]:
        """Every file that may import from one that declares the class: each of its languages a whole read of the graph
        reads, and each that no read does, such as a script in `.mjs`."""
        suffixes = self._suffixes
        read = [path for path in GraphSources(self._persisted_on).files if path.suffix in suffixes]
        with WALKS.walked_once():
            unread = scanned_files(self._root, suffixes & _READ_BY_NONE) if suffixes & _READ_BY_NONE else []
        return list(dict.fromkeys([*read, *unread]))

    def code_texts(self) -> Iterator[tuple[Path, str]]:
        """Each file of the class's languages with its text."""
        return ((path, self.text_of(path)) for path in self._code_files)

    @property
    def is_opened_by_names(self) -> bool:
        return self._persisted_on.reads.opened_by_names

    def text_of(self, path: Path) -> str:
        if path not in self._searched:
            self._searched[path] = searched_text(path)
        return self._searched[path]

    def has_read(self, path: Path) -> bool:
        """Whether the graph holds what path's code declares and calls."""
        return not self._is_unread(path)

    def _is_unread(self, path: Path) -> bool:
        """Whether the graph was opened by names and has not read path: such a graph holds only the files its calls
        opened, so a rename that asks the graph alone leaves every other file with the old name (card e8ba6f4fecb3)."""
        reads = self._persisted_on.reads
        return reads.opened_by_names and not reads.has_read(path)

    def _unread_where(self, is_asked: Callable[[str], bool], *names: str) -> list[Path]:
        """Each file of the class's languages not read yet that uses one of names (``files_using``) and whose text
        is_asked says yes to."""
        if not self._persisted_on.reads.opened_by_names:
            return []
        return [path for path in self.files_using(*names) if self._is_unread(path) and is_asked(self.text_of(path))]

    def _unimported_read(self, name: str) -> None:
        """Have a graph opened by names read each file whose code names the class called name and imports nothing of
        that name, since only the graph's links say whether it means this class. A file that writes the name only in its
        comments or strings is left unread: a read links it to no class, and the rename leaves those words as they are.
        Reading them took 0.4 s of a rename's check, and 1.0 s more once the rename's own imports were written and the
        name stood only in strings (card 70f94bcaf3b0)."""
        self.read(path for path in self._unread_where(_naming(name), name, f"{IMPORTED}{name}") if not _called(self.imports_in(path), name) and self.names_in(path).names_as_code(name))

    def declaring_files_read(self, folder: str, name: str) -> None:
        """Have a graph opened by names read each code file under folder, by its path from the project, whose text
        declares a class called name and which it has not read, so a card added for that class finds it."""
        declaring = re.compile(rf"\b(?:class|interface|enum|struct|record)\s+{re.escape(name)}\b")
        under = [path for path in GraphSources(self._persisted_on).files if Format.from_extension(path.suffix).is_code and path.is_relative_to(self._root / folder)]
        self.read(path for path in under if name in (text := self.text_of(path)) and declaring.search(text))

    def importing_files(self) -> set[Path]:
        """Each file that imports the class, or one passing it on, from a file of its languages that declares it."""
        declared = [self._places[format].file for format in self.code_formats]
        return {self._root / importer for file in declared for importer in self._importers(self._node.name, file, {})[0]}

    def nodes_of(self, relative: str) -> "list[Node]":
        """Every practice's nodes written in the file at relative, from the project's folder."""
        named = (node for practice in self._persisted_on.practices.opened.values() for node in practice.reading.in_graph.naming_lines_of(relative))
        return [node for node in named if node.source is not None and node.source.file == relative and node.source.start_line]

    def callers_renamed(self, callers: "MemberCallers | None", old: str, new: str) -> list[str]:
        """Write new in place of old at each of callers, every other character of every file as it was; answer each file
        written that the graph has read, by its path from the project, for it to read again once the edit is written:
        read before the member has its new name everywhere, a call of it would be a call of nothing. A place on the line that declares the member, whose
        own name is written by now, is as many characters on as the new name is longer."""
        shift = len(new) - len(old)
        written = {}
        named = re.compile(rf"{re.escape(old)}(?![\w$])")
        for file, places in callers.places.items() if callers is not None else ():
            held = self._texts.of(file)
            now = [place if named.match(held[place.line - 1], place.column) else CodePlace(place.line, place.column + shift) for place in places]
            written[file] = CodeNames(held, self.relative(file), self._root).written(now, old, new)
        return [self.relative(file) for file in self._put(written)]

    ## the files written and read again

    def names_in(self, file: Path) -> CodeNames:
        """The names file's code writes, as its language reads them."""
        from cdd_guidance.practices.clean_engineering.model.python.python_names import PythonNames

        lines, kept = self.lines_now(file), self._names_read.get(file)
        if kept is None or kept.lines != lines:
            read = PythonNames if file.suffix == ".py" else CodeNames
            kept = self._names_read[file] = read(lines, self.relative(file), self._root, self.import_roots)
        return kept

    def lines_now(self, file: Path) -> list[str]:
        """The lines of file, read again by the graph when a hand, or another chat, changed it since: a file that only
        may name the class holds no edit to keep apart. One that declares it is refused, as its own edit is."""
        try:
            return self._texts.of(file)
        except FileChangedOutside:
            if file in {self._root / place.file for place in self._places.values()}:
                raise
            self._persisted_on.reads.refresh([str(file)], checks=False)
            return self._texts.of(file)

    def _put(self, written: dict[Path, list[str]]) -> list[Path]:
        """Write each file whose lines changed, keeping each line written (``lines_written``), and answer those the graph
        has read, each on disk."""
        changed = [file for file, lines in written.items() if lines != self._texts.of(file)]
        for file in changed:
            was = self._texts.of(file)
            kept = self.lines_written.setdefault(self.relative(file), {})
            for at, (before, now) in enumerate(zip(was, written[file]), 1):
                if before != now:
                    kept[at] = (kept.get(at, (before, now))[0], now)
            self._texts.write(file, written[file])
        # The names a later rename of the same edit finds the files by (``files_using``), as the files say them now.
        if changed and self.clean_engineering is not None:
            for file in changed:
                self.clean_engineering.reading.names_in_text.search_written(file, "".join(written[file]))
        read = [file for file in changed if self.has_read(file)]
        if read:
            self._texts.write_held()
        return read

    def relative(self, file: Path) -> str:
        """The file's path from the project."""
        return file.relative_to(self._root).as_posix()

    @property
    def root(self) -> Path:
        return self._root

    @cached_property
    def import_roots(self) -> ImportRoots:
        """The folders the project's imports are read from, as they stand before the edit this answers for."""
        return ImportRoots(self._root)

    def file_at(self, relative: str) -> Path:
        return self._root / relative

    @property
    def texts(self) -> Any:
        """The texts of the graph's files, as its edits write them."""
        return self._texts

    @property
    def clean_engineering(self) -> Any:
        """Clean Engineering's practice on the graph, whose reading links the calls; none when it is not open."""
        return self._persisted_on.practices.opened.get(_CLEAN_ENGINEERING)

    @property
    def code_index(self) -> "CodeIndex | None":
        return self.clean_engineering.reading.code_index if self.clean_engineering is not None else None

    def classes_extended(self, declared: Node) -> list[Node]:
        """Each class declared extends, at any depth, nearest first, as the graph's edges from its code say; a graph
        opened by names first reads the files the code of each imports its bases from. The one walk up the classes a
        member edit asks (card adbdfb982e64)."""
        found: list["Node"] = []
        waiting = [declared]
        while waiting:
            each = waiting.pop(0)
            self._bases_read(each)
            for base in self.extended_by(each):
                if base is not declared and base not in found:
                    found.append(base)
                    waiting.append(base)
        return found

    def classes_extending(self, declared: Node) -> list[Node]:
        """Each class that extends declared, at any depth, nearest first, as the graph's edges to it from their code
        say; a graph opened by names first reads the files that may declare one (``files_bringing_in``). The one walk
        down the classes a member edit asks (card adbdfb982e64)."""
        found = [declared]
        for each in found:
            if self.is_opened_by_names:
                self.read(self.files_may_extend(each))
            found += [edge.parent for edge in self.edges_to(each) if edge.kind == "baseClass" and edge.parent not in found]
        return found[1:]

    def _bases_read(self, declared: "Node") -> None:
        """Have a graph opened by names read the files the code of declared imports its bases from."""
        written = {str(base).split("[")[0].split("<")[0].strip().rsplit(".", 1)[-1] for base in declared.get_fact("bases") or []} if declared.has_fact("bases") else set()
        code = [place.file for format, place in declared.places.items() if Format(format).is_code]
        if written and code:
            self.read(path for file in code for path in self.files_followed(self.root / file, written))

    def files_may_extend(self, declared: Node) -> list[Path]:
        """The files that bring in the class declared is (``files_bringing_in``) and may declare a class extending it:
        each declaring it, each writing a class heading that names it among its bases, and each bringing it in under
        another name. A file that only uses the class, as every story test of it does, is left unread: a story test read
        makes Stories read it and the story map beside it, 9 s of an ooad-class.new_member of 10 s (card 6016e7e26b03).
        A heading written in a string of Python, as a test's example code is, declares no class, so it is left unread
        too: a story test whose example code extends ChangeLog was read for a new_member of ChangeLog, 18 s of 19 s.
        Each file such a class imports it through, such as a package's `__init__.py`, is read as well, since the class is
        linked to it only once that file is (card 51bc5006f2d4)."""
        declaring = {self._root / place.file for format, place in declared.places.items() if Format(format).is_code}
        may_extend = _may_extend(declared.name)
        extending = [path for path in self.files_bringing_in(declared) if path in declaring or self._may_extend_in(path, may_extend)]
        return [*extending, *self._passed_through([path for path in extending if path not in declaring], declared.name)]

    def _passed_through(self, files: list[Path], name: str) -> list[Path]:
        """Each file not read yet that one of files imports the class called name through, and each that one imports it
        through in turn."""
        found: list[Path] = []
        asked = list(files)
        while asked:
            for path in self.files_followed(asked.pop(), {name}):
                if path not in found and path not in files:
                    found.append(path)
                    asked.append(path)
        return found

    def _may_extend_in(self, path: Path, may_extend: Callable[[str], bool]) -> bool:
        """Whether the code of the file at path may declare a class extending the one may_extend looks for: its text,
        and of a Python file its text with every string and comment blanked, which is worked out only for a text that
        names a heading at all."""
        text = self.text_of(path)
        if not may_extend(text):
            return False
        return path.suffix != ".py" or may_extend("".join(python_code(text.splitlines(keepends=True))))

    def files_bringing_in(self, declared: Node) -> list[Path]:
        """Each code file that declares the class declared is, and each whose imports bring it in from that file, or
        from one that passes it on under its name: the files a class extending it can be declared in, found by what
        each imports and never by the class's name written in a comment or a string (card b0935af8c9d9)."""
        files: list[str] = []
        for format, place in declared.places.items():
            if Format(format).is_code:
                files += [place.file, *self._importers(declared.name, place.file, {})[0]]
        return [self._root / file for file in dict.fromkeys(files)]


def _called(references: Iterable, name: str) -> list[ClassReference]:
    """The references, each kept as a pair of the module and the name, that bring in name, or every name by a star."""
    return [reference for reference in (ClassReference(*each) for each in references) if reference.name in (name, STAR)]


def _may_extend(name: str) -> Callable[[str], bool]:
    """Whether a text may declare a class extending name: a class or interface heading that names it before the heading
    ends, as `class Runner(Counter):` and `class Runner extends Counter {` do, or an import of it under another name,
    whose headings name it by that name."""
    heading = re.compile(rf"(?<![\w$])(?:class|interface)\s+[\w$]+[^:{{;]*?(?<![\w$]){re.escape(name)}(?![\w$])")
    renamed = re.compile(rf"(?<![\w$]){re.escape(name)}\s+as\s+[\w$]")
    return lambda text: name in text and (heading.search(text) is not None or renamed.search(text) is not None)


def _naming(name: str) -> Callable[[str], bool]:
    """Whether a text writes name as a word of its own. The plain search for its letters comes first: it rules out nearly
    every file in a hundredth of the time the word takes to look for."""
    word = re.compile(rf"(?<![\w$]){re.escape(name)}(?![\w$])")
    return lambda text: name in text and word.search(text) is not None


def _is_written_in(node: "Node", document: str) -> bool:
    """Whether document, a path from the project, is the file node is read from or one it is written in besides, read
    from its facts alone (``Node.places``)."""
    return node.source_file == document or any(place and place[0] == document for place in (node.data.get(WRITTEN_IN_FACT) or {}).values())
