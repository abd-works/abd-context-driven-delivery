"""One read of the code into Clean Engineering's graph: the files it parses, the folders it takes, and the class nodes
it adds and links, each class a model document describes joined to the code's node of that class, or added on its own
while no code declares it. The practice makes one for each
read (``GraphReading.read_working_copy``), so nothing one read finds stays on the practice for the next."""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.agent_tools.progress import report_progress
from harness.annotations.name import Name
from harness.graph.file_lines import text_at
from harness.graph.kept_scans import KeptScans
from harness.graph.skipped_folders import skips_folder
from harness.graph.edge import NAMED_ON_FACT
from harness.graph.file_node import HOLDS
from harness.graph.fidelities_disagree import FidelitiesDisagree
from harness.graph.location import Location
from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.markdown.format import Format
from harness.graph.schema_conformance import EXEMPT_FACT
from harness.process.whole_path import whole_path
from harness.whiteboard import UnreadableBoard

from cdd_guidance.practices.clean_engineering.model.base_class_model import (
    MODEL_DOCUMENT_ENDING,
    Module,
    OoadClass,
    UnreadableSource,
)
from cdd_guidance.practices.clean_engineering.model.code_class_model import CodeCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.reading.call_links import FIELD_RELATIONSHIPS
from cdd_guidance.practices.clean_engineering.reading.code_file import REACHED_FACT, THROUGH_FACT
from cdd_guidance.practices.clean_engineering.reading.document_cards import CARD_READ_FACT
from cdd_guidance.practices.clean_engineering.reading.kept_reads import text_digest
from cdd_guidance.practices.clean_engineering.model.concept import GROUPS, Concept
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.code_names import unclosed_bracket
from cdd_guidance.practices.clean_engineering.model.source_facts import CONSTRUCTOR_NAMES
from cdd_guidance.practices.clean_engineering.reading.folder_facts import FOLDER_TYPES, folders_of
from cdd_guidance.practices.clean_engineering.reading.relinked_files import RelinkedFiles
from cdd_guidance.practices.clean_engineering.measures.read_facts import DESCRIBED_FACT
from cdd_guidance.practices.clean_engineering.model.module_context_files import CARD_NAME, ModuleContext, internal_notes_in
from cdd_guidance.practices.source_code import SCRIPT_SUFFIXES, ScriptImports

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Node
    from harness.graph.load_scope import LoadScope

    from cdd_guidance.practices.clean_engineering.reading.graph_reading import GraphReading
    from cdd_guidance.practices.clean_engineering.model.property import Property
    from cdd_guidance.practices.source_code import ClassReference

