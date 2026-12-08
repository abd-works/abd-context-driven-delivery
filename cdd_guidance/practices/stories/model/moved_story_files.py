"""The story files of the epics and stories a story map read again in place moved under another parent: the files the
graph read their scenarios and story tests from, which the map alone does not say, so they are read again by
themselves once the map's nodes are moved, rather than with the whole map and every story file."""

from __future__ import annotations

import posixpath
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.file_lines import long_path
from harness.markdown.markdown import MarkdownText

from cdd_guidance.practices.stories.model.story_map_files import story_path_in

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

    from cdd_guidance.practices.stories.model.story_map import StoryNode

_MARKDOWN = ".md"


class MovedStoryFiles:
    """*MovedStoryFiles* are the files, other than the story map file, that the graph read the nodes under each moved
    epic and story from, and the files the moved headings now link to, worked out before the move changes their paths.
    A file still there is read again after the move (``to_read``), which places its nodes under the story where the
    map now writes it; the nodes of a file that is gone, as a move made in the Story UI moves a story's folder, are
    dropped (``drop_gone``). A scenarios file in markdown places its story by the folders it sits in, so one still in
    the folders of the place the story left gives a story of its own, which only a read of the map with its story files
    records (``may_move``)."""

    def __init__(self, nodes: PracticeNodes, file: str, moves: list[tuple[Node, str, StoryNode]]) -> None:
        self._nodes = nodes
        self._file = file
        self._root = Path(nodes.source_root)
        # Each moved node with the nodes under it read from another file, and the path and part the map now writes it at.
        self._moves = [(node, self._read_elsewhere_under(node), anew, part) for node, anew, part in moves]

    def may_move(self) -> bool:
        """Whether every scenarios file in markdown under a moved story, still there, sits in the folders of the place
        the map now writes the story at, so a read of it alone places its story there."""
        return all(story_path_in(other.source.file, node.name) == anew for node, others, anew, _ in self._moves if node.type == "Story" for other in others if self._is_scenarios_file_there(other.source.file))

    def drop_gone(self) -> None:
        """Drop every node under a moved node read from a file that is no longer there, with every edge joining one."""
        gone = {other.source.file for _, others, _, _ in self._moves for other in others if not self._there(other.source.file)}
        dropped = {id(node) for node in self._nodes.nodes() if node.source is not None and node.source.file in gone}
        if not dropped:
            return
        for practice in self._nodes.graph.practices.opened.values():
            practice.reading.in_graph.edge_index.drop(lambda edge: id(edge.parent) in dropped or id(edge.child) in dropped)
        self._nodes.drop(dropped)

    def to_read(self) -> list[Path]:
        """The files to read again once the nodes are moved: each one still there that a node under a moved node was read
        from, and each file a moved heading now links to."""
        held = {other.source.file for _, others, _, _ in self._moves for other in others}
        linked = {file for _, _, _, part in self._moves for file in self._linked_from(part)}
        return sorted(self._root / file for file in held | linked if self._there(file))

    def _read_elsewhere_under(self, node: Node) -> list[Node]:
        """Every node under node, and at its path, that the graph read from a file other than the story map."""
        found, pending, seen = [], [node, *self._nodes.nodes_at_path(node.path)], set()
        while pending:
            each = pending.pop()
            if id(each) in seen:
                continue
            seen.add(id(each))
            if each.source is not None and each.source.file and each.source.file != self._file:
                found.append(each)
            pending.extend(self._nodes.graph.edges.direct_children(each))
        return found

    def _linked_from(self, part: StoryNode) -> list[str]:
        """The files the heading the map writes part on links to, each named from the project."""
        lines = long_path(self._root / self._file).read_text(encoding="utf-8").splitlines()
        line = lines[part.source.start_line - 1] if 0 < part.source.start_line <= len(lines) else ""
        folder = posixpath.dirname(self._file)
        return [posixpath.normpath(posixpath.join(folder, link.file)) for link in MarkdownText(line).links()]

    def _is_scenarios_file_there(self, file: str) -> bool:
        return file.endswith(_MARKDOWN) and self._there(file)

    def _there(self, file: str) -> bool:
        return not file.startswith("..") and long_path(self._root / file).is_file()
