"""How BDD takes part in the graph: each spec file's language model reads its describe tree, whose spec, descriptions,
contexts, and observations are added to the graph that holds BDD as they are; then each observation is linked to the
operations and properties of the code it drives, and each describe to the class it describes. A spec reaches code
only through what its own imports name, never through a name alone."""

from __future__ import annotations

import functools
import re
from pathlib import Path
from typing import TYPE_CHECKING

from harness.agent_tools.progress import report_progress
from harness.graph.documents_read import DocumentsRead
from harness.graph.file_lines import text_at
from harness.annotations.name import Name
from harness.graph.graph import Node
from harness.graph.load_scope import LoadScope
from harness.graph.location import Location
from harness.graph.practice_node_types import PracticeNodeTypes
from harness.graph.practice_reading import PracticeReading, files_read_under
from harness.graph.earlier_reads import EarlierReads
from harness.graph.realization_documents import RealizationDocuments, is_realization_document
from harness.installation.context_config import CONFIG_NAME, ContextConfig
from harness.graph.model_node import schema_sync_paused
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.names_in_text import NameInText
from harness.graph.skipped_folders import skips_folder
from harness.process.whole_path import whole_path

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.reading.code_file import CodeFile, CodeSpan
from cdd_guidance.practices.clean_engineering.reading.relinked_files import RELINKING_EDGE_KINDS, RELINKING_FACTS, keep_looked_up_unreached
from cdd_guidance.practices.source_code import HoldsProjectTestCode
from cdd_guidance.practices.source_code import ClassReference, ScriptImports
from cdd_guidance.practices.source_code.test_files import TestFileName
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.bdd.model.block_links import ALIGNS_WITH, BLOCK_LINKS, BlockLinks, ClassLinks
from cdd_guidance.practices.bdd.model.realization import RealizationSpec
from cdd_guidance.practices.bdd.model.spec_source import is_bdd_realization
from cdd_guidance.practices.bdd.model.specs_named_in_text import spec_names_in
from cdd_guidance.practices.bdd.model.relinked_specs import RelinkedSpecs

if TYPE_CHECKING:
    from harness.graph.model_node import ModelNode

    from cdd_guidance.practices.bdd.model.bdd_model import BddModel

class SpecNotRead(LookupError):
    """A spec file written for a new spec gave the knowledge graph no spec when it was read: it is not on disk, or
    cannot be read there."""

    def __init__(self, file: str) -> None:
        super().__init__(f"no spec could be read from {file}, the file written for a new spec")
        self.file = file


_BEHAVIOR_EDGES = {"Description": "descriptions", "Context": "contexts", "Observation": "observations"}
# The edges the observation links record from a spec's blocks.
_LINK_KINDS = ("invokes", "alignsWith")
# The language a node read from Python names; a script spec drives script code.
_PYTHON = "python"
_ARTICLES = ("a ", "an ", "the ")
# A tool called by its name, `<toolset>.<operation>`: `call("ticket.move_next", ticket="pet-visits")`.
_TOOL_NAMED = re.compile(r"""\b(\w+)\(\s*["']([a-z][a-z-]*)\.([a-zA-Z_]+)["']""")
_QUOTED = re.compile(r"""(['"`])(?:\\.|(?!\1).)*\1""")
# A mamba spec's own state, `self.cart`, which its blocks reach as a local.
_SPEC_STATE = re.compile(r"\bself\.(\w+)")
# A block that runs after each observation or after them all: `with after.each:`, `afterEach(() => {`.
_PYTHON_TEARDOWN = re.compile(r"^(\s*)with\s+after\.(?:each|all)\b")
_SCRIPT_TEARDOWN = re.compile(r"^\s*after(?:Each|All)\s*\(")
# The comment a BDD realization writes above the spec tree of each spec it draws: `<!-- spec: space/cart/cart_spec.py -->`.
_REALIZED_SPEC = re.compile(r"^\s*<!--\s*spec:\s*(\S+?)\s*-->")
# The fidelity a BDD realization is written at.
_REALIZATION = "realization"

# The facts of a spec its whole file gives, which an edit of one block changes, as a signature added to a finished spec.
_FACTS_OF_THE_WHOLE_SPEC = ("patches_infrastructure", "signature_marker", "developed", "top_level_describes", "private_probe")


class BddNodeTypes(PracticeNodeTypes):
    """BDD's node types: its reading records itself what an observation ``invokes``, by what its code reaches, and the
    schema edges record no ``demonstrates`` from the names an observation's words spell. A spec lists its descriptions, a description its contexts, and a context its observations and
    examples."""

    child_lists = frozenset({"descriptions", "contexts", "observations", "examples"})
    edge_order = {"descriptions": 1, "contexts": 2, "observations": 3, "demonstrates": 4, "specifies": 4, "examples": 5, "invokes": 12}
    read_kinds = frozenset({"invokes", "demonstrates"})


