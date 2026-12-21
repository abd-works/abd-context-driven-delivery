"""SavedGraph. The graph a folder keeps in its ``.context/graph.json``: every practice's nodes, edges, and violations,
each written and read by field name, so the graph's loader, the Validate action's reader, and the board read one shape.

A saved node names its ``node_id``, ``name``, ``type``, and ``practice`` the way ``graph.return_nodes`` names them, and a
saved violation is the same Violation data a returned node's rule lists, so a reader of either needs one set of names.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import threading
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, Callable, Collection, NotRequired, Protocol, TypeAlias, TypedDict

from harness.annotations.name import Name
from harness.graph.edge import Edge, EdgeIndex, EdgeRecord
from harness.graph.graph_file_written import GraphFileWritten
from harness.graph.graph_manifest import GraphManifest, GraphManifestUnreadable, overlay_names
from harness.graph.render_stamps import RenderStampsUnreadable, SavedStamps
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.json_parts import JsonParts, JsonPartsRead
from harness.graph.location import Location
from harness.graph.settled_heap import SETTLED_HEAP
from harness.graph.unsaved_graphs import UNSAVED_GRAPHS
from harness.graph.violation import Violation, ViolationData
from harness.installation.data_class import data_of
from harness.installation.json_file import JsonFile, JsonFileBusy

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node, PracticeNodes
    from harness.guidance.declared_outputs import RenderPlacement
    from harness.guidance.guidance import PracticeGuidance

_LOG = logging.getLogger(__name__)

GRAPH_FILE_NAME = "graph.json"
# The fact a node keeps of where it is written in each format besides its own file's (``Node.written_at``): by the
# format's name, the file, its first line and its last.
WRITTEN_IN_FACT = "written_in"
# The shape this code writes. A saved graph of any other shape is read as no saved graph, so the next load replaces it.
# Shape 6 names the story map's class StoryMap, where shape 5 named it StoryModel; shape 7 keeps each edge's facts, such
# as how a class reaches the class it depends on, which a graph saved in shape 6 lacks; shape 8 may keep the manifest of
# what the graph was made from (``GraphManifest``) beside its practices; shape 9 keeps each source a practice could not
# read (``unreadable_sources``) as a file and a reason, where shape 8 kept a "path: reason" string; shape 10 marks each
# relationship Clean Engineering reads from a class's field as read (``reached``), so a refresh makes it again, where
# shape 9 kept it unmarked, like one a person wrote; shape 11 keeps each lookup Clean Engineering's code made of a member
# on a class that reached no member (``looked_up_unreached``), which a refresh follows to the files a new member changes,
# and which a graph of shape 10 lacks for every member; shape 12 keeps the types a member answers whatever member a read
# asked first (*AnswerGroups*) and the edges a refresh carried to the nodes it read again, where a graph of shape 11 may
# keep an answer read in another order; shape 13 keeps a node of its own for each source file that does not parse
# (``UnreadableSource``), where a folder kept a list of them (``unreadable_sources``); shape 14 names what a UX screen or
# control shows ``shows`` and ``shows_scenarios``, its facts and its edges alike, where shape 13 kept the facts as
# ``story_keys`` and ``scenario_keys`` and the scenarios' edges as ``showsScenarios``; shape 15 names the UX links as the
# UX maps write them, an interaction's When→Then pair the fact ``pair`` and the edges ``when``, ``thens``, ``chrome_of``,
# ``from_screen``, ``to_screen``, ``nav_components`` and ``content_types``, where shape 14 kept the fact ``step_pair``
# and the edges ``whenStep``, ``thenSteps``, ``chromeOf``, ``from``, ``to``, ``navComponents`` and ``contentTypes``;
# shape 16 holds no story that only a story test gives once a story map is read (f31996b19), where shape 15 kept each one
# under the epic its test's folders named, marked ``not_on_story_map``, which a server restored from it went on drawing.
# A node is named by its path, so an ``identity`` key an older graph.json still writes on a node is not read.
SAVED_SHAPE_VERSION = 16

# What a node knows about itself beyond its place, by name, as a graph's parser read it and ``graph.json`` keeps it.
# One fact a node records: plain JSON data, as a parser read it.
FactValue: TypeAlias = Any
NodeFacts: TypeAlias = dict[str, FactValue]


class NodeIdentity(TypedDict):
    """What a node is called: the id its practice holds it by, the name the explorer shows, and its type. A node is
    made from it, and ``graph.json`` writes it as the first keys of the node's record."""

    node_id: str
    name: str
    type: str


class NodeRecord(NodeIdentity):
    """A node as ``graph.json`` writes it: what it is called, then its practice, its place, its stage, and its facts."""

    practice: str
    file: str
    line: int
    end_line: int
    stage: str
    facts: NodeFacts
    # The node's path in its practice (``Node.path``), kept only on a node a violation beside a report was found on.
    path: NotRequired[str]


class PracticeRecord(TypedDict):
    """A practice as ``graph.json`` writes it: violations as their data (``data_of``)."""

    source_root: str
    root_facts: NodeFacts
    nodes: list[NodeRecord]
    edges: list[EdgeRecord]
    violations: list[ViolationData]


class JudgmentRecord(TypedDict):
    """A judgment as the graph saved beside a validation report writes it: the judgment's text it was read from, as a
    digest, and each finding as its violation's data (``data_of``)."""

    made_from: str
    violations: list[ViolationData]


# How deep a graph file's objects and arrays are written a part at a time: the file, its practices, one practice, and its
# nodes, edges and violations, each of which is then encoded on its own (*JsonParts*).
_RECORDS_DEPTH = 4


class GraphDocument(TypedDict, total=False):
    """``graph.json`` as a whole: its shape version, the overlays it was loaded with, each practice by key, the manifest
    of what it was made from, when it was saved with one, and the judgment of the report it is saved beside, once read."""

    version: int
    overlays: list[str]
    practices: dict[str, PracticeRecord]
    held_beside: list[str]
    manifest: dict[str, Any]
    judgment: JudgmentRecord


class SavedRecordsTaker(Protocol):
    """What a graph file's records are handed to as each is read (*SavedGraphRecords*), such as the graph that holds
    them: each practice as the file names it, then that practice's nodes, edges and violations, one record at a time,
    so no record outlives its own taking."""

    def overlays(self, overlays: list[str]) -> None:
        """The pattern overlays the file was saved with, before its first practice is begun, so each node taken
        carries the rules those overlays add and keeps its violations of them."""
        ...

    def practice(self, key: str, source_root: str, root_facts: NodeFacts) -> bool:
        """Begin taking the practice called key, read from source_root, with the facts about it as a whole; whether its
        records are taken, the others being read past."""
        ...

    def node(self, record: NodeRecord) -> None: ...

    def edge(self, record: EdgeRecord) -> None: ...

    def violation(self, record: ViolationData) -> None: ...


class SavedGraphOutdated(Exception):
    """A saved graph in another shape than this code writes. Load the working copy again to replace it."""

    def __init__(self, source: str, version: int | str | None) -> None:
        super().__init__(f"{source or 'The saved graph'} is in shape {version!r}, not {SAVED_SHAPE_VERSION}; load the working copy again.")
        self.source = source
        self.version = version


