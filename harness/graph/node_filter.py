"""FilterRequest, FilterChoices and Filter. What a call asks the graph's explorer to keep, the choices the explorer
offers for a filter, and the filter made for one request, which matches the nodes it keeps."""

from __future__ import annotations

import os
import posixpath
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Callable, Iterable, Iterator, TypedDict

from harness.annotations.name import Name
from harness.graph.explorer import FilteredNode, answered_rules
from harness.graph.node_metric import MEASURED_FACTS, METRICS_GROUP
from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.installation.data_class import data_field
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node, Source
    from harness.graph.graph_rules_collection import GraphRule
    from harness.graph.practice_reading import PracticeReading


class FilterRequest(TypedDict, total=False):
    """What a call to ``graph.return_nodes``, ``graph.explorer_trees``, or ``graph.explorer_branch`` asks the filter
    for: practice(s), type(s), a name, the identities a view names (``identities``, as every format writes a node's),
    rules, relationships (``metrics`` among them, for the nodes that have a metric, such as a measured figure), whether only violations, path(s), the files a node must itself be written in (``written_in``), the format groups a view chose (``formats``, such as
    ``markdown``, ``code`` or ``diagram``), and the areas a session narrows its views to (``areas``: node paths by
    practice key, as a session's three areas hold them), and the pattern overlays laid on the graph that a view leaves
    out (``overlays_left_out``, each by its folder or its name), with every node type and rule only they add, since the
    checkout's one graph keeps laid an overlay one session chose while another did not. A key that takes a list also takes one value under its singular
    name. A practice and a node type may be written in any case: ``BDD`` or ``Clean Engineering``, ``description`` or
    ``ooad-class``."""

    practices: list[str]
    practice: str
    types: list[str]
    type: str
    name: str
    rules: list[str]
    relationships: list[str]
    violations: bool
    paths: list[str]
    path: str
    written_in: list[str]
    formats: list[str]
    areas: dict[str, list[str]]
    overlays_left_out: list[str]


