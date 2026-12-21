"""How one practice takes part in the knowledge graph: the part of a practice the graph that holds it talks to."""
from __future__ import annotations

import functools
import importlib
import pkgutil
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable

from harness.graph.earlier_reads import EarlierReads
from harness.graph.load_scope import LoadScope, lies_under, those_under
from harness.graph.file_node import FILE_NODE_TYPE
from harness.graph.names_in_text import NameInText, NamesInText, NamesListed
from harness.graph.node_links import WrittenLinks, links_written_as
from harness.graph.node_creation import NodeCreation
from harness.graph.node_metric import NodeMetric, measured_metrics
from harness.graph.practice_files import PracticeFiles, higher_fidelity
from harness.graph.practice_node_types import NODE_TYPE_TABLES, PracticeNodeTypes
from harness.graph.saved_graph import GRAPH_FILE_NAME, WRITTEN_IN_FACT
from harness.graph.skipped_folders import CONTEXT_FOLDER, scanned_files
from harness.guidance.guidance import PracticeGuidance
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE, PracticeCatalogue, PracticesNotRegistered
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node, PracticeNodes
    from harness.graph.location import Location
    from harness.graph.moved_in_graph import PartsAsRead
    from harness.graph.practice_rule import PracticeGraphRule


class PracticeReading:
    """How one practice takes part in the knowledge graph: which of its node types the graph treats as classes,
    members, or source-ordered, how it reads its nodes from the working copy, and the graph rules it checks. The graph
    names no practice, so these words live with the practice: each practice holds one, made from the kind of reading
    its class names (``PracticeGuidance.reading_type``), and the graph that holds the practice talks to it.

    The graph hands it the graph and the practice's place there (``held_in``): code holding the practice asks
    ``practice.reading.in_graph`` for its nodes. A practice that reads files from the working copy reads them in its own
    kind of reading (``read_working_copy``), after the practices it names in ``reads_after``, and links its nodes to
    theirs there."""

    reads_after: tuple[type[PracticeGuidance], ...] = ()
    """The practices whose nodes this one reads while it reads its own, by their classes; the graph reads them first, so
    this one links its nodes to theirs once its own are read."""

    reads_of_earlier: dict[type[PracticeGuidance], EarlierReads] = {}
    """What the practice reads of each practice of ``reads_after`` when a refresh reads it again only because that one
    was read again (*EarlierReads*); a refresh that changed none of it there leaves the practice as it is. A practice
    of reads_after it declares nothing for is taken as read whole (``EarlierReads.every``)."""

    linked_from_parent_kinds: frozenset[str] = frozenset()
    """The kinds of edge between two of the practice's nodes that it links from the file of the edge's parent alone, as
    a call is linked from the caller's file: a refresh that reads the parent's file again links such an edge again, so
    the file of the node it led to has nothing to link again for it."""

    carries_edges: bool = False
    """Whether the practice makes again, once it has read its files on a refresh and before it links them, each edge the
    refresh dropped from a node it kept to one of its nodes read again (``PracticeLoading.carry_edges``): such a node
    then keeps what reaches it. A practice that does not loses those edges, and the files that held them link again."""

    linked_from_child_kinds: frozenset[str] = frozenset()
    """The kinds of edge from one of the practice's nodes to a node of another file that the other node's practice links
    from the other node's side, as a member's ``invokedBy`` an observation is linked from the spec that calls it: a
    refresh that reads the member's file again, in a practice that carries edges, leads such an edge from the node read
    again under the member's identity (``PracticeLoading.carry_edges``), so the spec has nothing to link again for it."""

    node_types: tuple[str, ...] = ()
    """Node types the graph explorer offers for this practice even before any node of them is read."""

    class_types: tuple[str, ...] = ()
    """Node types that are classes, which the source view opens a call into and folds in place."""

    member_types: tuple[str, ...] = ()
    """Node types that are a class's operations and properties, which the source view can open a call to."""

    class_node_type: str = ""
    """The node type this practice's checks run on as a whole class. Another practice's node that lies inside one of
    these classes skips this practice's checks, since they already ran on the class."""

    source_ordered_types: frozenset[str] = frozenset()
    """Node types the explorer lists in the order they appear in their files, not the order they were read."""

    explorer_areas: tuple[tuple[str, str], ...] = ()
    """The areas the explorer tree shows the practice's root in, each its name and the kind of direct edge that hangs
    its entries under the root, such as Stories' Story Map of epics and Increments of its thin slice: each area lists
    those entries, and an entry no area names stays straight under the root."""

    def explorer_creations(self, area: str = "") -> list[NodeCreation]:
        """The nodes a person may create at the practice's root, area empty, or in its area called area (one of
        ``explorer_areas``), each with the node tool that makes it and what that tool is sent besides the name, such as
        Stories' new Epic on its story map: none for a practice that names none. Every other node's entry adds its
        children through its own client."""
        return []

    folder_types: frozenset[str] = frozenset()
    """Node types read from a folder, whose file is the folder's path; the explorer labels each by its path from the
    folder above it, so two folders of one name, such as ``src`` and ``bookshop/src``, read apart."""

    link_writers: tuple[type, ...] = ()
    """The writers the practice's schema names in a ``written:`` block, for links no field alone holds as paths, such as
    a screen's domain terms, each a link to a class's heading (``links_written_as``); each is called by its class name."""

    @functools.cached_property
    def writers_named(self) -> dict[str, type]:
        """Each of ``link_writers`` by its class name, as a schema names it, and those of the practice this one extends,
        whose schema writes the links of the types this one's are there, as a DDD entity's dependencies."""
        extended = self.practice.working_set.extended
        inherited = extended.reading.writers_named if extended is not None else {}
        return {**inherited, **{writer.__name__: writer for writer in self.link_writers}}

    def links_written_by(self, node: Node, node_type: str) -> dict[str, WrittenLinks]:
        """Each relation a node of node_type, beside node in its practice, writes as links, as the ``written:`` block of
        its type, or of a type its ``is:`` chain reaches, says (``PracticeSchema.written_links``), with that writer
        (``links_written_as``), such as the screens a transition the map adds joins."""
        return {relation: links_written_as(relation, written, self.writers_named) for relation, written in node.schema.written_links(node_type).items()}

    anchor_types: dict[str, str] = {}
    """The ``is:`` words another practice's schema uses to say one of its types is a type of this practice
    (``class`` for a Clean Engineering class), each with the node type it names."""

    rule_types: dict[str, tuple[str, ...]] = {}
    """Node types that also carry the rules the schema gives other types, such as every story node's rules on a story."""

    places_files_by_content: bool = False
    """Whether a file this reading placed at a fidelity (``files``) is that fidelity's whatever the paths the
    fidelity declares call it, and no other fidelity's: what a UX map file holds, not its name, says whether it is
    information architecture or a mockup. Otherwise a placed file is listed only where a declared path names it."""

    on_demand_types: frozenset[str] = frozenset()
    """Node types the graph loads only when asked for (``GraphPractices.load_on_demand``): no load of the working copy
    reads them, a whole read neither, and no save keeps them, so a graph is never slowed or changed by them until a view
    asks, such as the test runs a walk report is drawn from. A type is not on demand unless the practice names it."""

    facts_naming_lines: tuple[str, ...] = (WRITTEN_IN_FACT,)
    """The facts that name lines of files besides the one a node is read from, each place a file and its lines: an edit
    that moves a file's lines asks only the nodes read from it or named in one of these (*NodesByFile*)."""

    facts_of_the_reading: frozenset[str] = frozenset()
    """The facts the practice's own reading keeps for its next read and no rule reads, such as the digest of each file's
    text a folder keeps: a refresh that changes one of them alone changes nothing a rule sees, so no rule runs again."""

    types: PracticeNodeTypes = PracticeNodeTypes()
    """What the practice says of its node types to the graph's shared tables (``NODE_TYPE_TABLES``): its schema keys,
    child lists and edge order, the relationships its nodes' evidence decides, and the types a session's stories
    scope."""

    def __init__(self, practice: PracticeGuidance) -> None:
        self.practice = practice
        # The graph that holds the practice (harness/graph's *Graph*) and the practice's part of it (its
        # *PracticeNodes*: its root node, its nodes, and its edges); none until a graph holds the practice.
        self.graph: Graph | None = None
        self.in_graph: PracticeNodes | None = None
        # Whether each node is not read yet, by its id, as the graph's manifest it was asked of says (``not_read_yet``).
        self._not_read: tuple[object, frozenset[str], dict[int, bool]] | None = None
        # Whether each file a node is read from is one the graph has not read, by the file's name from the practice's
        # root, with the manifest and the files it kept when it was asked (``is_unread``).
        self._files_unread: tuple[object, frozenset[str], dict[str, bool]] | None = None
        # The practice's files last worked out, with the revision of the graph's nodes they were worked out at.
        self._files: tuple[int | None, PracticeFiles] | None = None

    def held_in(self, graph: Graph, nodes: PracticeNodes) -> None:
        """Be read in graph, where nodes, the practice's part of it, holds the practice's nodes and edges."""
        self.graph = graph
        self.in_graph = nodes

    def refresh_begins(self, files: list[Path]) -> None:
        """A refresh of files is about to drop the nodes read from them: note what the practice needs of them first,
        such as whether it ``carries_edges`` this time, which the refresh asks as it drops them. Most practices need
        nothing."""

    def facts_changed_in_meaning(self) -> frozenset[str]:
        """The facts of the practice's nodes whose meaning the read just made changed though no node holds another value
        of them, as a member of the code that writes no type comes to answer another class by its body alone: a practice
        reading one of them after this one is read again for it (``PracticesReadAgain``). None for most practices."""
        return frozenset()

    def nodes_kept(self, files: list[Path]) -> list[Node]:
        """The nodes read from files that a refresh of files, which has begun (``refresh_begins``), keeps with their
        edges, since the practice's read of the files gives each again just as it is but for its lines, which that read
        moves; none for a practice that reads every node of a file again."""
        return []

    def refresh_ends(self) -> None:
        """The refresh just built is done: let go of what the practice kept of the nodes it replaced for its next read,
        such as the nodes touched since a reading last read them, so they are freed now, not at the next refresh. Most
        practices keep nothing."""

    def rules_about_to_run(self) -> None:
        """The practice's rules are about to run (``PracticeRuleRun.check``): work out first what a read that ran none
        left for them, such as the facts that compare a node with every other, which only the rules read. A run of the
        rules that reads no file, as each after a graph opened by names read its files, otherwise found none of them
        (card e44671887e4f). Most practices leave nothing."""

    def linked_edited(self, paths: list[str]) -> None:
        """Take, on this practice's nodes that link them, what a tool of another practice changed of the nodes at paths
        and under them, such as the parts under a node that tool added one to, for a practice whose nodes link a set of
        those parts as a whole. Nothing for a practice whose links name a node by its path alone, which the other
        practice's tool rewrites itself when the path changes."""

    def lines_moved(self, node: Node, file: str, line_after: Callable[[int], int]) -> None:
        """Move each line of file a fact of node keeps besides its source and its places, as line_after moves a line,
        once an edit wrote lines of file (*NodeLines*): the facts a practice keeps of its own, such as the headings a
        story is written under in scenarios files, which a second edit in the session reads again. None for a practice
        that keeps no such fact."""

    def parts_as_read(self, file: str) -> PartsAsRead | None:
        """file, a file of the practice's from its root, as it reads now, once an edit put a new node's lines in it: the
        part whose own lines begin at a line, and that part recorded under a node of the graph as a read of the file
        records it (*PartsAsRead*), so the graph takes the addition without reading the file again (*MovedInGraph*
        ``added_at``);
        none for a practice whose nodes no edit adds yet."""
        return None

    @property
    def files(self) -> PracticeFiles:
        """The files this practice's nodes were read from, each at the fidelity it is written at, as the graph holds them
        now (*PracticeFiles*), which the practice answers as ``practice.files``: which files belong to a fidelity comes
        from what the graph read from them. Worked out from every node of the practice, which takes seconds on a large
        working copy, so the answer is kept until the graph's nodes or their paths change (``HeldPaths.revision``) and
        every list of files a page asks for in between reads it at once."""
        revision = self.graph.paths.revision if self.graph is not None else None
        kept = self._files
        if kept is not None and kept[0] == revision:
            return kept[1]
        files = PracticeFiles(self)
        self._files = (revision, files)
        return files

    def fidelity_written_at(self, file: str) -> str:
        """The fidelity file, a path from the practice's source root, is written at, as ``files`` answers it, worked out
        from the nodes that name its lines alone (*PracticeNodes* ``naming_lines_of``): an edit asks it of the one file
        it writes, and working out every file's took 1.4 s of a class added to 60,500 Clean Engineering nodes, since each
        edit leaves the files worked out before behind the graph (card 2036afa12ec7). Empty when the practice read no
        node from it."""
        if self.in_graph is None:
            return ""
        order = [fidelity.name for fidelity in self.practice.fidelities]
        written_at = ""
        for node in self.in_graph.naming_lines_of(file):
            if node.type != FILE_NODE_TYPE:
                written_at = higher_fidelity(order, written_at, self.fidelities_shown(node).get(file, ""))
        return written_at

    def fidelity_of(self, file: Path) -> str:
        """The fidelity file, a path in the checkout, is written at, as ``files`` answers it (*PracticeFiles*
        ``fidelity_of``), worked out from the nodes that name its lines alone (``fidelity_written_at``): the check after
        an edit asks it of the one file edited, where working out every file of every practice took 0.46 s a check on
        this repository (card 0ac705f75cda). Empty for a file outside the folder the practice is read from, or one the
        practice read no node from."""
        if self.graph is None or self.in_graph is None:
            return ""
        folder = Path(self.in_graph.source_root or self.graph.folder)
        if not file.is_relative_to(folder):
            return ""
        return self.fidelity_written_at(file.relative_to(folder).as_posix())

    def holds_none_of_its_model(self, file: Path) -> bool:
        """Whether file, one a format of this practice could be written in, holds none of the practice's model, so it is
        none of its fidelities' whatever a declared path calls it, such as another practice's drawing in an epic's
        ``.context``; no for every file by default, and for a file the reading cannot tell of without reading it into
        the graph."""
        return False

    def fidelities_shown(self, node: Node) -> dict[str, str]:
        """The fidelity node shows each file it is written in to be at, by the file as the graph names it. Its own file,
        the one with the most detail, such as the code of a class a model document also describes, is at the fidelity
        its reading recorded on it (``fidelity_read_at``), else the one that creates its type; every other file it is
        written in (``places``) is at the fidelity that creates its type, since what was recorded is read from the
        detail only its own file holds. A practice whose recorded fidelity says something else names its own."""
        creating = self.creating_fidelity(node)
        shown = {place.file: creating for _, place in node.all_places if place.file}
        own = str(getattr(node.source, "file", "") or "")
        if own:
            shown[own] = node.fidelity_read_at or creating
        return shown

    def creating_fidelity(self, node: Node) -> str:
        """The name of the fidelity of this practice that creates node's type; empty when the schema names none."""
        creating = node.fidelity
        return creating.name if creating is not None else ""

    def read(self) -> None:
        """Read the practice into its graph from the working copy that graph is loading: offer its node types, then read
        its nodes."""
        self.in_graph.offer_node_types(self.node_types)
        self.read_working_copy()

    def read_working_copy(self) -> None:
        """Read this practice's nodes and edges into its graph, and link them to the nodes of the practices it reads
        after. A practice that reads no files from the working copy reads nothing."""

    def files_of_names(self) -> list[Path]:
        """The files that hold the names the graph's first read takes of this practice, each absolute and read whole by
        it: the story map, the module cards, the domain documents, the UX maps. Every other file is read when a node it
        holds is opened. A practice whose names wait for that names none."""
        return []

    def read_names(self) -> None:
        """Read the names ``files_of_names`` holds into the practice's graph, whose scope names the files of every
        practice's names: a read of the working copy kept to them, unless the practice has a shorter way."""
        if self.files_of_names():
            self.read_working_copy()

    @functools.cached_property
    def names_in_text(self) -> NamesInText:
        """The names found in the text of each file of ``files_named_in_text``, kept for as long as the file stays as it was."""
        return NamesInText(self.names_found_in, self.names_used_in)

    def names_found_in(self, file: Path, text: str) -> list[NameInText]:
        """The names text, the text of file, gives nodes of the practice; none unless the practice finds them."""
        return []

    def names_used_in(self, file: Path, text: str) -> frozenset[str]:
        """The names text, the text of file, uses of other files (``files_unread_naming``); none unless the practice finds
        them."""
        return frozenset()

    def files_named_in_text(self) -> list[Path]:
        """Every file, each absolute, whose names a graph opened by names can hold before it reads it, as the text gives
        them (``names_found_in``): code and specs, too many to read before anything shows. None unless the practice says."""
        return []

    # The node types of which the graph holds every node by its name once every name is listed (``files_of_names``,
    # ``names_listed``), so a search for one of them misses none in a file not read yet.
    types_held_by_name: tuple[str, ...] = ()

    def folders_listed_by(self, node: Node) -> list[Path]:
        """The folders, each absolute, whose names a view opening node lists; none unless the practice says."""
        return []

    def files_listed_in(self, folder: Path) -> list[Path]:
        """The files whose names are listed with folder, each absolute, of ``files_named_in_text``."""
        return []

    @functools.cached_property
    def names_listed(self) -> NamesListed:
        """Which of the names the practice's files give in their text the graph holds."""
        return NamesListed(self)

    def hold_names(self, files: list[Path]) -> None:
        """Hold a node at each name the text of files, which the graph has not read, gives now (``nodes_named``); one held
        before at a name the text no longer gives goes, with its edges."""
        relative = self.in_graph.loading.from_root(files)
        before = [node for file in relative for node in self.in_graph.naming_lines_of(file) if node.source.file == file and node.type != FILE_NODE_TYPE]
        held = {id(node) for node in self.nodes_named(files)}
        gone = [node for node in before if id(node) not in held]
        self.in_graph.drop(gone)
        for practice in self.graph.practices.opened.values() if gone else ():
            practice.reading.in_graph.edge_index.drop_touching(gone)

    def nodes_named(self, files: list[Path]) -> list[Node]:
        """The node of each name the text of files gives (``names_in_text``), held under the node a read of the file puts
        it under and with the id that read gives it, so it is the same node to a reader before and after the read."""
        return []

    def files_behind(self, node: Node) -> list[Path]:
        """The files that hold what node holds, each absolute: read when the node is opened (``GraphReads.open_node``). The
        file it was read from, unless the practice says a node of its type is written in others, as a story's scenarios
        are written beside the map that names the story."""
        return self.own_file(node)

    def own_file(self, node: Node) -> list[Path]:
        """The one file node is written in, absolute, whose lines are its source; none for a node read from a folder, or
        from a file that is gone."""
        file = node.source.file if node.source is not None else ""
        read_from = Path(self.in_graph.source_root) / file
        return [whole_path(read_from)] if file and read_from.is_file() else []

    # The node types whose files behind a view opens, where the files hold more than the node's own does.
    types_viewed_whole: tuple[str, ...] = ()

    # The node types a tree comes holding open, every level down to the first node of another type: those whose children
    # one file the graph reads by names already holds, as the story map holds its epics, sub-epics and stories, so a page
    # opens them with no call (the person, 2026-12-19: the Knowledge Graph opens an epic as the Story UI does, from the
    # tree it holds, and asks the server only at the lowest parent, where files are read).
    types_opened_with_tree: tuple[str, ...] = ()

    def files_viewed(self, node: Node, looked_up: dict | None = None) -> list[Path]:
        """The files a view showing what node holds reads: those behind it for a node of ``types_viewed_whole``, such as
        a story, whose scenarios are written in files of their own; for any other the one file it is written in, since
        an edit may need more files than a view shows, as one of an aggregate does its code. A caller that asks it of
        many nodes at once gives one looked_up, where a practice keeps what it found in their folders, so it looks
        there once: a tree kept to one format asks it of every class."""
        return self.files_behind(node) if node.type in self.types_viewed_whole else self.own_file(node)

    # The node types whose view shows their children with what those link, so opening one reads ``files_linked_in`` of
    # its files too, as a scenario shows its steps with the operations they invoke; none for a practice that links none.
    types_showing_links: tuple[str, ...] = ()

    def files_linked_in(self, files: Iterable[Path], node: Node | None = None) -> list[Path]:
        """The files that the links in files, of this practice, lead to, each once, which a view that shows what its nodes
        link reads after them (``GraphReads.open_files``); node, when given, is the node a view opened, whose own code
        may say which of them it links, as Clean Engineering's does. None, as here, for a practice whose files link none."""
        return []

    def file_in_path(self, node: Node) -> str:
        """The level node's own file puts in its path, between its parent's path and its own name (``Node.path_by``), so
        nodes of one name that their files keep apart stand at paths of their own. Empty, as here, for a practice whose
        tree alone gives its nodes' paths."""
        return ""

    def is_unread(self, node: Node) -> bool:
        """Whether a view showing what node holds reads a file the graph has not read yet (``files_viewed``). A node read
        from its own file is told by the file's name alone, since a view asks it of every node it shows."""
        manifest = self.graph.manifest
        if manifest is None or node.is_group or node.source is None or not node.source.file:
            return False
        if node.type in self.types_viewed_whole:
            return self.not_read_yet(node)
        return self._file_unread(manifest, node.source.file)

    def _file_unread(self, manifest: object, file: str) -> bool:
        """Whether the file at file, from the practice's root, is there and the graph has not read it: kept for each file
        while the graph keeps the same files, as ``not_read_yet`` keeps its answers, since the trees ask it of every node
        below each entry, which made a path and named it from the project for each of 10,882 nodes, a quarter of an
        answer of 300 open stories (card d0a4d2f67de2)."""
        if self._files_unread is None or self._files_unread[0] is not manifest:
            names = manifest.file_key.names
            kept = {} if self._files_unread is None or self._files_unread[1] != names else self._files_unread[2]
            self._files_unread = (manifest, names, kept)
        held = self._files_unread[2]
        if file not in held:
            path = Path(self.in_graph.source_root, file)
            held[file] = not manifest.file_key.keeps(path) and path.is_file()
        return held[file]

    # The practices whose files hold the other end of links of this practice's nodes, so a file of theirs not read yet
    # may; none where every link is known once the node itself is.
    linked_with: tuple[str, ...] = ()

    def has_unread_links(self, node: Node) -> bool:
        """Whether a file the graph has not read yet may hold the other end of a link of node, so what a view shows of
        its links may not be all of them; never on a graph read whole."""
        if self.graph.manifest is None or node.is_group:
            return False
        reads = self.graph.reads
        return any(reads.files_not_read.is_any_of(practice) for practice in self.graph.practices.opened.values() if practice.key in self.linked_with)

    def files_unread_naming(self, node: Node) -> list[Path] | None:
        """The files the graph has not read yet whose text names node, so each may use it; none when the practice does not
        tell, as before the names of every file are listed."""
        return None

    def files_drawn_with(self, file: Path) -> list[Path]:
        """The files whose drawings an edit made in file draws again: file itself, and any other its practice draws from
        the same model, as a story map's thin slice."""
        return [file]

    def draws_first(self, file: Path) -> bool:
        """Whether a drawing format just chosen draws file where it has no drawing yet; otherwise only a render makes the
        first one, and an edit has nothing to draw until then."""
        return False

    def files_toward(self, node: Node, below: str) -> list[Path]:
        """The files, each absolute, that hold what lies at below, a path under node: read when an edit names a node at
        that path (``GraphReads.open_path``). What node holds (``files_behind``), unless the practice can name fewer, as
        a folder of code names only the files declaring the class an edit names under it."""
        return self.files_behind(node)

    def files_linked_from(self, node: Node) -> list[Path]:
        """The files, each absolute, an edit of node checks among those its links reach, read with the files toward it
        (``GraphReads.open_path``) on a graph opened by names: none, unless the practice says an edit of node checks
        what its links name, as a UX screen's checks the stories it serves. A holder loaded only to lead one of its links
        on reads none of them (``PersistentNode.load_to_relink``)."""
        return []

    def files_read_with(self, path: Path) -> list[Path]:
        """The files, each absolute, a read of the file at path needs read with it, on a graph opened by names: none,
        unless the practice says one file is read as one with another, as a BDD realization is with the code spec its
        spec comment names."""
        return []

    def not_read_yet(self, node: Node) -> bool:
        """Whether a file behind node is one the graph has not read, so what the graph holds under node is not all the
        files write: a view says so of it, and never that it holds none. Kept for each node while the graph reads no
        file, since a read of UX asks it of every story each of its links leads into, and kept while the graph keeps the
        same files: an edit reads its own file again, which gives the graph a new manifest, and listing the folders of
        every story UX links into again took 0.7 s of a 1 s edit (card d28752e68380)."""
        manifest = self.graph.manifest
        if manifest is None:
            return False
        if self._not_read is None or self._not_read[0] is not manifest:
            names = manifest.file_key.names
            self._not_read = (manifest, names, {} if self._not_read is None or self._not_read[1] != names else self._not_read[2])
        held = self._not_read[2]
        if id(node) not in held:
            held[id(node)] = any(not manifest.file_key.keeps(file) for file in self.files_behind(node))
        return held[id(node)]

    def waits_at(self, path: str) -> bool:
        """Whether path, where no node of the practice is, lies under a node whose files the graph has not read yet, so
        what is there is not known until that node is opened."""
        above = path.rpartition("/")[0]
        while above:
            held = self.in_graph.nodes_at_path(above)
            if held:
                return any(self.not_read_yet(node) for node in held)
            above = above.rpartition("/")[0]
        return False

    def is_on_demand(self, node_type: str) -> bool:
        """Whether nodes of node_type are loaded only when asked for (``on_demand_types``)."""
        return node_type in self.on_demand_types

    def read_on_demand(self, node_type: str) -> None:
        """Read the nodes of node_type, one of ``on_demand_types``, into the graph as the working copy holds them now, in
        place of those read before. A practice with no type on demand reads nothing."""

    def read_with(self, files: list[Path]) -> list[Path]:
        """The other files a refresh of files reads again with them, because this practice reads them as one: a story
        map and the story tests that give its stories their scenarios, say. A refresh drops their nodes too and reads
        them all, so the graph holds what a load of them holds. A practice that reads each file by itself names none. One
        whose read of files takes lines from a document too, as a class takes its card's place, names that document once
        it changed (``changed_since_read``): a document read and not named leaves the graph holding its new lines and its
        old text."""
        return []

    def changed_since_read(self, documents: Iterable[Path]) -> list[Path]:
        """Those of documents the graph has read whose files hold another text now, or are gone, in order."""
        manifest = self.graph.manifest if self.graph is not None else None
        return sorted({path for path in documents if manifest.file_key.changed_since_read(path)}) if manifest is not None else []

    @property
    def folders_read(self) -> list[Path]:
        """The folders a read of this practice takes its files from, each absolute, so a session holds its own artifacts
        and not another session's kept in the same project: those the graph is set to read under (``reads_under``); else the
        folders its session names for it (``PracticeGuidance.session_folders``), and those it names for each practice the
        graph reads that builds on this one's nodes, as DDD finds its building blocks among the classes Clean
        Engineering reads, so the code in DDD's folders is read. None for the whole folder, outside a session, or when
        one of those practices reads the whole folder."""
        named = self.in_graph.reads_under
        if named is not None:
            return named
        each = [list(practice.session_folders) for practice in (self.practice, *self._built_on_by())]
        if not all(each):
            return []
        return list(dict.fromkeys(folder for folders in each for folder in folders))

    def _built_on_by(self) -> list[PracticeGuidance]:
        """The practices the graph reads that extend this one, reading its nodes as their own."""
        if self.graph is None:
            return []
        return [practice for practice in self.graph.practices.chosen if practice.working_set.extended is self.practice]

    @property
    def folders_taken_from(self) -> list[Path]:
        """The folders a read of this practice takes files from: the folders it reads (``folders_read``); a practice
        that keeps files of its own beside a named folder, as Stories keeps the story tests beside a ``.context``, names
        those too. None for the whole folder."""
        return self.folders_read

    @property
    def folders_named_from(self) -> list[Path]:
        """The folders a file of this practice may be named from in a node's id, each once: the folder the graph reads,
        the folder the practice is read from, which this graph names each node's file from, then each folder its session
        names for it (``folders_read``). A node id is the id a graph reading the practice from one of them gave the node,
        so a link another graph wrote, such as a UX map's link to a domain model's property, names its file from there."""
        scope_folder = self.graph.scope.folder if self.graph is not None else None
        folders = [scope_folder, self.in_graph.source_root, *self.folders_read]
        return list(dict.fromkeys(whole_path(folder) for folder in folders if folder))

    def is_there(self, file: str) -> bool:
        """Whether file, named from any folder this practice's files may be named from (*folders_named_from*), is there."""
        return bool(self._located(file))

    def files_named(self, file: str) -> list[str]:
        """Each file there that file, named from a folder this practice's files may be named from (*folders_named_from*),
        is, named as this graph names its files: from the folder the practice is read from. None when file is under none
        of them."""
        root = whole_path(self.in_graph.source_root or ".")
        return list(dict.fromkeys(path.relative_to(root).as_posix() for path in self._located(file) if root in path.parents))

    def _located(self, file: str) -> list[Path]:
        return [path for path in (whole_path(folder / file) for folder in self.folders_named_from) if path.is_file()]

    @property
    def scope(self) -> LoadScope:
        """The graph's scope as this practice reads it: kept to the folders it takes files from."""
        return self.graph.scope.within(self.folders_taken_from)

    def reads(self, path: Path) -> bool:
        """Whether a read of this practice takes the file or folder at path: it lies under a folder the practice takes
        files from, or the practice reads every folder."""
        return lies_under(whole_path(path), self.folders_taken_from)

    def files_read(self, root: Path) -> list[Path]:
        """The candidate files of a read from root (``candidate_files``), each absolute, that lie under the folders the
        practice takes files from: what a graph's manifest keys, and what a refresh asks about."""
        candidates = self.candidate_files(root)
        if all(path.is_absolute() for path in candidates):
            return those_under(candidates, self.folders_taken_from)
        return [path for path in candidates if lies_under(_absolute(path), self.folders_taken_from)]

    def reads_apart(self, files: list[Path]) -> list[Path]:
        """Those of files a refresh of them all reads first, in a refresh of their own, because this practice reads
        them alone faster than with the rest: a story map with a few story tests, read together, has Stories read every
        story file again, while the map alone and then the story tests alone read only the stories they change. None by
        default: a practice that reads each file by itself reads them as fast together."""
        return []

    def reads_whole_for(self, files: list[Path]) -> bool:
        """Whether a refresh of files has this practice read its whole working copy again, not just those files, so the
        refresh takes seconds however few they are. A practice that reads each file by itself never does."""
        return False

    def nodes_answering_facts_of(self, other: Node) -> list[Node]:
        """This practice's nodes that answer the facts of other, a node of an earlier practice, as their own, so a fact a
        reading sets on other changes theirs too; none by default. A refresh's reach asks it of every practice for each
        node a reading sets a fact on (*RuleReach* ``setting_fact``), so it answers from what the practice keeps by
        other, without walking every edge that touches it."""
        return []

    def may_read(self, files: list[Path]) -> bool:
        """Whether a read of files, each an absolute path, as a refresh names them, may give this practice a node or a
        fact it does not hold: one of its candidate files is among them, or lies under one of them that is a folder. A
        refresh reads again only the practices that may, and those that read after them, so a refresh of one file costs
        what that file changes, not every practice's whole read: a practice that reads none of them, such as Clean
        Engineering for a story map or a drawio (#127), keeps its nodes and edges as they are. A practice that can tell
        by a file's name and place answers without listing its candidate files; a file whose nodes the practice held is
        read again whatever this says. A file that is gone is among no candidate files, so this reading, which tells by
        listing them, may have read it when it was there and says it may."""
        root = self.in_graph.source_root_path or (self.graph.scope.folder if self.graph is not None else None)
        if root is None or not files:
            return False
        if any(not Path(file).exists() for file in files):
            return True
        named = {Path(file) for file in files}
        return any(path in named or not named.isdisjoint(path.parents) for path in (_absolute(candidate) for candidate in self.files_read(root)))

    def keeps_hand_edits_of(self, file: Path) -> bool:
        """Whether a hand edit of file is one the practice's nodes stand on, so a write by an edit refuses to write over
        it and its change waits for graph.synch (``Graph`` ``file_texts``): any file it may read, by default. A practice
        whose nodes are drawn in a file whose read gives it nothing, as Stories draws a story map it reads from the
        markdown beside the drawing, answers for that file too."""
        return self.may_read([file])

    def candidate_files(self, root: Path) -> list[Path]:
        """Every file a full read of this practice from root reads, sorted: what a graph's manifest keys by its content
        hash, so a change to any of them, made inside CDD or not, is found. A practice names each document it keeps in a
        ``.context`` folder too, which a scan of code never enters. Naming a file the read then finds nothing in costs
        a hash; leaving one out leaves its change unseen, so a practice names every file it may read. A practice that
        reads no files from the working copy names none."""
        return []

    metric_node_types: tuple[str, ...] = ()
    """Node types whose nodes can hold a metric, a fact one of the practice's limit rules reads; none for a practice
    with no such rule."""

    def metrics_of(self, node: Node) -> list[NodeMetric]:
        """The metrics node holds: each fact a limit rule of this practice reads on it, then each figure measured of
        it, with its value and its limit. The explorer tree shows them under one child of the node, and
        ``graph.return_nodes`` answers them with it."""
        return [*self.rule_metrics_of(node), *measured_metrics(node)]

    def forget_measures(self) -> None:
        """Forget every figure a tool took of the files a check named, which a read of them does not give: another version
        of the tool, or of the code that asks it, gives another. Nothing for a practice that measures none."""

    def rule_metrics_of(self, node: Node) -> list[NodeMetric]:
        """Each fact a limit rule of this practice reads on node, with its value and its limit; none for a practice with
        no limit rule."""
        return []

    def steps(self) -> list[Node]:
        """This practice's nodes that are a story test's steps, whose calls a file view shows beside the step; none
        unless the practice reads steps."""
        return []

    def is_used_from_elsewhere(self, node: Node) -> bool:
        """Whether node, one of this practice's, is used from where something else declares it, so it is no part of
        the node above it and that node's lines open without it; none is, unless the practice says."""
        return False

    def headings_of(self, node: Node) -> list[Location]:
        """Each heading node, one of this practice's, is written under in a file other than the place it was read from,
        such as a story's heading in its scenarios file, so a view opens that file at the heading without reading it
        again; none, unless the practice keeps them."""
        return []

    def owner_of(self, node: Node) -> str:
        """The class node, one of this practice's operations or properties, belongs to, as a file view names it: its
        ``owner`` fact; empty for any other node."""
        return str(node.get_fact("owner", "") or "")

    def reads_model_document(self, file: Path) -> bool:
        """Whether this practice reads file, a model document in a ``.context`` folder, in a model format of its own,
        such as DDD's domain model; another practice whose documents share its name pattern then leaves it alone, as
        its own format would misread it. A practice that reads no model document of its own reads none."""
        return False

    @functools.cached_property
    def graph_checks(self) -> dict[str, PracticeGraphRule]:
        """Every graph rule (a *PracticeGraphRule*) this practice checks, by slug; read once."""
        return self.own_graph_checks()

    @property
    def _package(self) -> str:
        """The Python package that holds the practice, such as ``cdd_guidance.practices.stories``."""
        return type(self.practice).__module__.rsplit(".", 1)[0]

    def own_graph_checks(self) -> dict[str, PracticeGraphRule]:
        """The graph rules the practice's ``rules`` package lists; a practice that checks more overrides this."""
        return rules_in(f"{self._package}.rules")

    def checks(self) -> dict[str, PracticeGraphRule]:
        """The graph rules this practice checks, with those the pattern overlays its graph applies add to it, by slug;
        its own alone for a practice no graph holds."""
        return self.in_graph.rule_run.checks if self.in_graph is not None else dict(self.graph_checks)