class SavedGraphUnusable(Exception):
    """A saved graph a load cannot use, with the reason (``rebuilt``) the graph is opened by names instead: no graph is saved, the file cannot be read, it is in another shape, its manifest cannot be read or is missing, or it was made from other practices, roots or overlays. The reason goes into the progress, the answer and the session's log (``GraphReads.open_names``), so a save is never dropped without a word; a folder with no graph saved yet drops none, and has nothing to tell. With the render stamps the file keeps (``rendered``), when it was read far enough to say them, so the graph read whole again still knows the drawings it wrote, since the stamps say what is on disk, not what the graph was made under (card 9fc3aeeed014); none when it was not, or keeps none."""

    def __init__(self, path: Path, rebuilt: GraphRebuilt, rendered: SavedStamps | None = None) -> None:
        super().__init__(f"The saved graph at {path} cannot be used: {rebuilt.reason}.")
        self.path = path
        self.rebuilt = rebuilt
        self.rendered = rendered


class SavedJudgment:
    """The findings a judge failed a validation report's rules with, as the graph saved beside the report keeps them:
    each a violation on the node whose lines hold it, when the graph holds one, and the digest of the judgment's text
    they were read from (made_from), so a judgment the judge has changed since is read again. A graph no judgment was
    read into keeps none."""

    def __init__(self, made_from: str = "", violations: list[Violation] | None = None) -> None:
        self.made_from = made_from
        self.violations = list(violations or [])

    @classmethod
    def from_record(cls, record: JudgmentRecord) -> SavedJudgment:
        return cls(str(record.get("made_from") or ""), [Violation.from_data(item) for item in record.get("violations") or []])

    @property
    def record(self) -> JudgmentRecord:
        return {"made_from": self.made_from, "violations": [data_of(violation) for violation in self.violations]}


NO_JUDGMENT = SavedJudgment()


class SavedNode:
    """One node as the saved graph keeps it, read from its record: what it is, where it sits in its file, its stage,
    and its facts. A record that leaves out its place, or saves its line as 0, sits at no line: a node its read placed
    at none is kept at none, never at the first line of its file, where an edit of it would write over another node's
    lines (card e48b9d7f40ab)."""

    def __init__(self, record: NodeRecord) -> None:
        self.node_id = str(record["node_id"])
        self.name = str(record["name"])
        self.type = str(record["type"])
        self.practice = str(record["practice"])
        self.file = str(record.get("file") or "")
        self.line = int(record.get("line") or 0)
        self.end_line = int(record.get("end_line") or 0)
        self.stage = str(record.get("stage") or "")
        self.facts = dict(record.get("facts") or {})
        # The node's path in its practice, which a comment on the node names it by: kept only beside a report, for
        # the nodes its violations were found on (``SavedGraph.with_paths_from``); empty elsewhere.
        self.path = str(record.get("path") or "")

    @property
    def location(self) -> Location:
        """The lines the node sits on in its file."""
        return Location(self.file, self.line, self.end_line)

    @property
    def files(self) -> list[str]:
        """Each file the node is written in: its own, then the file of each other format it is written in
        (``Node.written_at``), such as the story test that writes again a scenario its markdown writes."""
        others = [str(place[0]) for place in (self.facts.get(WRITTEN_IN_FACT) or {}).values() if place]
        return [self.file, *[file for file in others if file and file != self.file]]

    def is_in(self, paths: list[str]) -> bool:
        """Whether one of the files the node is written in is one of paths or sits under one."""
        folders = [str(path).replace("\\", "/").strip("/") for path in paths if str(path).strip()]
        files = [file.replace("\\", "/") for file in self.files]
        return any(file == folder or file.startswith(f"{folder}/") for file in files for folder in folders)

    @classmethod
    def from_node(cls, node: Node) -> SavedNode:
        """node as the saved graph keeps it."""
        source = node.source
        return cls({
            "node_id": node.node_id,
            "name": node.name,
            "type": node.type,
            "practice": node.practice.key,
            "file": source.file,
            "line": source.start_line,
            "end_line": source.end_line,
            "stage": node.stage,
            "facts": node.facts,
        })

    def at_path(self, path: str) -> SavedNode:
        """This node kept at path, its path in its practice."""
        return SavedNode({**self.record, "path": path})

    @property
    def record(self) -> NodeRecord:
        record: NodeRecord = {
            "node_id": self.node_id,
            "name": self.name,
            "type": self.type,
            "practice": self.practice,
            "file": self.file,
            "line": self.line,
            "end_line": self.end_line,
            "stage": self.stage,
            "facts": self.facts,
        }
        if self.path:
            record["path"] = self.path
        return record


def _in_saved_order(files: dict[str, str | Path | None]) -> Callable[[Edge[str]], tuple[str, str, str]]:
    """The order a saved practice lists its edges in: by parent, kind and the file of the child, so a sort that keeps the
    order of equal keys lists the children a parent holds from one file as it holds them."""
    return lambda edge: (edge.parent, edge.kind, str(files.get(edge.child) or ""))


