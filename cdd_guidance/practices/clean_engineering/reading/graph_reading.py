"""How Clean Engineering takes part in the graph: it reads each source file with the class model of its language, from
its own formats, and adds the folders, classes, properties, operations, and parameters it parsed to its graph as nodes;
a class its model documents describe is the same node as the class its code declares, and is added on its own while
no code declares it, so the rules check a design whose code is not written; and it keeps the class models those
documents describe, so a realization can follow an interaction the model gives a member.

The practice holds two parts for as long as it lives, its code index and its model documents, and makes a code read,
with the folders that read takes, for each read: what one read finds stays on that read, not on the practice."""

from __future__ import annotations

import os
import re
from pathlib import Path, PurePosixPath
from collections.abc import Iterable
from typing import Callable

from harness.agent_tools.progress import report_progress
from harness.annotations.name import Name
from harness.graph.documents_read import DocumentsRead
from harness.graph.edge import CAME
from harness.graph.file_lines import text_at
from harness.graph.graph import Node
from harness.graph.graph_sources import GraphSources
from harness.graph.kept_scans import KeptScans
from harness.graph.rule_reach import ChangeSoFar
from harness.guidance.guidance import PracticeGuidance
from harness.graph.load_scope import LoadScope
from harness.graph.location import Location
from harness.graph.names_in_text import NameInText
from harness.graph.node_metric import NodeMetric
from harness.graph.practice_reading import PracticeReading, context_documents, files_read_under
from harness.installation.context_config import CONFIG_NAME, ContextConfig
from harness.graph.model_node import schema_sync_paused
from harness.graph.skipped_folders import skips_folder
from harness.graph.schema_conformance import EXEMPT_FACT

from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.process.whole_path import whole_path

from cdd_guidance.practices.clean_engineering.model.base_class_model import MODEL_DOCUMENT_ENDING, MODULE_FUNCTION_HOLDER, CleanEngineeringModel, OoadClass
from cdd_guidance.practices.clean_engineering.model.class_parts import DependencyLinks
from cdd_guidance.practices.clean_engineering.measures.checked_measures import MEASURED_FACTS, MEASURES_TAKEN_FACT, CheckedCodeMeasures
from cdd_guidance.practices.clean_engineering.measures.code_measures import (
    CLASSES_DEPENDED_ON,
    IMPORT_LOOPS,
    INSTABILITY,
    MEASURES,
    METHODS_SET_OFF,
    MODULE,
    MODULES_IMPORTED,
    MODULES_IMPORTING,
    NODE_TYPES,
    SHOWN_WITHOUT_LIMIT,
    ChosenTools,
    NotMeasuredYet,
)
from cdd_guidance.practices.clean_engineering.measures.measures_waiting import MeasuresWaiting
from cdd_guidance.practices.clean_engineering.measures.measuring_tools import TOOLS, MeasuringTool
from cdd_guidance.practices.clean_engineering.reading.annotation_links import AnnotationLinks
from cdd_guidance.practices.clean_engineering.reading.call_links import FIELD_RELATIONSHIPS, CallLinks, ClassLinks, FieldLinks
from cdd_guidance.practices.clean_engineering.reading.drawn_documents import DrawnDocuments, is_drawing
from cdd_guidance.practices.clean_engineering.reading.relinked_files import ANSWER_NOT_KNOWN, ANSWERING_FACTS, RelinkedFiles, answered_class, own_fact
from cdd_guidance.practices.clean_engineering.reading.statement_links import StatementLinks
from cdd_guidance.practices.clean_engineering.model import CONSTRUCTOR_NAMES
from cdd_guidance.practices.clean_engineering.reading.code_file import CREATED_IN_THE_CONSTRUCTOR, CREATED_ON_EACH_CALL, CodeFile, CodeSpan, MemberAnswers, ModuleDeclarations
from cdd_guidance.practices.clean_engineering.reading.code_read import CARD_FACT, PARSED_TEXTS, PRODUCTION_FACT, PUBLIC_SOURCES_READ, SOURCE_ENCODING, ClassNodes, CodeFolders, CodeRead, DescribedClasses, FilesByFolder, described_folder, is_scanned
from cdd_guidance.practices.clean_engineering.model.module_context_files import CARD_NAME
from cdd_guidance.practices.clean_engineering.measures.read_facts import DESCRIBED_FACT, is_under
from cdd_guidance.practices.clean_engineering.reading.compared_facts import ComparedFacts
from cdd_guidance.practices.clean_engineering.reading.kept_bodies import KeptOperations, source_order
from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptByFile, KeptReads, text_digest
from cdd_guidance.practices.clean_engineering.reading.receiver_causes import OutsideImports
from cdd_guidance.practices.clean_engineering.reading.named_nodes import NamedNodes
from cdd_guidance.practices.clean_engineering.reading.folder_facts import FOLDER_TYPES, folders_of
from cdd_guidance.practices.clean_engineering.reading.folder_files import FolderFiles, declaring
from cdd_guidance.practices.clean_engineering.reading.card_lines import CardLines
from cdd_guidance.practices.clean_engineering.reading.class_names import class_names_in
from cdd_guidance.practices.clean_engineering.reading.names_used import IMPORTED, may_import, names_used_in
from cdd_guidance.practices.clean_engineering.reading.document_cards import CARD_READ_FACT, DocumentCards
from cdd_guidance.practices.clean_engineering.reading.code_node_types import CodeNodeTypes
from cdd_guidance.practices.source_code import CODE_LANGUAGES, ClassReference, HoldsProjectTestCode, ImportRoots, ScriptImports
from cdd_guidance.practices.source_code.script_paths import path_aliases
from cdd_guidance.practices.source_code.code_reach import KeptCodeFiles
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property