def rules_in(module_path: str) -> dict[str, PracticeGraphRule]:
    """The graph rules a rules module lists, by slug: its ``BY_SLUG``, else each of its ``RULES``. A module that is not
    there has none. A practice reads its own rules package this way, and a pattern's overlay its rules modules."""
    try:
        module = importlib.import_module(module_path)
    except ModuleNotFoundError as missing:
        if missing.name and module_path.startswith(missing.name):
            return {}
        raise
    by_slug = getattr(module, "BY_SLUG", None)
    if isinstance(by_slug, dict):
        return dict(by_slug)
    if hasattr(module, "RULES"):
        return {rule.slug: rule for rule in module.RULES if getattr(rule, "slug", "")}
    return _rules_declared_in(module)


def _rules_declared_in(package) -> dict[str, PracticeGraphRule]:
    """Each graph rule class the modules of package declare, made once, by slug: a rules package the overlay node tools
    wrote lists none, as the overlay pattern finds rules by convention (card 0a1680370efc). A module, or a package
    with no modules, declares none here."""
    from harness.graph.practice_rule import PracticeGraphRule

    found: dict[str, PracticeGraphRule] = {}
    for listed in pkgutil.iter_modules(getattr(package, "__path__", [])):
        if listed.name.endswith("_spec"):
            continue
        module = importlib.import_module(f"{package.__name__}.{listed.name}")
        for declared in vars(module).values():
            if isinstance(declared, type) and issubclass(declared, PracticeGraphRule) and declared.__module__ == module.__name__ and getattr(declared, "slug", ""):
                found[declared.slug] = declared()
    return found