class SavedPractice:
    """One practice as the saved graph keeps it: the folder its source was read from, the facts about the practice as a
    whole (kept on its root, such as the Clean Engineering model's members), and its nodes, edges, and violations."""

    def __init__(self, name: str, source_root: str = "", root_facts: NodeFacts | None = None) -> None:
        self.name = name
        self.source_root = source_root
        self.root_facts: NodeFacts = dict(root_facts or {})
        self.nodes: list[SavedNode] = []
        self.edges: list[Edge[str]] = []
        self.violations: list[Violation] = []

    @classmethod
    def from_fields(cls, name: str, source_root: str, root_facts: NodeFacts, nodes: list[SavedNode], edges: list[Edge[str]], violations: list[Violation]) -> SavedPractice:
        """The practice called name read from source_root, with the facts about it as a whole and the nodes, edges, and
        violations it holds."""
        practice = cls(name, source_root, root_facts)
        practice.nodes = list(nodes)
        practice.edges = list(edges)
        practice.violations = list(violations)
        return practice

    @classmethod
    def from_practice(cls, practice: PracticeGuidance, files: SavedFiles) -> SavedPractice:
        """The practice as the graph that holds it has it now, only its nodes read from files and the edges files
        keeps. Its nodes are listed by id, their violations with them, and its edges by parent, kind and the file of their
        child, the children a parent holds from one file in the order it holds them, which a restore keeps, as a class's
        members in the order its file writes them: a refresh reads a file's nodes again at the end, so in the order held
        they moved on every save, and a diff of two saves, the graph's history, showed them all changed (the person,
        2026-12-16)."""
        nodes = sorted(files.kept_nodes(practice.reading.in_graph), key=lambda node: node.node_id)
        edges = files.kept_edges(practice.reading.in_graph.edge_index, nodes)
        return cls.from_fields(
            practice.key,
            practice.reading.in_graph.source_root,
            files.kept_root_facts(practice.reading.in_graph),
            [SavedNode.from_node(node) for node in nodes],
            sorted((edge.saved for edge in edges), key=_in_saved_order({node.node_id: node.source.file for node in nodes})),
            [violation for node in nodes for violation in node.violations],
        )

    @classmethod
    def from_record(cls, name: str, record: PracticeRecord) -> SavedPractice:
        return cls.from_fields(
            name,
            str(record.get("source_root") or ""),
            dict(record.get("root_facts") or {}),
            [SavedNode(item) for item in record.get("nodes") or []],
            [Edge.from_record(item) for item in record.get("edges") or []],
            [Violation.from_data(item) for item in record.get("violations") or []],
        )

    def root_in(self, folder: Path | None) -> Path | None:
        """The folder the practice's source was read from; folder when it was saved with none."""
        return Path(self.source_root) if self.source_root else folder

    def held_under(self, roots: set[str]) -> set[str]:
        """roots and every node an edge of the practice leads to from them, at any depth."""
        children: dict[str, list[str]] = {}
        for edge in self.edges:
            children.setdefault(edge.parent, []).append(edge.child)
        found, todo = set(), list(roots)
        while todo:
            node_id = todo.pop()
            if node_id not in found:
                found.add(node_id)
                todo.extend(children.get(node_id, []))
        return found

    def outside(self, paths: list[str], types: frozenset[str]) -> set[str]:
        """The ids of the practice's nodes of types that neither stand at one of paths nor are held under one that
        does, through the practice's edges: what lies outside the work those paths scope."""
        wanted = set(paths)
        inside = self.held_under({node_id for node_id, path in self._paths_by_id().items() if path in wanted})
        return {node.node_id for node in self.nodes if node.type in types and node.node_id not in inside}

    def _paths_by_id(self) -> dict[str, str]:
        """Each saved node's path, by its id: the kebab case of the name of each node its direct edges hang it under,
        from the top of its tree down, then its own (``Node.path``). The practice's root, which no node record keeps,
        starts every path."""
        parents = {}
        for edge in self.edges:
            if edge.type.display == "direct":
                parents.setdefault(edge.child, edge.parent)
        names = {node.node_id: Name(node.name).kebab for node in self.nodes}
        paths: dict[str, str] = {}
        for node_id in names:
            levels, at, seen = [], node_id, set()
            while at in names and at not in seen:
                seen.add(at)
                levels.append(names[at])
                at = parents.get(at, "")
            paths[node_id] = "/".join(reversed(levels))
        return paths

    @property
    def violated(self) -> SavedPractice:
        """This practice keeping only its violations and the nodes they were found on, each without its facts: what a
        reader of the violations needs to show them, a small part of a practice that can hold tens of thousands of nodes."""
        hit = {violation.node_id for violation in self.violations}
        nodes = [SavedNode({**node.record, "facts": {}}) for node in self.nodes if node.node_id in hit]
        return SavedPractice.from_fields(self.name, self.source_root, {}, nodes, [], self.violations)

    def with_paths_from(self, graph: Graph) -> SavedPractice:
        """This practice with each node kept at its path in graph, the graph it was saved from; a node graph no longer
        holds keeps none."""
        found = {node.node_id: graph.node(node.node_id) for node in self.nodes}
        nodes = [node.at_path(found[node.node_id].path) if found[node.node_id] is not None else node for node in self.nodes]
        return SavedPractice.from_fields(self.name, self.source_root, self.root_facts, nodes, self.edges, self.violations)

    @property
    def violations_by_node(self) -> dict[str, list[Violation]]:
        """The practice's violations, by the id of the node each was found on."""
        found: dict[str, list[Violation]] = {}
        for violation in self.violations:
            found.setdefault(violation.node_id, []).append(violation)
        return found

    @property
    def record(self) -> PracticeRecord:
        return {
            "source_root": self.source_root,
            "root_facts": self.root_facts,
            "nodes": [node.record for node in self.nodes],
            "edges": [edge.record for edge in self.edges],
            "violations": [data_of(violation) for violation in self.violations],
        }