# The fact a folder's module or package keeps: whether any of its source is production code.
PRODUCTION_FACT = "holds_production_code"
# The files a folder keeps beside its source code, by name: documents, templates, data. A README, which only says
# what the folder holds, and a hidden file are left out.
OTHER_FILES_FACT = "keeps_other_files"
_README = "readme"
# The module card a Module is read from, by its path from the source root: the node sits at its folder, and the card
# is the file whose text its facts and its rules come from.
CARD_FACT = "described_in"
# The classes a folder's production files import, kept on its node by each file's path from the source root.
IMPORTED_CLASSES_BY_FILE = "imported_classes_by_file"
# The folder fact that keeps the folders or modules each production file imports, by the file's path, which the folder
# depends on (``CodeFolders.link``).
IMPORTED_FOLDERS_BY_FILE = "imported_folders_by_file"
# The classes each production file no folder read holds imports, kept on the practice's root by the file's path from the
# source root, with the module that holds the file: the files an edited-file scope leaves out, and the files in no
# folder, such as a script at the project's root.
OUTSIDE_FACT = "imported_classes_outside"
# The type of the node that stands for a source file that does not parse, and the fact that keeps the reason: such a file
# has no class of its own, so what a rule finds of it names the file itself.
UNREADABLE_SOURCE, DOES_NOT_PARSE = "UnreadableSource", "does_not_parse"
# What each public source file of a folder said of itself when a read last parsed it, kept on the folder's node by the
# file's name and saved with the graph: the digest of the text parsed, the internal design notes its documentation
# carries (``internal_notes_in``), and the reason it does not parse, when it does not. A folder's facts count every public
# file in it, so a refresh of one file parsed each of its siblings again, about 1.3 s of each one-file refresh of this
# repository (#187), and the first refresh after a start still did (card 4cf85933af2c); a sibling is parsed again only
# when its text is no longer the text parsed. The text, not the file's modification time and size, says so: an edit made
# while a read parsed the file, or one of the same size within the time the file system can tell apart, leaves both as
# they were.
PUBLIC_SOURCES_READ = "public_sources_read"
SOURCE_DIGEST, SOURCE_NOTES, UNREADABLE_REASON = "digest", "internal_notes", "reason"
# The digest of the text each code file was last parsed from, test and example code included, kept by the file's path
# from the source root on the folder that holds it, the practice's root for a file in no folder read, and saved with the
# graph: a reader that works something out from a file's text, as the TDD overlay walks each test file, does it again
# only when the text is no longer the one the file's nodes were read from (card 9b2cfd0d65ad).
PARSED_TEXTS = "parsed_texts"
# How many public source files of a folder no read has taken yet, on a graph opened by names: its count of public files
# (``public_source_files``) and what they document leave them out until the folder is opened.
PUBLIC_SOURCES_NOT_READ = "public_sources_not_read"
# The fidelities a class is read at, by name: model while none of its operations has a body, code once one has.
MODEL_FIDELITY, CODE_FIDELITY = "model", "code"
# A name a type hint writes, as the code spells an identifier: each is resolved by the file the hint is written in.
_HINT_NAME = re.compile(r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*")
# The edges link_types links from a member to the classes its type names, and the members that have them.
_TYPE_EDGES = ("hasType", "returns")
_TYPED_MEMBERS = ("Property", "Operation", "Parameter")
# The facts a relationship read from a field keeps of how it was read, which one a person wrote does not keep.
_READ_FACTS = (REACHED_FACT, THROUGH_FACT)


# Source files are UTF-8; a byte-order mark an editor put first is read as the file's start, not as its first character.
SOURCE_ENCODING = "utf-8-sig"

class CodeRead:
    """One read of the code into the practice's graph: the files it parses, the module each parses into, and the files
    that do not parse, with the reason. Made for each read, so nothing one read finds stays on the practice for the
    next. It holds the folders the read takes and the class nodes it adds."""

    def __init__(self, reading: "GraphReading", parsed: "dict[Path, Module | None] | None" = None) -> None:
        """parsed, when given, is what each file parsed into at the reads before this one of a graph that is made again at
        each (*CodeApart*), which this one keeps what it parses in; such a graph holds no documentation, and the imports
        of no file left out."""
        self._reading = reading
        self._root = Path(reading.in_graph.source_root)
        self._is_apart = parsed is not None
        report_progress("clean_engineering · folders")
        self._folders = CodeFolders(reading)
        # A file a call names in a folder no scan enters, such as a whiteboard in a `.context`, is no code a whole read reads.
        self._files = [file for file in reading.scope.source_files(self._root, reading.practice.formats.suffixes) if is_scanned(file.parent, self._root)]
        # The module of each file this read tried, by its resolved path; none for a file that does not parse.
        self._tried: dict[Path, Module | None] = {} if parsed is None else parsed
        self._modules: dict[Path, Module] = {}
        self._unreadable: dict[Path, str] = {}
        # Each file whose parse this read decides, by parsing it or by what was kept for it, so it is kept as one that
        # does not parse only as this read finds it.
        self._decided: set[Path] = set()
        # The digest of the text each file this read parsed was parsed from, by its resolved path (``PUBLIC_SOURCES_READ``).
        self._parsed_texts: dict[Path, str] = {}

    def read(self) -> None:
        """Parse the files, add the folders, classes, and members they hold, join or add each class a model document
        describes, then link the types and the folders."""
        self._parse()
        if not self._is_apart:
            self._record_public_sources()
            OutsideScope(self._reading, self._files).keep_imports()
        classes = ClassNodes(self._reading)
        self._folders.add()
        for file, module in self._modules.items():
            relative = file.relative_to(self._root).as_posix()
            folder = self._folders.take(relative, module)
            for cls in module.classes:
                classes.add(relative, folder, cls)
        DescribedClasses(self._reading, classes).add()
        self._folders.keep_parsed(self._parsed_now())
        # Every node the read adds is added now: the edges a refresh dropped into the nodes it read again reach the nodes
        # read under their identities again, so only the files whose node lost one link again.
        self._reading.in_graph.loading.carry_edges()
        # The files it links again are known (*RelinkedFiles*).
        self._reading.relinked_files = RelinkedFiles(self._reading, self._reading.relinked_files, classes.added)
        classes.link_types(self._reading.relinked_files)
        self._folders.link()
        self._folders.keep_unreadable({file.relative_to(self._root).as_posix(): self._unreadable.get(file) for file in self._decided | set(self._unreadable)})

    def _parsed_now(self) -> dict[str, str | None]:
        """The digest of the text each file this read parsed cleanly was parsed from, by its path from the source root,
        and none for each file it read that does not parse, cannot be read or is gone, so what was kept of it goes too: a
        digest says the file's nodes are of that text, and a file that does not parse has none of it (card aa3627b6db2e)."""
        parsed: dict[str, str | None] = {file.relative_to(self._root).as_posix(): self._clean_digest(file) for file in self._files if whole_path(file) in self._tried}
        named = self._reading.in_graph.loading.from_root([Path(file) for file in self._reading.graph.scope.named or []])
        parsed.update({relative: None for relative in named if relative not in parsed and not (self._root / relative).is_file()})
        return parsed

    def _clean_digest(self, file: Path) -> str | None:
        """The digest of the text file was parsed from when it parsed into a module with no reason against it; else none."""
        resolved = whole_path(file)
        if self._tried.get(resolved) is None or file in self._unreadable:
            return None
        return self._parsed_texts.get(resolved)

    def _parse(self) -> None:
        for index, file in enumerate(self._files, start=1):
            relative = file.relative_to(self._root).as_posix()
            report_progress(f"clean_engineering · classes · {index}/{len(self._files)} · {relative}")
            module = self._module_of(file)
            if module is not None:
                self._modules[file] = module

    def _module_of(self, file: Path) -> Module | None:
        """The file's module, parsed once in this read; none for a file that does not parse."""
        resolved = whole_path(file)
        self._decided.add(file)
        if resolved not in self._tried:
            self._tried[resolved] = self._parsed(file, resolved)
        return self._tried[resolved]

    def _parsed(self, file: Path, resolved: Path) -> Module | None:
        """The file's module, read by its language's class model from the practice's formats, with its source facts
        loaded. A file that does not parse is kept with the reason, so the source-parses rule reports it, a script with
        a bracket that has no other among them (``_note_unclosed``). A saved board
        is a drawing, not source: one that draws no module and no class, such as a Stories story map, is another
        practice's, and one that draws Clean Engineering's modules or classes draws the design the code is read for, so
        neither holds a module and neither is kept."""
        text = self._text_of(file)
        if text is None:
            return None
        self._parsed_texts[resolved] = text_digest(text).hex()
        self._keep_refreshed(file)
        self._note_unclosed(file, text)
        try:
            parsed = self._reading.practice.formats.for_file(file).parse(text)
        except UnreadableSource as unreadable:
            self._unreadable[file] = str(unreadable)
            return None
        except UnreadableBoard:
            return None
        if not isinstance(parsed, CodeCleanEngineeringModel):
            return None
        module = parsed.file_module()
        module.source_facts.load(file, self._root)
        return module

    def _keep_refreshed(self, file: Path) -> None:
        """Keep the text of file, a code file a refresh parses, among the code files kept for the graph, so the next
        refresh of it, once the file holds another text, works out what its members answered from this one
        (``GraphReading.refresh_begins``, card a3160cd96bba). A whole read keeps none: the texts of every code file of
        a large repository would all be held."""
        graph = self._reading.graph
        if graph is not None and graph.build.refreshing:
            self._reading.code_index.kept_files.file(file)

    def _note_unclosed(self, file: Path, text: str) -> None:
        """Keep text, a script's, as one its language cannot parse when a bracket of it has no other. What its model finds
        in it is kept too, since the model reads a script by its declarations and takes what it can: without the reason
        the file counted as checked and clean."""
        if file.suffix.lower() in SCRIPT_SUFFIXES and (line := unclosed_bracket(text.splitlines())):
            self._unreadable[file] = f"does not parse at line {line}: a bracket there has no other"

    def _text_of(self, file: Path) -> str | None:
        """The file's text, a byte-order mark read as its start and not as text; none for a file the disk cannot give,
        which is kept with the reason."""
        try:
            return text_at(file, encoding=SOURCE_ENCODING, errors="strict")
        except (OSError, UnicodeDecodeError) as error:
            self._unreadable[file] = f"cannot be read: {error}"
            return None

    def _record_public_sources(self) -> None:
        """Give each folder what its own public source files document: each one this read parsed, and each one an
        edited-file scope left out, as an earlier read kept it on the folder's node while the file holds the text that
        read parsed, else read now (``PUBLIC_SOURCES_READ``). A file that cannot be read counts as a file with no
        documentation and is kept nowhere, so the next read tries it again. On a graph opened by names, a file the graph
        has not read is not read now either, and the folder counts it as not read yet (``PUBLIC_SOURCES_NOT_READ``)."""
        for folder, directory, paths in self._folders.public_files():
            # Each file by its whole path, the folder's worked out once for the files listed in it (card 2f5349326f11).
            whole, before = whole_path(directory), self._folders.public_sources_read_before(folder, directory)
            read = {path.name: self._public_source_read(path, whole / path.name, before.get(path.name)) for path in paths if self._is_read(whole / path.name, before.get(path.name))}
            folder.source_facts.take_public_sources([source[SOURCE_NOTES] for source in read.values()])
            folder.set_fact(PUBLIC_SOURCES_READ, {name: source for name, source in read.items() if source[SOURCE_DIGEST]})
            folder.set_fact(PUBLIC_SOURCES_NOT_READ, len(paths) - len(read))

    def _is_read(self, resolved: Path, before: dict | None) -> bool:
        """Whether this read takes what the public file at resolved documents: always, but on a graph opened by names,
        where only a file this read parses, one an earlier read kept, or one the graph has read is; parsing every sibling
        of a file opened took 1.0 s of opening one file of harness/graph (card baf9af6cecfc)."""
        reads = self._reading.graph.reads
        return not reads.opened_by_names or resolved in self._tried or before is not None or reads.has_read(resolved)

    def _public_source_read(self, path: Path, resolved: Path, before: dict | None) -> dict:
        """What the public source file at path, resolved its whole path, says of itself: as before, what an earlier read
        kept, while the file holds the text that read parsed; else from this read's parse when it parsed the file, or
        read now, without the file's classes. A file that does not parse is kept on its folder with the reason either
        way."""
        self._decided.add(path)
        if before is not None and resolved not in self._tried and before[SOURCE_DIGEST] == _digest_of(resolved):
            if before[UNREADABLE_REASON] is not None:
                self._unreadable[path] = before[UNREADABLE_REASON]
            return before
        module = self._tried.get(resolved)
        documented = module.documentation if module is not None else "" if resolved in self._tried else self._documentation_read(path)
        return {SOURCE_DIGEST: self._parsed_texts.get(resolved), SOURCE_NOTES: internal_notes_in(documented), UNREADABLE_REASON: self._unreadable.get(path)}

    def _documentation_read(self, path: Path) -> str:
        """What the file at path documents, read by its language's class model; nothing for one that does not parse,
        which is kept with the reason."""
        text = self._text_of(path)
        if text is None:
            return ""
        self._parsed_texts[whole_path(path)] = text_digest(text).hex()
        self._note_unclosed(path, text)
        try:
            return self._reading.practice.formats.for_file(path).documentation_in(text)
        except UnreadableSource as unreadable:
            self._unreadable[path] = str(unreadable)
            return ""


def _digest_of(file: Path) -> str | None:
    """The digest of the text the file holds now, as a folder's node keeps it; none for a file the disk cannot give as
    text."""
    try:
        return text_digest(text_at(file, encoding=SOURCE_ENCODING, errors="strict")).hex()
    except (OSError, UnicodeDecodeError):
        return None


class FilesByFolder:
    """*FilesByFolder* keeps the files each scan of the working copy listed (*KeptScans*) by their folder, named from the
    source root, for as long as the scan lists the same files: a refresh asks which folders hold nothing read, and
    grouping two thousand files again for each took a thirtieth of a one-file refresh (card 2f5349326f11)."""

    def __init__(self) -> None:
        self._kept: dict[Path, tuple[tuple[Path, ...], dict[str, list[Path]]]] = {}

    def of(self, files: tuple[Path, ...], root: Path) -> dict[str, list[Path]]:
        """Files, as one scan lists them, by their folder's path from root."""
        if not files:
            return {}
        kept = self._kept.get(files[0])
        if kept is not None and kept[0] is files:
            return kept[1]
        by_folder: dict[Path, list[Path]] = {}
        for path in files:
            by_folder.setdefault(path.parent, []).append(path)
        named = {folder.relative_to(root).as_posix(): paths for folder, paths in by_folder.items()}
        self._kept[files[0]] = (files, named)
        return named


class OutsideScope:
    """The source files an edited-file scope leaves out, in folders the practice holds nothing read from: the classes
    their production files import, each with the module it comes from.

    The scope's own files are parsed. The imports of the other files come from their text, so reading the files the
    scope leaves out stays cheap. A refresh holds every other folder as it was read, its classes parsed and its imports
    on its module, so it reads none of them again: a text match would name more than the parse did, and a refresh would
    then link and check what a fresh build does not. A whole load leaves nothing out.
    """

    def __init__(self, reading: "GraphReading", parsed: list[Path]) -> None:
        self._reading = reading
        self._scope = reading.scope
        self._in_graph = reading.in_graph
        self._test_code = reading.test_code
        self._root = Path(reading.in_graph.source_root)
        self._suffixes = reading.practice.formats.suffixes
        self._parsed = set(parsed)
        # The module folder that holds each folder read, by the folder; empty for one in no module.
        self._owners: dict[Path, str] = {}

    def keep_imports(self) -> None:
        """Keep on the practice's root, by file, the classes each production file outside the scope imports and the
        module that holds the file (``imported_classes_outside``), so the deep-module rule sees the callers that make a
        class public, and the re-exports they pass through, even when the scope leaves them out."""
        files = self._files()
        importers: dict[str, dict] = {}
        for index, file in enumerate(files, start=1):
            report_progress(f"clean_engineering · imports outside the scope · {index}/{len(files)} · {file.name}")
            try:
                text = text_at(file, encoding=SOURCE_ENCODING, errors="strict")
            except (OSError, UnicodeDecodeError):
                continue
            relative = file.relative_to(self._root).as_posix()
            if not self._test_code.is_test_code(relative):
                references = ScriptImports(text).class_references(file, self._root)
                importers[relative] = {"module": self._module_folder_of(file.parent), "classes": sorted(references)}
        self._in_graph.root.set_fact(OUTSIDE_FACT, importers)

    def _files(self) -> list[Path]:
        if self._scope.edited_files is None:
            return []
        held = {node.source.file for node in folders_of(self._in_graph)}
        # Whether each folder is held, asked once for each folder rather than once for each of its files: a refresh scans
        # every code file of the scope, some two thousand on this repository (card 2f5349326f11).
        scans = KeptScans.of(self._reading.graph)
        found = []
        for top in self._scope.roots(self._root):
            files = self._reading.files_by_folder.of(scans.files(self._scope, top, set(self._suffixes)), self._root)
            found.extend(sorted(path for folder, paths in files.items() if folder not in held for path in paths if path not in self._parsed))
        return found

    def _module_folder_of(self, folder: Path) -> str:
        """The root-relative path of the nearest folder at or above this one that holds a module card; empty for none."""
        if folder not in self._owners:
            found = folder
            while found != self._root and self._root in found.parents and not ModuleContext(found).exists():
                found = found.parent
            self._owners[folder] = found.relative_to(self._root).as_posix() if found != self._root and self._root in found.parents else ""
        return self._owners[folder]


class DescribedClasses:
    """The classes the practice's model documents describe. One class is one node, whatever formats it is written in.
    A card is the class of the code at its path: the folder its document describes, then the kebab case of its name; a
    class of the code is at the nearest folder at or above its file whose ``.context`` holds a model document, then the
    kebab case of its name. The code's node takes the document's place (``Node.written_at``), the document's facts, and
    each member the code lacks, so the code's measures and the document's description sit on one node. A path drops the
    underscore of a private class, such as a spec's helper `_Graph` beside `Graph`, so of several classes at a card's
    path the card is the one whose name is written as the card writes it. A card at a path no class of the code is at,
    or where several are written alike, since such classes name neither, is a class no code declares yet, added at its
    card in its document, so the model's rules check the design before its code is written, owned by the folder the document describes (the
    one holding its ``.context``), else the practice's root, and keeps the fact that only a document declares it."""

    def __init__(self, reading: "GraphReading", classes: "ClassNodes") -> None:
        self._documents = reading.model_documents
        self._in_graph = reading.in_graph
        self._classes = classes
        self._joins = ClassJoins(reading, classes)
        self._root = Path(reading.in_graph.source_root)
        # The classes of the code at each path, as (the folder that names them, the kebab case of the name); made once.
        self._code_at: "dict[tuple[str, str], list[Node]] | None" = None
        # Whether each folder's .context holds a model document of the practice's own, by the folder from the root.
        self._describes: dict[str, bool] = {}
        # The folder that names the classes of each file's code, by the file from the root (``_named_by``).
        self._naming: dict[str, str] = {}

    def add(self) -> None:
        """Add or join each class the documents read now describe, the documents of the folders nearest the code first,
        so a class two documents describe keeps the place of the one nearest its code."""
        in_graph = self._in_graph
        found = {_kebab(node.name) for node in in_graph.nodes_read_now("OoadClass")}
        found.update(_kebab(name) for kind, name in in_graph.loading.forgotten_names if kind == "OoadClass")
        described = sorted(self._documents.described_now(found), key=lambda pair: -_depth(described_folder(pair[0])))
        for relative, oclass in described:
            code = self.code_of(described_folder(relative), oclass.name)
            if code is not None:
                self._joins.join(relative, code, oclass)
                continue
            self.add_described(relative, self._documents.holder_of(relative), oclass)

    def add_described(self, relative: str, folder: "Node", oclass: OoadClass) -> None:
        """Add oclass, a class the document at relative describes and no code declares yet, under folder, the folder its
        document describes or the practice's root, at its card, keeping that only a document declares it."""
        self._classes.add(relative, folder, oclass)
        oclass.set_fact(DESCRIBED_FACT, True)
        oclass.set_fact(PRODUCTION_FACT, True)

    def code_of(self, folder: str, card: str) -> "Node | None":
        """The class of the code at the path of the card called card, folder and the kebab case of its name: of several
        there, the one whose name is written as the card's is; none when no class of the code is there, or several are written alike."""
        if self._code_at is None:
            self._code_at = {}
            for node in (*self._in_graph.nodes("OoadClass"), *self._in_graph.named_only("OoadClass")):
                if not node.has_fact(DESCRIBED_FACT) and not node.source.file.endswith(MODEL_DOCUMENT_ENDING):
                    self._code_at.setdefault((self._naming_folder_of(node.source.file), _kebab(node.name)), []).append(node)
        found = self._code_at.get((folder, _kebab(card)), [])
        if len(found) > 1:
            found = [node for node in found if node.name == card]
        return found[0] if len(found) == 1 else None

    def _naming_folder_of(self, file: str) -> str:
        """The folder that names the classes of the code in file (``_named_by``), worked out once for each file."""
        naming = self._naming.get(file)
        if naming is None:
            naming = self._naming[file] = self._named_by(PurePosixPath(file).parent.as_posix())
        return naming

    def _named_by(self, folder: str) -> str:
        """The nearest folder at or above folder, from the root, whose ``.context`` holds a model document: the folder
        that names the classes of folder's code; ``.`` for the root."""
        while folder not in ("", ".") and not self._holds_document(folder):
            folder = PurePosixPath(folder).parent.as_posix()
        return "." if folder in ("", ".") else folder

    def _holds_document(self, folder: str) -> bool:
        if folder not in self._describes:
            self._describes[folder] = self._documents.describes(self._root / folder)
        return self._describes[folder]


@lru_cache(maxsize=1 << 14)
def _kebab(name: str) -> str:
    """The kebab case of a class's name, kept for the next refresh, which asks it of every class again."""
    return Name(name).kebab


def described_folder(document: str) -> str:
    """The folder a model document describes, the one holding its ``.context``: ``.`` for the practice's root."""
    return Path(document).parent.parent.as_posix()


def _depth(folder: str) -> int:
    """How many folders deep folder lies under the practice's root: 0 for the root."""
    return 0 if folder in ("", ".") else len(folder.split("/"))


class ClassNodes:
    """The classes one read adds to the graph, with their properties, operations, and parameters, so the read links
    each member to the classes its type names once every class is added."""

    def __init__(self, reading: "GraphReading") -> None:
        self._graph = reading.graph
        self._in_graph = reading.in_graph
        self._index = reading.code_index
        # Each relationship a person wrote on a property, as (the class's node, its kind, the class it names).
        self._written: "list[tuple[Node, str, str]]" = []
        # The classes, properties and operations the graph did not hold before this read.
        self.added: "list[Node]" = []

    def add(self, relative: str, folder: "Node", cls: OoadClass) -> None:
        """Add the class, its properties, and its operations; each is the object the parser built."""
        cls.source_facts.load()
        cls.properties.extend(cls.source_facts.constructor_fields())
        for member in [*cls.public_properties, *cls.operations]:
            member.keep_owner()
        node = self._in_graph.add(cls, f"clean_engineering:OoadClass:{relative}:{cls.name}", Location(relative, cls.line, cls.end_line))
        if node is cls:
            self.added.append(node)
        # The fidelity the class is read at goes by what it holds, in any format: code once an operation has a body,
        # else model. Its operations, properties and parameters answer the class's.
        node.read_at(CODE_FIDELITY if any(operation.has_body for operation in cls.operations) else MODEL_FIDELITY)
        self._graph.edges.link("owns", folder, node)
        self._graph.edges.relate("belongsTo", node, folder)
        self.keep_relationships(node, cls)
        shown = cls.public_properties
        # The node the graph holds for each member: the member itself, or the node a saved graph kept under its id.
        held: "dict[int, Node]" = {}
        for prop in shown:
            held[id(prop)] = self.add_property(relative, node, prop)
        # A getter its instances do not show, a private one, is read as the operation it is, so what its body calls and
        # raises is read too.
        for operation in cls.operations:
            if not operation.is_property or not any(operation is prop for prop in shown):
                held[id(operation)] = self.add_operation(relative, node, operation)
        # Each concept gathers the nodes the graph holds, which in a graph read back from its saved file are plain nodes
        # the concept object cannot record edges to.
        for concept in cls.concepts:
            concept_node = self.add_concept(relative, node, concept)
            for member in concept.members:
                if id(member) in held:
                    self._graph.edges.gather(GROUPS, concept_node, held[id(member)])

    def keep_relationships(self, node: "Node", cls: OoadClass) -> None:
        """Keep each relationship a person wrote on a property of cls, which ``link_types`` links from node once every
        class is added."""
        self._written.extend((node, prop.relationship.kind, prop.relationship.target) for prop in cls.properties if prop.stereotype and prop.relationship)

    def link_types(self, relinked: "RelinkedFiles") -> None:
        """Link each property to the classes its type names, and each operation to the classes it returns, once every
        class is added, so a type in a file read later still links. Each property and operation of the files the read
        links (*RelinkedFiles*) is linked, those read now and those held from before, from the type each saves with the
        graph (``value_type``, ``return_type``): a refresh drops the edges to the classes of the files it reads again,
        and this links the members of the files that named them, or name a class it read now, to the classes it read
        now. Every other member keeps the edges it has; linking every member of a large repository again took about
        2 s of each refresh of one file (#187)."""
        if relinked.is_partial:
            self._forget_links_of(relinked)
        for edge in self._in_graph.edge_index.of("properties"):
            # A class's dependencies are dropped by the class's file, and a property a model document describes beside
            # the code's is linked with them, so the dependency it gives its class is made again.
            if relinked.links(edge.child.source.file) or relinked.links(edge.parent.source.file):
                self._link_property(edge.parent, edge.child)
        for operation in self._in_graph.nodes("Operation"):
            if relinked.links(operation.source.file):
                for other in self._classes_named_in(operation.get_fact("return_type"), operation.source.file):
                    self._graph.edges.relate("returns", operation, other, self._return_named_on(operation))
        for parameter in self._in_graph.nodes("Parameter"):
            if relinked.links(parameter.source.file):
                self._link_parameter(parameter)
        written = [(cls, kind, self._index.file(cls.source.file).class_named(target)) for cls, kind, target in self._written]
        written = [(cls, kind, related) for cls, kind, related in written if related is not None]
        self._forget_read_of(written)
        for cls, kind, related in written:
            self._graph.edges.relate(kind, cls, related)

    def _forget_read_of(self, written: "list[tuple[Node, str, Node]]") -> None:
        """Make each relationship a person wrote stand for its two classes alone, matched by the nodes: the edge the read
        made from a field (``REACHED_FACT``) between them loses its read mark when it is of the written kind, where it
        stands, so the class's relationships keep their order, and is dropped when it is of another kind. A written
        relationship recorded over a read edge would keep the read's facts, and a refresh that links its class again
        without reading its model would make it a read one again; a read one of another kind beside it says the code
        relates the two classes in two ways. A person may write several kinds between the same two classes, and each
        counts."""
        kinds = {(id(cls), kind, id(related)) for cls, kind, related in written}
        pairs = {(id(cls), id(related)): (cls, related) for cls, _kind, related in written}
        read = [edge for cls, related in pairs.values() for edge in self._read_between(cls, related)]
        unmarked = [edge for edge in read if (id(edge.parent), edge.kind, id(edge.child)) in kinds]
        for edge in unmarked:
            self._in_graph.edge_index.take_facts_off(edge, _READ_FACTS)
        kept = {id(edge) for edge in unmarked}
        dropped = {id(edge) for edge in read if id(edge) not in kept}
        if dropped:
            self._in_graph.edge_index.drop(lambda edge: id(edge) in dropped)

    def _read_between(self, cls: "Node", related: "Node") -> "list":
        """The field relationships the read made from cls to related."""
        return [edge for kind in FIELD_RELATIONSHIPS for edge in self._graph.edges.from_parent(kind, cls)
                if edge.child is related and REACHED_FACT in edge.facts]

    def _forget_links_of(self, relinked: "RelinkedFiles") -> None:
        """Drop the edges a type names from each member of the files a refresh links again, and each class's
        dependencies there, before the read links them again: ``link_types`` here, then the calls, the statements and
        the fields (``CallLinks``, ``StatementLinks``, ``FieldLinks``), each of which links every class of those files.
        Linking only adds edges, so a member whose type names another class now, or none, as when a class is renamed to
        a name another file declares too, kept the old one, which a fresh read does not make. A relationship with the
        class a field holds is dropped only when the read found it from the field (``REACHED_FACT``): one a person
        wrote stays as they wrote it. A refresh finds the edges from the nodes of the files it links again, not by reading
        every edge of the practice, which took a sixth of a second of a refresh of one file (card 2f5349326f11). A class
        whose calls the refresh does not link again keeps its dependencies, which only its members' calls make again
        (``RelinkedFiles.links_calls_of``)."""
        index = self._in_graph.edge_index
        if not relinked.is_partial:
            index.drop(lambda edge: self._is_relinked_edge(edge) and edge.parent.source is not None)
            return
        files = relinked.files
        parents = [node for node in self._in_graph.nodes() if node.source is not None and node.source.file in files]
        index.drop_edges([edge for parent in parents for edge in index.leaving(parent) if self._is_relinked_edge(edge) and (edge.kind != "dependsOn" or relinked.links_calls_of(parent))])

    def _is_relinked_edge(self, edge) -> bool:
        if edge.kind in _TYPE_EDGES:
            return edge.parent.type in _TYPED_MEMBERS
        if edge.parent.type != "OoadClass":
            return False
        return edge.kind == "dependsOn" or (edge.kind in FIELD_RELATIONSHIPS and REACHED_FACT in edge.facts)

    def add_property(self, relative: str, cls: "Node", prop: "Operation | Property") -> "Node":
        """A field the class declares, or a getter: the operation that reads it, which is the property's node. Its type
        is the field's declared type, or the type the getter returns, which ``link_types`` links once every class is
        added. A getter's node spans the getter's whole body, so the calls its body makes and the failures it raises
        are read as an operation's are; a field's spans its line."""
        start, end = prop.source_lines if isinstance(prop, Operation) else (prop.line or 1, prop.line or 1)
        node = self._in_graph.add(prop, f"clean_engineering:Property:{relative}:{prop.name}:{cls.name}", Location(relative, start, end))
        if node is prop:
            self.added.append(node)
        self._graph.edges.group("properties", cls, node)
        return node

    def add_concept(self, relative: str, cls: "Node", concept: Concept) -> Concept:
        """A concept the class's members serve, under the class at the line that names it, else at the class's own."""
        line = concept.line or cls.source.start_line
        node = self._in_graph.add(concept, f"clean_engineering:Concept:{relative}:{concept.name}:{cls.name}", Location(relative, line, line))
        self._graph.edges.link("concepts", cls, node)
        return node

    def add_operation(self, relative: str, cls: "Node", operation: "Operation") -> "Node":
        start, end = operation.source_lines
        operation.source_facts.load()
        node = self._in_graph.add(operation, f"clean_engineering:Operation:{relative}:{operation.name}:{cls.name}", Location(relative, start, end))
        if node is operation:
            self.added.append(node)
        self._graph.edges.link("owns", cls, node)
        for parameter in operation.parameters:
            param_id = f"clean_engineering:Parameter:{relative}:{parameter.name}:{cls.name}.{operation.name}"
            line = parameter.line or start
            # Grouped, as a class's properties are, so the edge places the parameter under its operation and its path
            # is the operation's, then its name, which two parameters of one name in one file never share.
            self._graph.edges.group("hasParameter", node, self._in_graph.add(parameter, param_id, Location(relative, line, line)))
        return node

    def link_member(self, cls: "Node", member: "Node") -> None:
        """Link member, a property or operation of cls just added, and each parameter it takes, to the classes its type
        names, as ``link_types`` links every member once a read added every class."""
        if member.type == "Property":
            self._link_property(cls, member)
            return
        for other in self._classes_named_in(member.get_fact("return_type"), member.source.file):
            self._graph.edges.relate("returns", member, other, self._return_named_on(member))
        for edge in self._graph.edges.from_parent("hasParameter", member):
            self._link_parameter(edge.child)

    def _return_named_on(self, operation: "Node") -> dict:
        """The line operation's code writes its return type on, which a rename of a class the type names writes its
        new name on; none for an operation whose parser read no such line, such as a model document's."""
        line = operation.get_fact("return_line")
        return {NAMED_ON_FACT: [int(line)]} if line else {}

    def _link_property(self, cls: "Node", prop: "Node") -> None:
        """The class depends on each other class its property's type names, which the property has as its type. A
        property whose type names a class only an import from a file the read left out names keeps its relative edge,
        as the read of every file links it. A property whose type names no class the graph holds and no file holds,
        such as one whose class's file was deleted since a read linked it, keeps no relative edge from its class, as a
        fresh build of the files leaves it."""
        hint = prop.get_fact("value_type")
        named = self._classes_named_in(hint, cls.source.file)
        imported = any(self._index.file(cls.source.file).imports_class_from_a_file_left_unread(name) for written in _HINT_NAME.findall(hint or "") for name in written.split("."))
        if not named and not imported:
            self._unrelate(cls, prop)
            return
        self._graph.edges.link("relative", cls, prop)
        for other in named:
            if other.name != cls.name:
                # The property's line names the type, which a rename of the type writes its new name on.
                self._graph.edges.relate("hasType", prop, other, {NAMED_ON_FACT: [prop.source.start_line]})
                self._graph.edges.relate("dependsOn", cls, other)

    def _link_parameter(self, parameter: "Node") -> None:
        """A parameter has as its type each class its type names, on the line it is written on, which a rename of the
        type writes its new name on, as a constructor's `lines: OrderLine` is; a parameter no code file holds, such as a
        model document's, links none."""
        if parameter.source is None or not Format.from_extension(Path(parameter.source.file).suffix).is_code:
            return
        for other in self._classes_named_in(parameter.get_fact("type_hint"), parameter.source.file):
            self._graph.edges.relate("hasType", parameter, other, {NAMED_ON_FACT: [parameter.source.start_line]})

    def _unrelate(self, cls: "Node", prop: "Node") -> None:
        """Drop the relative edge from cls to prop, which an earlier read linked; nothing when it holds none."""
        if any(edge.child is prop for edge in self._graph.edges.from_parent("relative", cls)):
            self._in_graph.edge_index.drop(lambda edge: edge.type.kind == "relative" and edge.parent is cls and edge.child is prop)

    def _classes_named_in(self, hint: str | None, file: str) -> "list[Node]":
        """The class file means by each name the hint writes, each a whole identifier as the code writes it: the one
        the file declares or imports; a collection's hint names the class it holds. A name the file neither declares
        nor imports names no class."""
        code_file = self._index.file(file)
        written = dict.fromkeys(_HINT_NAME.findall(hint or ""))
        names = (each for name in written for each in ([name] if code_file.names_module(name.rpartition(".")[0]) else name.split(".")))
        found = (code_file.class_named(name) for name in names)
        return [named for named in found if named is not None]


class ClassJoins:
    """The joining of each class a model document describes to the node of the class the code declares, which one read
    of the code makes once: the code's node takes the document's place, the document's facts by the format that
    supplies each, each relationship the document writes on a property, and each member the code does not declare, at
    the document's lines and read at the model fidelity; a member both declare takes the document's place."""

    def __init__(self, reading: "GraphReading", classes: ClassNodes) -> None:
        self._graph = reading.graph
        self._in_graph = reading.in_graph
        self._documents = reading.model_documents
        self._classes = classes

    def join(self, relative: str, code: "Node", described: OoadClass) -> None:
        """Make the class the document at relative describes one node with code. A node the described class was
        before its code was written is dropped first. The node keeps what the read took from the document for the
        class (*DocumentCards*), so a refresh of the document reads its code again only when that changed."""
        described.source_facts.load()
        described.properties.extend(described.source_facts.constructor_fields())
        self._drop_held(relative, described)
        code.written_at(Location(relative, described.line, described.end_line))
        code.set_fact(CARD_READ_FACT, {**(code.get_fact(CARD_READ_FACT) or {}), relative: self._documents.cards_of(relative).read_of(described)})
        self._take_facts(code, described)
        self._classes.keep_relationships(code, described)
        declared = {edge.child.name: edge.child for kind in ("owns", "properties") for edge in self._held_from(kind, code)}
        joined = {}
        for member in [*described.public_properties, *described.operations]:
            member.keep_owner()
            joined[id(member)] = self._join_member(relative, code, described, member, declared)
        self._join_concepts(relative, code, described, joined)

    def _join_member(self, relative: str, code: "Node", described: OoadClass, member: "Operation | Property", declared: "dict[str, Node]") -> "Node | None":
        """The member both declare takes the document's place, a private one the document writes without its underscore
        (`+ words(): int` for `_words`) too, since the two have one path; one only the document declares is added under
        code. The node that holds the member now; none for a member the read leaves out."""
        held = declared.get(member.name) or self._constructor_named(member.name, described.name, declared) or declared.get(f"_{member.name}")
        if held is not None:
            start, end = member.source_lines if isinstance(member, Operation) else (member.line or 1, member.line or 1)
            held.written_at(Location(relative, start, end))
            return held
        if any(member is prop for prop in described.public_properties):
            added = self._classes.add_property(relative, code, member)
        elif isinstance(member, Operation):
            added = self._classes.add_operation(relative, code, member)
        else:
            return None
        added.read_at(MODEL_FIDELITY)
        return added

    def _join_concepts(self, relative: str, code: "Node", described: OoadClass, joined: "dict[int, Node | None]") -> None:
        """The concepts the document gathers the class's members by, joined to the concepts the code names: a concept
        the code names too is the code's node, and any other is added under code at the document's line. Each groups the
        node that holds each member it groups, unless the code's comments already put that member under a concept, since
        a member serves one concept."""
        held = {edge.child.name: edge.child for edge in self._held_from("concepts", code)}
        grouped = {id(edge.child) for node in held.values() for edge in self._graph.edges.from_parent(GROUPS, node)}
        for concept in described.concepts:
            node = held.get(concept.name) or self._classes.add_concept(relative, code, concept)
            for member in concept.members:
                holder = joined.get(id(member))
                if holder is not None and id(holder) not in grouped:
                    self._graph.edges.gather(GROUPS, node, holder)
                    grouped.add(id(holder))

    def _held_from(self, kind: str, code: "Node") -> "list[Edge]":
        """The edges of kind from code to a node the practice holds: a refresh of a document that keeps the code's node
        keeps its edges into the members and concepts only the document declares, which it dropped to read again, until
        they are led to the nodes read again, so the join adds those again rather than taking the dropped ones."""
        return [edge for edge in self._graph.edges.from_parent(kind, code) if self._in_graph.holds_this(edge.child)]

    def _constructor_named(self, name: str, class_name: str, declared: "dict[str, Node]") -> "Node | None":
        """The constructor the code declares, when a document names its class's constructor by the class's name, as a
        model writes it (`+ Ledger(owner: str)`) and code does not (`__init__`, `constructor`); none for any other name."""
        if name != class_name:
            return None
        return next((declared[found] for found in sorted(CONSTRUCTOR_NAMES) if found in declared), None)

    def _take_facts(self, code: "Node", described: OoadClass) -> None:
        """Give code each fact of the described class from the format that supplies it: a list, such as the class's
        stereotypes, holds what each format names, the code's first; any other fact is the code's when its reading
        records it, else the document's."""
        for key, value in described.facts.items():
            held = code.get_fact(key) if code.has_fact(key) else None
            if isinstance(value, list) and isinstance(held, list):
                value = [*held, *(item for item in value if item not in held)]
            elif code.has_fact(key):
                continue
            code.keep_fact(key, value)

    def _drop_held(self, relative: str, described: OoadClass) -> None:
        """Drop the nodes the class the document at relative describes was held as, with their edges, while no code
        declared it: a refresh that reads the code new since keeps the document's nodes of the read before, and the
        class is one node now."""
        held = self._in_graph.node(f"clean_engineering:OoadClass:{relative}:{described.name}")
        if held is None:
            return
        owned = [edge.child for kind in ("owns", "properties", "concepts") for edge in self._graph.edges.from_parent(kind, held)]
        parameters = [edge.child for node in owned for edge in self._graph.edges.from_parent("hasParameter", node)]
        dropped = [held, *owned, *parameters]
        self._in_graph.drop(dropped)
        self._in_graph.edge_index.drop_touching(dropped)
        self._drop_emptied_document(relative)

    def _drop_emptied_document(self, relative: str) -> None:
        """Drop the File node of the document at relative once it holds no node, its last class joined to its code: a
        graph opened by names reads a document before the code its cards describe, and a read of the two together holds
        no File node for a document whose every class code declares (card 7a4bfdc236ea)."""
        document = self._in_graph.file_node(relative)
        if document is None or any(self._in_graph.holds_this(edge.child) for edge in self._graph.edges.from_parent(HOLDS, document)):
            return
        self._in_graph.drop([document])
        self._in_graph.edge_index.drop_touching([document])


def is_scanned(folder: Path, root: Path) -> bool:
    """Whether a read of the whole working copy under root enters folder: a read of named files takes its code from no
    other folder, so it holds the folders and files a whole read holds."""
    return not any(skips_folder(name) for name in folder.relative_to(root).parts)


class CodeFolders:
    """The folders one read of the code takes, by each one's path from the source root: the folder's Module, the node it
    is added as, and what its production files import. A module owns a module card (``.context/module-context.md``);
    any other folder with source is a package. With an edited-file scope, only the folders holding those files."""

    def __init__(self, reading: "GraphReading", scope: "LoadScope | None" = None) -> None:
        """The folders of scope, as reading names them, or of the read under way when none is given."""
        self._graph = reading.graph
        self._in_graph = reading.in_graph
        self._test_code = reading.test_code
        self._root = Path(self._in_graph.source_root)
        self._suffixes = reading.practice.formats.suffixes
        self._scope = reading.scope if scope is None else scope
        self._modules: dict[str, Module] = self._found(self._scope.folders)
        self._nodes: "dict[str, Node]" = {}

    def public_files(self) -> list[tuple[Module, Path, list[Path]]]:
        """Each folder's Module with its directory and its own public source files."""
        found = []
        for relative, folder in self._modules.items():
            directory = self._root / relative
            paths = (path for path in directory.iterdir() if path.is_file() and path.suffix.lower() in self._suffixes)
            found.append((folder, directory, sorted(path for path in paths if self._is_public_source(path.name))))
        return found

    def public_sources_read_before(self, module: Module, directory: Path) -> dict[str, dict]:
        """What the folder's node keeps of the public source files a read before this one parsed, by file name; none for
        a folder the graph does not hold yet."""
        node = self._in_graph.node(self._node_id(directory.relative_to(self._root).as_posix(), module))
        return node.get_fact(PUBLIC_SOURCES_READ) if node is not None and node.has_fact(PUBLIC_SOURCES_READ) else {}

    def _node_id(self, relative: str, module: Module) -> str:
        return f"clean_engineering:{module.type}:{relative}"

    def _is_public_source(self, file_name: str) -> bool:
        """True for a file of a folder other modules may read: production code whose name does not start with `_`."""
        return not file_name.startswith("_") and not self._test_code.is_test_code(file_name)

    def add(self) -> None:
        """Add each folder to the graph as its Module's node. A folder the graph holds already, as a refresh of one of
        its files finds it, keeps its node, which takes what the folder says now."""
        for relative, module in self._modules.items():
            node = self._in_graph.add(module, self._node_id(relative, module), Location(relative, 1, 1))
            if node is not module:
                self._read_again(node, relative, module)
            self._nodes[relative] = node

    def _read_again(self, node: "Node", relative: str, module: Module) -> None:
        """Give node, the folder's node a read before added, the facts the folder's Module read now holds, and keep
        what its files import only for the files still in it, so it holds what a node read anew holds: a file added
        counts among its public files, and a file deleted or moved away leaves no import behind. A fact the read
        works out again on every node, such as which relationships test code is exempt from, starts afresh."""
        for key, fact in module.facts.items():
            node.keep_fact(key, fact)
        node.forget_fact(EXEMPT_FACT)
        for key in (IMPORTED_CLASSES_BY_FILE, IMPORTED_FOLDERS_BY_FILE):
            self._keep_files_still_there(node, key)

    def _keep_files_still_there(self, node: "Node", key: str) -> None:
        """Keep the fact at key only for the files still there; a file deleted or moved away imports nothing, as a read
        anew finds it."""
        held = node.get_fact(key) if node.has_fact(key) else {}
        kept = {file: imported for file, imported in held.items() if (self._root / file).is_file()}
        if kept:
            node.set_fact(key, kept)
        else:
            node.forget_fact(key)

    def take(self, relative: str, module: Module) -> "Node":
        """The folder node that holds the file at relative, which keeps what the file imports when it is production
        code; the practice's root for a file in no folder read. A spec's imports are not its module's dependencies: a
        spec of a lower module may import the one above it."""
        owner = self._nearest(str(Path(relative).parent).replace("\\", "/"), self._modules)
        if not owner:
            if not self._test_code.is_test_code(relative):
                self._record_outside(relative, module.imported_classes)
            return self._in_graph.root
        if not self._test_code.is_test_code(relative):
            self._record(IMPORTED_FOLDERS_BY_FILE, self._nodes[owner], relative, sorted(set(module.dependencies)))
            self._record(IMPORTED_CLASSES_BY_FILE, self._nodes[owner], relative, sorted(module.imported_classes))
        return self._nodes[owner]

    def keep_unreadable(self, decided: "dict[str, str | None]") -> None:
        """Keep an UnreadableSource node, with the reason, for each file of decided that does not parse, under the module or folder that
        holds it, or straight under the practice when no folder read does, so validate reports the file instead of skipping
        it. decided gives each file this read decided the reason, none for one that parses: an earlier read's node goes
        when its file parses now or is gone, so a file fixed or deleted since is not kept for good."""
        in_graph = self._in_graph
        mended = [node for node in in_graph.nodes(UNREADABLE_SOURCE) if self._parses_or_gone(node.source.file, decided)]
        in_graph.drop(mended)
        in_graph.edge_index.drop_touching(mended)
        for relative, reason in decided.items():
            if reason is not None:
                unreadable = in_graph.add_file(UNREADABLE_SOURCE, relative, PurePosixPath(relative).name)
                unreadable.set_fact(DOES_NOT_PARSE, reason)
                self._graph.edges.link("owns", self._holding(relative), unreadable)

    def _parses_or_gone(self, relative: str, decided: "dict[str, str | None]") -> bool:
        return decided.get(relative, "not decided") is None or not (self._root / relative).is_file()

    def _holding(self, relative: str) -> "Node":
        """The module that holds the file at relative, else the nearest folder that does; the practice's root for none."""
        folder = str(PurePosixPath(relative).parent)
        cards = {path: module for path, module in self._modules.items() if module.type == "Module"}
        return self._nodes.get(self._nearest(folder, cards)) or self._nodes.get(self._nearest(folder, self._modules)) or self._in_graph.root

    def link(self) -> None:
        """Each folder is owned by the folder that encloses it, and depends on each folder its files import from."""
        held = {node.source.file: node for node in folders_of(self._in_graph)}
        held.update(self._nodes)
        for relative in sorted(self._modules, key=lambda item: (item.count("/"), item)):
            folder = self._nodes[relative]
            parent = self._enclosing(relative) or self._in_graph.root
            imported = self._imported(folder, held)
            # A folder read before depends no more on a folder no file of it imports now; the classes its modules'
            # statements use are linked with the files that write them (*StatementLinks*).
            index = self._in_graph.edge_index
            index.drop_edges([edge for edge in index.leaving(folder) if edge.kind == "dependsOn" and edge.child.type in FOLDER_TYPES and edge.child not in imported])
            for each in imported:
                self._graph.edges.relate("dependsOn", folder, each)
            self._graph.edges.link("owns", parent, folder)
            if self._modules[relative].type == "Package":
                self._graph.edges.relate("belongsTo", folder, parent)

    def _record(self, key: str, folder: "Node", relative: str, imported: list) -> None:
        """What a production file imports, kept on its folder at key by the file's path, so a refresh that reads the file
        again replaces what it named before and keeps what the folder's other files name: the folders, as it writes
        them, or the classes it imports, re-exports, or qualifies, each with the module it names it from."""
        kept = folder.get_fact(key) if folder.has_fact(key) else {}
        folder.set_fact(key, {**kept, relative: imported})

    def _record_outside(self, relative: str, references: "list[ClassReference]") -> None:
        """The classes a production file in no folder read imports, such as a script at the project's root, kept on the
        practice's root beside those of the files an edited-file scope leaves out (``imported_classes_outside``), so a
        class only such a file names is public on every read, whether the read parses the file or leaves it out."""
        root = self._in_graph.root
        kept = root.get_fact(OUTSIDE_FACT) if root.has_fact(OUTSIDE_FACT) else {}
        root.set_fact(OUTSIDE_FACT, {**kept, relative: {"module": "", "classes": sorted(references)}})

    def _enclosing(self, relative: str) -> "Node | None":
        parent = str(Path(relative).parent).replace("\\", "/")
        owner = self._nearest(parent, self._modules) if parent != "." else ""
        return self._nodes[owner] if owner else None

    def _imported(self, importer: "Node", held: "dict[str, Node]") -> "list[Node]":
        """The graph folder each of the importer folder's imports lands in (longest match), whichever read read the file
        that writes it; imports of the folder itself drop out."""
        found: "dict[str, Node]" = {}
        by_file = importer.get_fact(IMPORTED_FOLDERS_BY_FILE) if importer.has_fact(IMPORTED_FOLDERS_BY_FILE) else {}
        for target in {target for targets in by_file.values() for target in targets}:
            parts = target.split("/")
            while parts and "/".join(parts) not in held:
                parts.pop()
            folder = "/".join(parts)
            if folder and folder != importer.source.file:
                found[folder] = held[folder]
        return [found[folder] for folder in sorted(found)]

    def _nearest(self, path: str, among: dict[str, Module]) -> str:
        """The path of the nearest folder of among at or above path; empty for none."""
        current = path
        while current and current != ".":
            if current in among:
                return current
            parent = str(Path(current).parent).replace("\\", "/")
            if parent == current:
                break
            current = "" if parent == "." else parent
        return ""

    def _found(self, scope: list[Path] | None) -> dict[str, Module]:
        """Each folder read, by its path from the root: the folders of the scope, or every folder under the folders the
        practice takes files from, or under the root."""
        if scope is not None:
            scanned = [folder for folder in scope if is_scanned(folder, self._root)]
            found = {folder.relative_to(self._root).as_posix(): self._folder_module(folder, os.listdir(folder)) for folder in scanned}
            return {relative: module for relative, module in found.items() if module is not None}
        folders: dict[str, Module] = {}
        for top in self._scope.roots(self._root):
            for dirpath, dirnames, filenames in os.walk(top):
                dirnames[:] = [name for name in dirnames if not skips_folder(name)]
                folder = Path(dirpath)
                module = self._folder_module(folder, filenames) if folder != self._root else None
                if module is not None:
                    folders[folder.relative_to(self._root).as_posix()] = module
        return folders

    def _folder_module(self, folder: Path, filenames: list[str]) -> Module | None:
        """The folder's Module, made once with its folder, which holds its card: typed ``Module`` when it holds a module
        card and ``Package`` when it holds only source; none for a folder with neither. It records whether any of its
        source is production code: a folder of specs and story tests alone is test code, held to no relationship the
        schema requires."""
        relative = folder.relative_to(self._root).as_posix() if folder != self._root else ""
        sources = [name for name in filenames if Path(name).suffix.lower() in self._suffixes]
        has_code = bool(sources)
        if not has_code and not (folder / ".context").is_dir():
            return None
        module = Module(name=folder.name, sequential_order=1)
        module.source_facts.load_folder(folder)
        module.set_fact(PRODUCTION_FACT, any(not self._test_code.is_test_code(f"{relative}/{name}".lstrip("/")) for name in sources))
        module.set_fact(OTHER_FILES_FACT, self._other_files(folder, filenames, sources))
        if module.has_module_context:
            module.type = "Module"
            self._described_by_card(module, folder, relative)
        elif has_code:
            module.type = "Package"
        else:
            return None
        return module

    def _described_by_card(self, module: Module, folder: Path, relative: str) -> None:
        """Give module what its card says of it: the card it is described in, written as its place in the markdown
        format, and the name the card gives it, which differs from the folder's once a person changes it there by hand;
        the folder then warns that the code fidelity keeps the module under its old name
        (*FidelitiesDisagree*). A card that writes the folder's name in another case or spelling of the same words
        (`# Shop` for `shop`) leaves the module its folder's name, and so does the project's own folder, as every path
        below it does."""
        card = ModuleContext(folder)
        place = f"{relative}/.context/{CARD_NAME}".lstrip("/")
        module.set_fact(CARD_FACT, place)
        module.set_fact(WRITTEN_IN_FACT, {"markdown": [place, 1, max(1, card.line_count)]})
        if relative and card.name and Name(card.name).kebab != Name(folder.name).kebab:
            module.name = card.name
            FidelitiesDisagree(module).raised("code", relative)

    def _other_files(self, folder: Path, names: list[str], sources: list[str]) -> list[str]:
        """The files of the folder that are not its source code, a README, or hidden; names can hold folders too."""
        kept = (name for name in names if name not in sources and not name.startswith(".") and Path(name).stem.lower() != _README)
        return sorted(name for name in kept if (folder / name).is_file())

    def keep_parsed(self, parsed: dict[str, str | None]) -> None:
        """Keep on the folder that holds each file of parsed the digest of the text it was parsed from, by its path from
        the source root, letting go of each file parsed gives none (``PARSED_TEXTS``): the practice's root holds a file in
        no folder read. A folder keeps what it kept of its other files that are still there, so a refresh of one file
        changes one entry, and a file deleted or renamed since falls away; a read of the whole working copy keeps only
        what it parsed."""
        changes: dict[int, tuple["Node", dict[str, str | None]]] = {}
        for relative, digest in parsed.items():
            owner = self._nearest(str(PurePosixPath(relative).parent), self._modules)
            holder = self._nodes[owner] if owner in self._nodes else self._in_graph.root
            changes.setdefault(id(holder), (holder, {}))[1][relative] = digest
        is_whole = self._scope.named is None
        for holder, now in changes.values():
            held = holder.get_fact(PARSED_TEXTS) if holder.has_fact(PARSED_TEXTS) else {}
            still_there = {} if is_whole else {file: digest for file, digest in held.items() if file in now or (self._root / file).is_file()}
            kept = {file: digest for file, digest in {**still_there, **now}.items() if digest is not None}
            if kept != held:
                holder.set_fact(PARSED_TEXTS, dict(sorted(kept.items())))
