"""LinksFollowed. A rename or a move of a story map's node changes its path, and the path of every node under it, and a
step moved or removed changes the place, and so the path, of the steps after it. A link from another practice's file,
such as a UX map's ``[Pay For Cart › Pay by card](#shop/pay-for-cart/pay-by-card)``, and a step's link to the example
it observes, ``[paid order](#shop/pay-for-cart/pay-by-card/paid-order)``, in the Stories file that writes the step, name a
node by its path alone, so the edit rewrites each link to a path it changed in the same change, never leaving it to be
mended by hand. A link's label names the node and those above it, ``Story › Scenario``, one name for each of the last
levels of its path, so a rename gives the label the node's new name at the renamed node's level, where the label names it
by its old one."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Dict, List, NamedTuple, Optional, Sequence, Tuple

from harness.graph.node_names import NodeNames
from cdd_guidance.practices.stories.model.example_links import ExampleLinks
from cdd_guidance.practices.stories.model.story_tree import EXAMPLE_TYPE, KEY_SEPARATOR

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from space.session.session import Session

    from cdd_guidance.practices.stories.model.story_map import StoryMap, StoryNode

# A link's target, as every format writes a link to a node: ``](#`` and the node's path, then ``)``, after its label
# when the label holds no bracket.
_LINK_TARGET = re.compile(r"(?:\[(?P<label>[^\[\]\n]*))?\]\(#(?P<path>[^)\s#]+)\)")
# The separator between the names of a label, as written and as a JSON file escapes it.
_LABEL_SEPARATOR = re.compile("( (?:{}|{}) )".format(re.escape(KEY_SEPARATOR.strip()), re.escape(json.dumps(KEY_SEPARATOR.strip())[1:-1])))


class _HeldPath(NamedTuple):
    """A written part of the map, its path on the graph before the edit, and how many levels of its path on the edited
    map lie above the map's own levels on the graph."""

    part: "StoryNode"
    old: str
    above: int
    name: str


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
        # The new path of each part an edit moves to another scenarios file's map (``leaving``), by its old one.
        self._gone_to: Dict[str, str] = {}
        # The name of the part that held it and of the one that holds it now, by the old path of the part that left.
        self._held_by: Dict[str, Tuple[str, str]] = {}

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
        return _HeldPath(part, part.read_path, len(on_map) - shared, part.name)

    def leaving(self, old: str, new: str, held_by: Tuple[str, str]) -> "LinksFollowed":
        """Itself, the part at old, and each under it, followed to new, its path on the map of the file the edit moves it
        into, where this map no longer holds it; a link's label names the part that holds it now in place of the one that
        did (held_by)."""
        self._held_by = {old: held_by}
        self._gone_to = {part.old: f"{new}{part.old[len(old):]}" for part in self._before if f"{part.old}/".startswith(f"{old}/")}
        return self

    def moves(self) -> Dict[str, str]:
        """The new path of each part whose path the edit changed, by its old path; a part the edit removed has none."""
        if self._gone_to:
            return {old: new for old, new in self._gone_to.items() if new != old}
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

    def renames(self, moved: Dict[str, str]) -> Dict[str, Tuple[str, str]]:
        """The name each part had before the edit and its name now, by its old path, for each part of moved the edit
        renamed."""
        return {before.old: (before.name, before.part.name) for before in self._before
                if before.old in moved and before.part.name != before.name}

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
        name the node's new path, its label giving each node the edit renamed its new name, and each `Story:` link of the session's idea file, which names the stories its
        ticket covers; then tell every practice the graph holds that the steps of each scenario of edited changed
        (``PracticeReading.linked_edited``), as a Then added under a When changes the pair a UX interaction carries
        out; answer what save answered. A map opened from no file has no graph, and is saved, or refused, as save says.

        The graph takes the rewritten links in place (``_LinksRewritten.followed_in``): each linking node's facts and
        name name the new paths, as a read of its file would give them, and its edges already join the nodes the edit
        moved, so no file is read again. Reading them again read every file linked with them in a worker, minutes on a real
        project, for each replayed move (card beee8389496c). Only a file holding a node parsed in this process that
        works a link out from what it read, such as a UX screen read here, is read again, since nothing but a read
        changes what it read (``_worked_out``)."""
        if self._session is None:
            return save()
        moved = self.moves()
        links = _LinksRewritten(moved, self.renames(moved), self._held_by)
        linking = self._nodes_linking_as_on_disk(moved)
        saved = save()
        rewritten = [path for path in linking if self._rewritten(path, links)]
        if moved:
            self._session.idea_file.follow_story_links(lambda path: _followed(path, moved))
        # A cell's words and the paths it links are read from its row, so an example that links one is read again too.
        read_again = [path for path in rewritten if any(node.type == EXAMPLE_TYPE or links.worked_out_by(node) for node in linking[path])]
        in_place = [path for path in rewritten if path not in read_again]
        if in_place:
            nodes = list({id(node): node for path in in_place for node in linking[path]}.values())
            practices = list(dict.fromkeys(node.practice.key for node in nodes))
            self._session.session_graph.changed_in_place(in_place, lambda: links.followed_in(nodes), practices)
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

    def _nodes_linking_as_on_disk(self, moved: Dict[str, str]) -> Dict[Path, List["Node"]]:
        """Each file linking a node at a path in moved, with its nodes that link one (``_nodes_linking``), once each of
        those files that changed outside since the graph read it is read again, before anything is saved, so its links
        are rewritten on the file as it is and the change made outside is kept. Unread, such a file is refused as a hand
        edit when its links are rewritten, though it may hold no link to change, and the edit, saved by then, was told to
        wait in the change log (issue #256)."""
        linking = self._nodes_linking(moved)
        behind = [path for path in linking if self._changed_since_read(path)]
        if not behind:
            return linking
        self._session.session_graph.read_again(behind)
        return self._nodes_linking(moved)

    def _changed_since_read(self, path: Path) -> bool:
        """Whether the file at path no longer holds what the graph's read of it holds, as after a hand edit."""
        manifest = self._session.graph.manifest
        return manifest is not None and manifest.file_key.changed_since_read(path)

    def _nodes_linking(self, moved: Dict[str, str]) -> Dict[Path, List["Node"]]:
        """Each file another practice read a node from that links a node at a path in moved, or under one, with the
        nodes it writes that link one: a practice linking a Stories node records the edge back from it (a step
        ``pairedOn`` the interaction that carries it out), so the Stories edges leaving the node name every such node.
        And each Stories file writing a step or an example that links an example at such a path (*ExampleLinks*
        ``linking``), whatever the step does with it, since a link is followed by its path."""
        files: Dict[Path, List["Node"]] = {}
        if not moved:
            return files
        stories = self._stories_nodes
        edges, practice = stories.edge_index, stories.root.practice
        # Only the edges of the nodes the edit moved are read, not every edge of Stories (card 2f5349326f11).
        nodes_moved = self._nodes_moved(moved)
        linking_examples = ExampleLinks(practice.reading.story_tree).linking({node.path for node in nodes_moved if node.type == EXAMPLE_TYPE})
        for linked in nodes_moved:
            linking = [edge.child for edge in edges.leaving(linked) if edge.child.practice is not None and edge.child.practice is not practice]
            linking.extend(linking_examples.get(linked.path, []))
            for node in linking:
                for file in node.written_files:
                    files.setdefault(file, []).append(node)
        return files

    def _nodes_moved(self, moved: Dict[str, str]) -> List["Node"]:
        """Every Stories node at a path in moved, or under one, each once."""
        stories = self._stories_nodes
        found: Dict[int, "Node"] = {}
        pending = [node for path in moved for node in stories.nodes_at_path(path)]
        while pending:
            node = pending.pop()
            if id(node) in found:
                continue
            found[id(node)] = node
            pending.extend(child for child in stories.edge_index.direct_children(node) if child.practice is node.practice)
        return list(found.values())

    def _rewritten(self, path: Path, links: "_LinksRewritten") -> bool:
        """Write path again with each link to a path the edit moved naming its new path, and its label the new name of
        each node it renamed, through the text the graph keeps of the file; whether it held such a link."""
        texts = self._session.graph.file_texts
        text = "".join(texts.of(path))
        changed = links.of(text)
        if changed == text:
            return False
        texts.write(path, changed.splitlines(keepends=True))
        return True


class _LinksRewritten:
    """The links an edit changes: each to a path it moved names the new path (``_followed``), and its label gives each
    node it renamed its new name, at the level of the label that names that node, and the node that holds a moved one
    now in place of the one that did (held_by)."""

    def __init__(self, moved: Dict[str, str], renamed: Dict[str, Tuple[str, str]], held_by: Dict[str, Tuple[str, str]]) -> None:
        self._moved = moved
        # Each node whose name a label changes: the path its links are at or under, how many levels above it the name
        # stands in the label, and the name before and now.
        self._renamed = [(path, 0, *names) for path, names in renamed.items()] + [(path, 1, *names) for path, names in held_by.items()]

    def followed_in(self, nodes: List["Node"]) -> bool:
        """Have each of nodes name, in its facts and its name, the new path and name of each node its links name, as
        its file now writes them: a link is kept in a fact as the text the file writes, alone, in a list, or in a record
        such as an interaction's When→Then pair. A fact a parsed node works out from the graph each time it is read,
        such as a UX screen's story keys from the stories it serves, is left to a read of its file (``worked_out_by``).
        Always taken."""
        for node in nodes:
            for fact, value in node.facts.items():
                followed = self.of(value)
                if followed != value and not _worked_out(node, fact):
                    node.keep_fact(fact, followed)
                    node.forget_rules()
            name = self.of(node.name)
            if name != node.name:
                NodeNames(node.practice.reading.in_graph).call(node, name)
        return True

    def worked_out_by(self, node: "Node") -> bool:
        """Whether node works out a fact naming a link the edit changes each time it is read, which only a read of its
        file changes."""
        return any(_worked_out(node, fact) and self.of(value) != value for fact, value in node.facts.items())

    def of(self, value):
        """value, a fact, a name or a file's text, with each link it writes rewritten."""
        if isinstance(value, str):
            return _LINK_TARGET.sub(self._link, value) if "](#" in value else value
        if isinstance(value, list):
            return [self.of(each) for each in value]
        if isinstance(value, dict):
            return {key: self.of(each) for key, each in value.items()}
        return value

    def _link(self, link: re.Match) -> str:
        """The link matched, naming its new path, its label renamed."""
        path, label = link.group("path"), link.group("label")
        target = f"](#{_followed(path, self._moved)})"
        return target if label is None else f"[{self._label(label, path)}{target}"

    def _label(self, label: str, path: str) -> str:
        """label, of a link to path, with the name at each renamed node's level given its new name, where it is the old
        one: a label names the last levels of its path, its last name the node at path, so the renamed node's name is
        as many names from the end as path lies below it."""
        parts = _LABEL_SEPARATOR.split(label)
        names = parts[::2]
        depth = len(path.split("/"))
        for old_path, above, old, new in self._renamed:
            if path != old_path and not path.startswith(f"{old_path}/"):
                continue
            at = len(names) - 1 - (depth - len(old_path.split("/"))) - above
            if at >= 0:
                names[at] = _renamed_name(names[at], old, new)
        parts[::2] = names
        return "".join(parts)


def _renamed_name(written: str, old: str, new: str) -> str:
    """new, written as written is, when written is old, as plain text or as a JSON file escapes it; written otherwise."""
    if written == old:
        return new
    escaped = lambda name: json.dumps(name)[1:-1]
    return escaped(new) if written == escaped(old) else written


def _worked_out(node: "Node", fact: str) -> bool:
    """Whether node works fact out each time it is read, a property with no setter, rather than keeping it."""
    held = getattr(type(node), fact, None)
    return isinstance(held, property) and held.fset is None


def _followed(path: str, moved: Dict[str, str]) -> str:
    """The path a link to path names once the nodes in moved are at their new paths: its own new path, else, for a node
    under a moved node that the map edited does not write, such as a scenario under a story renamed on the story map,
    the moved node's new path with path's levels below it; path itself when nothing above it moved."""
    if path in moved:
        return moved[path]
    above = max((old for old in moved if path.startswith(f"{old}/")), key=len, default="")
    return f"{moved[above]}{path[len(above):]}" if above else path