class SavedGraph:
    """Every practice a folder's saved graph keeps, with the pattern overlays it was loaded with. A graph kept for the
    files a validate checks also names the folders of the other files the graph held (``held_beside``): a rule over a
    whole practice compared the checked files with those too, so its hits depend on them. A graph saved with its
    manifest keeps it beside the practices, so the two are written and read together and can never disagree. A graph
    saved with the render stamps of the drawings it wrote (``rendered``) keeps them beside its manifest, not in it, since
    they say what is on disk, not what one build read, so a save with no manifest keeps them too (card 24d58cf0409a)."""

    def __init__(
        self,
        overlays: list[str],
        practices: dict[str, SavedPractice],
        held_beside: list[str] | None = None,
        manifest: GraphManifest | None = None,
        judgment: SavedJudgment = NO_JUDGMENT,
        log_position: int = 0,
        rendered: SavedStamps | None = None,
        roots: dict[str, str] | None = None,
        checked: bool = False,
    ) -> None:
        self.overlays = list(overlays)
        self.practices = dict(practices)
        # The source root of each practice the file keeps, by its key, as its head says it before any practice's
        # records: a restore that reads the head alone knows every practice the file keeps (card bdf717056bba).
        self._head_roots = dict(roots or {})
        # Whether the rules had run on a node of it when it was saved, as its head says, so a graph opened on its head
        # alone knows a check was saved with it (*WholeCheck.saved_check_held*).
        self.checked = checked
        self.held_beside = list(held_beside or [])
        self.manifest = manifest
        self.judgment = judgment
        # The last change of the graph's change log this save holds.
        self.log_position = log_position
        # The render stamps this save keeps; none says nothing of them, so a save keeps those its file holds.
        self.rendered = rendered

    @property
    def roots(self) -> dict[str, str]:
        """The source root of each practice the file keeps, by its key: those its head names, and each practice it holds,
        so a graph read only as far as its head still says every practice it keeps and where each was read from."""
        return {**self._head_roots, **{name: practice.source_root for name, practice in self.practices.items()}}

    @property
    def practices_named_first(self) -> bool:
        """Whether the file this graph was read from names its practices and their roots before any practice's records,
        as every save writes it, so its head alone says what it keeps; a graph holding no practice names none to read."""
        return bool(self._head_roots) or not self.practices

    def at_log_position(self, position: int) -> SavedGraph:
        """This saved graph holding every change of the graph's change log up to position."""
        return SavedGraph(self.overlays, self.practices, self.held_beside, self.manifest, self.judgment, position, self.rendered, self._head_roots, self.checked)

    def with_manifest(self, manifest: GraphManifest) -> SavedGraph:
        """This saved graph keeping manifest, what it was made from."""
        return SavedGraph(self.overlays, self.practices, self.held_beside, manifest, self.judgment, self.log_position, self.rendered, self._head_roots, self.checked)

    def with_rendered(self, rendered: SavedStamps | None) -> SavedGraph:
        """This saved graph keeping rendered, the render stamps of the drawings its graph wrote; none says nothing of them."""
        return SavedGraph(self.overlays, self.practices, self.held_beside, self.manifest, self.judgment, self.log_position, rendered, self._head_roots, self.checked)

    def keeping_rendered(self, kept: SavedStamps | None) -> SavedGraph:
        """This saved graph as written over a file holding kept, its render stamps: kept as they are when this graph says
        nothing of them, as a graph that stamped no drawing saves it (card 264a2f807953); else its own
        put over them (``SavedStamps.over``), so a graph that stamped a drawing before it restored the saved stamps
        keeps every other drawing's (card 24d58cf0409a); either way without the stamp of a drawing gone from disk
        (``SavedStamps.standing``, card 8ccf373dd0e5)."""
        written = kept if self.rendered is None else self.rendered.over(kept)
        return self.with_rendered(None if written is None else written.standing())

    def with_judgment(self, judgment: SavedJudgment, judged: list[SavedNode]) -> SavedGraph:
        """This saved graph keeping judgment, and judged, the nodes its findings are on, in their practices beside the
        nodes it holds already, each once and without its facts: a graph saved beside a report keeps only the nodes its
        violations were found on."""
        practices = dict(self.practices)
        for node in judged:
            saved = practices.get(node.practice) or SavedPractice(node.practice)
            if all(held.node_id != node.node_id for held in saved.nodes):
                bare = SavedNode({**node.record, "facts": {}})
                saved = SavedPractice.from_fields(saved.name, saved.source_root, saved.root_facts, [*saved.nodes, bare], saved.edges, saved.violations)
            practices[node.practice] = saved
        return SavedGraph(self.overlays, practices, self.held_beside, self.manifest, judgment, self.log_position, self.rendered)

    def with_violations(self, found: dict[str, list[Violation]]) -> SavedGraph:
        """This saved graph keeping found too, violations by the key of the practice they were found in, as a check
        writes what an earlier one found in the files it did not read."""
        practices = dict(self.practices)
        for key, violations in found.items():
            saved = practices.get(key) or SavedPractice(key)
            practices[key] = SavedPractice.from_fields(saved.name, saved.source_root, saved.root_facts, saved.nodes, saved.edges, [*saved.violations, *violations])
        return SavedGraph(self.overlays, practices, self.held_beside, self.manifest, self.judgment, self.log_position, self.rendered)

    @classmethod
    def from_graph(cls, graph: Graph, files: list[str] | None = None, practices: list[str] | None = None) -> SavedGraph:
        """The graph as it is now; with files, only the nodes read from them, and the folders, two levels deep, of every
        other file the graph held a node of; with practices, only the practices of those keys."""
        saved_files = SavedFiles(files)
        opened = {name: practice for name, practice in graph.practices.opened.items() if not practices or name in practices}
        saved_files.survey([practice.reading.in_graph for practice in opened.values()])
        beside = [] if files is None else saved_files.folders_beside(graph)
        kept = {name: SavedPractice.from_practice(practice, saved_files) for name, practice in opened.items()}
        if files is None:
            # An edge of a practice restored that waits for one not restored yet is the practice's all the same.
            for name, practice in kept.items():
                practice.edges.extend(graph.practices.edges_waiting.of(name))
        checked = files is None and any(node.rules_have_run for practice in opened.values() for node in practice.reading.in_graph.nodes())
        return cls(graph.overlays, kept, beside, checked=checked)

    @classmethod
    def from_document(cls, document: GraphDocument, source: str = "") -> SavedGraph:
        """The saved graph a JSON document holds; ``SavedGraphOutdated`` when it is in another shape, and
        ``GraphManifestUnreadable`` when the manifest it keeps is not one, and ``RenderStampsUnreadable`` when its render
        stamps are not."""
        version = document.get("version")
        if version != SAVED_SHAPE_VERSION:
            raise SavedGraphOutdated(source, version)
        practices = document.get("practices") or {}
        kept = {name: SavedPractice.from_record(name, record) for name, record in practices.items()}
        manifest = GraphManifest.from_record(document["manifest"]) if "manifest" in document else None
        judgment = SavedJudgment.from_record(document["judgment"]) if "judgment" in document else NO_JUDGMENT
        rendered = SavedStamps.from_record(document["rendered"]) if "rendered" in document else None
        roots = {str(name): str(root or "") for name, root in document["roots"].items()} if isinstance(document.get("roots"), dict) else None
        return cls(list(document.get("overlays") or []), kept, list(document.get("held_beside") or []), manifest, judgment, int(document.get("log_position") or 0), rendered, roots, bool(document.get("checked")))

    @classmethod
    def from_text(cls, text: str, source: str = "") -> SavedGraph:
        """The graph a checked graph's text holds: a saved graph document, or the node list ``graph.return_nodes``
        answers with, whose rules' violations and candidates it keeps, each under the practice of its node (a node list keeps
        no pattern overlays, so only each practice's own scanners count); empty text holds no practices.
        ``SavedGraphOutdated`` for a saved graph in another shape."""
        return cls.from_read(JsonPartsRead.of_text(text, _RECORDS_DEPTH) if text and not text.isspace() else None, source)

    @classmethod
    def from_read(cls, read: JsonPartsRead | None, source: str = "") -> SavedGraph:
        """The graph read holds, as ``from_text`` reads a checked graph's text; none holds no practices. The document is
        read a part at a time (*JsonPartsRead*), never in one call that holds the interpreter of every thread, and the
        collector waits while it is made (``SETTLED_HEAP.paused_while_decoding``): a saved graph of 214 MB decoded whole held every
        call of the cdd server for seconds (#210)."""
        with SETTLED_HEAP.paused_while_decoding():
            document = read.document() if read is not None else {"version": SAVED_SHAPE_VERSION}
        if isinstance(document, list):
            return cls.from_violations([
                Violation.from_data({"practice": node.get("practice", ""), **hit})
                for node in document
                for rule in node.get("rules") or []
                if rule.get("status") in ("violating", "candidate")
                for hit in rule.get("violations") or []
            ])
        if not isinstance(document, dict):
            raise SavedGraphOutdated(source, type(document).__name__)
        saved = cls.from_document(document, source)
        _let_go(document)
        return saved

    @classmethod
    def from_file(cls, path: Path) -> SavedGraph:
        """The graph a checked graph file holds, read as ``from_text`` reads its text; a graph of this process saved
        there writes the changes it holds first (*UnsavedGraphs*)."""
        UNSAVED_GRAPHS.save_before_reading(path)
        data = path.read_bytes()
        return cls.from_read(JsonPartsRead.of_bytes(data, _RECORDS_DEPTH) if data and not data.isspace() else None, str(path))

    @classmethod
    def from_violations(cls, violations: list[Violation], overlays: list[str] | None = None) -> SavedGraph:
        """A graph that keeps only violations, each under the practice that found it: what a node list holds, or the
        violations of several graph files read together."""
        found: dict[str, list[Violation]] = {}
        for violation in violations:
            found.setdefault(violation.practice, []).append(violation)
        return cls(list(overlays or []), {name: SavedPractice.from_fields(name, "", {}, [], [], hits) for name, hits in found.items()})

    @property
    def document(self) -> GraphDocument:
        document: GraphDocument = {
            "version": SAVED_SHAPE_VERSION,
            "overlays": list(self.overlays),
        }
        if self.held_beside:
            document["held_beside"] = list(self.held_beside)
        if self.manifest is not None:
            document["manifest"] = self.manifest.record
        if self.rendered is not None:
            document["rendered"] = self.rendered.record
        if self.judgment.made_from:
            document["judgment"] = self.judgment.record
        if self.log_position:
            document["log_position"] = self.log_position
        if self.checked:
            document["checked"] = True
        document["roots"] = {name: practice.source_root for name, practice in self.practices.items()}
        # Last, so what the file says of itself is read before any practice, and a restore of one practice stops once
        # past it (``SavedGraphRecords.restored_into``).
        document["practices"] = {name: practice.record for name, practice in self.practices.items()}
        return document

    @property
    def text(self) -> str:
        return json.dumps(self.document, separators=(",", ":"))

    def written_at(self, file: str | Path) -> Path:
        """Write the graph as the whole of file, each node, edge and violation encoded on its own (*JsonParts*), so a
        big graph is never held as one text: the text ``text`` holds, without holding it."""
        return JsonParts(self.document, _RECORDS_DEPTH).written_at(file)

    @property
    def violated(self) -> SavedGraph:
        """This graph keeping, in each practice, only its violations and the nodes they were found on, with the overlays
        it was loaded with: what a validation report keeps beside it, so the board shows each violation on its node."""
        return SavedGraph(self.overlays, {name: practice.violated for name, practice in self.practices.items()})

    def with_paths_from(self, graph: Graph) -> SavedGraph:
        """This saved graph with each node kept at its path in graph, the graph it was saved from, so a page can comment
        on the node a violation beside a report was found on, which a comment names by its practice and path. Asked of
        a graph that keeps only its violated nodes, since each path is worked out from the graph."""
        return SavedGraph(self.overlays, {name: practice.with_paths_from(graph) for name, practice in self.practices.items()})

    def of_practices(self, keys: list[str]) -> SavedGraph:
        """This saved graph holding only the practices keys names."""
        return SavedGraph(self.overlays, {key: self.practices[key] for key in keys if key in self.practices})

    def merged_over(self, older: SavedGraph | None) -> SavedGraph:
        """This graph, keeping the practices an older saved graph holds that this one did not load, and this graph's
        manifest, never the older one's: a manifest says what one build read, and the older practices were not read by
        it, so a graph saved with no manifest keeps none, and the next check of it makes the graph again. Its render stamps
        are this graph's too; a save puts them over the older one's (``keeping_rendered``)."""
        kept = dict(older.practices) if older is not None else {}
        kept.update(self.practices)
        return SavedGraph(self.overlays, kept, manifest=self.manifest, log_position=self.log_position, rendered=self.rendered, checked=self.checked or (older is not None and older.checked))

    def holds(self, practice_roots: dict[str, Path], overlays: list[str]) -> bool:
        """True when this saved graph holds every practice asked for, each read from the same folder, with the same
        overlays applied."""
        return not self.differences_from(practice_roots, overlays)

    def differences_from(self, practice_roots: dict[str, Path], overlays: list[str]) -> list[str]:
        """Each way this saved graph is not a load of practice_roots with overlays: a practice it does not hold, one it
        read from another folder, or other overlays; none when it holds them all. Practices it holds besides are fine."""
        reasons = []
        for name, root in practice_roots.items():
            saved = self.roots.get(name)
            if saved is None:
                reasons.append(f"the saved graph holds no {name}")
            elif Path(saved).resolve() != Path(root).resolve():
                reasons.append(f"the saved graph read {name} from {Path(saved).resolve().as_posix()}, not {Path(root).resolve().as_posix()}")
        if overlay_names(self.overlays) != overlay_names(list(overlays)):
            reasons.append(f"the saved graph applied {_overlays_named(self.overlays)}, not {_overlays_named(list(overlays))}")
        return reasons

    def scope_name(self, practice_key: str, placement: RenderPlacement, root: Path) -> str:
        """What the practice's nodes were read from, as a name a declared path's one named part takes: the one file's
        own name as placement reads it off the fidelity's declared paths (``cart`` for ``cart_spec.py``), else its stem;
        for several files, the folder holding them all, or, when that is the folder the graph was read from, that
        folder (root when the graph names none). Empty when the graph holds no file of the practice."""
        practice = self.practices.get(practice_key)
        files = sorted({node.file for node in practice.nodes if node.file and PurePosixPath(node.file).suffix}) if practice is not None else []
        if not files:
            return ""
        if len(files) == 1:
            return Name(placement.own_name_of(Path(files[0])) or PurePosixPath(files[0]).stem).kebab
        shared = PurePosixPath(os.path.commonpath([PurePosixPath(file).parent.as_posix() or "." for file in files]))
        return Name(shared.name or Path(practice.source_root or root).name).kebab

    def violations(self, practices: list[str] | None = None) -> list[Violation]:
        """Every violation the saved practices hold; with practices, only those the named practices found."""
        return [violation for name, saved in self.practices.items() if not practices or name in practices for violation in saved.violations]


