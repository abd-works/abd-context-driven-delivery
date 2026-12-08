"""LinksFollowed. A rename or a move of a story map's node changes its path, and the path of every node under it, and a
step moved or removed changes the place, and so the path, of the steps after it. A link from another practice's file,
such as a UX map's ``[Pay For Cart › Pay by card](#shop/pay-for-cart/pay-by-card)``, and a step's link to the example
it observes, ``[paid order](#shop/pay-for-cart/pay-by-card/paid-order)``, in the Stories file that writes the step, name a
node by its path alone, so the edit rewrites each link to a path it changed in the same change, never leaving it to be
mended by hand."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Dict, List, NamedTuple, Optional, Tuple

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Node
    from space.session.session import Session

    from cdd_guidance.practices.stories.model.story_map import StoryMap, StoryNode

# A link's target, as every format writes a link to a node: ``](#`` and the node's path, then ``)``.
_LINK_TARGET = re.compile(r"\]\(#(?P<path>[^)\s#]+)\)")
# A cell of a drawing beside the story map, named by the path of the part it draws: ``id="`` and the path, then ``"``.
_CELL_ID = re.compile(r'(?P<before>\bid=")(?P<path>[^"]+)(?P<after>")')
# The edge from a step to the example it observes, which the step's file writes as a link to the example's path.
_OBSERVES = "observes"


class _HeldPath(NamedTuple):
    """A written part of the map, its path on the graph before the edit, and how many levels of its path on the edited
    map lie above the map's own levels on the graph."""

    part: "StoryNode"
    old: str
    above: int


