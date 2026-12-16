"""LinksToMoved. A rename or a move of a node changes its path, and the path of every node under it, so each link that
reaches one of them from a node the edit leaves where it is, in any practice, is led to the new path by its holder's own
``relink`` edit, in the same edit (the person, 2026-12-15: "every crud; move, rename etc needs to work like above",
"EVERY SCHEMA, DON'T BE SPECIFIC TO UX"): a BDD describe's link to the class it describes, a UX screen's domain term,
a UX screen's link to a story. The links are found as a removal finds those it takes out (*LinksReaching*)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.links_reaching import LinksReaching, ReachingLink

if TYPE_CHECKING:
    from harness.graph.change_log import NodeChange
    from harness.graph.graph import Graph


class MovedLink(NamedTuple):
    """One link a rename or a move leads on: the link reaching the node (*ReachingLink*), the link as its holder wrote it
    before the edit, and the path of the node it led to then."""

    reaching: ReachingLink
    written: str
    path: str

    def led_on(self, call: ToolCall, graph: Graph, now: str) -> None:
        """Have the holder lead the link to now, the path the edit gave its node, through its ``relink`` edit, when the
        edit changed the path and left the link as its holder wrote it: a link the edit wrote itself, such as a class's
        name in another class's declaration, and one the holder writes in words of its own that the graph joins
        (*JoinedLinks*), are no longer held by those words, and are left as they are, as is a holder the graph holds no
        more where it was. The holder is loaded only for a link it still holds."""
        if now == self.path:
            return
        standing = self.reaching.standing
        if standing is None:
            return
        links = standing.link_fields[self.reaching.relation]
        held = links.held_named(standing, self.written)
        if not held or all(links.path_of(standing, link) == now for link in held):
            return
        self.reaching.holder_loaded(call, graph).relink(relation=self.reaching.relation, old=self.written, new=now)


class LinksToMoved(LinksReaching):
    """*LinksToMoved* are the links that reach node, which a node tool is about to rename or move, or a node under it,
    from nodes outside them (``held``, read before the edit); ``led_on`` leads each to its node's new path once the edit
    is made."""

    @property
    def held(self) -> list[MovedLink]:
        """Each link to lead on, with the link its holder writes now."""
        return [MovedLink(each, each.written, each.target.path) for each in self.reaching]

    def led_on(self, held: list[MovedLink], change: NodeChange) -> None:
        """Lead each link of held to its node's new path once change, the rename or the move, is made: an edit of its
        own in the change log written in every format. Each holder is loaded just before its edit, as an earlier edit may
        have read its file again."""
        call = CALLS_BEING_ANSWERED.current or ToolCall({}, Path(self._graph.scope.folder))
        now_at = self._paths_after(change)
        for link in held:
            link.led_on(call, self._graph, now_at(link.path))

    def _paths_after(self, change: NodeChange) -> Callable[[str], str]:
        """The path a node at a path is at once change is made: the path change gives the node it moved, the file it
        moved it to asked when it moved it to another (``PersistentNode.moved_to_file``), followed by the levels under
        it, as the change log follows them (``NodeChange.path_after``)."""
        moved = type(self._node).moved_to_file(change, self._graph, change.file)
        head = moved[1] if moved is not None else change.path_after(change.node_path)
        changed = change.node_path

        def after(path: str) -> str:
            if head is None or (path != changed and not path.startswith(f"{changed}/")):
                return path
            return head + path[len(changed):]

        return after