class FilterChoices:
    """The choices the explorer's filter offers once practices and node types are chosen: the node types the chosen
    practices hold, those chosen, and the relationships and rules of the chosen ones, or of every offered one when none
    is chosen. Choosing no practice offers those the graph's views show (``graph.practices.shown``: a session's graph
    shows the practices switched on). Made for one question and kept by no one, so no choice stays on the graph between
    calls."""

    def __init__(self, graph: Graph, practices: list[str], node_types: list[str], practices_before: list[str] | None = None) -> None:
        self._graph = graph
        self._practices = list(practices)
        self._node_types = self._chosen(list(node_types), practices_before)

    def _chosen(self, node_types: list[str], before: list[str] | None) -> list[str]:
        """The node types chosen. After a change of practice, when before names the practices chosen before and
        node_types those chosen then: the ones the new practices still hold stay chosen, and every node type of each
        practice added is chosen. A change from or to every practice chooses every node type the new choice holds."""
        if before is None:
            return node_types
        if not before or not self._practices:
            return self.offered_node_types
        kept = set(node_types)
        added = {node_type for key in self._practices if key not in before for node_type in self._node_types_of(key)}
        return [node_type for node_type in self.offered_node_types if node_type in kept | added]

    @property
    @data_field
    def node_types(self) -> list[str]:
        """The node types chosen."""
        return list(self._node_types)

    @property
    @data_field
    def offered_node_types(self) -> list[str]:
        """Every node type the chosen practices hold, or every shown practice's when none is chosen."""
        found: list[str] = []
        for key in self._scope():
            for node_type in self._node_types_of(key):
                if node_type not in found:
                    found.append(node_type)
        return found

    @property
    @data_field
    def relationships(self) -> list[str]:
        """The edge kinds the chosen node types sit on, of every offered node type when none is chosen, and last the
        metrics group when a node of those types holds a metric."""
        types = set(self._node_types or self.offered_node_types)
        found: list[str] = []
        for part in self._parts():
            for edge_type in sorted(part.edge_index.types.values(), key=lambda edge_type: edge_type.order):
                if edge_type.kind in found or not edge_type.is_offered:
                    continue
                if any(edge.parent.type in types or edge.child.type in types for edge in part.edge_index.of(edge_type.kind)):
                    found.append(edge_type.kind)
        return [*found, METRICS_GROUP] if self._holds_a_metric(types) else found

    def _holds_a_metric(self, types: set[str]) -> bool:
        """Whether a node of types, in a chosen practice, holds a metric: a fact a limit rule reads, looked for only on
        the node types a practice says can hold one, or a figure measured of it, which a node of any type can hold."""
        opened = self._graph.practices.opened
        readings = [opened[key].reading for key in self._scope() if key in opened]
        return self._holds_a_measured_figure(types, readings) or any(
            reading.rule_metrics_of(node)
            for reading in readings
            for node_type in reading.metric_node_types
            if node_type in types
            for node in reading.in_graph.nodes(node_type)
        )

    def _holds_a_measured_figure(self, types: set[str], readings: list[PracticeReading]) -> bool:
        return any(node.has_fact(MEASURED_FACTS) for reading in readings for node_type in types for node in reading.in_graph.nodes(node_type))

    @property
    @data_field
    def rules(self) -> list[str]:
        """The rules the chosen node types run or fail, of every offered node type when none is chosen."""
        types = set(self._node_types or self.offered_node_types)
        found: set[str] = set()
        for part in self._parts():
            found.update(part.rule_run.rule_labels_for(types))
        return sorted(found)

    def _scope(self) -> list[str]:
        """The practices chosen, else every open one the graph's views show."""
        if self._practices:
            return list(self._practices)
        shown = self._graph.practices.shown
        return [key for key in self._graph.practices.opened if key in shown]

    def _parts(self) -> list:
        opened = self._graph.practices.opened
        return [opened[key].reading.in_graph for key in self._scope() if key in opened]

    def _node_types_of(self, key: str) -> list[str]:
        practice = self._graph.practices.opened.get(key)
        return list(practice.reading.in_graph.node_types) if practice is not None else []