class BddGraphReading(HoldsProjectTestCode, PracticeReading):
    """How BDD takes part in the graph: it reads each spec file's describe tree, after Clean Engineering's code and the
    stories, then links each observation to the code it drives, and each block to the nodes its links name."""

    # The writers the BDD schema's ``written:`` blocks name, for a block's links on the lines under its opening line.
    link_writers = (ClassLinks, BlockLinks)

    reads_after = (CleanEngineering, Stories)
    # Read again only because Clean Engineering was, it follows the calls between its nodes from what each observation
    # reaches, works out the specs to link again as Clean Engineering works out its own files (*RelinkedFiles*: a class's
    # bases and lineage, and what code looked up and reached nothing), and reads of the rest only which nodes it holds
    # and the class that owns each member a toolset names.
    reads_of_earlier = {
        CleanEngineering: EarlierReads(facts=RELINKING_FACTS, edge_kinds=RELINKING_EDGE_KINDS | {"invokedBy"}),
        Stories: EarlierReads(),
    }
    node_types = ("Spec", "Description", "Context", "Observation")
    types = BddNodeTypes()
    # A spec drives the code, some of it through the test support of other files.
    linked_with = ("clean_engineering", "bdd")
    # A describe's states and observations are listed as its spec writes them, in turn, not kind by kind.
    source_ordered_types = frozenset({"Description", "Context", "Observation"})
    # The realization documents beside the specs one read read, looked for once for each read.
    _realizations: RealizationDocuments | None = None
    # The describe tree of each spec file read, kept for a render of the file (*SpecsRead*), made the first time asked.
    _specs: "SpecsRead | None" = None

    @property
    def specs(self) -> "SpecsRead":
        """The describe tree of each spec file this reading read, by the file's path from its root."""
        if self._specs is None:
            self._specs = SpecsRead(self)
        return self._specs

    types_held_by_name = ("Spec",)

    def files_named_in_text(self) -> list[Path]:
        """Each spec a whole read reads, written in code or drawn by a BDD realization whose code nobody wrote yet."""
        root = Path(self.in_graph.source_root)
        scope = LoadScope(self.graph.scope.folder).within(self.folders_taken_from)
        named = [(file.parent, file) for file in scope.source_files(root, self.practice.formats.suffixes) if self._is_spec_by_name(file)]
        # Asked of each folder once: every call that makes the graph current lists these files.
        read_from = {folder for folder in {folder for folder, _file in named} if _folder_read_as_code(folder, root)}
        drawn = (file for folder in scope.roots(root) for file in files_read_under(folder, {".md"}) if is_bdd_realization(file))
        return [*(file for folder, file in named if folder in read_from), *(file for file in drawn if not self.files_read_with(file))]

    def _is_spec_by_name(self, file: Path) -> bool:
        """Whether file is a spec (``reads_spec``), asked of its text only where its name leaves that open. What the name
        says is kept, since every call that makes the graph current asks it of every file of code."""
        if file not in self._said_by_name:
            named = TestFileName(file.as_posix())
            self._said_by_name[file] = named.is_spec or (None if named.may_be_a_test_by_content else False)
        said = self._said_by_name[file]
        return self.test_code.is_spec(file) if said is None else said

    @functools.cached_property
    def _said_by_name(self) -> dict[Path, bool | None]:
        return {}

    def names_found_in(self, file: Path, text: str) -> list[NameInText]:
        if not is_bdd_realization(file):
            return spec_names_in(file, text)
        drawn = RealizationSpec(text)
        return [NameInText(drawn.spec.name, drawn.title_line, "Spec"), *(NameInText(each.name, each.line, "Description") for each in drawn.spec.descriptions)]

    def folders_listed_by(self, node: Node) -> list[Path]:
        """Every spec sits at the top of BDD's tree, so opening the practice itself lists them all, and opening one of
        them lists no more."""
        return [whole_path(Path(self.in_graph.source_root))] if node is self.in_graph.root else []

    def files_listed_in(self, folder: Path) -> list[Path]:
        return self.files_named_in_text()

    def is_unread(self, node: Node) -> bool:
        """The practice itself is unread until its specs are listed; any other node as ``PracticeReading`` says."""
        if node is not self.in_graph.root:
            return super().is_unread(node)
        return self.graph.reads.opened_by_names and not any(self.names_listed.holds(folder) for folder in self.folders_listed_by(node))

    def nodes_named(self, files: list[Path]) -> list[Node]:
        """The node of each spec of files, under the practice, with the node of each describe at its top under it, each
        at the id a read of the file gives it."""
        root, nodes = Path(self.in_graph.source_root), []
        for file in files:
            relative = file.relative_to(root).as_posix()
            spec = None
            for found in self.names_in_text.of(file):
                at = f"bdd:Spec:{relative}" if spec is None else f"bdd:Description:{relative}:{found.line}:{found.name}"
                node = self.in_graph.add_named(found.node_type, found.name, at, Location(relative, found.line, found.line))
                self.graph.edges.link("owns" if spec is None else "descriptions", spec or self.in_graph.root, node)
                spec = spec or node
                nodes.append(node)
        return nodes

    def read_names(self) -> None:
        """Read no file: each spec is held by the name its file gives once the practice is opened (``names_listed``)."""
        self.names_listed.forget()

    def reads_spec(self, file: Path) -> bool:
        """Whether the file at file is a spec this reading reads: in a language its formats read, and named or written
        as the project's test code says a spec is."""
        return file.suffix in self.practice.formats.suffixes and self.test_code.is_spec(file)

    def may_read(self, files: list[Path]) -> bool:
        """Whether a read of files may change what the practice holds: a folder, a file in a language it reads specs in
        whose name makes it a spec or may (a ``test_*.py`` is one when it declares a test), or the project's config,
        which names its test code. A file it read a spec from before reaches it anyway, since the refresh drops what it
        read there. Any other file, such as production code, it reads none of: a statement added to a production
        module read every spec of this repository again, about a quarter of a second (card 2f5349326f11)."""
        return any(Path(file).is_dir() or self._may_be_a_spec(Path(file)) or Path(file).name == CONFIG_NAME or is_bdd_realization(Path(file)) for file in files)

    def _may_be_a_spec(self, file: Path) -> bool:
        named = TestFileName(file.as_posix())
        return file.suffix in self.practice.formats.suffixes and (named.is_spec or named.may_be_a_test_by_content)

    def candidate_files(self, root: Path) -> list[Path]:
        """Every file under root in a language the practice reads specs in, a spec or not, since a file is told for a
        spec by its name and, for a ``test_*.py``, by the tests it declares, which an edit can change; and the project's
        config, which names its test code."""
        config = ContextConfig(root).path
        realizations = [file for file in files_read_under(root, {".md"}) if is_bdd_realization(file)]
        return sorted({*files_read_under(root, self.practice.formats.suffixes), *realizations, *({config} if config.is_file() else set())})

    def read_working_copy(self) -> None:
        """Each spec file's language model reads its describe tree, whose spec, descriptions, contexts, and observations
        are added to its graph as they are; then each observation is linked to the operations and properties of the
        code it drives, when the graph reads Clean Engineering too."""
        root = Path(self.in_graph.source_root)
        self._realizations = None
        specs = [file for file in self.scope.source_files(root, self.practice.formats.suffixes) if self.test_code.is_spec(file) and _read_as_code(file, root)]
        with schema_sync_paused():
            for index, file in enumerate(specs, start=1):
                relative = file.relative_to(root).as_posix()
                report_progress(f"bdd · specs · {index}/{len(specs)} · {relative}")
                self._add_spec(file, relative)
            for file in self._realization_files(root):
                self._add_realization(file, file.relative_to(root).as_posix())
        self._record_developed_specs()
        clean = self.clean_engineering_reading
        if clean is not None:
            ObservationLinks(self, clean).link()
        for links in BLOCK_LINKS:
            links.related(self.in_graph.nodes("Description" if links is ALIGNS_WITH else "Observation"))

    def block_taken(self, file: str, path: str) -> None:
        """Keep what a read of file works out from the whole spec once an edit put the block at path where it now is:
        the spec's own facts, whether each block is in a finished spec, and what each `it` of the block drives there."""
        spec = next((spec for spec in self.in_graph.nodes("Spec") if spec.path == path.split("/", 1)[0] and any(place.file == file for place in spec.places.values())), None)
        if spec is None:
            return
        if not is_bdd_realization(Path(file)):
            self.graph.file_texts.write_held()
            text = text_at(Path(self.in_graph.source_root) / file)
            read = self.spec_as_read(Path(self.in_graph.source_root) / file, text)
            read.load_source_facts(text)
            given = MovedInGraph(self.in_graph, file)
            for fact in _FACTS_OF_THE_WHOLE_SPEC:
                given.fact_given(spec, fact, getattr(read, fact))
            # An edit may import what the block it added opens (*CodeBddModel* ``blocks_imported``).
            given.fact_given(spec, "imported_classes", self._imported_classes(Path(self.in_graph.source_root) / file, text))
        self._record_developed_specs()
        clean = self.clean_engineering_reading
        if clean is not None and not is_bdd_realization(Path(file)):
            ObservationLinks(self, clean).link_again(spec, path)

    def align_by_name(self, described: Node) -> None:
        """Align described, a describe left with no link to a class, with the class its words name, as a read does."""
        clean = self.clean_engineering_reading
        if clean is not None:
            ObservationLinks(self, clean).align(described)

    def spec_added(self, relative: str) -> Node:
        """The spec the new file at relative holds, read into the graph as a read of the file records it; its node. The
        file is read from disk, so the writes a batch of edits holds are written first: graph.batch held the new file's
        until its last edit, nothing was read, and spec.new_spec answered a bare StopIteration (card 000a78a7ea66).
        Refused when the file cannot be read (*SpecNotRead*)."""
        self.graph.file_texts.write_held()
        file = Path(self.in_graph.source_root) / relative
        with schema_sync_paused():
            if is_bdd_realization(file):
                self._add_realization(file, relative)
            else:
                self._add_spec(file, relative)
        self._record_developed_specs()
        added = next((spec for spec in self.in_graph.nodes("Spec") if spec.source.file == relative), None)
        if added is None:
            raise SpecNotRead(relative)
        return added

    def fidelities_shown(self, node: Node) -> dict[str, str]:
        """The fidelity node shows each file it is written in to be at; a spec shows, besides, each BDD realization near
        it that draws its spec tree, one whose spec comment names the spec's file, at the realization fidelity
        (*RealizationDocuments*). A realization is also read as a spec of its own, its spec's source until the spec is
        written in code (*RealizationSpec*)."""
        shown = super().fidelities_shown(node)
        realizations = self._realization_documents()
        if node.type != "Spec" or realizations is None:
            return shown
        spec = str(node.source.file)
        shown.update({document: _REALIZATION for document in realizations.near(spec) if _names_spec(realizations.lines_of(document), spec)})
        return shown

    def holds_none_of_its_model(self, file: Path) -> bool:
        """A realization document of another practice, such as a scenario realization, holds none of BDD's model once
        BDD is read, so no BDD fidelity lists it by the pattern it declares; a BDD realization holds its spec."""
        return bool(self.in_graph.source_root) and is_realization_document(file) and not is_bdd_realization(file)

    def _realization_documents(self) -> RealizationDocuments | None:
        """The realization documents beside what this read read, looked for once for each read; none before a read."""
        root = self.in_graph.source_root
        if not root:
            return None
        # Taken once, so a refresh on another thread that lets go of them between here and the answer still answers the
        # documents found (issue #299).
        realizations = self._realizations
        if realizations is None:
            realizations = self._realizations = RealizationDocuments(Path(root))
        return realizations

    def _record_developed_specs(self) -> None:
        """Whether each description and observation sits in a finished spec (``in_developed_spec``), one whose every
        signature has its test body, which the behavior fidelity's rules then leave alone."""
        finished = {spec.source.file for spec in self.in_graph.nodes("Spec") if spec.get_fact("developed", False)}
        # The fidelity each spec was read at, by what it holds: finished test bodies are development, signatures are
        # behavior. A realization's call graphs are not told apart from behavior here. Its blocks answer the spec's.
        for spec in self.in_graph.nodes("Spec"):
            spec.read_at(_REALIZATION if is_bdd_realization(Path(spec.source.file)) else "development" if spec.source.file in finished else "behavior")
        for kind in ("Observation", "Context"):
            for node in self.in_graph.nodes(kind):
                node.set_fact("in_developed_spec", node.source.file in finished)

    @property
    def clean_engineering_reading(self) -> PracticeReading | None:
        """The part of the Clean Engineering practice the graph this practice is read in reads too: the code each
        observation drives; none when the graph reads no Clean Engineering."""
        clean = self.graph.practices.loaded(CleanEngineering) if self.graph is not None else None
        return clean.reading if clean is not None else None

    def _add_spec(self, file: Path, relative: str) -> None:
        """The spec file's describe tree, read by the model of the file's language from the practice's own formats."""
        text = self._spec_text(file)
        if text is None:
            return
        spec = self.spec_as_read(file, text)
        self.specs.hold(relative, spec)
        spec.load_source_facts(text)
        spec.imported_classes = self._imported_classes(file, text)
        self._add_tree(spec, text.splitlines(), relative)

    def _imported_classes(self, file: Path, text: str) -> list[list[str]]:
        """The module and the name of each class text, the spec at file, imports."""
        return [list(reference) for reference in ScriptImports(text).class_references(file, Path(self.in_graph.source_root))]

    def files_read_with(self, path: Path) -> list[Path]:
        """The code spec a BDD realization at path names in its spec comment, from the project's top: the two are read
        as one spec only when the code spec is read with it (``_add_realization``), so an edit of the realization is
        written into the code too."""
        if not is_bdd_realization(path):
            return []
        root = Path(self.in_graph.source_root)
        named = [found.group(1) for line in text_at(path).splitlines() if (found := _REALIZED_SPEC.match(line))]
        return [whole_path(root / spec) for spec in named if (root / spec).is_file()]

    def _realization_files(self, root: Path) -> list[Path]:
        """The BDD realization documents a read reads: every one in a ``.context`` folder under the folders the scope
        keeps to, or only the edited ones when the scope names files."""
        if self.scope.edited_files is not None:
            return [file for file in self.scope.edited_files if is_bdd_realization(file)]
        return sorted({file for folder in self.scope.roots(root) for file in files_read_under(folder, {".md"}) if is_bdd_realization(file)})

    def _add_realization(self, file: Path, relative: str) -> None:
        """The spec a BDD realization document draws, read as its spec's source until development writes the spec in
        code (*RealizationSpec*), its spec at the document's title and each node of its tree at its own line. Once the
        code spec its spec comment names is read, the two are one spec: the code's, written in the document too."""
        text = self._spec_text(file)
        if text is None:
            return
        realization = RealizationSpec(text)
        lines = text.splitlines()
        developed = next((spec for spec in self.in_graph.nodes("Spec") if _names_spec(lines, spec.source.file)), None)
        if developed is None:
            self._add_tree(realization.spec, lines, relative, realization.title_line)
        else:
            self._join_tree(developed, realization.spec, lines, relative, realization.title_line)

    def _join_tree(self, developed: Node, spec: BddModel, lines: list[str], relative: str, first_line: int) -> None:
        """Make the spec a realization draws one node with developed, the code spec it names: developed takes the
        realization's title as its name and its lines as its place in the document, and each node of the tree at the
        path a node of the code's tree stands at takes its line there; a node only the realization draws is added at its
        line, under the node above it."""
        developed.written_at(Location(relative, first_line, max(first_line, len(lines))))
        developed.name = spec.name
        behavior = spec.behavior_nodes()
        parents = {id(node): node.parent for node in behavior}
        joined = {id(spec): developed}
        for node in behavior:
            parent = joined.get(id(parents[id(node)]), developed)
            location = Location(relative, node.line, node.end_line)
            held = next((edge.child for edge in self.graph.edges.from_parent(_BEHAVIOR_EDGES[node.type], parent) if edge.child.path == f"{parent.path}/{Name(node.name).kebab}"), None)
            if held is not None:
                held.written_at(location)
            else:
                node.load_span_facts("\n".join(lines[node.line - 1 : node.end_line]))
                held = self.in_graph.add(node, f"bdd:{node.type}:{relative}:{node.line}:{node.name}", location)
                self.graph.edges.link(_BEHAVIOR_EDGES[node.type], parent, held)
            joined[id(node)] = held

    def _spec_text(self, file: Path) -> str | None:
        """The spec file's text, a byte that is not UTF-8 read as a replacement character, so a spec saved in another
        code page is still read and checked; none for a file gone since the scan listed it."""
        try:
            return text_at(file, errors="replace")
        except OSError:
            return None

    def _add_tree(self, spec: BddModel, lines: list[str], relative: str, first_line: int = 1) -> None:
        """The spec, from first_line, the line that names it, to the file's end, and each node of its describe tree,
        each at its own lines with the facts its span holds."""
        behavior = spec.behavior_nodes()
        parents = {id(node): node.parent for node in behavior}
        added = {id(spec): self.in_graph.add(spec, f"bdd:Spec:{relative}", Location(relative, first_line, max(first_line, len(lines))))}
        self.graph.edges.link("owns", self.in_graph.root, added[id(spec)])
        for node in behavior:
            added[id(node)] = self.behavior_added(node, added.get(id(parents[id(node)]), added[id(spec)]), lines, relative)

    def behavior_added(self, node: "ModelNode", parent: Node, lines: list[str], relative: str) -> Node:
        """node, a describe, context or `it` of the realization at relative, whose text is lines, added under parent at
        its own lines with the facts its span holds."""
        node.load_span_facts("\n".join(lines[node.line - 1 : node.end_line]))
        added = self.in_graph.add(node, f"bdd:{node.type}:{relative}:{node.line}:{node.name}", Location(relative, node.line, node.end_line))
        self.graph.edges.link(_BEHAVIOR_EDGES[node.type], parent, added)
        return added

    def parts_as_read(self, file: str) -> "SpecAsRead | None":
        """file, a spec written in code or a BDD realization document, as it reads now, once an edit put a new block's
        lines in it (*SpecAsRead*); none for a file that is neither."""
        path = Path(self.in_graph.source_root) / file
        if not is_bdd_realization(path) and not self.reads_spec(path):
            return None
        return SpecAsRead(self, file)

    def spec_as_read(self, file: Path, text: str) -> BddModel:
        """The spec text holds, file's: a realization's as it draws it (*RealizationSpec*), else the describe tree the
        model of file's language reads, named by file's stem as a read of the working copy names it."""
        if is_bdd_realization(file):
            return RealizationSpec(text).spec
        spec = self.practice.formats.for_file(file).parse_code(text)
        spec.name = file.stem
        return spec