def _overlays_named(overlays: list[str]) -> str:
    return ", ".join(overlay_names(overlays)) if overlays else "no overlay"


class SavedFiles:
    """Which of a graph's nodes and edges a save keeps: with files, each a file or folder from its practice's source
    root, the nodes read from them and the edges that join two of them or one of them to the practice's root; every
    node and edge when no files are named. With files, a save also keeps every node holding a violation of a rule that
    runs over the whole working copy, which a validate reports wherever it is, unless it saves for the check after an
    edit (edited_only), which reports the violations on the edited files' nodes alone: the other files' stay with a full
    validate, and keeping them wrote and read back 4,000 nodes, 14 MB, on every check of one file on this repository
    (card 0ac705f75cda)."""

    def __init__(self, files: list[str] | None, edited_only: bool = False) -> None:
        self._named = None if files is None else [entry.replace("\\", "/").rstrip("/") for entry in files]
        self._edited_only = edited_only
        # Whether a node, or a node above it, is written in one of the files besides its own, by the node's id: one save
        # asks it of every node, edge and folder, and each node below asks it again of every node above.
        self._written_in_named: dict[int, bool] = {}
        # Whether each file is one of them, by its name, as a node names it: a save asks it of every end of every edge
        # it keeps and of every file a node is read from (card 60058fc5eccd).
        self._file_named: dict[str, bool] = {}
        # Whether some node of the graph saved is written in one of the files besides its own; unknown until ``survey``
        # looks, and then, when none is, no node's ancestors are walked, which places its practice's explorer tree first.
        self._some_written_in: bool | None = None
        # The nodes of each practice read from the files, and those holding a violation of a rule that runs over the whole
        # working copy, by their id, by the practice's part of the graph (``survey``).
        self._surveyed: dict[int, set[int]] = {}

    def survey(self, practices: list[PracticeNodes]) -> None:
        """Find the nodes of practices, the graph saved, that the files name (``PracticeNodes.naming_lines_where``), with
        those holding a violation of a rule that runs over the whole working copy, among the nodes whose rules were
        made, and look for one written in one of the files besides its own file, as a scenario is written again in a
        story test. A save then asks no other node whether it keeps it, which took a tenth of a one-file check on this
        repository, and a save that finds no node written in the files besides its own asks no node's ancestors:
        placing the explorer trees to walk them took seconds (card 2f5349326f11)."""
        if self._named is None:
            return
        written: list[Node] = []
        for in_graph in practices:
            named = in_graph.naming_lines_where(lambda file: self._names_file(file or ""))
            written.extend(node for node in named if node.data.get(WRITTEN_IN_FACT))
            chosen = {id(node) for node in named if self._names_file(node.source.file or "")}
            if not self._edited_only:
                chosen.update(map(id, in_graph.violated_over_all.nodes()))
            self._surveyed[id(in_graph)] = chosen
        self._some_written_in = any(self._written_besides_in_named(node) for node in written)

    def reads(self, node: Node) -> bool:
        """Whether node was read from one of the files, or it or a node above it is written in one of them besides its
        own file (``Node.places``), as a scenario its markdown writes, with its steps, is written again in a story test."""
        if self._named is None:
            return True
        return self._names_file(node.source.file or "") or self._written_in_files(node)

    def _names_file(self, file: str) -> bool:
        """Whether file, as a node names it, is one of the files or under one of the folders, worked out once a file."""
        known = self._file_named.get(file)
        if known is None:
            known = self._file_named[file] = self._names(file.replace("\\", "/"))
        return known

    def _written_in_files(self, node: Node) -> bool:
        """Whether node or a node above it is written in one of the files besides its own file, worked out once for each
        node over this save, since the graph does not change while it is saved."""
        if self._some_written_in is False:
            return False
        known = self._written_in_named.get(id(node))
        if known is None:
            known = self._written_besides_in_named(node) or (node.parent is not None and self._written_in_files(node.parent))
            self._written_in_named[id(node)] = known
        return known

    def _written_besides_in_named(self, node: Node) -> bool:
        """Whether node is written in one of the files besides its own (``Node.other_places``). The files its places
        name are looked at first, and only a node one of them names works out which of its places are besides its own,
        which asks each node's format: asking it of the seven thousand nodes written in two files took a fifth of a
        one-file check's save of its checked files (card 2f5349326f11)."""
        written = node.data.get(WRITTEN_IN_FACT)
        if not written or not any(place[0] and self._names(str(place[0]).replace("\\", "/")) for place in written.values()):
            return False
        return any(self._names(place.file.replace("\\", "/")) for place in node.other_places if place.file)

    def _names(self, file: str) -> bool:
        """Whether file is one of the named files or sits under a named folder; every file sits under ``.``, the top."""
        return any(item in (".", "") or file == item or file.startswith(f"{item}/") for item in self._named or [])

    def kept_root_facts(self, in_graph: PracticeNodes) -> NodeFacts:
        """The facts about one practice as a whole, kept on its root, that a save keeps: every one in a save of the whole
        graph, which a graph is opened from again (``PracticeRestore.nodes``); none in a save of named files, such as a
        validate's checked files, whose readers read only nodes, edges, violations and the folders held beside. After a
        restart a root's facts name every node whose rules are not yet run (*RulesNotRun*), 15 MB of this repository's
        graph, which each check after an edit wrote and read back for nothing (card 04578801d0f3)."""
        return in_graph.root.facts if self._named is None else {}

    def kept_nodes(self, in_graph: PracticeNodes) -> list[Node]:
        """The nodes of one practice a save keeps, in the order it holds them: each read from the files, or holding a
        violation of a rule that runs over the whole working copy, which a validate reports wherever it is, unless the save
        is for the check after an edit (``edited_only``). A node of a type loaded only when asked for is never kept, so a graph opened from the save holds none until asked again.
        Whether a type is loaded only when asked for is asked once for each type, not of each node: a save asked it of
        each of a hundred thousand nodes (card 2f5349326f11)."""
        reading = in_graph.practice.reading
        kinds = [kind for kind in in_graph.node_types if not reading.is_on_demand(kind)]
        chosen = self._surveyed.get(id(in_graph))
        if chosen is None or self._some_written_in is not False:
            return [node for kind in kinds for node in in_graph.nodes(kind) if self.reads(node) or (not self._edited_only and node.holds_violation_over_all)]
        return [node for kind in kinds for node in in_graph.nodes(kind) if id(node) in chosen]

    def keeps(self, edge: Edge[Node]) -> bool:
        """Whether edge joins two nodes read from the files, or one of them to its practice's root, and neither is loaded
        only when asked for."""
        parent, child = edge.parent, edge.child
        if _on_demand(parent) or _on_demand(child):
            return False
        if self._named is None:
            return True
        return all(self.reads(end) or end.type == "Practice" for end in (parent, child)) and (self.reads(parent) or self.reads(child))

    def kept_edges(self, index: EdgeIndex, nodes: list[Node]) -> list[Edge[Node]]:
        """The edges of index a save keeps (``keeps``), in their order; of a save of named files, by kind, each kind's in
        the order of the nodes they leave or reach, since no reader of one asks for theirs. When files are named, each kept edge has an end
        read from them among nodes, the nodes the save keeps, so only the edges of those nodes are asked about: asking
        it of every edge of the graph took about half a second of a one-file check on this repository (card
        2f5349326f11)."""
        if self._named is None:
            return [edge for edge in index.of() if self.keeps(edge)]
        near = {id(edge): edge for node in nodes if self.reads(node) for edge in (*index.leaving(node), *index.reaching(node))}
        kinds = {kind: place for place, kind in enumerate(index.kinds)}
        return sorted((edge for edge in near.values() if self.keeps(edge)), key=lambda edge: kinds[edge.kind])

    def folders_beside(self, graph: Graph) -> list[str]:
        """The folders, two levels deep, of the files graph holds a node of besides these files: read off each
        practice's index (``survey``) when no node is written in these files besides its own, so every node of the graph
        is not asked again."""
        files: set[str] = set()
        for practice in graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            if id(in_graph) in self._surveyed and self._some_written_in is False:
                files.update(file for file in in_graph.files_read() if file and not self._names_file(file))
                continue
            for node in in_graph.nodes():
                file = node.source.file
                if file not in files and not self.reads(node):
                    files.add(file)
        files -= {"", "."}
        # Read off each path's text: making a path of each of three thousand files took a fiftieth of a one-file check.
        beside = {file.replace("\\", "/").rpartition("/")[0] for file in files}
        return sorted({"/".join(folder.split("/")[:2]) or "." for folder in beside})