class Filter:
    """The filter one request asks for, made for that request: the practices, node types, name, identities, rules,
    relationships, violations, paths, and format groups it names. It matches a node, lists a file, and collects the nodes it keeps
    under roots."""

    def __init__(self, graph: Graph, request: FilterRequest | None = None) -> None:
        request = request or {}
        self.graph = graph
        # A practice and a node type are named by their words, as a chat writes them: "BDD" or "Clean Engineering" is the
        # practice keyed bdd or clean_engineering, and "description" or "ooad-class" the type Description or OoadClass
        # (card 43239d6315c9: return_nodes found nothing for practice "BDD" and type "description").
        self.practices = [Name(practice).snake for practice in self._listed(request, "practices", "practice")]
        self.node_types = self._listed(request, "types", "type")
        self._node_type_words = {Name(node_type).snake for node_type in self.node_types}
        # Whether each node type the graph holds is chosen, worked out once for this request, since every node asks.
        self._type_chosen: dict[str, bool] = {}
        self.name = request.get("name") or ""
        self.paths = self._listed(request, "paths", "path")
        # The paths as a node names its file, made once: a page listing every file of a repository names thousands, and
        # every node of the graph is checked against them, its parents too.
        self._listed_files = {posix for path in self.paths if (posix := self._posix(path))}
        # The files a node must itself be read from or written in, named as paths are: unlike paths, a node read from
        # another file is not kept for sitting under one that is, since a scenario of a scenarios file and one of a story
        # test sit under the same story of the story map, and only their files tell which stage wrote them.
        self._written_in_files = {posix for path in request.get("written_in") or [] if (posix := self._posix(path))}
        # Whether each node is listed or sits below a listed one, worked out once for this request by node id, since
        # every node below a node asks it again on its way up.
        self._listed_below: dict[str, bool] = {}
        # Whether each file a node is read from is listed, by its source root and its file, worked out once for this
        # request: naming each of about 190,000 nodes' file from the folder took most of a 16.5-19.5 s view of one file.
        self._sources_listed: dict[tuple[str, str], bool] = {}
        # Each folder files are read from, by its source root and its folder, named from the graph's folder once for this
        # request: nodes are read from thousands of files in far fewer folders, and naming each file from the graph's
        # folder took most of a view of one file.
        self._folders_named: dict[tuple[str, str], str] = {}
        # The format group of each file suffix, worked out once for this request.
        self._suffix_groups: dict[str, str] = {}
        # The id of each node an edge of each kind starts or ends at, by the edge index and the kind, gathered once for
        # this request rather than walking every edge of the kind for each node asked.
        self._on_kind: dict[tuple[int, str], set[int]] = {}
        self.violations = bool(request.get("violations"))
        self.rules = list(request.get("rules") or [])
        self.relationships = list(request.get("relationships") or [])
        self.formats = list(request.get("formats") or [])
        # What each practice found in the folders of the nodes asked for their files, by its key, for this request.
        self._looked_up: dict[str, dict] = {}
        # The node paths a session narrows its views to, by practice key: a node is kept only at or under one of them.
        self.areas = {key: list(paths) for key, paths in (request.get("areas") or {}).items() if paths}
        # The ids of the nodes at the areas' paths, found once for this request, and whether each node asked sits at or
        # under one of them, by node id, since every node below a node asks it again on its way up.
        self._area_ids: set[str] | None = None
        self._in_area: dict[str, bool] = {}
        # The patterns whose node types and rules a view leaves out, by name, and whether each practice's node type and
        # rule is one only such a pattern adds, by practice key, type and slug, worked out once for this request.
        self.overlays_left_out = frozenset(Path(overlay).name for overlay in request.get("overlays_left_out") or [])
        self._added_by_left_out: dict[tuple[str, str, str], bool] = {}

    def _listed(self, request: FilterRequest, many: str, one: str) -> list[str]:
        """A request key that takes a list or a single value, such as ``types`` or ``type``."""
        return list(request.get(many) or ([request[one]] if request.get(one) else []))

    def matches(self, node: Node) -> bool:
        """True when the node is of a chosen practice and type, has the chosen name, fails a chosen rule when only
        violations are wanted, sits on a chosen relationship, and lies under a chosen path, or with no path named, is
        written in a chosen format: a node written in two formats when either is chosen. A node of neither stays in a
        tree as the way to one that is."""
        if node.type == "Practice" or node.is_group:
            return False
        if self.name and node.name != self.name:
            return False
        if self.node_types and not self.is_of_chosen_type(node.type):
            return False
        if self.practices and node.practice.key not in self.practices:
            return False
        if self.overlays_left_out and self._added_by_overlay_left_out(node, ""):
            return False
        if self.violations and not self._fails_selected_rule(node):
            return False
        if self.relationships and not self._on_relationship(node):
            return False
        if self.areas and not self._in_areas(node):
            return False
        if self._written_in_files and not self._is_written_in_named(node):
            return False
        if self.paths:
            return self._listed_or_below_listed(node)
        return not self.formats or self._in_chosen_format(node)

    def shows_rule(self, node: Node, slug: str) -> bool:
        """Whether a view shows the rule slug on node: every rule but one only a pattern overlay it leaves out adds."""
        return not self.overlays_left_out or not self._added_by_overlay_left_out(node, slug)

    def _added_by_overlay_left_out(self, node: Node, slug: str) -> bool:
        """Whether a pattern of ``overlays_left_out`` adds slug to node's type, or with no slug, adds the type itself."""
        if node.practice is None:
            return False
        key = (node.practice.key, node.type, slug)
        added = self._added_by_left_out.get(key)
        if added is None:
            added = self._added_by_left_out[key] = node.schema.pattern_adding(node.type, slug) in self.overlays_left_out
        return added

    def may_keep_below(self, node: Node) -> bool:
        """Whether the files behind node the graph has not read yet may hold a node this filter keeps, so a tree shows node
        as the way to them. Not where the filter asks what only a file read can tell, such as a broken rule, a relationship
        or a name, or, where it names the files it lists, for a node neither read from one of them nor below one that is:
        every folder not read yet would stand in the tree of three nodes found, so the tree's root says how many files are
        not read instead, while a story its listed story map holds keeps the way to the scenarios files behind it. Nor
        where the files a view of node reads, told by their names, are all of formats not chosen."""
        if node.is_group or node.practice is None or self.name or self.violations or self.relationships:
            return False
        if self.paths and not self._listed_at_or_above(node):
            return False
        if self.practices and node.practice.key not in self.practices:
            return False
        if self.node_types and not any(self.is_of_chosen_type(node_type) for node_type in node.practice.reading.in_graph.node_types):
            return False
        if self.areas and not (self._in_areas(node) or self._is_above_area(node)):
            return False
        reading = node.practice.reading
        if not reading.is_unread(node):
            return False
        looked_up = self._looked_up.setdefault(node.practice.key, {})
        if not (self.formats or self._written_in_files):
            return True
        viewed = reading.files_viewed(node, looked_up)
        if self.formats and not any(self._of_chosen_format(file.name) for file in viewed):
            return False
        return not self._written_in_files or any(self._viewed_file_named(file) for file in viewed)

    def _viewed_file_named(self, file: Path) -> bool:
        """Whether file, a whole path a view of a node not read yet reads, is one ``written_in`` names from the graph's
        folder: a class of src/order.py stands in no tree kept to the story map."""
        folder = self.graph.folder
        if not folder:
            return False
        try:
            return file.relative_to(folder).as_posix() in self._written_in_files
        except ValueError:
            return False

    def _is_above_area(self, node: Node) -> bool:
        return any(path.startswith(f"{node.path}/") for path in self.areas.get(node.practice.key, ()))

    def is_of_chosen_type(self, node_type: str) -> bool:
        """Whether node_type is one the request chose, named in any case: Description, description or ooad-class."""
        chosen = self._type_chosen.get(node_type)
        if chosen is None:
            chosen = self._type_chosen[node_type] = Name(node_type).snake in self._node_type_words
        return chosen

    def _in_areas(self, node: Node) -> bool:
        """Whether node sits at the path of a node an area names, or under one: a session's areas name an epic, a
        package or a class, and everything it holds is in the area with it. The walk up keeps its own list, as
        ``_listed_at_or_above`` does, since a chain of nodes runs deeper than Python's call stack."""
        if node.practice.key not in self.areas:
            return False
        named = self._area_node_ids()
        unknown: list[Node] = []
        above: Node | None = node
        while above is not None and above.node_id not in self._in_area:
            if above.node_id in named:
                self._in_area[above.node_id] = True
                break
            unknown.append(above)
            above = above.parent
        inside = above is not None and self._in_area[above.node_id]
        for passed in unknown:
            self._in_area[passed.node_id] = inside
        return inside

    def _area_node_ids(self) -> set[str]:
        """The id of every node at a path the areas name, in the practices the graph holds open: one node as each file
        it is written in reads it, such as a story on the story map and in its scenarios file."""
        if self._area_ids is None:
            opened = self.graph.practices.opened
            self._area_ids = {
                found.node_id
                for key, paths in self.areas.items() if key in opened
                for path in paths
                for found in opened[key].reading.in_graph.nodes_at_path(path)
            }
        return self._area_ids

    def lists(self, file: str) -> bool:
        """True when file, named as a viewer lists it, is one of the chosen paths or sits under one: the same test a
        node's file passes to stay in the trees, for a file a link names, which no node stands for."""
        return self._under_paths(file)

    def reaches(self, file: str) -> bool:
        """Whether a node of file, named as a viewer lists it, may be one this filter keeps, as its paths, or its formats
        when it names no path, tell; never a file other than those ``written_in`` names, when it names any, since reading
        one of those gives every node written there: a filter by name and by graph-model.md read every unread file of the
        repository whose text gave the name, for over 10 s (card a4f1ebb9cc14)."""
        if self._written_in_files and self._posix(file) not in self._written_in_files:
            return False
        return self.lists(file) if self.paths else not self.formats or self._of_chosen_format(file)

    def names_file(self, file: str) -> bool:
        """Whether one of the chosen paths is file itself, named as a viewer lists it, not a folder above it."""
        return self._posix(file) in self._listed_files

    def collect(self, roots: Iterable[Node]) -> list[FilteredNode]:
        """Every node under roots, the roots included, that this filter matches, each once, with its ancestors' names
        and the rules this filter shows. With paths named, the walk goes down only the way to the nodes read from a file
        under them and through everything below those (*_FilterWalk.toward*): walking every node of every practice to
        answer the 600 under harness/chat took 7-11 s (card bdf717056bba)."""
        walk = _FilterWalk(self)
        for root in roots:
            walk.visit(root, self._ways_to_listed(root) if self.paths else None)
        return walk.found

    def _ways_to_listed(self, root: Node) -> tuple[set[int], set[int]] | None:
        """The nodes of root's practice read from, or written in, a file under the chosen paths, and every node the tree
        places one of them under, each by its id; none for a root of no practice, whose walk goes everywhere."""
        if root.practice is None:
            return None
        in_graph = root.practice.reading.in_graph
        source_root = in_graph.source_root
        listed = in_graph.naming_lines_where(lambda file: self._file_listed(source_root, file))
        ways: set[int] = set()
        for node in listed:
            above = node.parent
            while above is not None and id(above) not in ways:
                ways.add(id(above))
                above = above.parent
        return {id(node) for node in listed}, ways


    def _listed_or_below_listed(self, node: Node) -> bool:
        """True when node's file is listed, or a node above it was read from a listed file: a story listed by its story
        map holds the scenarios and steps read for it from scenarios files the list leaves out. A node written in several
        formats (``Node.places``) is listed by any of its files. When the request chose format groups, a node below a
        listed one is kept only when one of its own files is of a chosen format, so a view shows only what the formats
        chosen hold: a story map listed with markdown alone holds no scenario only a story test in code holds; the
        nodes above what it keeps stay as the path to it."""
        if self._own_file_listed(node):
            return True
        if self.formats and not self._in_chosen_format(node):
            return False
        return node.parent is not None and self._listed_at_or_above(node.parent)

    def _listed_at_or_above(self, node: Node) -> bool:
        """Whether node's own file, or that of a node above it, is listed: worked out once for each node. The walk up
        keeps its own list, since a chain of nodes, such as operations each invoking the next, runs deeper than Python's
        call stack."""
        unknown: list[Node] = []
        above: Node | None = node
        while above is not None and above.node_id not in self._listed_below:
            if self._own_file_listed(above):
                self._listed_below[above.node_id] = True
                break
            unknown.append(above)
            above = above.parent
        listed = above is not None and self._listed_below[above.node_id]
        for passed in unknown:
            self._listed_below[passed.node_id] = listed
        return listed

    def _own_file_listed(self, node: Node) -> bool:
        return self._source_listed(node.source) or self._other_place_passes(node, self._under_paths)

    def _is_written_in_named(self, node: Node) -> bool:
        """Whether node was read from, or is written in, one of the files ``written_in`` names."""
        named = self._written_in_files
        source = node.source
        if self._posix(source.file) in named or self._posix(self._named_from_folder(source.root, source.file)) in named:
            return True
        return self._other_place_passes(node, lambda file: self._posix(file) in named)

    def _in_chosen_format(self, node: Node) -> bool:
        """Whether a file node was read from or is written in is of a format group the request chose."""
        return self._of_chosen_format(node.source.file) or self._other_place_passes(node, self._of_chosen_format)

    def _of_chosen_format(self, file: str) -> bool:
        return bool(file) and self._group_of(PurePosixPath(file).suffix) in self.formats

    def _other_place_passes(self, node: Node, passes: Callable[[str], bool]) -> bool:
        """Whether the file of a place node is written in besides its own passes: looked for first among every file its
        written-in fact names, and among its places (``Node.other_places``) only when one of those passes, since working
        out the format of its own file, which places leave out, for each of about 94,000 nodes took most of a view of one
        file."""
        written = node.data.get(WRITTEN_IN_FACT)
        if not written or not any(passes(place[0]) for place in written.values() if place):
            return False
        return any(passes(place.file) for place in node.other_places)

    def _group_of(self, suffix: str) -> str:
        group = self._suffix_groups.get(suffix)
        if group is None:
            group = self._suffix_groups[suffix] = Format.from_extension(suffix).group
        return group

    def _source_listed(self, source: Source) -> bool:
        return self._file_listed(source.root, source.file)

    def _file_listed(self, root: str, file: str) -> bool:
        """Whether file, a path from root, the folder a practice reads its source from, is listed."""
        key = (root, file)
        listed = self._sources_listed.get(key)
        if listed is None:
            listed = self._sources_listed[key] = self._under_paths(file) or self._under_paths(self._named_from_folder(root, file))
        return listed

    def _named_from_folder(self, root: str, file: str) -> str | None:
        """file, a path from root, named from the graph's folder, as a viewer listing the folder names it: a practice that reads from
        a folder of its own, such as Stories from the project's .context, names its files from there; a file above the
        folder is named with `..`, as Session names the paths it filters by."""
        folder = self.graph.folder
        if not folder or not root or not file:
            return None
        directory, _, name = posixpath.normpath(file.replace("\\", "/")).rpartition("/")
        if name in (".", ".."):
            directory, name = posixpath.join(directory, name), ""
        key = (root, directory)
        named = self._folders_named.get(key)
        if named is None:
            named = self._folders_named[key] = self._from_folder(Path(root, directory), folder)
        if named == "..":
            # The file may be the graph's folder itself, which only the whole path names as ".".
            return self._from_folder(Path(root, file), folder)
        return posixpath.normpath(f"{named}/{name}")

    def _from_folder(self, path: Path, folder: str) -> str:
        return os.path.relpath(os.path.normpath(path), folder).replace("\\", "/")

    def _under_paths(self, file: str | None) -> bool:
        """True when ``file`` is one of the chosen paths or sits under one."""
        location = self._posix(file)
        while location:
            if location in self._listed_files:
                return True
            location = location.rpartition("/")[0]
        return False

    def _posix(self, path: str | None) -> str:
        """path with forward slashes and no slash at either end, as a node names its file."""
        return str(path or "").replace("\\", "/").strip("/")

    def _fails_selected_rule(self, node: Node) -> bool:
        """Whether node fails a chosen rule: never a node whose rules were never made, which holds no finding, so asking
        makes no rule for it."""
        if not node.has_rules_made:
            return False
        hits = node.failed_rules
        if not hits:
            return False
        if not self.rules:
            return True
        return any(self._label_hits(node, label, hits) for label in self.rules)

    def failing_rules(self, node: Node) -> list[GraphRule]:
        """The rules node fails that this filter chooses, by slug or by ``practice.node.rule`` label; every one it fails
        when it chooses none."""
        return [rule for rule in node.rules.chosen(True, []) if not self.rules or any(self._label_hits(node, label, [rule.slug]) for label in self.rules)]

    def _label_hits(self, node: Node, label: str, hits: list[str]) -> bool:
        parts = label.split(".")
        if len(parts) < 3:
            return label in hits
        slug, node_type, practice = parts[-1], parts[-2], parts[-3]
        if slug not in hits or node.type != node_type:
            return False
        return node.practice.key == practice

    def _on_relationship(self, node: Node) -> bool:
        if METRICS_GROUP in self.relationships and node.practice.reading.metrics_of(node):
            return True
        index = node.practice.reading.in_graph.edge_index
        return any(id(node) in self._ends_of(index, kind) for kind in self.relationships)

    def _ends_of(self, index, kind: str) -> set[int]:
        """The id of each node an edge of kind in index starts or ends at."""
        key = (id(index), kind)
        ends = self._on_kind.get(key)
        if ends is None:
            ends = self._on_kind[key] = {id(end) for edge in index.of(kind) for end in (edge.parent, edge.child)}
        return ends