class SpecAsRead:
    """*SpecAsRead* are the *PartsAsRead* of a spec, written in code or drawn by a BDD realization document: the
    describe, context or `it` whose own lines it now begins at a line, read from the file as it is on disk now by the
    model of its format (``BddGraphReading.spec_as_read``), and that block recorded under its parent as a read of the
    file records it (*BddGraphReading* ``behavior_added``)."""

    def __init__(self, reading: BddGraphReading, relative: str) -> None:
        # The file is read from disk, so a batch of edits holding its writes writes them first.
        reading.graph.file_texts.write_held()
        self._reading = reading
        self._relative = relative
        file = Path(reading.in_graph.source_root) / relative
        text = text_at(file)
        self._lines = text.splitlines()
        self._spec = reading.spec_as_read(file, text)

    def part_at_line(self, line: int) -> "ModelNode | None":
        """The describe, context or `it` whose own lines begin at line; none when no block begins there."""
        return next((node for node in self._spec.behavior_nodes() if node.line == line), None)

    def line_at(self, path: str) -> int | None:
        """The line the file writes the block at path on, its spec's path first; none when it writes none there."""
        names, found = path.split("/")[1:], self._spec
        for name in names:
            found = next((block for block in found.held_blocks() if Name(block.name).kebab == name), None) if found is not None and hasattr(found, "held_blocks") else None
        return found.line if found is not None else None

    def recorded(self, part: "ModelNode", parent: Node) -> None:
        self._reading.behavior_added(part, parent, self._lines, self._relative)


