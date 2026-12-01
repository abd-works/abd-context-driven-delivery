"""GraphStoryLinks. The links each epic and story of the knowledge graph's Stories nodes gives the part a view makes of
it (*NodeLinks*), read from the node alone: its own place (``Source``), the headings that name it in markdown scenarios
files, the story tests in code that write its scenarios (``StoryTree.story_tests``), and the screens its ``shownOn``
edges lead to. Nothing is found by a name or by walking a folder."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from harness.design_canvas.versions import ported_project
from harness.markdown.markdown import MarkdownText

from cdd_guidance.practices.stories.model.node_links import LinkTarget, NodeLinks
from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_tree import StoryTree

_SHOWN_ON = "shownOn"
_SCREEN = "Screen"
_PROTOTYPE_FACT = "prototype"
_MARKDOWN = ".md"


class GraphStoryLinks:
    """The links of the Stories nodes of tree, each read from its node. A file's headings are read once, the first time a
    link names one of them, so a link to a heading carries the anchor GitHub and VS Code give it."""

    def __init__(self, tree: StoryTree) -> None:
        self._tree = tree
        self._root = Path(tree.stories.root).resolve()
        # The anchor of each heading of a markdown file a link names, by its line, read once for each file.
        self._anchors: Dict[Path, Dict[int, str]] = {}
        # How many stories have a heading in each markdown scenarios file, counted once from every story's headings.
        self._stories_headed: Optional[Dict[str, int]] = None

    def of(self, node: Node) -> NodeLinks:
        """node's links: its entry in the story map it was read from, and for a story its own file and its screens."""
        entry = self._entry(node)
        if node.type != "Story":
            return NodeLinks(entry)
        return NodeLinks(entry, self._story_file(node), self._screens(node))

    def _entry(self, node: Node) -> Optional[LinkTarget]:
        """The heading of the markdown story map node was read from; none for a node read from any other file."""
        file = node.source.file if node.source is not None else ""
        if not file or not is_story_map_file(file) or not file.lower().endswith(_MARKDOWN):
            return None
        return self._heading(file, node.source.start_line)

    def _story_file(self, story: Node) -> Optional[LinkTarget]:
        """The markdown scenarios file whose heading names story, at that heading when the file holds other stories
        too; else the first story test in code that writes its scenarios; none when no file but the map writes it."""
        headed = self._tree.stories.headings_of(story)
        if headed:
            place = headed[0]
            if self._stories_headed_in(place.file) > 1:
                return self._heading(place.file, place.line)
            return LinkTarget(self._root / place.file)
        tests = self._tree.story_tests(story)
        return LinkTarget(self._root / tests[0]) if tests else None

    def _stories_headed_in(self, file: str) -> int:
        if self._stories_headed is None:
            counts: Dict[str, int] = {}
            for story in self._tree.stories.in_graph.nodes("Story"):
                for place in {place.file for place in self._tree.stories.headings_of(story)}:
                    counts[place] = counts.get(place, 0) + 1
            self._stories_headed = counts
        return self._stories_headed.get(file, 0)

    def _heading(self, file: str, line: int) -> LinkTarget:
        """The heading on line of the markdown file, by the anchor its file gives it."""
        path = self._root / file
        if path not in self._anchors:
            text = path.read_text(encoding="utf-8") if path.is_file() else ""
            self._anchors[path] = {section.start_line: section.anchor for section in MarkdownText(text).sections()}
        return LinkTarget(path, self._anchors[path].get(line, ""), line)

    def _screens(self, story: Node) -> Tuple[Tuple[str, Path], ...]:
        """Each screen story's ``shownOn`` edges lead to, or to a control of, once each, with the file its prototype is
        kept in; a screen whose prototype is no file in the folder the graph reads is left out."""
        edges = self._tree.stories.graph.edges
        screens: List[Node] = []
        for edge in edges.from_parent(_SHOWN_ON, story):
            screen = edges.nearest_of_type(edge.child, _SCREEN)
            if screen is not None and screen not in screens:
                screens.append(screen)
        found = ((screen.name, self._prototype_file(screen)) for screen in screens)
        return tuple((name, path) for name, path in found if path is not None)

    def _prototype_file(self, screen: Node) -> Optional[Path]:
        """The file screen's prototype is kept in, in the project of the design canvas its UX map is ported to; none
        when its UX map leads to no canvas, or the file is not there or not inside the folder the graph reads."""
        prototype = str(screen.get_fact(_PROTOTYPE_FACT) or "")
        source = screen.source
        if not prototype or source is None or not source.root or not source.file:
            return None
        top = Path(source.root).resolve()
        project = ported_project(top / source.file, top)
        path = (project / prototype).resolve() if project is not None else None
        return path if path is not None and path.is_file() and top in path.parents else None