class _FilterWalk:
    """One walk of a filter down the trees it collects from: the nodes it matched so far, and every node it has seen,
    so a node reached twice is collected once."""

    def __init__(self, wanted: Filter) -> None:
        self._wanted = wanted
        self.found: list[FilteredNode] = []
        self._seen: set[int] = set()
        # The slugs of the rules whose text a node found before has sent, so each text is sent once.
        self._texts_sent: set[str] = set()

    def visit(self, node: Node, toward: tuple[set[int], set[int]] | None = None) -> None:
        """Collect node, when the filter matches it, and then each node under it, depth first in the order the tree
        holds them. With toward, the ids of the nodes read from a listed file and of every node above one, the walk goes
        only down the way to those and then through the nodes placed at home below them, since a node is kept only for
        its own file or a node its tree places it under (``Filter._listed_or_below_listed``): through the relationship
        groups below harness/chat's module it reached about 220,000 nodes to keep 600 (card bdf717056bba). The walk
        keeps its own stack: a chain of relationship edges, such as operations each invoking the next, runs deeper in a
        whole repository's graph than Python's call stack would let a visit call itself."""
        pending: list[Iterator[Node]] = [iter([node])]
        while pending:
            step = next(pending[-1], None)
            if step is None:
                pending.pop()
                continue
            if id(step) in self._seen:
                continue
            self._seen.add(id(step))
            self._collect(step)
            pending.append(iter(step.children) if toward is None else _toward(step, toward))
    def _collect(self, node: Node) -> None:
        """Keep node, with the nodes above it, when the filter matches it."""
        wanted = self._wanted
        if wanted.matches(node):
            rules = [rule for rule in answered_rules(node).chosen(wanted.violations, list(wanted.rules)) if _says_something(rule)]
            self.found.append(FilteredNode(node, _placed_above(node), rules, node.practice.reading.metrics_of(node), rule_texts=self._texts_first_sent(rules)))

    def _texts_first_sent(self, rules: list[GraphRule]) -> dict[str, str]:
        """The text of each of rules no node found before has sent, by its slug."""
        texts = {rule.slug: rule.body for rule in rules if rule.slug not in self._texts_sent}
        self._texts_sent.update(texts)
        return texts