class SpecsRead:
    """The describe tree each spec file holds, as the BDD reading read it, by the file's path from the reading's root: a
    render of the file draws from it rather than parsing the file again. A refresh read in a worker process hands this
    process the spec's nodes but not the tree it read, and a graph read back from a saved file read no file here, so a
    file written since, or never read here, is read again (*DocumentsRead*)."""

    def __init__(self, reading: BddGraphReading) -> None:
        self._reading = reading
        self._held: dict[str, object] = {}
        self._read = DocumentsRead()

    def hold(self, relative: str, spec: object) -> None:
        """Keep spec as the describe tree the file at relative, named from the root, holds: the reading just read it."""
        self._held[relative] = spec
        self._read.read(relative, self._root / relative)

    def of(self, relative: str) -> object | None:
        """The describe tree the spec file at relative, named from the root, holds; none for a file that is no spec or
        is not there."""
        file = self._root / relative
        if relative in self._held and not self._read.is_written_since(relative, file):
            return self._held[relative]
        if not file.is_file() or not self._reading.reads_spec(file):
            return None
        self.hold(relative, self._reading.practice.formats.for_file(file).parse_code(text_at(file, errors="replace")))
        return self._held[relative]

    @property
    def _root(self) -> Path:
        return Path(self._reading.in_graph.source_root)