# The documents in a `.context` Clean Engineering reads besides class model documents: a module's card, whose words are
# facts of its module, and a bounded context's document, whose presence is one.
_CONTEXT_DOCUMENTS_READ = frozenset({CARD_NAME, "bounded-context.md"})
# The kinds of file a code measure is taken of.
_MEASURED_SUFFIXES = frozenset(suffix for language in CODE_LANGUAGES for suffix in language.suffixes)
# The edges by which code calls or reads a member: Clean Engineering's, a step's, a spec's and a test's alike.
_REACHING_KINDS = frozenset({"invokes", "retrievedUsing"})
# A name code writes, which may be a class or a function it calls or annotates with.
_WRITTEN_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class GraphReading(HoldsProjectTestCode, PracticeReading):
    """How Clean Engineering takes part in the graph: it reads the model documents, then the code, and holds a class a
    document describes and code declares as one node, written in both. Its classes are the classes the source view
    opens and folds, their operations and properties the members it opens a call to, and its checks run on each class
    as a whole. Every practice that links to the code asks its code index; a realization asks its model documents."""

    class_types = ("OoadClass",)
    # The writers the schema's written: blocks name: a class's arrows to the classes it acts on as it runs.
    link_writers = (DependencyLinks,)
    # Code in any other file, a spec and a step of a story may use a class or a member.
    linked_with = ("clean_engineering", "bdd", "stories")
    # A folder's digests of its files change with each edit of one; its rules read what the files document, kept apart.
    facts_of_the_reading = frozenset({PUBLIC_SOURCES_READ, PARSED_TEXTS})
    member_types = ("Operation", "Property")
    # A refresh makes each edge into a class or member it read again to the node read under the same identity, so the
    # files that call or name it keep their links (``PracticeLoading.carry_edges``).
    carries_edges = True
    # A call, a dependency, a member's type and an operation's return are linked from the file of the class or member
    # that calls or names the other; a class's module, the classes it extends or satisfies and those its fields hold,
    # from the class's own file.
    linked_from_parent_kinds = frozenset({"invokes", "dependsOn", "hasType", "returns", "belongsTo", "baseClass", "realizes", *FIELD_RELATIONSHIPS})
    # A member is invokedBy each spec observation or story step that calls it, and a class or module demonstrates and is
    # demonstratedThrough the examples that show it, is namedBy the steps that name it, retrievedUsing the examples that
    # retrieve it and usedBy the epics whose steps reach it: each linked from the spec's or story's side.
    linked_from_child_kinds = frozenset({"invokedBy", "demonstrates", "demonstratedThrough", "namedBy", "retrievedUsing", "usedBy"})
    class_node_type = "OoadClass"
    folder_types = frozenset(FOLDER_TYPES)
    types = CodeNodeTypes()
    anchor_types = {
        "module": "Module",
        "class": "OoadClass",
        "property": "Property",
        "operation": "Operation",
        "parameter": "Parameter",
        "package": "Package",
    }

    def owner_of(self, node: Node) -> str:
        """The class an operation or property belongs to; none for a module's function, which the class model gathers
        under a holder of its own (``MODULE_FUNCTION_HOLDER``)."""
        owner = super().owner_of(node)
        return "" if owner == MODULE_FUNCTION_HOLDER else owner

    def __init__(self, practice: PracticeGuidance) -> None:
        super().__init__(practice)
        self.code_index = CodeIndex(self)
        self.model_documents = ModelDocuments(self)
        # The model documents whose classes a batch edited and whose links are still to be made, by their paths.
        self.cards_unlinked: set[str] = set()
        # The tools a project's choices name, by that name; a spec stands its own in for an outside tool here.
        self.measuring_tools: dict[str, type[MeasuringTool]] = dict(TOOLS)
        # The choices read, with the session, or the folder the graph reads from, they were read for.
        self._chosen_tools: tuple[object, ChosenTools] | None = None
        # Each member the refresh under way, and those before it whose links are still owed, linked again that now calls
        # other members than it did; none after a whole read, nor in a refresh that reads no code.
        self.calls_changed: list[Node] | None = None
        # What each member of the files the refresh under way reads again called before it dropped them, with the scope
        # of that refresh (``refresh_begins``).
        self._calls_before: tuple[object, dict[str, set[str]]] | None = None
        # The class each member of those files returned or held before the refresh dropped them, by the member's identity,
        # with the scope of that refresh (``refresh_begins``).
        self._types_before: tuple[object, dict[str, str]] | None = None
        # The files the last read links, worked out once for its linking passes.
        self.relinked_files: RelinkedFiles | None = None
        # The attributes each class's own body assigns, by the class's id with the class and the text they were read
        # from, from the last read: a refresh works out only the classes read again or written since (``ClassLinks``).
        self.class_attributes: dict[int, tuple[Node, str, set[str]]] = {}
        # What the parts that compare the operations with each other keep of them, by the part (*KeptOperations*).
        self.kept_operations: dict[type, KeptOperations] = {}
        # The collections each code file assigned when *SecondRegistries* last compared them, by the file.
        self.collections_read: dict[str, tuple[tuple[str, frozenset[str]], ...]] = {}
        # The code files under the source root by their folder, kept while a scan lists the same ones.
        self.files_by_folder = FilesByFolder()
        # Every production code file on disk, by its path from the source root, with the scans and the test code it was told
        # apart by, kept while they stay the same (``production_files_under``).
        self._production_files: tuple[tuple, object, dict[str, Path]] | None = None
        # The drawings rendered beside what the last read read, looked for as its files are placed.
        self._drawn: DrawnDocuments | None = None

    def parts_as_read(self, file: str) -> "ClassModelAsRead | CodeFileAsRead":
        """file as it reads now, once an edit wrote a class's lines in it: a class model document (*ClassModelAsRead*),
        else a code file (*CodeFileAsRead*)."""
        return ClassModelAsRead(self, file) if file.endswith(".md") else CodeFileAsRead(self, file)

    def refresh_begins(self, files: list[Path]) -> None:
        """Note what each operation and property read from files calls, by its identity and theirs, before the refresh
        drops them: a member read again that calls what it called before drives what it drove, so the specs reaching
        code through it need not be linked again (``CallLinks.link``). What an earlier refresh found changed
        (``calls_changed``) is let go of, unless a practice still owes the links it made: kept, each story opened after
        a folder of code had BDD link again every spec the graph held. Note too the class each that code of any
        practice reaches answers or holds (``types_before_refresh``)."""
        if not self.graph.build.links_owed.owed:
            self.calls_changed = None
        # The names a rename finds the files using a member's name by (``ClassReferences.files_using``).
        self.names_in_text.search_again(files)
        read_from = self.in_graph.loading.from_root(files)
        edges = self.in_graph.edge_index
        members = [node for node in self.in_graph.naming_lines_where(read_from.__contains__) if node.type in ("Operation", "Property") and node.source.file in read_from]
        self._calls_before = (self.graph.scope, {node.node_id: {edge.child.node_id for edge in edges.from_parent("invokes", node)} for node in members})
        self._types_before = (self.graph.scope, self._answered_before([node for node in members if self._reached(node)]))

    def _answered_before(self, members: list[Node]) -> dict[str, str]:
        """The class each of members answered or held before the refresh under way, by its identity, worked out from the
        text each file of theirs was parsed from (``CodeIndex.answer_as_parsed``). When that text is not kept, as on the
        first refresh of a file after the graph was opened from its save, what they answered is not known
        (``ANSWER_NOT_KNOWN``), so each counts as answering another class now, and the code that calls it is linked again
        (card a3160cd96bba)."""
        if not members:
            return {}
        texts = {relative: self._text_parsed(relative) for relative in {member.source.file for member in members}}
        if any(text is None for text in texts.values()):
            return {member.node_id: ANSWER_NOT_KNOWN for member in members}
        self.code_index.answer_as_parsed(texts)
        return {member.node_id: answered_class(self.code_index, member) for member in members}

    def _text_parsed(self, relative: str) -> str | None:
        """The text Clean Engineering's last parse of the code file at relative read, as the kept code files still hold it
        (*KeptCodeFiles* ``as_kept``); none when they hold another text or none."""
        digest = self.parsed_digest(relative)
        kept = self.code_index.kept_files.as_kept(Path(self.in_graph.source_root) / relative) if digest is not None else None
        if kept is None or text_digest(kept.text.removeprefix("\ufeff")).hex() != digest:
            return None
        return kept.text

    def calls_before_refresh(self) -> dict[str, set[str]]:
        """What each member the refresh under way reads again called before it, by the member's identity; none on any
        other read."""
        held = self._calls_before
        return held[1] if held is not None and held[0] is self.graph.scope else {}

    def refresh_ends(self) -> None:
        """Have each part that compares the operations keep, of the nodes touched since it last read them, only those its
        next record reads (``KeptOperations.settle``), so the nodes the refresh replaced are freed now (card
        8ec20655334b)."""
        self._calls_before = None
        self._types_before = None
        for kept in self.kept_operations.values():
            kept.settle(self.in_graph)

    def rules_about_to_run(self) -> None:
        """Record the compared facts a read that ran no rule left to the rules (``ComparedFacts.waiting_recorded``), and
        take the code measures it left waiting (*MeasuresWaiting*), of those files alone."""
        ComparedFacts(self).waiting_recorded()
        MeasuresWaiting(self).take()

    @property
    def chosen_tools(self) -> ChosenTools:
        """The tool and the limit the project it reads chose for each code measure, read once for each project and
        again after each read: the project of the session the practice works in, else the folder the graph reads the
        practice from. Every node a limit rule measures asks, so the session's project, which is found by reading the
        disk, is looked up only when the choices are read. No folder above that one is looked in, so a sample or a
        fixture kept inside a project that measures its code is not measured by that project's choices."""
        session = self.practice.session
        held_for = session if session is not None else self.in_graph.source_root_path if self.in_graph is not None else None
        if self._chosen_tools is None or self._chosen_tools[0] != held_for:
            folder = session.checkout.root if session is not None else held_for
            self._chosen_tools = (held_for, ChosenTools.of_project(whole_path(folder)) if folder else ChosenTools(None))
        return self._chosen_tools[1]

    metric_node_types = tuple(node_type for node_types in NODE_TYPES.values() for node_type in node_types)

    def rule_metrics_of(self, node: Node) -> list[NodeMetric]:
        """The measures of production code a limit rule reads on node, each with its value and the project's limit:
        the one list the limit rules and the explorer tree's metrics group both read. After them come the measures
        shown for information (``SHOWN_WITHOUT_LIMIT``), each with its value and no limit. A project that holds its
        code to no limit has none, and neither does test code, which no production rule judges. A measure that counts
        what files not read yet may add to is not measured yet (``_waiting_for_files``), since a low number reads as code
        within its limit."""
        chosen = self.chosen_tools
        if node.type not in self.metric_node_types or not chosen.measures_code or self.test_code.is_test_code(node.source.file):
            return []
        limited = [(measure, chosen.limit(measure)) for measure in MEASURES if node.type in NODE_TYPES[measure.of]]
        waiting = self._waiting_for_files(node)
        held = [(measure, limit, None if measure.name in waiting else measure.value_on(node)) for measure, limit in limited if limit is not None or measure in SHOWN_WITHOUT_LIMIT]
        untaken = waiting | self._not_measured_yet(node) | self._left_waiting(node) if any(value is None for _measure, _limit, value in held) else set()
        return [
            NotMeasuredYet(measure.name, measure.label, None, limit, measure.least) if value is None else NodeMetric(measure.name, measure.label, value, limit, measure.least)
            for measure, limit, value in held
            if value is not None or measure.name in untaken
        ]

    def _waiting_for_files(self, node: Node) -> set[str]:
        """The names of the measures of node that a file the graph has not read yet may add to: what a class reaches
        through a class of such a file, and what a module imports, is imported by, and closes a loop of imports with.
        None on a graph read whole."""
        if not self.has_unread_links(node):
            return set()
        if node.type == "OoadClass":
            reached = (edge.child for kind in ("dependsOn", "baseClass") for edge in self.graph.edges.from_parent(kind, node))
            return {CLASSES_DEPENDED_ON.name, METHODS_SET_OFF.name} if any(child.is_named_only for child in reached) else set()
        if node.type != "Module":
            return set()
        waiting = {IMPORT_LOOPS.name}
        if self.files_unread_naming(node) != []:
            waiting |= {MODULES_IMPORTING.name, INSTABILITY.name}
        if self.not_read_yet(node):
            waiting |= {MODULES_IMPORTED.name, INSTABILITY.name}
        return waiting

    def _left_waiting(self, node: Node) -> set[str]:
        """The names of the measures of node a read that ran no rules left to the next run of the rules, as it left its
        file's (*MeasuresWaiting*): a class read with Rules off showed no measure at all, as if it had none to take."""
        if node.source is None or not MeasuresWaiting(self).holds(node.source.file):
            return set()
        return {measure.name for measure in MEASURES if node.type in NODE_TYPES[measure.of]}

    def _not_measured_yet(self, node: Node) -> set[str]:
        """The names of the measures of the module node that nobody has taken since its files last changed
        (``MEASURES_TAKEN_FACT``) and that no reason is kept for; none for any other node, and for a module that holds
        no production code, which is never measured."""
        taken = node.get_fact(MEASURES_TAKEN_FACT, None) or []
        names = {measure.name for measure in MEASURES if measure.of == MODULE and self.chosen_tools.supplied_by_a_tool(measure) and measure.name not in taken and not node.has_fact(measure.not_taken_fact)}
        return names if node.type == "Module" and names and self._holds_production_code(node) else set()

    def _holds_production_code(self, module: Node) -> bool:
        """Whether a file of the module's own folder, or of a package inside it, is production code."""
        own = [module, *(folder for folder in self.in_graph.nodes("Package") if is_under(folder.source.file, module.source.file))]
        return any(folder.get_fact(PRODUCTION_FACT, False) for folder in own)

    def production_files_under(self, folder: str) -> dict[str, Path]:
        """Each production code file on disk at or below folder, or every one when folder is empty, by its path from the
        source root: those of the folders the practice takes its files from, whether or not the graph read them. Every
        one is worked out again only when a scan lists other files: a check of one file asked for them all once for each
        module it measures, 0.13 s of each after-edit check on this repository (card bdf717056bba)."""
        every = self._every_production_file()
        return every if not folder else {relative: path for relative, path in every.items() if is_under(relative, folder)}

    def _every_production_file(self) -> dict[str, Path]:
        root, suffixes = Path(self.in_graph.source_root), set(self.practice.formats.suffixes)
        scans = tuple(KeptScans.of(self.graph).files(self.scope, top, suffixes) for top in self.scope.roots(root))
        kept = self._production_files
        if kept is not None and kept[1] is self.test_code and len(kept[0]) == len(scans) and all(one is other for one, other in zip(kept[0], scans)):
            return kept[2]
        found: dict[str, Path] = {}
        for listed in scans:
            found.update({path.relative_to(root).as_posix(): path for path in listed if path.suffix in _MEASURED_SUFFIXES})
        every = {relative: found[relative] for relative in sorted(found) if not self.test_code.is_test_code(relative)}
        self._production_files = (scans, self.test_code, every)
        return every

    def keep_code_measures(self, files: list[Path], checking: bool = True) -> None:
        """Keep the code measures of files as facts on the functions, classes and modules read from them, each supplied
        by the tool the project chose for the measure in the file's language, so the limit rules read them as they read
        any fact. checking says whether the rules run next: only then is every file of a module measured that nobody has
        measured yet, since a body changed by hand runs none. A project whose config chooses no tools keeps none."""
        if files and self.chosen_tools.measures_code:
            report_progress("clean_engineering · code measures")
            CheckedCodeMeasures(self, files, self.chosen_tools, self.measuring_tools, self._classes_linked_again(), checking).take()

    def forget_measures(self) -> None:
        """Keep no code measure, as after a read of every file: the next validate naming a file measures it again."""
        for node in self.in_graph.nodes():
            for fact in MEASURED_FACTS & node.data.keys():
                node.forget_fact(fact)

    def _classes_linked_again(self) -> list[Node]:
        """The classes the refresh under way kept whose own edges, or their members' edges, came or went, as a class
        whose calls into a file read again are linked again; none outside a refresh, and every class when the refresh's
        log of edges could not keep them all. A refresh measures only the classes of the files it read, so such a class
        kept the count of the methods it called before (card 2f5349326f11)."""
        if not self.graph.build.refreshing:
            return []
        log = self.in_graph.edge_index.logged_so_far()
        if log is None:
            return self.in_graph.nodes("OoadClass")
        net: dict[tuple, int] = {}
        parents: dict[tuple, Node] = {}
        for change, key, edge in log:
            net[key] = net.get(key, 0) + (1 if change == CAME else -1)
            parents[key] = edge.parent
        found: dict[int, Node] = {}
        for key, count in net.items():
            held = self._class_holding(parents[key]) if count else None
            if held is not None:
                found[id(held)] = held
        return list(found.values())

    def _class_holding(self, node: Node) -> Node | None:
        """node when it is a class, the class that owns it when it is a member, else none."""
        if node.type == "OoadClass":
            return node
        if node.type in ("Operation", "Property"):
            owner = self.graph.edges.direct_parent(node)
            return owner if owner is not None and owner.type == "OoadClass" else None
        return None

    def read_with(self, files: list[Path]) -> list[Path]:
        """The code files of the classes whose card changed in a model document among files: the class a document and
        code both write is one node, holding the document's facts and relationships beside the code's, so a refresh of
        the document reads that code again too, and the node holds what the document says now, as a fresh read leaves
        it. A class whose card reads as the node's read of it (*DocumentCards*) keeps its code's node, which the read of
        the document joins again at the card's place now.

        A refresh of code reads with it each model document above that code changed since the graph read it, since the
        read joins the code's classes to their cards as the document is now: read unnamed, the document gave the class
        its card's new line while the graph still said it held the old text, and the next edit of the card looked for
        that line in the old text and was refused (card 9e638dacde0f). Any other refresh reads no other file."""
        changed = self.model_documents.changed_above([path for path in files if not path.name.endswith(MODEL_DOCUMENT_ENDING)])
        documents = self.in_graph.loading.from_root([*(whole_path(path) for path in files if path.name.endswith(MODEL_DOCUMENT_ENDING)), *changed])
        if not documents:
            return []
        reads = {relative: self.model_documents.card_reads_now(relative) for relative in documents}
        joined = {node.source.file for node in self.in_graph.nodes("OoadClass") if node.source.file not in documents and self._card_changed(node, reads)}
        return sorted([*changed, *(Path(self.in_graph.source_root) / file for file in joined)])

    def _card_changed(self, node: Node, reads: dict[str, dict[str, list[str]] | None]) -> bool:
        """Whether a document of reads, each document's reads of its classes now by name, joined to node, the code's
        node of a class, gives it other than what the node's read of it took, or no longer gives it alone; a document
        gone, or one whose read the node does not keep, changed it."""
        kept = node.data.get(CARD_READ_FACT) or {}
        joined = {place[0] for place in (node.data.get(WRITTEN_IN_FACT) or {}).values()} | set(kept)
        for document in joined & reads.keys():
            now = reads[document]
            if now is None or document not in kept or now.get(Name(node.name).kebab, []) != [kept[document]]:
                return True
        return False

    def may_read(self, files: list[Path]) -> bool:
        """Whether a read of files may change what the practice holds, told by each file's name and place without
        listing its candidate files: a folder; a code file in a language it reads; a model document, or a drawing kept
        beside one; a module card or a bounded context, whose words are facts of their folder's module; or the project's
        config, which chooses its tools, limits and test code. Any other file, such as a story map or a drawio in a
        ``.context``, it reads none of (#127)."""
        return any(self._may_read_file(Path(file)) for file in files)

    def code_files_read_again(self, change: "ChangeSoFar", with_cards: bool = False) -> list[str] | None:
        """The files the refresh under way names that the practice reads, each from its source root, when each is a
        code file or a class model document still there whose nodes the refresh dropped to read again, or one that gave
        no node before or now, as a module of values alone, or a document whose every card its code declares, does;
        none when the refresh names none, or names a module card, the project's config, or a file gone or read for the
        first time, whose change a reading may read past what its nodes hold; a module card counts with_cards, for a
        reading that reads its words only as facts of its module. What a document says of a class is facts
        of the class's node, which a reading that reads them is asked about. A file the practice reads nothing of, such
        as a scenarios file Stories reads with its story tests, is left out: a step reworded in one worked out every
        compared fact and every test's reach again, and a card reworded by hand in a model document every compared
        fact, 3.4 s (card 3f1a7a65122c). A drawing kept beside a model document (``keeps_drawing``) counts with the
        document, since no reading reads a drawing: an edited_only validate names both, and the drawing worked out every
        compared fact, 57% of a 2.4 s check on this repository (card c62eddea46ce)."""
        named = [path for path in self.scope.named or [] if self.may_read([Path(path)])]
        held = self.in_graph.loading.from_root(named)
        if not named or len(held) != len(named) or not all(Path(path).is_file() for path in named):
            return None
        suffixes = {suffix for language in CODE_LANGUAGES for suffix in language.suffixes}
        read_now = {node.source.file for node in self.in_graph.nodes_read_now()}
        if any(not (Path(file).suffix in suffixes or self._is_model_document(file) or self.keeps_drawing(Path(file)) or (with_cards and PurePosixPath(file).name == CARD_NAME)) or (file not in change.dropped_files and file in read_now) for file in held):
            return None
        return sorted(held)

    def _is_model_document(self, file: str) -> bool:
        """Whether file, from the source root, is a class model document in a ``.context``."""
        path = PurePosixPath(file)
        return path.parent.name == ".context" and path.name.endswith(MODEL_DOCUMENT_ENDING)

    def _may_read_file(self, file: Path) -> bool:
        if file.is_dir() or (file.suffix.lower() in self.practice.formats.suffixes and not is_drawing(file)) or self.keeps_drawing(file):
            return True
        return file.parent.name == ".context" and (file.name.endswith(MODEL_DOCUMENT_ENDING) or file.name in _CONTEXT_DOCUMENTS_READ or file.name == CONFIG_NAME)

    def candidate_files(self, root: Path) -> list[Path]:
        """Every code file under root in a language the practice reads, the documents in a ``.context`` under it that it
        reads (the class model documents, each module card, whose words are facts of its module, and each bounded
        context's document, whose presence is one), and the project's config, which chooses the tools and limits of its
        code measures and names its test code. No other document in a ``.context``, such as a story map, is named, since
        the practice reads none of it."""
        config = ContextConfig(root).path
        documents = (path for path in context_documents(root) if path.name in _CONTEXT_DOCUMENTS_READ or path.name.endswith(MODEL_DOCUMENT_ENDING))
        found = {*files_read_under(root, self.practice.formats.suffixes), *documents}
        return sorted(found | ({config} if config.is_file() else set()))

    def fidelities_shown(self, node: Node) -> dict[str, str]:
        """The fidelity node shows each file it is written in to be at, as every practice's node shows them, and for a
        module its card (``.context/module-context.md``), whose words are facts of the module read from its folder, at
        the fidelity that creates modules. The drawings rendered from them are at the same fidelity (*DrawnDocuments*):
        a model document's drawio and whiteboard beside it, and the project's drawings of its modules for a module."""
        shown = super().fidelities_shown(node)
        card = str(node.get_fact(CARD_FACT, "") or "") if node.type == "Module" else ""
        if card:
            shown[card] = self.creating_fidelity(node)
        drawn = self._drawn_documents()
        if drawn is None:
            return shown
        drawings = {drawing: fidelity for file, fidelity in shown.items() for drawing in drawn.beside(file)}
        if card:
            drawings.update({drawing: shown[card] for drawing in drawn.of_modules()})
        return {**drawings, **shown}

    def _drawn_documents(self) -> DrawnDocuments | None:
        """The drawings rendered beside what this read read, looked for once for each read; none before a read."""
        root = self.in_graph.source_root
        if not root:
            return None
        if self._drawn is None:
            self._drawn = DrawnDocuments(Path(root))
        return self._drawn

    def keeps_drawing(self, file: Path) -> bool:
        """Whether file is a drawio or whiteboard drawn beside a model document, ``.context/*-model.md``: a render
        format of the document the graph holds nothing of (CDR 0006), refreshed with the document it is drawn from."""
        document = Path(file).with_suffix(".md")
        return is_drawing(Path(file)) and document.parent.name == ".context" and document.name.endswith(MODEL_DOCUMENT_ENDING)

    types_held_by_name = (*FOLDER_TYPES, "OoadClass")

    def files_of_names(self) -> list[Path]:
        """Each module's card, which names the module its folder is."""
        return [path for path in context_documents(Path(self.in_graph.source_root)) if path.name == CARD_NAME]

    def files_named_in_text(self) -> list[Path]:
        """Each code file a whole read reads, and each model document of the practice's own."""
        root = Path(self.in_graph.source_root)
        scope = LoadScope(self.graph.scope.folder).within(self.folders_taken_from)
        files = [(file.parent, file) for file in scope.source_files(root, _MEASURED_SUFFIXES)]
        # Asked of each folder once: every call that makes the graph current lists these files.
        scanned = {folder for folder in {folder for folder, _file in files} if is_scanned(folder, root)}
        return [*(file for folder, file in files if folder in scanned), *self.model_documents.every()]

    def names_found_in(self, file: Path, text: str) -> list[NameInText]:
        return class_names_in(file, text)

    def names_used_in(self, file: Path, text: str) -> frozenset[str]:
        return names_used_in(text)

    def files_unread_naming(self, node: Node) -> list[Path] | None:
        """Those that name a class, a member or a function in their code or their imports, a constructor by its class;
        those whose imports may lead to a folder, for a module or a package."""
        if not self.names_listed.holds_every_name:
            return None
        root, names, reads = Path(self.in_graph.source_root), self.names_in_text, self.graph.reads
        if node.type in FOLDER_TYPES:
            folder = node.source.file
            named = names.files_using(f"{IMPORTED}{PurePosixPath(folder).name}")
            found = [file for file in named if may_import(names.used_by(file), file.relative_to(root).as_posix(), folder)]
        elif node.type in ("OoadClass", "Operation", "Property"):
            name = str(node.get_fact("owner")) if node.name in CONSTRUCTOR_NAMES else node.name
            found = names.files_using(name, f"{IMPORTED}{name}")
        else:
            return None
        return [file for file in found if not reads.has_read(file)]

    def folders_listed_by(self, node: Node) -> list[Path]:
        """The folder node stands for and, for a class of the code, the folder of the model documents that card it, which
        a view reads (``files_viewed``): a card of theirs is its code's class only where the graph holds that class. A
        class's are the folders of the files its own file imports too, so its base and each class it uses are joined to
        the names those files give, without reading them. A class or a member of the code lists the folder of its own
        file too, so a class beside it that its code names outright, as `Board.reread(board)` names Board, is held by
        its name when the node is opened from a link, such as a story step that invokes it, with its package never
        opened; ``files_linked_in`` then reads that class's file (card 1a9155e3a5cb)."""
        if node.type in FOLDER_TYPES:
            return [self._folder_of(node)]
        if node.type not in ("OoadClass", "Operation", "Property") or node.source is None or not node.source.file:
            return []
        root = Path(self.in_graph.source_root)
        own = [(root / node.source.file).parent] if self._code_relative(whole_path(root), root / node.source.file) is not None else []
        if node.type != "OoadClass":
            return own
        imported = self.code_index.file(node.source.file).imported_files_of()
        documents = [file for file in self.files_viewed(node) if file.name.endswith(MODEL_DOCUMENT_ENDING)]
        return list({*own, *(document.parent.parent for document in documents), *((root / file).parent for file in imported)})

    def files_listed_in(self, folder: Path) -> list[Path]:
        """The source files of folder and, where it holds model documents, those documents and every source file under it,
        since a document cards the classes of the folders below too."""
        documents, suffixes = self.model_documents.of_folder(folder), self.practice.formats.suffixes
        if not documents:
            return FolderFiles(folder, suffixes).own()
        return [*documents, *(file for file in self.files_named_in_text() if file.suffix in suffixes and file.is_relative_to(folder))]

    def file_in_path(self, node: Node) -> str:
        """The name of the file of a class of test code, `output-spec` for `shop/output_spec.py`, so the class stands at
        `shop/output-spec/fidelity` in its module: a spec's classes are its own, as its language keeps them, and never
        take the path of the module's class of their name, nor of another spec's. Its underscore is how Python writes
        private, which a path leaves out to join a card's `- tidy()` to the code's `_tidy`, so a spec's `_Fidelity` took
        the path of the module's `Fidelity` (card 2d132380adab). Empty for any other node."""
        if node.type != "OoadClass" or node.source is None or not node.source.file or not self.test_code.is_test_code(node.source.file):
            return ""
        return Name(PurePosixPath(node.source.file).stem).kebab

    def is_unread(self, node: Node) -> bool:
        """A folder is unread until the names of its files are listed; any other node as ``PracticeReading`` says."""
        if node.type not in FOLDER_TYPES:
            return super().is_unread(node)
        return not self.names_listed.holds(self._folder_of(node)) and self.not_read_yet(node)

    def _folder_of(self, node: Node) -> Path:
        return whole_path(Path(self.in_graph.source_root) / node.source.file)

    def files_viewed(self, node: Node, looked_up: dict | None = None) -> list[Path]:
        """The file a node is read from and, for a class of the code, the model documents that card it, whose description
        of it a view shows; none for a folder, whose classes the graph holds by the names the text of its files gives."""
        if node.type != "OoadClass" or node.source.file.endswith(MODEL_DOCUMENT_ENDING):
            return super().files_viewed(node)
        looked_up = {} if looked_up is None else looked_up
        if node.source.file not in looked_up:
            viewed = super().files_viewed(node)
            looked_up[node.source.file] = viewed, self._cards_nearest(node.source.file, looked_up) if viewed else {}
        viewed, cards = looked_up[node.source.file]
        named = Name(node.name).kebab if cards else ""
        return [*viewed, *(document for document, names in cards.items() if named in names)]

    def _cards_nearest(self, file: str, looked_up: dict) -> dict[Path, set[str]]:
        """The model documents that may card a class of file, each with the kebab names its text cards: those in the
        ``.context`` of the folder that names the class's path, the nearest at or above file that holds one. What each
        folder holds is kept in looked_up."""
        root = whole_path(Path(self.in_graph.source_root))
        for folder in (root / file).parents:
            if folder not in looked_up:
                documents = self.model_documents.of_folder(folder)
                looked_up[folder] = {each: {Name(found.name).kebab for found in self.names_in_text.of(each)} for each in documents}
            if looked_up[folder] or folder == root:
                return looked_up[folder]
        return {}

    def files_behind(self, node: Node) -> list[Path]:
        """A folder's own source files, and the model documents that describe its classes; any other node's are the file it
        was read from."""
        if node.type not in FOLDER_TYPES:
            return super().files_behind(node)
        files = self._folder_files(node)
        return sorted([*files.own(), *files.described()])

    types_showing_links = ("OoadClass", "Operation", "Property")

    def files_linked_in(self, files: Iterable[Path], node: Node | None = None) -> list[Path]:
        """The files the code of node, a class or a member viewed, leads to by the names it writes, each once, which a
        view of it reads after its own file: of each name, the file an import of node's file brings it from, and the
        file of a class the graph holds by its name alone (``add_named``) that the file's imports or folder lead to
        (``CodeFile.may_mean_one_of``), as `Board.reread(board)` names a class beside it. The trees are read with no file
        read (card 9b39e3b56078), so a call naming a class of a file nobody opened was joined to nothing, and the
        operation showed no invokes and said nothing (card ae4342470feb). Only the names node's own code writes, its
        calls and annotations, never every import of its file: ticket.py's thirty imports took a class's view from 3 s
        to 25 s. None for files read with no node viewed, or a node of a file that is not code of this practice."""
        root = whole_path(Path(self.in_graph.source_root))
        if node is None or node.type not in self.types_showing_links or not node.source.file:
            return []
        relative = self._code_relative(root, root / node.source.file)
        if relative is None or not any(whole_path(path) == root / relative for path in files):
            return []
        named_only: dict[str, set[str]] = {}
        for held in self.in_graph.named_only("OoadClass"):
            named_only.setdefault(held.name, set()).add(held.source.file)
        code_file = self.code_index.file(relative)
        linked: list[str] = []
        for name in sorted(set(_WRITTEN_NAME.findall(self._code_naming_links(node)))):
            linked.extend(sorted(code_file.imported_files_of(name)))
            linked.extend(file for file in sorted(named_only.get(name, ())) if code_file.may_mean_one_of(name, {file}))
        return [path for file in dict.fromkeys(linked) if file != relative and (path := root / file).is_file()]

    def _code_relative(self, root: Path, path: Path) -> str | None:
        """path from root, when it is a code file of this practice under root; none for a model document or another file."""
        whole = whole_path(path)
        if whole.suffix not in self.practice.formats.suffixes or whole.name.endswith(MODEL_DOCUMENT_ENDING) or not whole.is_relative_to(root):
            return None
        return whole.relative_to(root).as_posix()

    def _code_naming_links(self, node: Node) -> str:
        """The code whose names node links: a member's own lines; a class's declaration line, which names its bases, and
        the lines of its properties, which name the classes it holds, never its operations' bodies, each read when it
        is opened."""
        if node.type != "OoadClass":
            return self.code_index.code_of(node)
        own = self.code_index.code_of(node).splitlines()[:1]
        held = [self.code_index.code_of(each) for each in self.in_graph.nodes("Property") if each.source.file == node.source.file and each.get_fact("owner") == node.name]
        return "\n".join([*own, *held])

    def files_toward(self, node: Node, below: str) -> list[Path]:
        """Of a folder, the model documents that card its classes, and of its own files only those declaring a class at
        the first part of below, or none when that part is a folder of its own or below is empty; any other node's are
        its files behind. A tool of a module writes its card or its folder and reads for itself each file it changes:
        with the module's files read first, the first edit of harness/graph's card waited over 30 s (card 1e5640d04bbb).
        An edit of a class card names the class by the path its code gives it, so the read joins the card to that code
        without reading the module: reading every file of harness/graph made each edit of graph-populate-model.md take
        25 to 78 s (card 9eb5fa46b8a1). A class the folder cards and none of its own files declares is looked for in the
        folders under it, whose code gives the class another path, so an edit at the card's own path is refused naming
        that one rather than written on the card alone (card e8ba6f4fecb3)."""
        if node.type not in FOLDER_TYPES:
            return self.files_behind(node)
        files = self._folder_files(node)
        if not below:
            return sorted(files.described())
        part = below.split("/")[0]
        if any(each.type in FOLDER_TYPES for each in self.in_graph.nodes_at_path(f"{node.path}/{part}")):
            return sorted(files.described())
        own = files.declaring(part)
        below_it = self.code_of_cards(Path(self.in_graph.source_root) / node.source.file, {part}) if not own and files.cards(part) else []
        return sorted([*own, *files.described(), *below_it])

    def code_of_cards(self, folder: Path, parts: set[str]) -> list[Path]:
        """Each code file under folder the graph has not read yet that declares a class at one of parts, the last part
        of the path of a class a model document of folder cards; only the text of each is searched."""
        under, reads = whole_path(folder), self.graph.reads
        files = [path for path in GraphSources(self.graph).files_of([self.practice.key]) if path.suffix in self.practice.formats.suffixes and path.is_relative_to(under)]
        return declaring([path for path in files if not reads.has_read(path)], parts)

    def _folder_files(self, folder: Node) -> FolderFiles:
        return FolderFiles(self._folder_of(folder), self.practice.formats.suffixes)

    def read_names(self) -> None:
        """Add each folder of code as its module or package, under the folder around it, with its card; no source file is
        read, and the classes their text names are listed as a folder is opened (``names_listed``)."""
        report_progress("clean_engineering · names")
        self.code_index.forget()
        folders = CodeFolders(self, LoadScope(self.graph.scope.folder).within(self.folders_taken_from))
        folders.add()
        folders.link()
        self.names_listed.forget()

    def hold_names(self, files: list[Path]) -> None:
        """Hold the classes files name, and those of each listed model document above one of them again: a class it alone
        carded may be declared there now. A folder above the graph's own is none of them: its documents have no path from
        the graph's folder, and once every name is listed ``NamesListed.holds`` says yes to any folder."""
        root = Path(self.in_graph.source_root)
        above = {folder for file in files for folder in file.parents if folder.is_relative_to(root) and self.names_listed.holds(folder)}
        documents = (document for folder in above for document in self.model_documents.of_folder(folder) if not self.graph.reads.has_read(document))
        super().hold_names(list(dict.fromkeys([*files, *documents])))
        self.code_index.forget()

    def nodes_named(self, files: list[Path]) -> list[Node]:
        """A class node at each class the text of files names, under the folder of its file: of a code file at the id its
        read gives it, so a card names the code's class before and after either is read, and of a model document only
        each class no code declares. A folder the graph does not hold yet is added."""
        documents = {file for file in files if file.name.endswith(MODEL_DOCUMENT_ENDING)}
        code = {file.relative_to(Path(self.in_graph.source_root)).as_posix(): file for file in files if file not in documents}
        held = self._folders_holding(code)
        nodes = [self._class_named(relative, held(relative), found) for relative, file in code.items() for found in self.names_in_text.of(file)]
        described = DescribedClasses(self, ClassNodes(self))
        for file in sorted(documents):
            relative = file.relative_to(Path(self.in_graph.source_root)).as_posix()
            uncoded = (found for found in self.names_in_text.of(file) if described.code_of(described_folder(relative), found.name) is None)
            nodes += [self._class_named(relative, self.model_documents.holder_of(relative), found) for found in uncoded]
        return nodes

    def _class_named(self, relative: str, folder: Node, found: NameInText) -> Node:
        """The node of a class the text of the file at relative names, under folder, held at the line that names it."""
        node_id = f"clean_engineering:{found.node_type}:{relative}:{found.name}"
        node = self.in_graph.add_named(found.node_type, found.name, node_id, Location(relative, found.line, found.line))
        self.graph.edges.link("owns", folder, node)
        return node

    def _folders_holding(self, code: dict[str, Path]) -> Callable[[str], Node]:
        """What gives the folder that holds a file of code, by its path from the source root, or the practice's root for a
        file in none; a folder of code the graph does not hold yet is added first."""
        held = {node.source.file: node for node in folders_of(self.in_graph)}
        unheld = [file for relative, file in code.items() if PurePosixPath(relative).parent.as_posix() not in (".", *held)]
        if unheld:
            folders = CodeFolders(self, LoadScope(self.graph.scope.folder, unheld))
            folders.add()
            folders.link()
            held = {node.source.file: node for node in folders_of(self.in_graph)}
        return lambda relative: next((held[above.as_posix()] for above in PurePosixPath(relative).parents if above.as_posix() in held), self.in_graph.root)

    def read_working_copy(self) -> None:
        """Keep the class model each model document describes, then read each source file with its language's class
        model, adding the folders, classes, properties, operations, and parameters it parsed as nodes, and each class a
        document describes. A read that names its files, as the refresh a validate asks for does, keeps the code
        measures of those files as facts too; a load that names the whole working copy (``LoadScope.over_whole``), as a
        spec's fixture loads its project, keeps none, because a measuring tool run over every file would slow every load
        of the graph. A refresh keeps them whatever it names, so a validate of the project's top folder measures it."""
        self.code_index.forget()
        # A file the refresh names gone, or the old path of one renamed, is no longer kept.
        self.code_index.kept_files.forget_gone(self.scope.named or [])
        self.code_index.outside_imports.forget_reaching(self.scope.named)
        self._drawn = None
        # The project's choices are read again with each read, so a limit changed in its config holds from the next one.
        self._chosen_tools = None
        with schema_sync_paused():
            self.model_documents.read()
            # The read works out the files it links again (``relinked_files``) once it has added every node.
            CodeRead(self).read()
        ClassLinks(self).link()
        AnnotationLinks(self).link()
        changed = CallLinks(self).link()
        self.calls_changed = None if changed is None else [*(self.calls_changed or []), *changed]
        StatementLinks(self).link()
        FieldLinks(self).link()
        ComparedFacts(self).record()
        if self.graph.build.refreshing or not self.scope.over_whole:
            # Only a rule reads a code measure: a read that runs none leaves its files' measures to the next run of the
            # rules (card 9b39e3b56078: the refresh that opened the saved graph after a deploy measured every changed
            # file, holding the graph for minutes with Rules off).
            edited = list(self.scope.edited_files or [])
            if self.graph.build.checking:
                self.keep_code_measures(edited)
            else:
                MeasuresWaiting(self).leave([file for file in edited if file.suffix in _MEASURED_SUFFIXES])
        self._exempt_test_code()

    def _exempt_test_code(self) -> None:
        """A spec, a test, or test support is no part of the model the schema describes, as no production rule judges it
        either: none of its nodes, and no folder holding only them, is held to the relationships its type requires."""
        requirements = self.in_graph.rule_run.schema.requirements
        # The fields each node type is required to relate by, worked out once a type: a node of a type required to
        # relate by none is never exempted, so whether it is test code is never asked (card 2f5349326f11).
        for kind in self.in_graph.node_types:
            fields = list({requirement.field for requirement in requirements if kind in requirement.owner.node_types})
            if fields:
                self._exempt_test_code_of(kind, fields)

    def _exempt_test_code_of(self, kind: str, fields: list[str]) -> None:
        """Exempt each node of kind that is test code from fields, the relationships its type requires."""
        for node in self.in_graph.nodes(kind):
            if (not self.test_code.is_test_code(node.source.file) and node.get_fact(PRODUCTION_FACT, True)):
                continue
            node.merge_fact(EXEMPT_FACT, list(fields))

    def types_before_refresh(self) -> dict[str, str]:
        """The class each member the refresh under way reads again, that code reaches, answered or held before it, as
        the code resolved it, by the member's identity (``answered_class``); none on any other read. A call chained
        after a member that answers another class now reaches another class's member (*ChangedDeclarations*
        ``_retyped``, card 155125af8de0)."""
        held = self._types_before
        return held[1] if held is not None and held[0] is self.graph.scope else {}

    def facts_changed_in_meaning(self) -> frozenset[str]:
        """The facts that write the class a member answers (``ANSWERING_FACTS``) when the read read again a member that
        answers or holds another class than before though those facts read as they did, as a member that writes no type
        whose `return` builds another class does: a practice whose code calls a member on what such a member answers is
        read again for it (card a3160cd96bba). A whole read, such as the one after a folder of code is removed, changed
        no declaration since a read before it (*RelinkedFiles* ``declarations`` none), so it names none."""
        declarations = self.relinked_files.declarations if self.relinked_files is not None else None
        return ANSWERING_FACTS if declarations is not None and declarations.retypes_members else frozenset()

    def _reached(self, member: Node) -> bool:
        """Whether code of any practice the graph holds calls or reads member: a step, a spec or a test as well as
        Clean Engineering's own code, each edge kept by the practice of the code that makes it."""
        return any(edge.kind in _REACHING_KINDS for practice in self.graph.practices.opened.values() for edge in practice.reading.in_graph.edge_index.reaching(member))

    def parsed_digest(self, relative: str) -> str | None:
        """The digest of the text (``text_digest``, as hex) Clean Engineering's last parse of the code file at relative,
        its path from the source root, was made from, read as a parse reads it, a byte-order mark left out; none for a
        file no read parsed, or whose last parse failed or gave a reason against it, and for one deleted or renamed since
        (``PARSED_TEXTS``). Kept on the nearest folder that holds the file, else the practice's root,
        so it stays through refreshes of other files and is saved with the graph."""
        folder = str(PurePosixPath(relative).parent)
        while folder not in ("", "."):
            for kind in FOLDER_TYPES:
                node = self.in_graph.node(f"clean_engineering:{kind}:{folder}")
                if node is not None and relative in (kept := own_fact(node, PARSED_TEXTS) or {}):
                    return kept[relative]
            folder = str(PurePosixPath(folder).parent)
        return (own_fact(self.in_graph.root, PARSED_TEXTS) or {}).get(relative)


