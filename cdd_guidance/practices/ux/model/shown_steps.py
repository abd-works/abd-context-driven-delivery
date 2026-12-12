"""ShownSteps. The steps a screen or a control of a UX map kept as the knowledge graph's slice shows on its own, beside its
stories and scenarios: its ``showsSteps`` edges, each leading to a step by its node id and keeping the step's path
(``step_address``), as each edge to a step does, so a step reworded since is found again at its place. A step still reaches
the screen through the When→Then pair an interaction carries out; the edge says which steps of those pairs the screen
shows, so a step no interaction of the screen or control carries out is refused. Only the slice holds these edges: the nested
map, the drawings, the board and the pages hold a step only in an interaction's pair."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from cdd_guidance.practices.stories.model.story_tree import StepId, StoryTree
from cdd_guidance.practices.ux.model.slice_links import STEP_PATH_FACT, LinkForm, SliceLinks, step_address
from cdd_guidance.practices.ux.model.story_link import PAIRED_ON, SHOWS_STEPS, StepPlaceOutOfRange, StoryLink, StoryLinkWithoutTarget

if TYPE_CHECKING:
    from harness.graph.graph import Node


class ShownSteps:
    """The steps node, a screen or a control of a map kept as the graph's slice, shows on its own."""

    def __init__(self, node: "Node") -> None:
        self.node = node
        self.graph = node.practice.reading.graph
        self._form = LinkForm(self.graph)

    @property
    def links(self) -> list[str]:
        """Each step node shows, as a markdown link to the step's path; then each stale link it keeps, as the old id the
        slice names it by, since the graph holds no step for it."""
        return [*(StoryLink.from_shown("Step", step).written for step in self._steps), *(self._form.kept(edge["child"]) for edge in self._stale)]

    def named(self, written: str) -> Optional[str]:
        """The one of ``links`` that written names: a step by a markdown link to its path, a stale link by its old id, in
        the form the slice keeps or the one the graph names files in, or by the step's path its edge kept; none when node
        shows no such step."""
        path = self._path_of(written)
        for step in self._steps:
            if step.path == path:
                return StoryLink.from_shown("Step", step).written
        for edge in self._stale:
            kept = ((edge.get("facts") or {}).get(STEP_PATH_FACT) or [""])[0]
            if written in (edge["child"], self._form.kept(edge["child"])) or (kept and kept == path):
                return self._form.kept(edge["child"])
        return None

    def _path_of(self, written: str) -> str:
        try:
            return StoryLink.from_shown("Step", written).path
        except StoryLinkWithoutTarget:
            return ""

    def pairs(self, written: str) -> bool:
        """Whether an interaction of node, or of a control under it, carries out the step written leads to."""
        step = self.step_at(written)
        return step is not None and self._is_paired(step)

    @property
    def unpaired(self) -> list[str]:
        """Each step node shows that no interaction of it carries out, which a map written in any other format loses."""
        return [StoryLink.from_shown("Step", step).written for step in self._steps if not self._is_paired(step)]

    def set_to(self, links: list[str]) -> None:
        """Show the steps links name, and no other: each edge and each stale link whose step links leaves out taken off,
        each edge kept holding what it held, such as where the screen is, and each new step linked as a read links it."""
        kept = [step for step in self._steps if StoryLink.from_shown("Step", step).written in links]
        added = [self.step_at(link) for link in links if self.named(link) is None]
        edges = self.node.practice.reading.in_graph.edge_index
        edges.drop(lambda edge: edge.kind == SHOWS_STEPS and edge.parent is self.node and not any(edge.child is step for step in kept))
        for step in added:
            self.graph.edges.relate(SHOWS_STEPS, self.node, step, step_address(step))
        self._stale_kept(links)

    def _stale_kept(self, links: list[str]) -> None:
        held = self._slice_links
        for edge in held.stale_of(self.node.node_id):
            if edge["kind"] == SHOWS_STEPS and self._form.kept(edge["child"]) not in links:
                held.taken_out(edge)
        held.keep_on(self.node.practice.reading.in_graph.root)

    @property
    def _steps(self) -> list["Node"]:
        return [edge.child for edge in self.graph.edges.from_parent(SHOWS_STEPS, self.node)]

    @property
    def _slice_links(self) -> SliceLinks:
        return SliceLinks.of_file(self.graph, self.node.source.file)

    @property
    def _stale(self) -> list[dict]:
        return [edge for edge in self._slice_links.stale_of(self.node.node_id) if edge["kind"] == SHOWS_STEPS]

    def step_at(self, written: str) -> Optional["Node"]:
        """The step written, a markdown link, leads to by its path; none when no step is there."""
        tree = StoryTree.of_graph(self.graph)
        try:
            return StoryLink.from_shown("Step", written).found_in(tree) if tree is not None else None
        except (StoryLinkWithoutTarget, StepPlaceOutOfRange):
            return None

    def _is_paired(self, step: "Node") -> bool:
        edges = self.node.practice.reading.in_graph.edge_index
        for edge in self.graph.edges.from_parent(PAIRED_ON, step):
            holder = edges.direct_parent(edge.child)
            while holder is not None and holder is not self.node:
                holder = edges.direct_parent(holder)
            if holder is self.node:
                return True
        return False


def names_step(node: "Node", written: str) -> bool:
    """Whether written names a step: a markdown link to the path of one the graph holds, or the id of one."""
    return StepId.parse(written) is not None or ShownSteps(node).step_at(written) is not None