class ObservationLinks:
    """Each observation invokes the operations and properties its realization starts from: what the nearest enclosing
    setup calls, the event the observation follows, and what the observation's own body calls or reads. Each describe
    aligns with the class it describes. A spec's code is resolved by the spec's own file as Clean Engineering's index
    knows it, given the classes the spec imports (``CodeFile.members_called_in``), so an observation invokes the member
    a call in the code it drives would invoke; a spec and the helpers only specs use drive the code under test, so they
    are never part of it: a call of one is followed through what it invokes, as Clean Engineering's own ``invokes``
    edges say, to the members of the code under test it reaches. A tool called by its name is that toolset's operation."""

    def __init__(self, bdd: BddGraphReading, clean: PracticeReading) -> None:
        self.bdd = bdd
        self.clean = clean
        self.graph = bdd.graph
        # The members of the code under test each member of test code reaches, by the member, read once per link.
        self.driven: dict[int, list[Node]] = {}

    def link(self) -> None:
        """Link the blocks of every spec on a whole read, and on a refresh those of the specs it links again
        (``RelinkedSpecs``), each dropping the links it had first; every other spec keeps the links the graph holds."""
        relinked = RelinkedSpecs(self.bdd, self.clean)
        by_file: dict[str, list[Node]] = {}
        for node in self.bdd.in_graph.nodes():
            if node.type in _BEHAVIOR_EDGES and node.source.file and not is_bdd_realization(Path(node.source.file)) and relinked.links(node.source.file):
                by_file.setdefault(node.source.file, []).append(node)
        if relinked.is_partial:
            self._forget_links_of({id(node) for nodes in by_file.values() for node in nodes})
        specs = {spec.source.file: spec for spec in self.bdd.in_graph.nodes("Spec")}
        for file, nodes in by_file.items():
            nodes.sort(key=lambda node: node.source.start_line)
            self._links_of(specs[file], nodes).link()

    def link_again(self, spec: Node, path: str) -> None:
        """Link again each `it` of spec at path or under it, dropping what it drove where it was before."""
        nodes = sorted((node for node in self.bdd.in_graph.nodes() if node.type in _BEHAVIOR_EDGES and node.source.file == spec.source.file), key=lambda node: node.source.start_line)
        moved = {id(node) for node in nodes if node.type == "Observation" and (node.path == path or node.path.startswith(f"{path}/"))}
        self._forget_links_of(moved)
        self._links_of(spec, nodes).link(moved)

    def align(self, described: Node) -> None:
        """Align described, a describe of a spec in code, with the class its words name."""
        spec = next((spec for spec in self.bdd.in_graph.nodes("Spec") if spec.source.file == described.source.file), None)
        if spec is not None and not is_bdd_realization(Path(spec.source.file)):
            self._links_of(spec, [described]).align(described)

    def _links_of(self, spec: Node, nodes: list[Node]) -> _SpecLinks:
        """The links of nodes, blocks of spec, read through its file with the classes it imports."""
        imports = [ClassReference(*pair) for pair in spec.get_fact("imported_classes") or []]
        return _SpecLinks(self, nodes, self.clean.code_index.file(spec.source.file, imports), spec.file_language == _PYTHON)

    def _forget_links_of(self, blocks: set[int]) -> None:
        """Drop the edges this linking records for blocks: each block's ``invokes`` and ``alignsWith``, and each
        member's ``invokedBy`` back to one of them, so a spec linked again holds only what it drives now."""
        self.bdd.in_graph.edge_index.drop(lambda edge: edge.kind in _LINK_KINDS and id(edge.parent) in blocks)
        self.clean.in_graph.edge_index.drop(lambda edge: edge.kind == "invokedBy" and id(edge.child) in blocks)