class CodeIndex:
    """The code read into the practice's graph, by name: its classes, and its operations and properties, and each file as
    its code names things (*CodeFile*). Brought up to date once after each read, the first time a reader asks, so the type linking,
    every rule, and every practice that links to the code ask one index, and a graph read back from its saved file
    answers from the nodes it restored."""

    def __init__(self, reading: GraphReading) -> None:
        self._reading = reading
        self._classes = NamedNodes("classes by name", ("OoadClass",), _class_order)
        self._members = NamedNodes("members by name", ("Operation", "Property"), _member_order)
        # The classes each production file imports, by its path, as its folder kept them.
        self._imports: dict[str, list[ClassReference]] | None = None
        self._files: dict[str, CodeFile] = {}
        self._import_roots: ImportRoots | None = None
        # The classes that extend or satisfy each class, by its id, read once the inheritance edges are linked.
        self._extended_by: dict[int, list[Node]] | None = None
        # The classes each class extends, as the file it is written in names them, by the class's id with the class:
        # linking the calls of the files that import a well-used file asked it 1.5 million times (card 2f5349326f11).
        self._bases: dict[int, tuple[Node, list[Node]]] = {}
        # What each member answers where the code writes no type hint for it, read once per index.
        self.answers = MemberAnswers(self)
        # The code files' texts, for a reading of no graph, and the classes a file's text imports, kept from one read to
        # the next: a refresh asks them of every file the graph holds, and a file is read again only when it changed since.
        self._own_kept_files = KeptCodeFiles()
        # Whether a package's `__init__.py` that no read took still passes on what it imports (*CodeApart*).
        self.follows_files_not_read = False
        self._kept_imports = KeptReads(self._imports_read)
        # What each file declares at its top, and the names it imports from outside the code, kept by its path from one
        # read to the next while its text stays the same: each after-edit check worked them out again for every test
        # file it walked (card e18e6bae477d).
        self.declarations: KeptByFile[ModuleDeclarations] = KeptByFile(lambda text, _relative, is_script: ModuleDeclarations(text, is_script))
        self.outside_imports = OutsideImports(lambda: self.import_roots)
        # The text each code file a refresh reads again was parsed from, by its path from the source root, while the refresh
        # works out what the files' members answered before it (``answer_as_parsed``); none at any other time.
        self._as_parsed: dict[str, str] | None = None

    @property
    def kept_files(self) -> KeptCodeFiles:
        """The code files as they are now, each read again only when it changed since: the ones kept for the graph,
        which every reader of the graph shares (*KeptCodeFiles*)."""
        graph = self._reading.graph
        return KeptCodeFiles.of(graph) if graph is not None else self._own_kept_files

    def forget(self) -> None:
        """Drop the index, so the next question after a read indexes what the read added. What a file's text alone
        answers is kept (``declarations``, ``outside_imports``), read again once the text changes."""
        self._classes.renew()
        self._members.renew()
        self._imports = None
        self._files = {}
        self._import_roots = None
        self._extended_by = None
        self._bases = {}
        self.answers = MemberAnswers(self)
        self._as_parsed = None

    def answer_as_parsed(self, texts: dict[str, str]) -> None:
        """Answer, until the index is forgotten, from texts, the text each code file a refresh reads again was parsed
        from, by its path from the source root: a file and a member's own lines are read from disk when first asked, and
        by the time a refresh begins the file holds the text it reads now, so what a member answered before was worked
        out from the code after (card a3160cd96bba). What was worked out from the files so far is let go of."""
        self._as_parsed = texts
        self._files = {}
        self.answers = MemberAnswers(self)

    def parsed_text(self, relative: str) -> str | None:
        """The text the file at relative was parsed from while the index answers as parsed (``answer_as_parsed``); none
        for any other file, and at any other time."""
        return self._as_parsed.get(relative) if self._as_parsed is not None else None

    def code_of(self, member: Node) -> str:
        """member's own lines: as the text its file was parsed from holds them while the index answers as parsed, else
        as its node reads them."""
        parsed = self.parsed_text(member.source.file) if member.source.file else None
        if parsed is None:
            return member.source.text
        return "\n".join(parsed.splitlines()[max(0, member.source.start_line - 1) : member.source.end_line])

    @property
    def source_root(self) -> str:
        """The folder the code read is read from, which each node's file is named from."""
        return str(self._reading.in_graph.source_root)

    @property
    def import_roots(self) -> ImportRoots:
        """The folders the code's imports are read from, `src/` among them, as the project's folders are for this read."""
        if self._import_roots is None:
            self._import_roots = ImportRoots(Path(self.source_root))
        return self._import_roots

    def class_declaring(self, member: Node) -> Node | None:
        """The class that declares member; none for a module's function."""
        owner = member.get_fact("owner")
        if not owner or owner == MODULE_FUNCTION_HOLDER:
            return None
        return next((node for node in self.classes_named(owner) if node.source.file == member.source.file), None)

    def constructors_of(self, declared: Node) -> list[Node]:
        """The constructor the class declared writes; none when it writes none. It is found among the operations the
        class owns (``operations_of``), not among every constructor the code declares, which a class's lookup would read
        again for each class."""
        own = [
            member for member in self.operations_of(declared)
            if member.name in CONSTRUCTOR_NAMES and member.get_fact("owner") == declared.name and member.source.file == declared.source.file
        ]
        return sorted(own, key=lambda member: member.name)

    def operations_of(self, declared: Node) -> list[Node]:
        """The operations the class declared owns, in the order the read added them."""
        return [edge.child for edge in self._reading.graph.edges.from_parent("owns", declared) if edge.child.type == "Operation"]

    def span_of(self, member: Node, written: list[str] | None = None) -> CodeSpan:
        """The member's own code, as its node read it, or written, the lines its file now holds of it, the class that declares it, the type hint of each of its parameters, and how an object
        it builds is reached: in the constructor for a constructor or a field, whose initializer runs as its object is
        built, else on each call."""
        text = CodeSpan.code_of("".join(written) if written is not None else self.code_of(member)) if member.source.file else ""
        typed = {edge.child.name: str(edge.child.get_fact("type_hint") or "") for edge in self._reading.graph.edges.from_parent("hasParameter", member)}
        builds = member.name in CONSTRUCTOR_NAMES or (member.type == "Property" and not member.get_fact("is_property"))
        return CodeSpan(text, self.class_declaring(member), typed, creates=CREATED_IN_THE_CONSTRUCTOR if builds else CREATED_ON_EACH_CALL)

    @staticmethod
    def span_after(before: list[str], line: str) -> CodeSpan:
        """line alone, written in no class, read after the lines before it, which make the locals it names."""
        return CodeSpan(CodeSpan.code_of(line), before=CodeSpan.code_of("".join(before)))

    def file(self, relative: str, imports: list[ClassReference] | None = None) -> CodeFile:
        """The file at relative, from the source root, as its code names things. A production file's imports are those
        its folder kept; a file the read keeps no imports for, such as a spec, is given the imports its text names."""
        if imports is not None:
            return CodeFile(self, relative, imports)
        if relative not in self._files:
            kept = self._imports_of(relative) if self.has_imports(relative) else self._imports_written_in(relative)
            self._files[relative] = CodeFile(self, relative, kept)
        return self._files[relative]

    def _imports_written_in(self, relative: str) -> list[ClassReference]:
        """The classes and functions the text of a file the read keeps no imports for imports, such as test support
        (`rule_examples.py`, `spec_support.py`) or a spec's own helpers, so a call it makes on a class it imports is
        joined as a production file's is; none for a file that cannot be read."""
        text = self.answers.text_of(relative)
        if not text:
            return []
        root = Path(self.source_root)
        # A script's imports mean what its nearest tsconfig's path aliases say, so they are kept by those too.
        aliases = () if relative.endswith(".py") else tuple(path_aliases(root / relative, root).items())
        return list(self._kept_imports(text, relative, self.source_root, aliases))

    def _imports_read(self, text: str, relative: str, source_root: str, _aliases: tuple) -> list[ClassReference]:
        root = Path(source_root)
        return ScriptImports(text).class_references(root / relative, root)

    def imports_written(self, relative: str, text: str) -> None:
        """Keep what the file at relative imports as an edit just left its text, text, so the next rename or move of a class
        it now imports finds it; nothing for a file whose imports the read does not keep."""
        for folder in folders_of(self._reading.in_graph):
            kept = folder.get_fact("imported_classes_by_file") if folder.has_fact("imported_classes_by_file") else {}
            if relative in kept:
                root = Path(self.source_root)
                references = ScriptImports(text).class_references(root / relative, root)
                folder.set_fact("imported_classes_by_file", {**kept, relative: sorted(references)})
                self._imports = None
                self._files.pop(relative, None)

    def follows_imports_of(self, relative: str) -> bool:
        """Whether an import is followed through the file at relative to the class it passes on: one the read keeps the
        imports of, or, for a graph of some files alone, any, as its text writes them."""
        return self.follows_files_not_read or self.has_imports(relative)

    def has_imports(self, relative: str) -> bool:
        """Whether the read keeps the imports of the file at relative, as it does for each production file it read."""
        self._imports_of(relative)
        return relative in (self._imports or {})

    def _imports_of(self, relative: str) -> list[ClassReference]:
        if self._imports is None:
            self._imports = {}
            for folder in folders_of(self._reading.in_graph):
                kept = folder.get_fact("imported_classes_by_file") if folder.has_fact("imported_classes_by_file") else {}
                for file, references in kept.items():
                    self._imports[file] = [ClassReference(*reference) for reference in references]
        return self._imports.get(relative, [])

    def subclasses_of(self, declared: Node) -> list[Node]:
        """Every class that extends declared, at any depth, or satisfies it when it is a protocol, as the read's
        inheritance and realization edges (``baseClass``, ``realizes``) say."""
        if self._extended_by is None:
            self._extended_by = {}
            for edge in [*self._reading.in_graph.edge_index.of("baseClass"), *self._reading.in_graph.edge_index.of("realizes")]:
                self._extended_by.setdefault(id(edge.child), []).append(edge.parent)
        extended_by = self._extended_by
        found: list[Node] = []
        waiting = [declared]
        while waiting:
            for sub in extended_by.get(id(waiting.pop()), []):
                if sub not in found and sub is not declared:
                    found.append(sub)
                    waiting.append(sub)
        return found

    def is_protocol(self, declared: Node) -> bool:
        """Whether declared is a protocol, a class others satisfy by declaring its members (`class Washer(Protocol)`)."""
        return any(str(base).split("[")[0].rsplit(".", 1)[-1].strip() == "Protocol" for base in declared.get_fact("bases") or [])

    def common_base(self, classes: list[Node]) -> Node | None:
        """The nearest class every one of classes is or extends; none when they share none."""
        lines = [self._lineage(declared) for declared in classes]
        return next((candidate for candidate in lines[0] if all(candidate in line for line in lines[1:])), None) if lines else None

    def _lineage(self, declared: Node) -> list[Node]:
        """The class, then each class it extends, nearest first."""
        line = [declared]
        for current in line:
            line.extend(edge.child for edge in self._reading.graph.edges.from_parent("baseClass", current) if edge.child not in line)
        return line

    def bases_of(self, holder: Node, file: CodeFile | None = None) -> list[Node]:
        """The classes holder extends that the code reads, as file names them, by default the file holder is written in
        as the index reads it, whose answer is kept until the index is forgotten."""
        if file is not None:
            return self._bases_named(file, holder)
        kept = self._bases.get(id(holder))
        if kept is None or kept[0] is not holder:
            kept = self._bases[id(holder)] = (holder, self._bases_named(self.file(holder.source.file), holder))
        return kept[1]

    def _bases_named(self, file: CodeFile, holder: Node) -> list[Node]:
        named = (file.class_named(str(base).split("[")[0].split("<")[0].strip()) for base in holder.get_fact("bases") or [])
        return [base for base in named if base is not None and base is not holder]

    def classes_named(self, name: str) -> list[Node]:
        """The classes the graph holds called name, the code's before those a model document describes, then in the order
        of their node ids."""
        return self._classes.named(self._reading.in_graph, name)

    def members_named(self, name: str) -> list[Node]:
        """The operations and properties called name, the code's before those a model document describes, each class's
        operation before its property."""
        return self._members.named(self._reading.in_graph, name)

    def is_operation_of_a_class(self, name: str) -> bool:
        """Whether some class of the code declares an operation called name; a module's function is none."""
        return any(member.type == "Operation" and member.get_fact("owner") not in (None, "", MODULE_FUNCTION_HOLDER) for member in self.members_named(name))

    def functions_named(self, name: str) -> list[Node]:
        """The module functions called name, in the order ``members_named`` answers them."""
        return self._members.made_of(self._reading.in_graph, name, "functions", lambda members: [member for member in members if member.get_fact("owner") == MODULE_FUNCTION_HOLDER])

    def member_declared(self, holder: Node, name: str) -> Node | None:
        """The member called name that holder itself declares, an operation before a property; never a setter. Found by
        its name, its file and its class in one lookup: a refresh links every call the code makes, and looking among
        every member of a common name, such as every `__init__`, for each call took minutes (#157)."""
        return self._members.made_of(self._reading.in_graph, name, "declared", _by_file_and_owner).get((holder.source.file, holder.name))


