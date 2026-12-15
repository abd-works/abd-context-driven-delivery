"""PairLinks. The links of an interaction to the steps of the When→Then pair it carries out, as every format writes them
in the pair (``{"when": link, "thens": [link, ...]}``): its When (``whenStep``) and its Thens (``thenSteps``). The
interaction's screen or control sets the pair whole (``ServesStories.interaction_pair_set``); the base node's link
edits take a link out of it, as a removal of a step takes out every edge to the step (*LinksToRemoved*), so the pair
needs nothing of its own to stay right."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from cdd_guidance.practices.ux.model.story_link import PAIRED_ON, THEN_STEPS, WHEN_STEP
from harness.graph.node_links import LinkText, WrittenLinks

if TYPE_CHECKING:
    from harness.graph.moved_in_graph import MovedInGraph
    from harness.graph.persistent_node import PersistentNode

_PAIR = "step_pair"


class PairLinks(WrittenLinks):
    """*PairLinks* are an interaction's links of one side of its pair: the When, or the Thens. A pair is whole or none, so
    links that leave it without its When or without a Then leave the interaction carrying out no pair, which the rule
    ``key-interactions-wired`` then reports of it."""

    def __init__(self, relation: str) -> None:
        super().__init__(relation, _PAIR, back=PAIRED_ON)

    def written_in(self, read: Any) -> list[str]:
        """The links of this side of the pair read writes: a node of the graph, a node a format's adapter read, or the
        pair as the formats write it."""
        pair = _pair_of(read)
        if not pair:
            return []
        return [pair["when"]] if self.relation == WHEN_STEP else list(pair.get("thens") or [])

    def write_in(self, read: Any, links: list[str]) -> None:
        """Have read, the interaction as a format's adapter read it, carry out the pair with links on this side."""
        read.step_pair = self.pair_with(_pair_of(read), links)

    def pair_with(self, pair: Mapping[str, Any], links: list[str]) -> dict[str, Any]:
        """pair with links on this side; none when that leaves it without its When or without a Then."""
        side = {"when": links[0] if links else ""} if self.relation == WHEN_STEP else {"thens": list(links)}
        whole = {**pair, **side}
        return whole if whole.get("when") and whole.get("thens") else {}

    def taken(self, moved: MovedInGraph, node: PersistentNode, links: list[str]) -> None:
        """Have the knowledge graph's interaction carry out the pair links leave, and lead to each step it names on both
        sides, none when it carries out no pair."""
        interaction = node._graph_node
        pair = self.pair_with(_pair_of(interaction), links)
        moved.fact_given(interaction, _PAIR, pair)
        for side in (PAIR_LINKS[WHEN_STEP], PAIR_LINKS[THEN_STEPS]):
            targets = [side.target_of(node, LinkText(link).path) for link in side.written_in(pair)]
            moved.links_given(interaction, side.relation, [target for target in targets if target is not None], side.back)


def _pair_of(read: Any) -> dict[str, Any]:
    """The pair read writes, as the formats write it; empty when it carries out none."""
    if isinstance(read, Mapping):
        return dict(read)
    held = read.get_fact(_PAIR) if hasattr(read, "has_fact") and read.has_fact(_PAIR) else getattr(read, _PAIR, None)
    return dict(held or {})


PAIR_LINKS: dict[str, PairLinks] = {WHEN_STEP: PairLinks(WHEN_STEP), THEN_STEPS: PairLinks(THEN_STEPS)}
"""Each side of an interaction's pair, by the relation the graph reads it as."""