class SavedGraphRecords:
    """A graph file read a record at a time into what takes its records (*SavedRecordsTaker*): each practice's nodes,
    edges and violations are handed on as each is read from disk, a piece at a time (``JsonPartsRead.of_file``), and
    let go of once taken, so the read holds no more than the record it is on beside what takes them. Main's graph of
    247 MB read whole, then restored, held 1.3 GB of private bytes at the peak of every server start (card
    b9425cd866d9). What it answers is what the file says of itself, its practices with their roots and no records."""

    # Which of a practice's arrays hands its records to which of the taker's operations.
    _TAKEN_BY = {"nodes": "node", "edges": "edge", "violations": "violation"}

    def __init__(self, path: Path) -> None:
        self.path = path

    def restored_into(self, taker: SavedRecordsTaker, practices: Collection[str] | None = None) -> SavedGraph:
        """Hand each record of the file to taker as it is read, of the practices named alone when named; the saved graph
        the file holds, without its records. A file whose practices come after everything else it keeps, as every save
        writes it, is read only as far as the last practice named: the practices of this repository's graph are 314 MB,
        Stories the first 32 MB, and reading past the rest took 1.3 s of a story map's restore (card bdf717056bba); the
        saved graph then holds the practices read so far. A graph of this process saved there writes the changes it holds
        first (*UnsavedGraphs*). ``SavedGraphOutdated`` for a file of another shape, before any record is taken;
        ``ValueError`` for one that is not JSON, and ``GraphManifestUnreadable`` for a manifest that cannot be read, once
        taker took what was read before it."""
        UNSAVED_GRAPHS.save_before_reading(self.path)
        begun: dict[str, bool] = {}
        named = None if practices is None else frozenset(practices)

        def sink(path: tuple[str, ...], within: list[dict]) -> Callable[[Any], None] | None:
            if len(path) != 3 or path[0] != "practices" or path[2] not in self._TAKEN_BY:
                return None
            if within[0].get("version") != SAVED_SHAPE_VERSION:
                raise SavedGraphOutdated(str(self.path), within[0].get("version"))
            key, holder = path[1], within[-1]
            if named is not None and key not in named:
                if named <= set(begun) and "roots" in within[0]:
                    raise _PastPracticesNamed({**within[0], "practices": dict(within[1])})
                return _read_past
            if not begun:
                taker.overlays(list(within[0].get("overlays") or []))
            if key not in begun:
                begun[key] = taker.practice(key, str(holder.get("source_root") or ""), dict(holder.get("root_facts") or {}))
            return getattr(taker, self._TAKEN_BY[path[2]]) if begun[key] else _read_past

        try:
            with SETTLED_HEAP.paused():
                document = JsonPartsRead.of_file(self.path, _RECORDS_DEPTH, sinks=sink).document()
        except _PastPracticesNamed as past:
            document = past.document
        if not isinstance(document, dict):
            raise SavedGraphOutdated(str(self.path), type(document).__name__)
        return SavedGraph.from_document(document, str(self.path))