def _class_order(declared: Node) -> tuple:
    """Where a class comes among those of its name: the code's before those a model document describes, then by id."""
    return declared.has_fact(DESCRIBED_FACT), declared.node_id


def _member_order(member: Node) -> tuple:
    """Where a member comes among those of its name: the code's before those of a model document, whose files are
    markdown, then the operations before the properties, then in source order."""
    return member.source.file.endswith(".md"), member.type, source_order(member)


def _by_file_and_owner(members: list[Node]) -> dict[tuple[str, str], Node]:
    """The first of members that is no setter in each file and owning class."""
    declared: dict[tuple[str, str], Node] = {}
    for member in members:
        if not member.get_fact("is_setter"):
            declared.setdefault((member.source.file, member.get_fact("owner")), member)
    return declared


class CodeFileAsRead:
    """*CodeFileAsRead* are the *PartsAsRead* of a code file: the class it declares at a line, or the member a class
    declares there, read from the file as it is on disk now by its language's class model, as a read of the code reads
    it (*CodeRead*), and that part recorded under its folder or its class as the read records it (*ClassNodes*)."""

    def __init__(self, reading: GraphReading, relative: str) -> None:
        # The file is read from disk, so a batch of edits holding its writes writes them first.
        reading.graph.file_texts.write_held()
        root = Path(reading.in_graph.source_root)
        file = root / relative
        module = reading.practice.formats.for_file(file).parse(text_at(file, encoding=SOURCE_ENCODING)).file_module()
        module.source_facts.load(file, root)
        self._relative = relative
        self._classes = module.classes
        for oclass in self._classes:
            oclass.source_facts.load()
            oclass.properties.extend(oclass.source_facts.constructor_fields())
        self._nodes = ClassNodes(reading)

    def part_at_line(self, line: int) -> OoadClass | Operation | Property | None:
        """The class the file declares at line, else the member a class declares there: a property its instances show,
        or an operation, each where a read places it."""
        for oclass in self._classes:
            if oclass.line == line:
                return oclass
            member = next((each for each in self._members_of(oclass) if self._line_of(each) == line), None)
            if member is not None:
                return member
        return None

    def recorded(self, part: OoadClass | Operation | Property, parent: Node) -> None:
        """Record part under parent: a class under its folder, a member under its class, each linked to the classes
        its type names, as a read of the code records them."""
        if isinstance(part, OoadClass):
            self._nodes.add(self._relative, parent, part)
            return
        part.keep_owner()
        shown = any(part is prop for prop in self._owner_of(part).public_properties)
        member = self._nodes.add_property(self._relative, parent, part) if shown else self._nodes.add_operation(self._relative, parent, part)
        self._nodes.link_member(parent, member)

    def _members_of(self, oclass: OoadClass) -> list[Operation | Property]:
        """The members a read adds under oclass: each property its instances show, then each operation that is not
        one of them (*ClassNodes* ``add``)."""
        shown = oclass.public_properties
        return [*shown, *(each for each in oclass.operations if not each.is_property or not any(each is prop for prop in shown))]

    def _owner_of(self, member: Operation | Property) -> OoadClass:
        return next(oclass for oclass in self._classes if any(member is each for each in self._members_of(oclass)))

    def shares_a_line(self, name: str) -> bool:
        """Whether two members of the class called name stand on one line, as a script's constructor and each field one of
        its parameters declares do, where ``part_at_line`` tells only the first."""
        lines = [self._line_of(each) for oclass in self._classes if oclass.name == name for each in self._members_of(oclass)]
        return len(set(lines)) < len(lines)

    def _line_of(self, member: Operation | Property) -> int:
        """The line a read places member at: an operation's first line, a field's own."""
        return member.source_lines[0] if isinstance(member, Operation) else (member.line or 1)