def _toward(node: Node, toward: tuple[set[int], set[int]]) -> Iterator[Node]:
    """The children of node a walk toward the listed nodes goes into: those the tree places at home under node when node
    is listed or lies below a listed node, else those on the way to one."""
    listed, ways = toward
    if id(node) in listed:
        # A child of another practice is never asked where it is placed: that places its practice's whole tree.
        listed.update(id(child) for child in node.children if child.practice is node.practice and child.parent is node)
    return (child for child in node.children if id(child) in listed or id(child) in ways)


def _says_something(rule: GraphRule) -> bool:
    """Whether rule tells a node's answer anything: one no check has run here and that names no violation says nothing,
    and every such rule of 1,089 nodes made 1.5 MB of a 3.3 MB answer (card bdf717056bba)."""
    return rule.status != "unchecked" or bool(rule.violations)


def _placed_above(node: Node) -> list[Node]:
    """The nodes the explorer tree places node under, its practice's root first (``Node.parent``): never the way a walk
    first reached it, which through relationship groups, such as operations each invoking the next, ran through
    thousands of nodes of a whole repository and made return_nodes answer 0.5 to 1 MB a node (card 9357b8d8d4e1)."""
    above: list[Node] = []
    seen: set[int] = {id(node)}
    parent = node.parent
    while parent is not None and id(parent) not in seen:
        seen.add(id(parent))
        above.append(parent)
        parent = parent.parent
    return above[::-1]