class _PastPracticesNamed(Exception):
    """The read of a saved graph's records is past every practice it was asked for, carrying what the file said of
    itself and the practices read so far, so it stops there."""

    def __init__(self, document: dict) -> None:
        super().__init__("past the practices named")
        self.document = document


def _read_past(_record: Any) -> None:
    """Take nothing of a record of a practice not taken."""


def _let_go(document: GraphDocument) -> None:
    """Let go of the records of a graph document read here, once the saved graph made from it holds what it keeps of
    them, so the memory they hold is freed before the rest of the restore runs."""
    for practice in (document.get("practices") or {}).values():
        for records in (practice.get("nodes"), practice.get("edges"), practice.get("violations")):
            if isinstance(records, list):
                records.clear()


def file_stamp(path: Path) -> tuple[int, int] | None:
    """The file's modification time and size, which change whenever it is written again; none when it is not there."""
    try:
        status = path.stat()
    except FileNotFoundError:
        return None
    return status.st_mtime_ns, status.st_size


class SavedGraphFile:
    """The ``.context/graph.json`` a folder's graph is saved in, and whether it holds the practices a load asks for.
    One holder at a time reads or writes it, in any process (``JsonFile.held``): Windows refuses the swap of a new
    graph.json while another process reads the old one, and a file of a hundred megabytes takes seconds to read, so two
    servers building one session's graph at once had the swap refused (GitHub #194)."""

    def __init__(self, folder: Path, report_progress: Callable[[str], None], path: Path | None = None) -> None:
        self.path = path if path is not None else folder / ".context" / GRAPH_FILE_NAME
        # The folder whose graph the file keeps, which the render stamps it holds are read under (``_rooted``).
        self._folder = folder
        self._report_progress = report_progress
        # Held by one holder at a time, in any process, while it is read or written (``save``).
        self._file = JsonFile(self.path)
        # The file as this object last read or wrote it: its time and size then, its practices and its log position.
        self._held: GraphFileWritten | None = None
        # The render stamps the file held then, none when it held none: what a save puts its own stamps over while the
        # file is as this object left it (``save``). A save that stamped none keeps them too.
        self._rendered: SavedStamps | None = None

    @property
    def is_saved(self) -> bool:
        """Whether a graph is saved in the file: none is before the folder's first save, of which a first open drops
        nothing, so it has no reason to tell."""
        return self._file.exists()

    def read(self) -> SavedGraph:
        """The saved graph; ``SavedGraphUnusable``, naming the reason, when no graph is saved, the file cannot be read,
        or it is not a saved graph of the shape this code writes, with a manifest that can be read. The file is a copy
        of what a load reads from the folder, so a load reads the folder again instead, and says why: also when another
        holder keeps the file past the wait, whether for the changes this process's graph holds for it, written first,
        or for the read itself. The file is held only while its text is copied, never while that text is parsed, which
        takes seconds for a graph of a hundred megabytes, so no other reader queues behind the parse (card
        09397f680bfb). A graph opened from the file is restored from it a record at a time instead (``restored_into``)."""
        try:
            UNSAVED_GRAPHS.save_before_reading(self.path)
            with self._file.held():
                data, stamp = self._copied()
        except JsonFileBusy as busy:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph is held by another writer: {busy}")) from busy
        saved = self._parsed(data)
        self._hold(saved, stamp)
        return saved

    @property
    def is_as_held(self) -> bool:
        """Whether the file is as this object last read or wrote it, so what it keeps of a practice not read yet is what
        it kept then."""
        held = self._held
        return held is not None and self._stamp() == held.stamp

    def restored_into(self, taker: SavedRecordsTaker, practices: Collection[str] | None = None) -> SavedGraph:
        """Hand each record of the saved graph to taker as it is read (*SavedGraphRecords*), of the practices named alone
        when named; the saved graph, without its records, as ``read`` answers it. The file is held only while it is copied to a file of this read's own beside
        it, by the system, never while that copy is read, and the copy is removed once read. ``SavedGraphUnusable`` naming
        the reason as ``read`` does, once taker took what was read before the reason was found."""
        try:
            UNSAVED_GRAPHS.save_before_reading(self.path)
            with self._file.held():
                reading, stamp = self._copied_beside()
        except JsonFileBusy as busy:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph is held by another writer: {busy}")) from busy
        try:
            saved = self._restored(reading, taker, practices)
        finally:
            reading.unlink(missing_ok=True)
        self._hold(saved, stamp)
        return saved

    def _copied_beside(self) -> tuple[Path, tuple[int, int] | None]:
        """A copy of the file beside it under a name of this read's own, with the file's time and size;
        ``SavedGraphUnusable`` when no graph is saved, or the file cannot be copied."""
        if not self._file.exists():
            raise SavedGraphUnusable(self.path, GraphRebuilt("no graph is saved yet"))
        self._report_progress("Reading the saved graph")
        reading = self.path.with_name(f"{self.path.name}.reading-{os.getpid()}-{threading.get_ident()}")
        try:
            shutil.copyfile(self.path, reading)
        except OSError as unreadable:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph {self.path} cannot be read: {unreadable}")) from unreadable
        return reading, self._stamp()

    def _restored(self, reading: Path, taker: SavedRecordsTaker, practices: Collection[str] | None = None) -> SavedGraph:
        """The saved graph the copy at reading holds, its records handed to taker; ``SavedGraphUnusable`` naming why
        when it cannot be used, with the render stamps a graph saved in another shape keeps, as ``kept_for`` gives them,
        so a graph opened by names after an upgrade still lists the drawings a render wrote (card 9fc3aeeed014). The file
        is read whole for them only then, once an upgrade."""
        try:
            return self._rooted(SavedGraphRecords(reading).restored_into(taker, practices))
        except GraphManifestUnreadable as unreadable:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph's manifest cannot be read: {unreadable}")) from unreadable
        except RenderStampsUnreadable as unreadable:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph's render stamps cannot be read: {unreadable}")) from unreadable
        except SavedGraphOutdated as outdated:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph is in shape {outdated.version}, not {SAVED_SHAPE_VERSION}"), self._rendered_of_outdated_at(reading)) from outdated
        except ValueError as unreadable:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph {self.path} cannot be read: {unreadable}")) from unreadable

    def _rendered_of_outdated_at(self, reading: Path) -> SavedStamps | None:
        """The render stamps the saved graph of another shape copied at reading keeps (``_rendered_of_outdated``); none
        when the copy cannot be read as one document."""
        try:
            document = json.loads(reading.read_bytes())
        except (OSError, ValueError):
            return None
        return self._rendered_of_outdated(document) if isinstance(document, dict) else None

    def _copied(self) -> tuple[bytes, tuple[int, int] | None]:
        """The file's bytes and its time and size, read while this holder has the file; ``SavedGraphUnusable`` when no
        graph is saved, or the file cannot be read."""
        if not self._file.exists():
            raise SavedGraphUnusable(self.path, GraphRebuilt("no graph is saved yet"))
        self._report_progress("Reading the saved graph")
        try:
            return self.path.read_bytes(), self._stamp()
        except OSError as unreadable:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph {self.path} cannot be read: {unreadable}")) from unreadable

    def _parsed(self, data: bytes) -> SavedGraph:
        """The saved graph data holds, as ``read`` answers it, read a part at a time (*JsonPartsRead*), giving way to the
        calls beside a run in the background, with the collector waiting (``SETTLED_HEAP.paused_while_decoding``): ``json.loads`` of a
        214 MB graph held every call of the cdd server for seconds (#210)."""
        try:
            with SETTLED_HEAP.paused_while_decoding():
                document = JsonPartsRead.of_bytes(data, _RECORDS_DEPTH).document()
        except ValueError as unreadable:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph {self.path} cannot be read: {unreadable}")) from unreadable
        if not isinstance(document, dict):
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph {self.path} cannot be read: expected an object, found {type(document).__name__}"))
        try:
            saved = SavedGraph.from_document(document, str(self.path))
        except SavedGraphOutdated as outdated:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph is in shape {outdated.version}, not {SAVED_SHAPE_VERSION}"), self._rendered_of_outdated(document)) from outdated
        except GraphManifestUnreadable as unreadable:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph's manifest cannot be read: {unreadable}")) from unreadable
        except RenderStampsUnreadable as unreadable:
            raise SavedGraphUnusable(self.path, GraphRebuilt(f"the saved graph's render stamps cannot be read: {unreadable}")) from unreadable
        _let_go(document)
        return self._rooted(saved)

    def _rooted(self, saved: SavedGraph) -> SavedGraph:
        """saved with the render stamps it keeps under this file's folder (``SavedStamps.rooted_at``): a graph.json
        copied from another checkout names that checkout's drawings, none of them a file here (card 8ccf373dd0e5)."""
        return saved if saved.rendered is None else saved.with_rendered(saved.rendered.rooted_at(self._folder))

    def _rendered_of_outdated(self, document: GraphDocument) -> SavedStamps | None:
        """The render stamps document, a saved graph of another shape, keeps, as this shape writes them, such as a graph
        saved before an upgrade keeps them; none when it keeps none, or keeps them in another form, which is logged, since
        the graph is read whole again either way and only loses which drawings it wrote."""
        rendered = document.get("rendered")
        if not isinstance(rendered, dict):
            return None
        try:
            return SavedStamps.from_record(rendered).rooted_at(self._folder)
        except RenderStampsUnreadable as unreadable:
            _LOG.warning("the render stamps the saved graph %s keeps in another shape cannot be read, so none are kept: %s", self.path, unreadable)
            return None

    def save(self, saved: SavedGraph) -> Path:
        """Write saved over what the file holds: the practices it keeps that saved does not hold stay in the file. A file
        that cannot be used keeps nothing worth keeping, since a load would not read it, so saved replaces it. The file
        is read for them only when saved may not hold every practice it keeps: a graph saved after each edit holds them
        all, and reading the whole file to keep none of it held every other call on the graph for seconds. A save waits
        while another holder reads or writes the file, then refuses (*JsonFileBusy*). The document is written a part at
        a time, giving way between parts on a run in the background (*JsonParts*): one ``json.dumps`` of it held every
        call of the cdd server for seconds as a restart's catch-up saved a 223 MB graph (#217). A save that says nothing of
        the render stamps, as a graph that stamped none does, keeps those the file holds, never writing none over them (card
        264a2f807953); one whose stamps are not every stamp its graph keeps puts them over the file's (card 24d58cf0409a)."""
        with self._file.held():
            merged = self._merged(saved)
            JsonParts(merged.document, _RECORDS_DEPTH).swapped_in_at(self.path)
            self._hold(merged, self._stamp())
        return self.path

    def _merged(self, saved: SavedGraph) -> SavedGraph:
        """saved as the file is to hold it: with the practices the file keeps that saved does not hold, read from the
        file only when saved may not hold them all, and its render stamps put over those the file holds
        (``keeping_rendered``), as the file was last read or written by this object or as the older file read for its
        practices holds, so the file is never read only for its stamps."""
        if self._holds_every_practice_kept(saved):
            return saved.keeping_rendered(self._rendered)
        older = self._older()
        rendered = None if older is None else older.rendered
        return saved.merged_over(older).keeping_rendered(rendered)

    def _older(self) -> SavedGraph | None:
        """What the file holds, read while this holder has it; none when it is not there or cannot be used. A file that is
        there and cannot be used is logged, naming it and why, before the save writes over it: what it kept is read again
        from the working copy, its render stamps from the drawings on disk, but never lost without a word (card
        3eef3c04272b)."""
        try:
            return self._parsed(self._copied()[0])
        except SavedGraphUnusable as unusable:
            if self._file.exists():
                _LOG.warning("the saved graph %s cannot be read, so this save writes over it: %s", self.path, unusable)
            return None

    def _holds_every_practice_kept(self, saved: SavedGraph) -> bool:
        """Whether saved holds every practice the file held when this object last read or wrote it, and the file is as
        it left it then."""
        held = self._held
        if held is None:
            return False
        return self._stamp() == held.stamp and held.practices <= saved.practices.keys()

    def _hold(self, saved: SavedGraph, stamp: tuple[int, int] | None) -> None:
        """Keep the practices saved holds, its log position and its render stamps, as the file's, with the file's time
        and size, stamp, as it was read or written."""
        self._held = None if stamp is None else GraphFileWritten(self.path, stamp, frozenset(saved.roots), saved.log_position)
        self._rendered = saved.rendered

    def _stamp(self) -> tuple[int, int] | None:
        return file_stamp(self.path)

def _on_demand(node: Node) -> bool:
    """Whether node is of a type its practice loads only when asked for."""
    practice = getattr(node, "practice", None)
    return practice is not None and practice.reading.is_on_demand(node.type)
