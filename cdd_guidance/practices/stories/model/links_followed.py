"""LinksFollowed. A rename or a move of a story map's node changes its path, and the path of every node under it, and a
step moved or removed changes the place, and so the path, of the steps after it. A link from another practice's file,
such as a UX map's ``[Pay For Cart › Pay by card](#shop/pay-for-cart/pay-by-card)``, and a step's link to the example
it observes, ``[paid order](#shop/pay-for-cart/pay-by-card/paid-order)``, in the Stories file that writes the step, name a
node by its path alone, so the edit rewrites each link to a path it changed in the same change, never leaving it to be
mended by hand."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

from harness.graph.node_names import NodeNames

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Node
    from space.session.session import Session

    from cdd_guidance.practices.stories.model.story_map import StoryMap, StoryNode

# A link's target, as every format writes a link to a node: ``](#`` and the node's path, then ``)``.
_LINK_TARGET = re.compile(r"\]\(#(?P<path>[^)\s#]+)\)")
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

    def saved_with(self, save: Callable[[], "StoryMap"], edited: Sequence["StoryNode"] = ()) -> "StoryMap":
        """Save the edit (save), then rewrite each link, in each file of another practice whose nodes the graph linked
        to a node the edit moved, and in each Stories file writing a step that observes an example the edit moved, to
        name the node's new path, and each `Story:` link of the session's idea file, which names the stories its
        ticket covers; then tell every practice the graph holds that the steps of each scenario of edited changed
        (``PracticeReading.linked_edited``), as a Then added under a When changes the pair a UX interaction carries
        out; answer what save answered. A map opened from no file has no graph, and is saved, or refused, as save says.

        The graph takes the rewritten links in place (``_links_followed_in``): each linking node's facts and name name
        the new paths, as a read of its file would give them, and its edges already join the nodes the edit moved, so
        no file is read again. Reading them again read every file linked with them in a worker, minutes on a real
        project, for each replayed move (card beee8389496c). Only a file holding a node parsed in this process that
        works a link out from what it read, such as a UX screen read here, is read again, since nothing but a read
        changes what it read (``_worked_out``)."""
        if self._session is None:
            return save()
        moved = self.moves()
        linking = self._nodes_linking(moved)
        saved = save()
        rewritten = [path for path in linking if self._rewritten(path, moved)]
        if moved:
            self._session.idea_file.follow_story_links(lambda path: _followed(path, moved))
        read_again = [path for path in rewritten if any(_link_worked_out(node, moved) for node in linking[path])]
        in_place = [path for path in rewritten if path not in read_again]
        if in_place:
            nodes = list({id(node): node for path in in_place for node in linking[path]}.values())
            self._session.session_graph.changed_in_place(in_place, lambda: _links_followed_in(nodes, moved))
        if read_again:
            self._session.session_graph.read_again(read_again)
        self._told_edited(edited, moved)
        return saved

    def _told_edited(self, edited: Sequence["StoryNode"], moved: Dict[str, str]) -> None:
        """Tell each practice the graph holds the path each scenario of edited is at once the edit is made, its path as
        read followed to where the edit moved it, so the practices linking its steps take what changed."""
        held = {id(before.part): before.old for before in self._before}
        paths = list(dict.fromkeys(_followed(held[id(part)], moved) for part in edited if id(part) in held))
        if not paths:
            return
        for practice in self._session.graph.practices.held.values():
            practice.reading.linked_edited(paths)

    def _nodes_linking(self, moved: Dict[str, str]) -> Dict[Path, List["Node"]]:
        """Each file another practice read a node from that links a node at a path in moved, or under one, with the
        nodes it writes that link one: a practice linking a Stories node records the edge back from it (a step
        ``pairedOn`` the interaction that carries it out), so the Stories edges leaving the node name every such node.
        And each Stories file writing a step that observes an example at such a path, since the step links the example
        by its path in the same file (``observes``)."""
        files: Dict[Path, List["Node"]] = {}
        if not moved:
            return files
        # Whether each node a link names moved, worked out once a node: its path is worked out from every node above it,
        # and every edge of Stories is walked (card 2f5349326f11).
        followed: Dict[int, bool] = {}
        for edge in self._stories_nodes.edge_index.of():
            linking, linked = self._linking_of(edge)
            if linking is None:
                continue
            if id(linked) not in followed:
                followed[id(linked)] = _followed(linked.path, moved) != linked.path
            if followed[id(linked)]:
                for file in linking.written_files:
                    files.setdefault(file, []).append(linking)
        return files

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
        changed = _value_followed(text, moved)
        if changed == text:
            return False
        texts.write(path, changed.splitlines(keepends=True))
        return True


def _links_followed_in(nodes: List["Node"], moved: Dict[str, str]) -> bool:
    """Have each of nodes name, in its facts and its name, the new path of each node in moved its links name, as its
    file now writes them: a link is kept in a fact as the text the file writes, alone, in a list, or in a record such as
    an interaction's When→Then pair. A fact a parsed node works out from the graph each time it is read, such as a UX
    screen's story keys from the stories it serves, is left to a read of its file (``_link_worked_out``). Always taken."""
    for node in nodes:
        for fact, value in node.facts.items():
            followed = _value_followed(value, moved)
            if followed != value and not _worked_out(node, fact):
                node.keep_fact(fact, followed)
                node.forget_rules()
        name = _value_followed(node.name, moved)
        if name != node.name:
            NodeNames(node.practice.reading.in_graph).call(node, name)
    return True


def _link_worked_out(node: "Node", moved: Dict[str, str]) -> bool:
    """Whether node works out a fact naming a path in moved each time it is read, which only a read of its file changes."""
    return any(_worked_out(node, fact) and _value_followed(value, moved) != value for fact, value in node.facts.items())


def _worked_out(node: "Node", fact: str) -> bool:
    """Whether node works fact out each time it is read, a property with no setter, rather than keeping it."""
    held = getattr(type(node), fact, None)
    return isinstance(held, property) and held.fset is None


def _value_followed(value, moved: Dict[str, str]):
    """value, a fact or a name, with each link it writes naming the path _followed gives it."""
    if isinstance(value, str):
        return _LINK_TARGET.sub(lambda link: f"](#{_followed(link.group('path'), moved)})", value) if "](#" in value else value
    if isinstance(value, list):
        return [_value_followed(each, moved) for each in value]
    if isinstance(value, dict):
        return {key: _value_followed(each, moved) for key, each in value.items()}
    return value


def _followed(path: str, moved: Dict[str, str]) -> str:
    """The path a link to path names once the nodes in moved are at their new paths: its own new path, else, for a node
    under a moved node that the map edited does not write, such as a scenario under a story renamed on the story map,
    the moved node's new path with path's levels below it; path itself when nothing above it moved."""
    if path in moved:
        return moved[path]
    above = max((old for old in moved if path.startswith(f"{old}/")), key=len, default="")
    return f"{moved[above]}{path[len(above):]}" if above else path