def _absolute(path: Path) -> Path:
    """path as a read compares it with the folders it reads: as it is when absolute, since candidate files are named
    from a root already resolved, else resolved. Resolving every candidate asks the disk once for each of thousands of
    files, which on Windows made one story map edit take over a minute."""
    return path if path.is_absolute() else whole_path(path)


def files_read_under(root: Path, suffixes: set[str] | frozenset[str] | None = None) -> list[Path]:
    """Every file under root a full read may read, with one of suffixes when given: those a scan of code lists, and
    those in each folder's ``.context``, but never the graph a folder saves there, which a read makes and does not
    read. Each is named from root resolved, sorted."""
    found = scanned_files(whole_path(root), set(suffixes) if suffixes is not None else None, entering_context=True)
    return [path for path in found if not (path.name == GRAPH_FILE_NAME and path.parent.name == CONTEXT_FOLDER)]


def context_documents(root: Path) -> list[Path]:
    """Every markdown document in a ``.context`` folder under root: the model documents, module cards, bounded
    contexts, and story maps practices read."""
    return [path for path in files_read_under(root, {".md"}) if CONTEXT_FOLDER in path.parts]


# A practice that names no reading of its own takes part in the graph with this one. harness/guidance sits below this
# module, so it names no kind of reading; the graph sets the default when it is imported.
PracticeGuidance.reading_type = PracticeReading


class RegisteredPracticeTypes:
    """The node types of the practices registered with a catalogue, each said by the reading its class names, as the
    graph's node type tables read them (``NODE_TYPE_TABLES``)."""

    def __init__(self, catalogue: PracticeCatalogue) -> None:
        self._catalogue = catalogue

    def node_types(self) -> tuple[PracticeNodeTypes, ...]:
        """The node types of the practices registered now; none before a package registers them, as in a spec of the
        framework alone, whose graph then reads only the tables the graph and the patterns give."""
        try:
            return tuple(practice.reading_type.types for practice in self._catalogue.practice_classes)
        except PracticesNotRegistered:
            return ()


NODE_TYPE_TABLES.read_from(RegisteredPracticeTypes(PRACTICE_CATALOGUE))
