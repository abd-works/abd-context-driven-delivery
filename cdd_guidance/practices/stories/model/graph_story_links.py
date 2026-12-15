"""GraphStoryLinks. The links each epic and story of the knowledge graph's Stories nodes gives the part a view makes of
it (*NodeLinks*), read from the node alone: its own place (``Source``), the headings that name it in markdown scenarios
files, the story tests in code that write its scenarios (``StoryTree.tests_and_scenarios_files``), and the screens its ``shownOn``
edges lead to. Only a story whose files the graph, opened by names, has not read yet is looked for in the folder its path
names (*StoryFilesNotRead*)."""

from __future__ import annotations

import weakref
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Dict, List, Optional, Sequence, Tuple

from harness.design_canvas.versions import ported_project
from harness.guidance.link_target import LinkTarget

from cdd_guidance.practices.stories.model.node_links import NodeLinks
from cdd_guidance.practices.stories.model.story_files_not_read import StoryFilesNotRead
from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_tree import StoryTree

_SHOWN_ON = "shownOn"
_SCREEN = "Screen"
_PROTOTYPE_FACT = "prototype"
_MARKDOWN = ".md"


class GraphStoryLinks:
    """The links of the Stories nodes of tree, each read from its node. A file's headings and their anchors come from the
    sections its File node keeps, so a link to a heading carries the anchor GitHub and VS Code give it without reading
    the file."""

    def __init__(self, tree: StoryTree) -> None:
        self._tree = tree
        # The links a map made before looks for are worked out from the tree as it is now (``_looked_for``).
        tree.story_links = self
        self._root = Path(tree.stories.root).resolve()
        self._not_read = StoryFilesNotRead(tree.stories)
        # The anchor of each heading of each markdown file a link names, by its line, from the file's node.
        self._anchors: Dict[str, Dict[int, str]] = {}
        # How many stories have a heading in each markdown scenarios file, counted once from every story's headings.
        self._stories_headed: Optional[Dict[str, int]] = None
        # The file each screen's prototype is kept in, by the screen's node id, found once for every story it shows: a
        # map of this repository asked 208 times for a few dozen screens, each a look on disk (card 2f5349326f11).
        self._prototypes: Dict[str, Optional[Path]] = {}

    def of(self, node: Node, tests: Sequence[str] = ()) -> NodeLinks:
        """node's links: its entry in the story map it was read from, and for a story its own file and its screens;
        tests are the story tests in code that write a story's scenarios, which the map made from the graph looks up
        once for each story it shows (``StoryTree.tests_and_scenarios_files``). The file of a story whose files the graph
        has not read is looked for when it is first asked for (*NodeLinks* ``file``)."""
        entry = self._entry(node)
        if node.type != "Story":
            return NodeLinks(entry)
        if not tests and not self._tree.stories.headings_of(node):
            return NodeLinks(entry, self._looked_for(node), self._screens(node))
        return NodeLinks(entry, self._story_file(node, tests), self._screens(node))

    def _looked_for(self, story: Node) -> Callable[[], Optional[LinkTarget]]:
        """What looks for story's file once its link is read. It holds neither the tree nor story, only where they are:
        a map kept after an edit holds its links, and one that held the graph through them kept a graph its session let
        go of in memory for ever. Once the graph is gone it finds no file."""
        tree, node = weakref.ref(self._tree), weakref.ref(story)

        def looked_for() -> Optional[LinkTarget]:
            held, asked = tree(), node()
            if held is None or asked is None:
                return None
            return held.story_links._story_file(asked, held.tests_and_scenarios_files(asked)[0])

        return looked_for

    def entry_now(self, links: NodeLinks, node: Node) -> NodeLinks:
        """links, those node gave before, its entry at the line node is on now: an edit above it on the story map moved
        it; links itself when it did not move."""
        if links.entry is None or node.source is None or links.entry.line == node.source.start_line:
            return links
        return links.with_entry(self._entry(node))

    def _entry(self, node: Node) -> Optional[LinkTarget]:
        """The heading of the markdown story map node was read from; none for a node read from any other file."""
        file = node.source.file if node.source is not None else ""
        if not file or not is_story_map_file(file) or not file.lower().endswith(_MARKDOWN):
            return None
        return self._heading(file, node.source.start_line)

    def _story_file(self, story: Node, tests: Sequence[str]) -> Optional[LinkTarget]:
        """The scenarios file whose heading names story, a markdown ``Story:`` heading or a story test's story call, at
        that heading's line, with its anchor when the file is markdown and holds other stories too; else the first story
        test in code that writes its scenarios, of tests; else the file that writes it when the graph has not read it yet;
        none when no file but the map writes it."""
        headed = self._tree.stories.headings_of(story)
        if headed:
            place = headed[0]
            if place.file.lower().endswith(_MARKDOWN) and self._stories_headed_in(place.file) > 1:
                return self._heading(place.file, place.line)
            return LinkTarget(self._root / place.file, line=place.line)
        return LinkTarget(self._root / tests[0]) if tests else self._not_read.link_of(story)

    def _stories_headed_in(self, file: str) -> int:
        if self._stories_headed is None:
            counts: Dict[str, int] = {}
            for story in self._tree.stories.in_graph.nodes("Story"):
                for place in {place.file for place in self._tree.stories.headings_of(story)}:
                    counts[place] = counts.get(place, 0) + 1
            self._stories_headed = counts
        return self._stories_headed.get(file, 0)

    def _heading(self, file: str, line: int) -> LinkTarget:
        """The heading on line of the markdown file, with the anchor its File node keeps for it, so no file is read to
        show a link; a place with no anchor when the graph holds no node of the file or no heading sits on that line."""
        if file not in self._anchors:
            stories = self._tree.stories
            node = stories.in_graph.file_node(file)
            sections = stories.graph.documents.sections(node) if node is not None else []
            self._anchors[file] = {section.start_line: section.anchor for section in sections}
        return LinkTarget(self._root / file, self._anchors[file].get(line, ""), line)

    def _screens(self, story: Node) -> Tuple[Tuple[str, Path], ...]:
        """Each screen story's ``shownOn`` edges lead to, or to a control of, once each, with the file its prototype is
        kept in; a screen whose prototype is no file in the folder the graph reads is left out."""
        edges = self._tree.stories.graph.edges
        screens: List[Node] = []
        for edge in edges.from_parent(_SHOWN_ON, story):
            screen = edges.nearest_of_type(edge.child, _SCREEN)
            if screen is not None and screen not in screens:
                screens.append(screen)
        found = ((screen.name, self._prototype_of(screen)) for screen in screens)
        return tuple((name, path) for name, path in found if path is not None)

    def _prototype_of(self, screen: Node) -> Optional[Path]:
        if screen.node_id not in self._prototypes:
            self._prototypes[screen.node_id] = self._prototype_file(screen)
        return self._prototypes[screen.node_id]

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