class _SpecLinks:
    """The links of one spec file's blocks, read through the spec's own file."""

    def __init__(self, links: ObservationLinks, nodes: list[Node], code_file: CodeFile, is_python: bool) -> None:
        self._graph = links.graph
        self._index = links.clean.code_index
        self._driven = links.driven
        self._test_code = links.bdd.test_code
        self._nodes = nodes
        self._file = code_file
        self._is_python = is_python

    def link(self, only: set[int] | None = None) -> None:
        """Link each block, or only those of the ids only names, each read with the blocks around it."""
        for index, node in enumerate(self._nodes):
            if only is not None and id(node) not in only:
                continue
            if node.type == "Description":
                self.align(node)
            if node.type != "Observation":
                continue
            enclosing = self._enclosing(index)
            setups = [self._setup_code(block) for block in enclosing]
            own = _SpecCode(node.source.text)
            # Each member the observation's code and its setups looked up on a class and reached no code under test by.
            unreached: list[str] = []
            # The setups run before the observation, outermost first, so each makes the locals the observation uses.
            before = "\n".join(code.code for code in reversed(setups))
            invoked = self._tool_operations(own) + self._called_in(own, before, unreached)
            # The nearest block that has a setup gives the event; a block with none passes to the one around it.
            at = next((index for index, code in enumerate(setups) if code.code.strip()), None)
            if at is not None:
                setup = setups[at]
                found = self._tool_operations(setup) + self._called_in(setup, "\n".join(code.code for code in reversed(setups[at + 1:])), unreached)
                invoked = found + [member for member in invoked if member not in found]
            for member in dict.fromkeys(invoked):
                self._graph.edges.relate("invokes", node, member)
                self._graph.edges.relate("invokedBy", member, node)
            keep_looked_up_unreached(node, sorted(set(unreached)))

    def _called_in(self, code: "_SpecCode", before: str, unreached: list[str]) -> list[Node]:
        """The members of the code under test the code calls and reads, after the code before it, directly or through
        the test support and the spec's own helpers it calls; a call that carries a tool by its name is transport, not
        the act, so it is none of them. Each member the code looked up on a class and reached no code under test by,
        test support's included, is added to unreached, so a refresh that declares such a member on a related class
        links the spec again (``RelinkedSpecs``)."""
        reach = self._file.reach_of(CodeSpan(code.code, None, {}, before))
        members = list(dict.fromkeys(reach.members))
        unreached.extend(reach.looked_up_unreached([member for member in members if member.source.file and not self._test_code.is_test_code(member.source.file)]))
        return [
            driven
            for member in members
            if member.source.file and member.name not in code.transports
            for driven in self._driven_by(member)
        ]

    def _driven_by(self, member: Node) -> list[Node]:
        """member itself when it is code under test; for a member of test code, each member of the code under test it
        invokes, in the order it calls them, followed through each member of test code it calls in turn."""
        if not self._test_code.is_test_code(member.source.file):
            return [member]
        if id(member) not in self._driven:
            # Kept empty first, so a helper that calls itself, or one that calls back the helper calling it, ends.
            self._driven[id(member)] = []
            reached = [
                driven
                for edge in self._graph.edges.from_parent("invokes", member)
                if edge.child.source.file
                for driven in self._driven_by(edge.child)
            ]
            self._driven[id(member)] = list(dict.fromkeys(reached))
        return self._driven[id(member)]

    def _tool_operations(self, code: "_SpecCode") -> list[Node]:
        """A tool is named by its toolset and operation, which is its address, so it is found without an import: the
        operation of the toolset a tool's name gives, in the spec's language family."""
        return [
            member
            for toolset, operation in code.tools
            for member in self._index.members_named(Name(operation).snake)
            if member.type == "Operation"
            and Name(member.get_fact("owner")).kebab == toolset
            and member.source.file
            and not self._test_code.is_test_code(member.source.file)
            and (member.file_language == _PYTHON) == self._is_python
        ]

    def align(self, described: Node) -> None:
        """A describe that writes no link to its class aligns with the imported class its subject opens with, `an order`
        or `a cart line that is new`; the longest name when several fit, none when no imported class is named."""
        if described.get_fact(ALIGNS_WITH.fact):
            return
        words = described.name.strip().lower()
        words = next((words[len(article):] for article in _ARTICLES if words.startswith(article)), words)
        imported = [node for node in self._file.imported_classes if not self._test_code.is_test_code(node.source.file)]
        named = [node for node in imported if f"{words} ".startswith(f"{Name(node.name).snake.replace('_', ' ')} ")]
        subject = max(named, key=lambda node: len(node.name), default=None)
        if subject is not None:
            self._graph.edges.relate("alignsWith", described, subject)

    def _enclosing(self, index: int) -> list[Node]:
        """Each describe or context around the node at index, innermost first."""
        observation = self._nodes[index]
        return [
            parent
            for parent in reversed(self._nodes[:index])
            if parent.type != "Observation" and parent.source.end_line >= observation.source.end_line
        ]

    def _setup_code(self, block: Node) -> "_SpecCode":
        """A describe's or context's own lines, after its opening line and before its first child."""
        start, end = block.source.start_line, block.source.end_line
        first_child = min((node.source.start_line for node in self._nodes if start < node.source.start_line <= end), default=end + 1)
        return _SpecCode("\n".join(_without_teardown(block.source.text.splitlines()[1:first_child - start])))


