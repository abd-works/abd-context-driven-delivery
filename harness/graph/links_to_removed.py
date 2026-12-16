"""LinksToRemoved. The links that reach a node a node tool removes, or a node under it, from a node the removal leaves,
wherever that node is written: a UX screen's link to a scenario, a scenario step's link to a DDD class, a nav
component's link to a screen of its own map. The removal takes each out through the holder's own link edit before it
takes the node out, in the same edit, so every file that held one is written and none is left naming a node nobody
holds (the person, 2026-12-15: "you remove a node, you remove its edges. FULL STOP", and "you remove its children, you
remove the children's edges. FULL STOP"). The links are found from the knowledge graph's own edges, and each is
written out through the field of its holder that writes it (``PersistentNode.link_fields``), as its kind or its
schema's ``written:`` block says, whatever tool sets that field, so one way serves every practice."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.links_reaching import LinksReaching, ReachingLink, kind_writing
from harness.graph.node_links import TAKING_OUT_LINKS_TO_REMOVED

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.persistent_node import PersistentNode


class HeldLink(NamedTuple):
    """One link a removal takes out: the link reaching the removed node (*ReachingLink*), and the path of the node it
    names."""

    reaching: ReachingLink
    target: str

    @property
    def kind(self) -> type[PersistentNode]:
        return self.reaching.kind

    def taken_out(self, call: ToolCall, graph: Graph) -> None:
        """Take the link out through its holder's ``unlink`` edit, the holder loaded as its tools load it
        (*ReachingLink* ``holder_loaded``)."""
        self.reaching.holder_loaded(call, graph).unlink(relation=self.reaching.relation, target=self.target)

    @property
    def is_held(self) -> bool:
        """Whether the holder still writes the link, as the graph holds it now."""
        return kind_writing(self.reaching.holder, self.reaching.relation, self.target) is not None


class LinksToRemoved(LinksReaching):
    """*LinksToRemoved* are the links that reach node, which a node tool is about to remove, or a node under it, from
    nodes the removal leaves, each written by its holder's kind as a link (``held``); ``taken_out`` takes each out."""

    @property
    def held(self) -> list[HeldLink]:
        """Each link to take out, once (*LinksReaching* ``reaching``)."""
        return [HeldLink(each, each.target.path) for each in self.reaching]

    def taken_out(self, held: list[HeldLink]) -> list[tuple[HeldLink, Exception]]:
        """Take each link of held out through its holder's ``unlink`` edit, an edit of its own in the change log written
        in every format, never refused as the last link of a relation its schema requires, since the node it leads to is
        going. Each holder is loaded just before its edit, as an earlier edit may have read its file again. Answer each
        link whose holder its tools do not load by the file it is read from, with why: a Stories increment read from the
        thin slice, which its tools name by the story map, whose removal of a story takes the story's bullets out of
        the thin slice itself (``left_checked``). Only the failure the holder's kind declares for that
        (``PersistentNode.named_elsewhere``) leaves a link; any other stops the removal."""
        call = CALLS_BEING_ANSWERED.current or ToolCall({}, Path(self._graph.scope.folder))
        left = []
        with TAKING_OUT_LINKS_TO_REMOVED.taking_out():
            for link in held:
                try:
                    link.taken_out(call, self._graph)
                except link.kind.named_elsewhere as not_loaded:
                    left.append((link, not_loaded))
        return left

    def left_checked(self, left: list[tuple[HeldLink, Exception]]) -> None:
        """Refuse, with why its holder could not be loaded, a link of left that the removal itself has not taken out, so
        no link to the removed node is left without a word, and the removal is put back with it."""
        for link, not_loaded in left:
            if link.is_held:
                raise not_loaded