class LinksFollowed:
    """The path each written part of a story map is at before an edit, read from the session's knowledge graph and from
    the map as it was shown; once the edit is made on the map, the path each is then at (``moves``), and the save that
    writes the edit (``saved_with``) rewrites each link that names one of the paths it changed.

    A part's path on the graph can start above the map that writes it, as a scenarios file's story is under the epics
    its folders under ``story_tests`` name, so the new path keeps the levels above the map and takes the rest from the
    edited map."""

    def __init__(self, story_map: "StoryMap", session: Optional["Session"]) -> None:
        self._story_map = story_map
        self._session = session
        self._schema = self._stories_nodes.root.schema if session is not None else None
        # The paths of the map's parts as read, each worked out once in this pass and kept by the part's id.
        known: Dict[int, str] = {}
        self._before: List[_HeldPath] = [self._held_at(part, known) for part in story_map.written_parts if part.read_path]

    @property
    def _stories_nodes(self):
        return self._session.graph.practices.of(self._story_map.practice_class).reading.in_graph

    def _held_at(self, part: "StoryNode", known: Dict[int, str]) -> _HeldPath:
        """part, its path on the graph, and how many levels of its path on the edited map lie above the map's own
        levels on the graph; none when the graph's path does not end the way the map's does. known holds the paths of
        the parts read before it in this pass."""
        on_graph = part.read_path.split("/")
        on_map = part.path_by(self._schema, known).split("/") if self._schema is not None else []
        shared = 0
        while shared < min(len(on_graph), len(on_map)) and on_graph[-1 - shared] == on_map[-1 - shared]:
            shared += 1
        return _HeldPath(part, part.read_path, len(on_map) - shared)

    def moves(self) -> Dict[str, str]:
        """The new path of each part whose path the edit changed, by its old path; a part the edit removed has none."""
        held = {id(part) for part in self._story_map.written_parts}
        moved: Dict[str, str] = {}
        # The parts' paths on the edited map, each worked out once in this pass: the edit is made, so none moves now.
        known: Dict[int, str] = {}
        for before in self._before:
            if id(before.part) not in held:
                continue
            new = self._now_at(before, known)
            if new and new != before.old:
                moved[before.old] = new
        return moved

    def _now_at(self, before: _HeldPath, known: Dict[int, str]) -> str:
        """The path the part held before is at on the edited map, under the levels above the map its old path started
        with; known holds the paths of the parts worked out before it in this pass."""
        on_map = before.part.path_by(self._schema, known).split("/")
        before_on_map = len(before.old.split("/")) - (len(on_map) - before.above)
        if before_on_map < 0:
            return ""
        return "/".join([*before.old.split("/")[:before_on_map], *on_map[before.above:]])

    def saved_with(self, save: Callable[[], "StoryMap"]) -> "StoryMap":
        """Save the edit (save), then rewrite each link, in each file of another practice whose nodes the graph linked
        to a node the edit moved, and in each Stories file writing a step that observes an example the edit moved, to
        name the node's new path, and each `Story:` link of the session's idea file, which names the stories its
        ticket covers; answer what save answered. A map opened from no file
        has no graph, and is saved, or refused, as save says."""
        if self._session is None:
            return save()
        moved = self.moves()
        files = self._files_linking(moved)
        # opened_story_map imports this module, so its refusal is imported where a refused save is caught.
        from cdd_guidance.practices.stories.model.opened_story_map import StoryMapEditRefused

        held = self._cells_followed(moved)
        try:
            saved = save()
        except StoryMapEditRefused:
            for drawing, text in held.items():
                drawing.write_text(text, encoding="utf-8")
            raise
        rewritten = [path for path in files if self._rewritten(path, moved)]
        if moved:
            self._session.idea_file.follow_story_links(lambda path: _followed(path, moved))
        if rewritten:
            self._session.session_graph.read_again(rewritten)
        return saved

    def _cells_followed(self, moved: Dict[str, str]) -> Dict[Path, str]:
        """Rename each cell of each drawing beside the map that draws a part the edit moved, or a part under one, to its
        new path, before the save draws the map again over the drawing: a cell's id is the path of the part it draws, so
        the card a person placed keeps its place under the part's new name. Answers what each drawing it changed held
        before, for a refused save to put back."""
        held: Dict[Path, str] = {}
        if not moved:
            return held
        for drawing in self._story_map.opened.drawings_beside:
            text = drawing.read_text(encoding="utf-8")
            followed = _CELL_ID.sub(lambda cell: f"{cell.group('before')}{_followed(cell.group('path'), moved)}{cell.group('after')}", text)
            if followed != text:
                held[drawing] = text
                drawing.write_text(followed, encoding="utf-8")
        return held

    def _files_linking(self, moved: Dict[str, str]) -> List[Path]:
        """Each file another practice read a node from that links a node at a path in moved, or under one: a practice
        linking a Stories node records the edge back from it (a step ``runBy`` the control that runs it), so the Stories
        edges leaving the node name every such node. And each Stories file writing a step that observes an example at
        such a path, since the step links the example by its path in the same file (``observes``)."""
        files: Dict[Path, None] = {}
        for edge in self._stories_nodes.edge_index.of():
            linking, linked = self._linking_of(edge)
            if linking is not None and _followed(linked.path, moved) != linked.path:
                files.update(dict.fromkeys(_files_of(linking)))
        return list(files)

    def _linking_of(self, edge: "Edge") -> Tuple[Optional["Node"], Optional["Node"]]:
        """The node whose file links a Stories node along edge, and the Stories node it links: the other practice's node
        at the edge's far end, or a Stories step that observes an example; neither when the edge links nothing written
        in a file, such as one inside Stories that is not ``observes``."""
        other = edge.child
        if other.practice is None:
            return None, None
        if other.practice is self._stories_nodes.root.practice:
            return (edge.parent, other) if edge.kind == _OBSERVES else (None, None)
        return other, edge.parent

    def _rewritten(self, path: Path, moved: Dict[str, str]) -> bool:
        """Write path again with each link to a path in moved naming its new path, through the text the graph keeps of
        the file; whether it held such a link."""
        texts = self._session.graph.file_texts
        text = "".join(texts.of(path))
        changed = _LINK_TARGET.sub(lambda link: f"](#{_followed(link.group('path'), moved)})", text)
        if changed == text:
            return False
        texts.write(path, changed.splitlines(keepends=True))
        return True


def _files_of(node: "Node") -> List[Path]:
    """The file node is read from, and each other file that writes it, under its practice's source root; never a folder,
    such as the one a module node is read from, which holds no link to rewrite."""
    if node.source is None:
        return []
    root = Path(node.practice.reading.in_graph.source_root)
    places = [(root / place.file).resolve() for place in [node.source, *node.other_places] if place.file]
    return [path for path in places if not path.is_dir()]


def _followed(path: str, moved: Dict[str, str]) -> str:
    """The path a link to path names once the nodes in moved are at their new paths: its own new path, else, for a node
    under a moved node that the map edited does not write, such as a scenario under a story renamed on the story map,
    the moved node's new path with path's levels below it; path itself when nothing above it moved."""
    if path in moved:
        return moved[path]
    above = max((old for old in moved if path.startswith(f"{old}/")), key=len, default="")
    return f"{moved[above]}{path[len(above):]}" if above else path
