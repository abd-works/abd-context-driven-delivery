"""SessionExplorer - what a page browsing a session's files asks of its knowledge graph."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.agent_tools.news_wait import NEWS_WAITS, NewsWait
from harness.graph.change_log import WAIT_CHECK_SECONDS
from harness.agent_tools.agent_tools import agent_tool, noSessionLog
from harness.agent_tools.tool_call import ToolCall
from harness.annotations.annotation import hosted_only
from harness.graph.explorer import ExplorerEntry, ExplorerTrees, NodeSource, ViolationTotals
from harness.graph.node_filter import FilterChoices, FilterRequest
from harness.mcp.mcp_annotations import graph_free, idempotent, long_call, mcp, waits_for_news
from space.session.files.graph_changes import FilesShownWhole, GraphChanges
from harness.graph.open_nodes import OpenNode, OpenNodes, OpenNodesHeld, PagesOpenNodes
from space.session.files.file_range import Range
from space.session.files.node_spans import NodeSpans

# How long a page's call waiting for an edit of the session's graph waits with none before it answers, as a page's wait
# for its guidance selection does (GUIDANCE_WAIT_SECONDS).
GRAPH_CHANGES_WAIT_SECONDS = 25
# How often a call waiting for an edit looks at the files its page shows whole, which a write outside the node tools
# changes without a word in the change log.
FILES_SHOWN_LOOKED_AT_SECONDS = 1.0

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from space.session.practices.guidance_selection import GuidanceSelection
    from space.session.session_graph import SessionGraph
    from space.session.files.session_file import SessionFile
    from space.session.files.session_files import SessionFiles
    from space.session.session_paths import SessionPaths


@hosted_only
class SessionExplorer:
    """*SessionExplorer* answers a page browsing one session's files from the session's graph, as the session's tools:
    the practice trees kept to the files the page lists, one node's entry, the lines a node covers, and every member the
    graph holds. Each makes the session's whole graph current, then narrows it with the filter of its view
    (``SessionGraph.viewed``): the files the page lists, named from the project, the practices switched on, and the
    node filter. No view builds the graph. Mixed into *Session*, whose graph, paths, and files it reads."""

    paths: SessionPaths
    graph: Graph
    work_root: Path
    work_folder: Path | None
    session_graph: SessionGraph
    guidance: GuidanceSelection
    file: Callable[[str], SessionFile]
    session_files: SessionFiles
    # The open nodes of each page of this session, read once a page first asks (open_nodes_of).
    _pages_open_nodes: PagesOpenNodes | None = None

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def graph_trees(self, page: str = "", call: ToolCall | None = None) -> ExplorerTrees:
        """Return the practice trees of this session's graph, every node of the practices switched on in the folder the session works in: each practice's root with the entries below it, closed, as graph.explorer_trees answers them, and, when the graph had to be read whole again first, why (rebuilt_because). Each entry names the files its node is read from and written in and their format groups (files, format_groups), by which a page keeps the trees it holds to the stages, formats and files the guidance selection shows (its graph_filter), so a press of the panel reads nothing. The graph is made current and reads no file for it: each practice's tree shows from the names it holds, such as the story map's, and the files below a sub-epic, a module or an aggregate are read when it opens (graph_branch; the person, 2026-12-17: "open the file when you get to the lowest node eg story"). page, the page reading them, such as knowledge-graph, answers with them the id of each node that page shows open (open_node_ids), followed through every rename and move since (OpenNodes), each with the entries below it, so the page draws them open with no call of its own. A session with every practice turned off answers no tree."""
        viewed = self.session_graph.viewed_whole()
        if viewed is None:
            return ExplorerTrees([])
        rebuilt = self.session_graph.current(call, [])
        # Read while the graph's reads are held, so a read on another thread, such as the read of every file, which gives
        # way between its steps, never shows a node it has read and not yet placed (card 5133940082ce): the call waits
        # for at most the step under way. Taken after the graph is made current, which may wait for the warm read, which
        # needs the reads.
        with self.graph.reads.taken():
            trees = ExplorerTrees(self.graph.explorer_trees(viewed), rebuilt)
            if page:
                trees.opened(self._open_node_ids(page), lambda node_id: self.graph.explorer_branch(node_id, viewed))
            return trees.totalled(self._violation_totals())

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def graph_branch(self, node_id: str, opened_on: str = "") -> ExplorerEntry | None:
        """Return the node node_id's entry in this session's graph, as graph_trees keeps its trees, with the entries below it, closed, each naming its files and format groups; None for an id the graph no longer holds, or a session with every practice turned off. The graph is made current, and reads only the files the node itself needs (graph.explorer_branch), such as a story's scenarios: an epic or sub-epic reads none, its children held from the story map, so a branch opens at once (the person, 2026-12-17: "open the file when you get to the lowest node"). opened_on names the page the person opened the node on, such as knowledge-graph, which then shows it open from now on (OpenNodes), so opening a node costs no call beyond this read; a read again after an edit names none."""
        viewed = self.session_graph.viewed_whole()
        if viewed is None:
            return None
        self.session_graph.current(None, [])
        # Read while the graph's reads are held, as the trees are read (card 5133940082ce).
        with self.graph.reads.taken():
            branch = self.graph.explorer_branch(node_id, viewed)
            if branch is None:
                return None
            if opened_on:
                self.open_nodes_of(opened_on).opened([OpenNode.of(branch.node)])
            return branch.totalled(self._violation_totals())

    @graph_free
    @mcp
    @agent_tool
    @noSessionLog
    def graph_nodes_shown(self, page: str, opened: list[str], closed: list[str], opened_entries: list[str] | None = None, closed_entries: list[str] | None = None) -> OpenNodesHeld:
        """Keep the nodes the person opened and closed on page, such as knowledge-graph, by their ids, since the page last told it: a node opened whose branch was read already, so no graph_branch named it, and each node closed. A page sends them together once the person pauses, never one call for each, and an id the graph no longer holds is left out. A node closed is kept closed, so a page whose nodes show open until closed, as the Story UI's lanes do, shows it folded again. opened_entries and closed_entries are the entries the page shows that are no node, by the key the page names each with, such as the Story UI's Unassigned band, kept open or closed as sent. Answers the page's open nodes and its closed nodes, each by its practice and path, with the id of each node the graph holds at those places now, by which a page drawn on another page's trees finds them, an area of a practice's root among them, and its open and closed entries."""
        # Read without the graph's reads, as a map already shown is read for the pages it is shown on (pages_kept_nodes):
        # the call keeps only view state, and waited 12 s for them behind an after-edit check (card c03d9fe96bb4). Each
        # node is found by its id and its place, which the graph keeps for a view asking while another thread edits
        # (NodesByPath); a node an edit under way moves is followed to its place through the change log.
        opened_nodes, closed_nodes = self._open_nodes_named(opened), self._open_nodes_named(closed)
        self.open_nodes_of(page).opened(opened_nodes).closed(closed_nodes).entries_opened(opened_entries or []).entries_closed(closed_entries or [])
        return self.open_nodes_held(page)

    def open_nodes_held(self, page: str) -> OpenNodesHeld:
        """The open and closed nodes page keeps, each with the id of the node the graph holds at its place now."""
        return OpenNodesHeld.of(self.open_nodes_of(page), self._node_id_held_at)

    def pages_kept_nodes(self, pages: list[str]) -> list[OpenNodes]:
        """The open and closed nodes each of pages keeps, by practice and path, in the order named, followed through the
        change log: for a read of a whole root already shown to find among its own nodes, as the story map's for the
        Story UI's cards and lanes (``StoryMap.shown_on``). Never waits for the graph's reads, so that read is answered
        at once while an edit or a whole read holds them (card 17d7688e8ff0, the second judging's fault 1)."""
        return [self.open_nodes_of(page) for page in dict.fromkeys(pages)]

    def open_nodes_of(self, page: str) -> OpenNodes:
        """The nodes page shows open, kept in the session's work folder and followed through the session's change log."""
        if self._pages_open_nodes is None:
            self._pages_open_nodes = PagesOpenNodes(self._open_nodes_folder, self.session_graph.changes)
        return self._pages_open_nodes.of(page)

    def forget_open_nodes(self) -> None:
        """Lets go of the open nodes of every page, held and kept, as the session closes: they are view state of an
        open session, and a session opened again shows its pages' nodes closed."""
        self._pages_open_nodes = None
        folder = self._open_nodes_folder
        if folder is not None and folder.is_dir():
            shutil.rmtree(folder)

    @property
    def _open_nodes_folder(self) -> Path | None:
        return self.work_folder / "open-nodes" if self.work_folder is not None else None

    def _open_nodes_named(self, node_ids: list[str]) -> list[OpenNode]:
        return [OpenNode.of(node) for node in (self.graph.node(node_id) for node_id in node_ids) if node is not None]

    def _open_node_ids(self, page: str) -> list[str]:
        """The id of each node page shows open that the graph holds now, found by its practice and path."""
        return self._node_ids_held(self.open_nodes_of(page).open_nodes)

    def _node_ids_held(self, nodes: list[OpenNode]) -> list[str]:
        """The id of each of nodes the graph holds now, found by its practice and path."""
        return [node_id for node_id in (self._node_id_held_at(node) for node in nodes) if node_id]

    def _node_id_held_at(self, open_node: OpenNode) -> str | None:
        node = self._node_held_at(open_node)
        return node.node_id if node is not None else None

    def _node_held_at(self, open_node: OpenNode) -> Node | None:
        practice = self.graph.practices.held.get(open_node.practice)
        in_graph = practice.reading.in_graph if practice is not None else None
        if in_graph is None or not in_graph.is_open:
            return None
        group = open_node.group_under
        if group is not None:
            return self._group_held_at(open_node, OpenNode(open_node.practice, group[0]))
        # The practice's root is at no path of its nodes, so a page's open root is found as the root.
        return in_graph.root if in_graph.root.path == open_node.path else in_graph.node_at_path(open_node.path)

    def _group_held_at(self, open_node: OpenNode, under: OpenNode) -> Node | None:
        """The group the explorer tree makes under the node at under that a page keeps open at open_node (OpenNode.of):
        an area of a practice's root, such as the Story Map, or a group of a node's relationships among its children."""
        parent = self._node_held_at(under)
        if parent is None:
            return None
        in_graph = parent.practice.reading.in_graph
        groups = [in_graph.area(name) for name, _ in in_graph.explorer_areas] if parent is in_graph.root else [child for child in parent.children if child.is_group]
        return next((group for group in groups if OpenNode.of(group) == open_node), None)

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def graph_violation_totals(self, node_ids: list[str]) -> dict[str, int]:
        """Return how many violations each node of node_ids holds with every node under it, by its id, as graph_trees and graph_branch total their entries (violation_total); 0 for a node that holds none or that the graph no longer holds. The Knowledge Graph app reads it when Rules is turned on or off or a check of the rules ends, and draws the counts on the tree it holds, never reading its trees again (the person, 2026-12-17: "it should not redraw the tree just the violation counts"). While Rules is off every count is 0, answered without making the graph current, so no file is read and nothing measured: with Rules off nothing is checked (card 9b39e3b56078)."""
        if not self.guidance.are_rules_counted:
            return {node_id: 0 for node_id in node_ids}
        self.session_graph.current(None, [])
        with self.graph.reads.taken():
            totals = self._violation_totals()
            return {node_id: totals.of(node_id) for node_id in node_ids}

    @idempotent
    @waits_for_news
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def graph_changes_after(self, position: int, shown_whole: dict[str, str] | None = None) -> GraphChanges:
        """Return the nodes edited in this session's graph since the change log stood at position, with its last position, once an edit is past position: at once when one already is, else as soon as an edit lands, else after GRAPH_CHANGES_WAIT_SECONDS with none. shown_whole names each file the page shows whole, from the project, by the version read_file or file answered for it, or a story map's file_version: the call answers too once one of them holds another version or is gone and the graph does not hold it as it is, naming it under files_changed, since a file written outside the node tools, by a chat's editor or the person's, never reaches the change log, while the change log tells of every file the graph's tools wrote (FilesShownWhole). A position below 0 answers the last position at once, with no node, and so does a position past the last, as a page asks once the cdd server started again and began its log anew, so the page reads its trees again at once. A page showing the graph holds one such call open, so a node a chat edits shows there in a fraction of a second; it reads again only the entries of its tree the changed paths sit in, and each file shown whole that changed."""
        changes = self.session_graph.changes
        # Past the log's last position, as every page asks once the cdd server started again and began its log anew:
        # answered at once, so the page learns the log went back and reads its trees, in place of waiting out the call.
        if position < 0 or position > changes.last_position:
            return GraphChanges.of(changes, position)
        shown = FilesShownWhole(shown_whole or {}, self.session_files.read, self.session_files.modified, self._held_as_is, lambda: self.graph.reads.changing.is_held_elsewhere)
        appends = changes.appends

        def is_new() -> bool:
            return changes.last_position > position or changes.appends != appends or bool(shown.changed())

        NEWS_WAITS.wait(NewsWait(changes.appended, is_new, min(FILES_SHOWN_LOOKED_AT_SECONDS, WAIT_CHECK_SECONDS), GRAPH_CHANGES_WAIT_SECONDS))
        return GraphChanges.of(changes, position, shown.changed())

    def _held_as_is(self, file: str) -> bool:
        """Whether the session's graph holds file, named from the project, as it is on disk: its tools wrote it, or a read
        of the graph took it in, so the change log tells of what changed it (*FilesShownWhole*)."""
        manifest = self.graph.manifest
        if manifest is None:
            return False
        path = self.paths.listed([file])[0]
        return manifest.file_key.keeps_as_is(path)

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def graph_filter_choices(self, practices: list[str], node_types: list[str], practices_before: list[str] | None = None) -> FilterChoices:
        """Return the node types the graph view's node filter offers and those it chooses, with the connectors and rules of the chosen ones, as graph.filter_choices answers them on this session's graph, of the practices switched on when practices names none."""
        return self.graph.filter_choices(practices, node_types, practices_before)

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def graph_fix_prompt(self, paths: list[str], node_filter: FilterRequest | None = None, rule: str = "", node_id: str = "", call: ToolCall | None = None) -> str:
        """Return what the graph view's Fix buttons send the chat, read from the session's graph for the files at paths, kept by node_filter and the guidance selection's stages and formats, each file as it is now: Fix all, with no rule and no node_id, every rule broken on every node the view shows; Fix rule, with rule, every node the view shows breaking that rule; Fix this one, with rule and node_id, that rule on that node. Each names its node, file and lines, rule, code and what is wrong, asking for the fix test first. Empty when the view shows no such broken rule, such as one fixed since and read again."""
        viewed = self.session_graph.viewed(self.paths.in_project(paths), node_filter)
        if viewed is None:
            return ""
        self.session_graph.current(call, self.paths.listed(paths))
        chosen: FilterRequest = {**viewed, "rules": [rule]} if rule else viewed
        # Read while the graph's reads are held, as the trees are read (card 5133940082ce).
        with self.graph.reads.taken():
            return self.graph.fix_prompt(chosen, node_id)

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def graph_node_ranges(self, node_id: str, paths: list[str]) -> list[Range]:
        """Return the lines the node node_id covers, one range for each file, each named from the project, so a viewer opens every file there. A node read from lines of a file answers that one range; a node read from no file's lines, such as a module that is a folder, answers each file the nodes below it come from, among paths, spanning the lines they cover; none for an id the graph no longer holds, or a view that keeps no node. A node the graph read from the lines of a file that is no longer there, such as one moved since, is refused, naming that file. The graph is made current first, so the lines of a file changed since graph_trees read it are the file's as it is now, and the files the node shows, such as a story's scenarios, are read then if the graph has not read them; no other file listed is read."""
        viewed = self.session_graph.viewed(self.paths.in_project(paths), every_type=True)
        if viewed is None:
            return []
        self.session_graph.current(None, [])
        # The node's own files, such as a story's scenarios, read on the press, and none of the other files listed: a
        # restart left the first ten listed read instead, so a story pressed showed nothing until its files were read by
        # some other call (card e7d15976627e).
        node = self.graph.node(node_id)
        if node is not None:
            self.graph.reads.open_viewed(node)
        # Read while the graph's reads are held, as the trees are read (card 5133940082ce).
        with self.graph.reads.taken():
            spans = NodeSpans(self.graph, viewed, self.work_root).collect(node_id).spans
        return [self.file(self.paths.from_project(path)).range(start, end) for path, (start, end) in spans.items()]

    @idempotent
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def graph_source(self, node_id: str) -> NodeSource | None:
        """Return the source of the node node_id as graph.source answers it, with each file it is written in named from the project, its own file first, as graph_node_ranges names its ranges, so a page opens and marks the file it lists for the node, never one guessed by how its path ends. None for an id the graph does not hold or with no source."""
        source = self.graph.source(node_id)
        node = self.graph.node(node_id)
        if source is None or node is None or node.source is None:
            return source
        root = Path(node.source.root or self.work_root)
        return source.named_by(lambda file: self.paths.from_project(root / file))

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def graph_members(self, file: str = "") -> list[NodeSource]:
        """Return each class, operation, and property the lines of file, named from the project, reach in this session's graph, and each those reach in turn, with its text and the class it belongs to, so a viewer opens a call in place even when it reaches another file. The file is read first when the graph has not read it; a call to a file nobody opened yet reaches nothing. With no file, every one the graph holds."""
        if not file:
            return self.graph.source_members()
        return [member for path in self.paths.paths_named(self.paths.in_project([file])) for member in self.graph.members_reached_from(path)]

    def _violation_totals(self) -> ViolationTotals:
        # Each entry's count of the violations on its node and every node under it, from the violations the guidance
        # panel's counts count for the session's chosen stages and practices (*GuidanceSelection.violations_counted*), so
        # a practice's root counts what its chip counts (the person, 2026-12-16: "violations should show on graph nodes
        # and aggregate up"; card e187f9643de7). It makes no graph and reads no file.
        def root_of(practice: str) -> Node | None:
            opened = self.graph.practices.opened.get(practice)
            return opened.reading.in_graph.root if opened is not None and opened.reading.in_graph.is_open else None

        return ViolationTotals(self.graph.node, self.guidance.violations_counted, root_of)