class _SpecCode:
    """A spec's lines as code: each tool its calls carry by name, the calls that carry them, and the code itself, without
    its strings, with the spec's own state on `self` read as locals, since a mamba spec keeps its fixtures there."""

    def __init__(self, text: str) -> None:
        named = [(match.group(1), match.group(2), match.group(3)) for match in _TOOL_NAMED.finditer(text)]
        self.tools = [(toolset, operation) for _transport, toolset, operation in named]
        self.transports = {transport for transport, _toolset, _operation in named}
        self.code = _SPEC_STATE.sub(r"\1", _QUOTED.sub('""', CodeSpan.code_of(text)))


def _read_as_code(file: Path, root: Path) -> bool:
    """Whether a read of the whole working copy under root reads file as code: one named by a refresh, such as a file in
    a ``.context`` folder, where a practice keeps documents, or in an ``external`` folder, is read only where a whole
    read would read it, so the two reads hold the same specs."""
    return _folder_read_as_code(file.parent, root)


def _folder_read_as_code(folder: Path, root: Path) -> bool:
    """Whether a read of the whole working copy under root reads the files of folder as code (``_read_as_code``)."""
    return not any(skips_folder(name) for name in folder.relative_to(root).parts)


def _names_spec(lines: list[str], spec: str) -> bool:
    """Whether a realization's lines name spec, a file from the folder BDD reads, in a spec comment, which names the
    spec from the project's top, a folder at or above it."""
    for line in lines:
        found = _REALIZED_SPEC.match(line)
        if found and (found.group(1) == spec or found.group(1).endswith(f"/{spec}")):
            return True
    return False