class ClassModelAsRead:
    """*ClassModelAsRead* are the *PartsAsRead* of a class model document: the class whose card it now writes at a path,
    read from the document as it is on disk now, and that class recorded under its folder, or the practice's root, as
    a read of the document records a class no code declares yet (*DescribedClasses* ``add_described``)."""

    def __init__(self, reading: GraphReading, relative: str) -> None:
        # The document is read from disk, so a batch of edits holding its writes writes them first.
        reading.graph.file_texts.write_held()
        self._relative = relative
        model = reading.model_documents.model_described_by(text_at(Path(reading.in_graph.source_root) / relative))
        self._classes = [oclass for module in model.modules for oclass in module.classes]
        self._nodes = ClassNodes(reading)
        self._described = DescribedClasses(reading, self._nodes)

    def part_at_line(self, line: int) -> OoadClass | Operation | Property | None:
        """The class whose card the document begins at line, its heading; else the member a card declares on line, as
        a read places each (*CardLines*)."""
        for oclass in self._classes:
            if oclass.line == line:
                return oclass
            member = next((each for each in [*oclass.public_properties, *oclass.operations] if each.line == line), None)
            if member is not None:
                return member
        return None

    def recorded(self, part: OoadClass | Operation | Property, parent: Node) -> None:
        """Record part under parent: a class under its folder or the practice's root, as a read records a class no code
        declares yet; a member under its class, as a read adds the members of a class (*ClassNodes*)."""
        if isinstance(part, OoadClass):
            self._described.add_described(self._relative, parent, part)
            return
        part.keep_owner()
        if isinstance(part, Property):
            self._nodes.add_property(self._relative, parent, part)
        else:
            self._nodes.add_operation(self._relative, parent, part)


