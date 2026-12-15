"""SessionExplorer - what a page browsing a session's files asks of its knowledge graph."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.agent_tools.agent_tools import agent_tool, noSessionLog
from harness.agent_tools.tool_call import ToolCall
from harness.annotations.annotation import hosted_only
from harness.graph.explorer import ExplorerEntry, ExplorerTrees, NodeSource
from harness.graph.graph_reads import FILES_OPENED_AT_ONCE
from harness.graph.node_filter import FilterChoices, FilterRequest
from harness.mcp.mcp_annotations import long_call, mcp
from space.session.files.file_range import Range
from space.session.files.node_spans import NodeSpans

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from space.session.session_graph import SessionGraph
    from space.session.files.session_file import SessionFile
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
    session_graph: SessionGraph
    file: Callable[[str], SessionFile]

    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def graph_trees(self, paths: list[str], node_filter: FilterRequest | None = None, call: ToolCall | None = None) -> ExplorerTrees:
        """Return the practice trees of this session's graph kept to the files at paths, each named from the project as the Files app lists them, and holding only the nodes read from them: each practice's root with the entries below it, closed, as graph.explorer_trees answers them, and, when the graph had to be read whole again first, why (rebuilt_because). The session's graph holds the whole working copy of every practice, made current first, so only the files changed since it was read are read again; the files listed, the practices switched on, and node_filter only narrow it, so a story read from a map the page does not list keeps its links and findings. node_filter is a node filter as graph.explorer_trees takes it (types, relationships, violations, rules, practices): it applies with the file list and the practices switched on, narrowing the nodes of the files listed, and never widens either, so any paths it names are the list's. No paths, or none in the project, answer no tree, and so does a session with every practice turned off."""
        viewed = self.session_graph.viewed(self.paths.in_project(paths), node_filter)
        if viewed is None:
            return ExplorerTrees([])
        rebuilt = self.session_graph.current(call, self._opened(paths))
        return ExplorerTrees(self.graph.explorer_trees(viewed), rebuilt)

    @mcp
    @agent_tool
    @noSessionLog
    def graph_branch(self, node_id: str, paths: list[str], node_filter: FilterRequest | None = None) -> ExplorerEntry | None:
        """Return the node node_id's entry in this session's graph, kept to the nodes read from the files at paths and matched by node_filter as graph_trees keeps them, with the entries below it, closed; None for an id the graph no longer holds, or a view that keeps no node."""
        viewed = self.session_graph.viewed(self.paths.in_project(paths), node_filter)
        if viewed is None:
            return None
        self.session_graph.current(None, self._opened(paths))
        return self.graph.explorer_branch(node_id, viewed)

    @mcp
    @agent_tool
    @noSessionLog
    def graph_filter_choices(self, practices: list[str], node_types: list[str], practices_before: list[str] | None = None) -> FilterChoices:
        """Return the node types the graph view's node filter offers and those it chooses, with the connectors and rules of the chosen ones, as graph.filter_choices answers them on this session's graph, of the practices switched on when practices names none."""
        return self.graph.filter_choices(practices, node_types, practices_before)

    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def graph_fix_prompt(self, paths: list[str], node_filter: FilterRequest | None = None, rule: str = "", node_id: str = "", call: ToolCall | None = None) -> str:
        """Return what the graph view's Fix buttons send the chat, read from the session's graph as graph_trees reads it for paths and node_filter, each file as it is now: Fix all, with no rule and no node_id, every rule broken on every node the view shows; Fix rule, with rule, every node the view shows breaking that rule; Fix this one, with rule and node_id, that rule on that node. Each names its node, file and lines, rule, code and what is wrong, asking for the fix test first. Empty when the view shows no such broken rule, such as one fixed since and read again."""
        viewed = self.session_graph.viewed(self.paths.in_project(paths), node_filter)
        if viewed is None:
            return ""
        self.session_graph.current(call, self._opened(paths))
        chosen: FilterRequest = {**viewed, "rules": [rule]} if rule else viewed
        return self.graph.fix_prompt(chosen, node_id)

    @mcp
    @agent_tool
    @noSessionLog
    def graph_node_ranges(self, node_id: str, paths: list[str]) -> list[Range]:
        """Return the lines the node node_id covers, one range for each file, each named from the project, so a viewer opens every file there. A node read from lines of a file answers that one range; a node read from no file's lines, such as a module that is a folder, answers each file the nodes below it come from, among paths, spanning the lines they cover; none for an id the graph no longer holds, or a view that keeps no node. A node the graph read from the lines of a file that is no longer there, such as one moved since, is refused, naming that file. The graph is made current first, so the lines of a file changed since graph_trees read it are the file's as it is now."""
        viewed = self.session_graph.viewed(self.paths.in_project(paths), every_type=True)
        if viewed is None:
            return []
        self.session_graph.current(None, self._opened(paths))
        spans = NodeSpans(self.graph, viewed, self.work_root).collect(node_id).spans
        return [self.file(self.paths.from_project(path)).range(start, end) for path, (start, end) in spans.items()]

    def _opened(self, paths: list[str]) -> list[Path]:
        """The files at paths a view of them opens, the first ``FILES_OPENED_AT_ONCE`` the graph has not read yet: the
        graph reads them, and the rest stay not read yet until a view opens them."""
        reads = self.graph.reads
        return [path for path in self.paths.paths_named(paths) if path.is_file() and not reads.has_read(path)][:FILES_OPENED_AT_ONCE]

    @mcp
    @agent_tool
    @noSessionLog
    def graph_members(self, file: str = "") -> list[NodeSource]:
        """Return each class, operation, and property the lines of file, named from the project, reach in this session's graph, and each those reach in turn, with its text and the class it belongs to, so a viewer opens a call in place even when it reaches another file. The file is read first when the graph has not read it; a call to a file nobody opened yet reaches nothing. With no file, every one the graph holds."""
        if not file:
            return self.graph.source_members()
        return [member for path in self.paths.paths_named(self.paths.in_project([file])) for member in self.graph.members_reached_from(path)]
