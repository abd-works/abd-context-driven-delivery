"""StepLinksBefore. What each step a refresh drops reached in the code, kept as the refresh begins, so a step read again
from code just as it was takes the links it had instead of working its calls out again.

A refresh of one scenarios file reads again every file of the stories it changes, and of every story sharing a file
with them, such as an examples module a sub-epic's story tests import: each of their steps is a node read again, and
linking each to the code it calls walked its code through Clean Engineering's code index, about 6 s of a validate after
one step was reworded (card 3f1a7a65122c). A step keeps, as its ``link_read`` fact, a digest of what its link read:
the story file its code is in, that file's text, its body and the code that runs before it. A step read again with the
same digest reaches what it reached, unless Clean Engineering's read changed what such code reaches by
(``RelinkedSteps.reaches_as_before``), so it is given the operations it invoked, its ``calls_reach`` and the lookups it
made that reached nothing, each found again by its node's identity."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Iterable

from cdd_guidance.practices.clean_engineering.reading.relinked_files import LOOKED_UP_UNREACHED_FACT

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

# The digest of what a step's link to the code read (*StepLinksBefore*).
LINK_READ_FACT = "link_read"
# What a step's calls reach, as the rule code-steps-invoke-code reads it.
CALLS_REACH_FACT = "calls_reach"


@dataclass(frozen=True)
class StepLinks:
    """What one step reached when it was last linked: the digest of what its link read, the identities of the operations
    it invoked, what its calls reach, and the lookups that reached nothing."""

    read: str
    invoked: tuple[str, ...]
    calls_reach: str
    unreached: tuple[str, ...]


class StepLinksBefore:
    """The links of each step a refresh is about to drop that kept what its link read, by the step's identity."""

    def __init__(self, steps: Iterable["Node"] = ()) -> None:
        self._kept: dict[str, StepLinks] = {}
        for step in steps:
            read = step.data.get(LINK_READ_FACT)
            if not read:
                continue
            invoked = tuple(edge.child.node_id for edge in step.graph.edges.from_parent("invokes", step))
            self._kept[step.node_id] = StepLinks(read, invoked, step.data.get(CALLS_REACH_FACT) or "", tuple(step.data.get(LOOKED_UP_UNREACHED_FACT) or ()))

    def links_of(self, step: "Node", read: str, code: "PracticeNodes") -> "tuple[StepLinks, list[Node]] | None":
        """What step reached before, when the step dropped under its identity read the same as it does now, with each
        operation it invoked as code, Clean Engineering's part of the graph, holds it now; none when it read otherwise,
        was not kept, or one of those operations is gone."""
        kept = self._kept.get(step.node_id)
        if kept is None or kept.read != read:
            return None
        invoked = [code.node(node_id) for node_id in kept.invoked]
        if any(operation is None for operation in invoked):
            return None
        return kept, invoked