class ModelDocuments:
    """The class models the practice's model documents describe, ``{folder}/.context/*-model.md``, by each document's
    path from the source root; a document another practice reads in a format of its own, such as DDD's domain model,
    is that practice's. A realization follows an interaction into a class the load left out through them, and the code
    read joins each class they describe to the code's node of it, or adds it at the document's lines."""

    def __init__(self, reading: GraphReading) -> None:
        self._reading = reading
        # The format the practice's model documents are written in, which reads each into the class model it describes.
        self._format: type[CleanEngineeringModel] = reading.practice.model_document_format
        self._models: dict[str, CleanEngineeringModel] = {}
        # When each document was last written, as it was when it was read: a document written since is read again.
        self._documents_read = DocumentsRead()
        # The documents of the folders the last read was in, by path from the source root, and those of them it kept as
        # they were read before: a refresh reads only some.
        self._in_scope: list[str] = []
        self._kept: set[str] = set()
        # The class cards of each document as it was last read, by the same path.
        self._cards: dict[str, DocumentCards] = {}
        # Whether the documents have been read for the graph the practice is in.
        self._read = False

    def read(self) -> None:
        """Read the documents of the folders in scope. A refresh reads only some documents, so the models the others
        describe stay; a whole load reads them all again. A refresh that names no model document keeps each one not
        written since it was read, until the code read asks for one of the classes it describes (``described_now``):
        parsing the three documents above a file and joining their eighty classes to their code again took a tenth of
        each one-file refresh of this repository (card 2f5349326f11)."""
        scope = self._reading.scope
        if scope.edited_files is None or not self._read:
            self._models, self._cards = {}, {}
            self._documents_read.forget()
        self._read = True
        self._in_scope, self._kept = [], set()
        names_a_document = any(Path(path).name.endswith(MODEL_DOCUMENT_ENDING) for path in (*(scope.edited_files or []), *(scope.named or [])))
        for file in self._files():
            relative = file.relative_to(self._root).as_posix()
            self._in_scope.append(relative)
            if relative in self._models and not names_a_document and not self._documents_read.is_written_since(relative, file):
                self._kept.add(relative)
                continue
            report_progress(f"clean_engineering · model · {relative}")
            self._read_document(file, relative)

    def _read_document(self, file: Path, relative: str) -> None:
        """Read the model document at file, relative from the source root, each class at its card's lines."""
        self._documents_read.read(relative, file)
        text = self._text_of(file)
        self._models[relative] = self.model_described_by(text)
        self._cards[relative] = DocumentCards(text, self._models[relative])

    def cards_of(self, relative: str) -> DocumentCards:
        """The class cards of the document at relative, its path from the source root, as its last read read them."""
        return self._cards[relative]

    def card_reads_now(self, relative: str) -> dict[str, list[str]] | None:
        """What a read of the document at relative, its path from the source root, takes for each class it describes
        now, by the kebab case of the class's name (*DocumentCards*); none for a document no longer there."""
        file = self._root / relative
        if not file.is_file():
            return None
        text = self._text_of(file)
        return DocumentCards(text, self.model_described_by(text)).reads_by_name()

    def described_now(self, changed: set[str]) -> list[tuple[str, OoadClass]]:
        """Each class the documents the last read read describe, with its document's path from the source root, in the
        order the documents and their cards give them. A document the read kept is read again when it describes a class
        of one of changed, the names, in kebab case, of the classes the read found in code or dropped; any other kept
        one describes what the graph holds already, each class joined to its code or standing for itself."""
        for relative in sorted(self._kept):
            if any(Name(oclass.name).kebab in changed for oclass in self._classes_of(self._models[relative])):
                self._read_document(self._root / relative, relative)
                self._kept.discard(relative)
        return [(relative, oclass) for relative in self._in_scope if relative not in self._kept for oclass in self._classes_of(self._models[relative])]

    def _classes_of(self, model: CleanEngineeringModel) -> list[OoadClass]:
        return [oclass for module in model.modules for oclass in module.classes]

    def holder_of(self, relative: str) -> Node:
        """The node the graph holds each class the document at relative, its path from the source root, describes and
        no code declares under: the folder the document describes, the one holding its ``.context``, else the
        practice's root. A class put beside any card of the document goes there too, whichever folder the code of the
        class beside it is in, so it is held where a read of the document holds it."""
        in_graph = self._reading.in_graph
        folder = Path(relative).parent.parent.as_posix()
        held = (in_graph.node(f"clean_engineering:{kind}:{folder}") for kind in FOLDER_TYPES)
        return next((node for node in held if node is not None), in_graph.root)

    def _text_of(self, file: Path) -> str:
        """The text of one model document, as it is on disk now."""
        return text_at(file)

    def model_described_by(self, text: str) -> CleanEngineeringModel:
        """The class model a document's text describes, read in the practice's model document format, each class at its
        card's lines."""
        return CardLines(text).place_every_class(self._format().parse(text))

    def model_of(self, relative: str) -> CleanEngineeringModel | None:
        """The class model the document at relative, its path from the source root, describes, as the graph's read
        holds it, each class at its card's lines; none for a file that is no model document the practice reads. A graph
        read back from a saved file reads the documents under its source root the first time it is asked, and a
        document written or changed since it was read is read again as it is now, so its drawing holds every class."""
        if not self._read:
            self.read()
        file = self._root / relative
        if self._is_document(file) and self._documents_read.is_written_since(relative, file):
            self._read_document(file, relative)
        return self._models.get(relative)

    def _is_document(self, file: Path) -> bool:
        """Whether file is a model document of the practice's own, there now: a graph built in a worker process reads
        its documents there and hands this process their nodes, not the models it read, so the reading in this process
        reads a document it never read, or one written since it read it, when asked for its model."""
        return file.name.endswith(MODEL_DOCUMENT_ENDING) and file.is_file() and not self._read_by_another_practice(file)

    @property
    def _root(self) -> Path:
        return Path(self._reading.in_graph.source_root)

    def _files(self) -> list[Path]:
        """Each scoped folder's and each of its parents' ``.context/*-model.md``, up to the root, as the graph's scope
        names them. ``.context`` is a skipped folder, so the code scan never reaches them."""
        scope = self._reading.scope
        edited = scope.edited_files
        folders = self._every_folder() if edited is None else {folder for folder in (self._root, *(scope.folders or [])) if self._reading.reads(folder)}
        named = {path for path in (edited or []) if path.name.endswith(MODEL_DOCUMENT_ENDING)}
        found = {model for folder in folders for model in (folder / ".context").glob(f"*{MODEL_DOCUMENT_ENDING}") if self._is_opened(model)} | named
        return sorted(document for document in found if not self._read_by_another_practice(document))

    def every(self) -> list[Path]:
        """Each model document of the practice's own under the folders it reads."""
        kept = (document for document in context_documents(self._root) if document.name.endswith(MODEL_DOCUMENT_ENDING) and self._reading.reads(document.parent.parent))
        return [document for document in kept if not self._read_by_another_practice(document)]

    def of_folder(self, folder: Path) -> list[Path]:
        """Each model document of the practice's own in the ``.context`` of folder."""
        return sorted(document for document in (folder / ".context").glob(f"*{MODEL_DOCUMENT_ENDING}") if not self._read_by_another_practice(document))

    def _is_opened(self, document: Path) -> bool:
        """Whether a read of the folders around document reads it: always, but on a graph opened by names, where only a
        document the graph has read is, so one waits until its folder is opened; opening one code file of harness/graph
        read its folder's three model documents and added 1,311 nodes of classes whose code nobody opened (card
        baf9af6cecfc)."""
        reads = self._reading.graph.reads
        return not reads.opened_by_names or reads.has_read(document)

    def changed_above(self, files: list[Path]) -> list[Path]:
        """Each model document of a folder that holds one of files, however deep, that changed since the graph read it."""
        root = whole_path(self._root)
        folders = {folder for file in files for folder in whole_path(file).parents if folder.is_relative_to(root)}
        documents = (document for folder in folders for document in (folder / ".context").glob(f"*{MODEL_DOCUMENT_ENDING}"))
        return [document for document in self._reading.changed_since_read(documents) if not self._read_by_another_practice(document)]

    def describes(self, folder: Path) -> bool:
        """Whether the ``.context`` of folder holds a model document of the practice's own."""
        return bool(self.of_folder(folder))

    def _read_by_another_practice(self, document: Path) -> bool:
        """Whether another practice the graph holds reads the document in a model format of its own."""
        own = self._reading.practice
        held = self._reading.graph.practices.held.values()
        return any(practice is not own and practice.reading.reads_model_document(document) for practice in held)

    def _every_folder(self) -> set[Path]:
        """Every folder under the folders the practice takes files from, or under the root."""
        folders = set()
        for top in self._reading.scope.roots(self._root):
            for dirpath, dirnames, _files in os.walk(top):
                dirnames[:] = [name for name in dirnames if not skips_folder(name)]
                folders.add(Path(dirpath))
        return folders