def _without_teardown(lines: list[str]) -> list[str]:
    """A block's lines without those that run after its observations, which clean up what the observation did and are
    no part of the event it observes."""
    teardown = _Teardown()
    return [line for line in lines if not teardown.holds(line)]


class _Teardown:
    """The teardown a walk down a block's lines is inside: a Python ``with after.each`` block, known by the indent of its
    opening line, or a script ``afterEach(`` call, known by the brackets still open; outside one, neither."""

    _SCRIPT = "script"

    def __init__(self) -> None:
        self._inside: str | None = None
        self._open_brackets = 0

    def holds(self, line: str) -> bool:
        """Whether line belongs to a teardown: one it opens, or one an earlier line opened and this line continues."""
        if self._inside == self._SCRIPT:
            return self._continues_script(line)
        if self._inside is not None and self._continues_python(line):
            return True
        self._inside = None
        return self._opens(line)

    def _continues_script(self, line: str) -> bool:
        self._open_brackets += _bracket_balance(line)
        if self._open_brackets <= 0:
            self._inside = None
        return True

    def _continues_python(self, line: str) -> bool:
        """A blank line, or one indented deeper than the ``with after.each`` that opened the teardown."""
        return not line.strip() or len(line) - len(line.lstrip()) > len(self._inside or "")

    def _opens(self, line: str) -> bool:
        python = _PYTHON_TEARDOWN.match(line)
        if python is not None:
            self._inside = python.group(1)
            return True
        if _SCRIPT_TEARDOWN.match(line):
            self._open_brackets = _bracket_balance(line)
            self._inside = self._SCRIPT if self._open_brackets > 0 else None
            return True
        return False


def _bracket_balance(line: str) -> int:
    """How many more round brackets line opens than it closes."""
    return line.count("(") - line.count(")")
