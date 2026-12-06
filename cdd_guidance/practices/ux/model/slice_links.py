"""SliceLinks. The links of a UX map kept as the knowledge graph's slice whose other end the graph no longer holds, as one
read of the slice settles each, so none leaves ``ux.json`` without being named.

A step is reworded or moved more often than it is deleted, and its node id names a checksum of its words, so a
``showsSteps`` edge written before the change names an id the graph no longer holds. Each such edge is matched again: to
the step carrying the identity the edge recorded (``STEP_IDENTITY_FACT``), else to the step of the scenario its old id
names still written with the words its old id names, whatever its keyword and place are now, else to the step at the
place the edge recorded in that scenario (``STEP_PLACE_FACT``), and **re-linked** to it. The words come before the
place, so a step written above the one shown does not take its link. A story file moved to another folder keeps its
links: the step is found by its words in the one scenario of the same name another file holds. A link to a step whose
story file is deleted is **dropped**. Any other link is **stale**: kept in the slice under its old id with every fact it
keeps, so the next write of the slice holds it still and a person can mend it, and reported with the reason no step
matched it, such as a story the graph did not load. The practice's root keeps what each read settled, by file, and
``SliceLinks.of_file`` reads it back for whoever writes or renders the map."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from cdd_guidance.practices.stories.model.story_tree import StepId, StoryTree
from harness.graph.edge import Edge

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node

STEP_IDENTITY_FACT = "step_identity"
"""The fact a ``showsSteps`` edge keeps of the identity its step carries, which a reworded step keeps."""
STEP_PLACE_FACT = "step_place"
"""The fact a ``showsSteps`` edge keeps of its step's place among its scenario's steps, counted from 0."""
SLICE_LINKS_FACT = "slice_links"
"""The fact the UX practice's root keeps of the links each read of a slice re-linked, kept stale or dropped, by file."""
_SHOWS_STEPS = "showsSteps"


def step_address(step: "Node", tree: Optional[StoryTree]) -> dict[str, list[str]]:
    """The facts a ``showsSteps`` edge keeps of where its step is, so a read after the step is reworded or moved matches
    it again: the identity it carries, and its place among its scenario's steps."""
    facts: dict[str, list[str]] = {}
    if step.identity:
        facts[STEP_IDENTITY_FACT] = [step.identity]
    address = StepId.parse(step.node_id)
    scenario = tree.scenario_written(address.file, address.scenario) if tree is not None and address is not None else None
    if scenario is not None:
        lines = tree.step_lines(scenario)
        if step in lines:
            facts[STEP_PLACE_FACT] = [str(lines.index(step))]
    return facts


@dataclass
class SliceLinks:
    """What one read of the slice in file did with each link whose other end the graph no longer holds: each re-linked
    step as (old id, new id) with how it was matched, each stale link's saved edge and why no node matched it, and each
    dropped link's old id."""

    file: str
    relinked: list[tuple[str, str]] = field(default_factory=list)
    stale_edges: list[dict] = field(default_factory=list)
    """Each stale link's edge as the slice keeps it, under its old id with every fact it keeps."""
    dropped: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def stale(self) -> list[str]:
        """The old id each stale link still names."""
        return [edge["child"] for edge in self.stale_edges]

    @classmethod
    def of_file(cls, graph: "Graph", file: str) -> "SliceLinks":
        """What the last read of the slice in file kept on the UX practice's root; nothing for a file read as no slice."""
        kept = (graph.practices.named("ux").reading.in_graph.root.get_fact(SLICE_LINKS_FACT) or {}).get(file)
        if not kept:
            return cls(file)
        return cls(file, [(old, new) for old, new in kept["relinked"]], list(kept["stale_edges"]), list(kept["dropped"]), list(kept["warnings"]))

    def keep_on(self, root: "Node") -> None:
        """Keep what this read settled on the UX practice's root, in place of what an earlier read of the file settled."""
        held = dict(root.get_fact(SLICE_LINKS_FACT) or {})
        held[self.file] = {"relinked": [list(pair) for pair in self.relinked], "stale_edges": self.stale_edges, "dropped": self.dropped,
                           "warnings": self.warnings}
        root.set_fact(SLICE_LINKS_FACT, held)


class StepMatch:
    """The step the graph holds now for a step it held once, named by its old id (*StepId*), the identity it carried and
    its place among its scenario's steps: the step carrying that identity, else the step of the scenario its old id
    names still written with its old words, whatever its keyword and place are now, else the step at its old place in
    that scenario. The words come before the place, so a step written above the one meant does not take its place. A
    story file moved to another folder still finds its steps: by their words in the one scenario of the same name
    another file holds. A link of the UX map kept under an old id, and the anchor of a comment on a design canvas
    published before its step was reworded, are both matched so."""

    def __init__(self, tree: StoryTree) -> None:
        self.tree = tree

    def step_for(self, address: StepId, identity: str = "", place: Optional[int] = None) -> tuple[Optional["Node"], str]:
        """The step matched for address, with how it was matched; none, with no reason, when no step is."""
        same = next((step for step in self.tree.every_step() if identity and step.identity == identity), None)
        if same is not None:
            return same, f"the identity {identity} it carries"
        written = self._written_with_its_words(address)
        if written is not None:
            return written, f"its words, unchanged in scenario {address.scenario!r} in {written.source.file}"
        scenario = self.tree.scenario_written(address.file, address.scenario)
        lines = self.tree.step_lines(scenario) if scenario is not None else []
        if place is not None and place < len(lines):
            return lines[place], f"its place, step {place + 1} of scenario {address.scenario!r} in {address.file}"
        return None, ""

    def _written_with_its_words(self, address: StepId) -> Optional["Node"]:
        """The step of the scenario address names still written with the words address's step was written with,
        whatever keyword starts it now (``StepId.written_as``): in the file address names, or, when the graph holds
        nothing read from that file any more, in the one scenario of that name another file holds, as when the story
        file moved to another folder. None when no step is, or when several files hold such a step. A step written above
        it moves it down a place, so its words find it where its place would not."""
        scenario = self.tree.scenario_written(address.file, address.scenario)
        moved = [] if scenario is not None or self.tree.holds_file(address.file) else self.tree.scenarios_named(address.scenario)
        found = [step for written in ([scenario] if scenario is not None else moved) if (step := self._step_with_words(written, address))]
        return found[0] if len(found) == 1 else None

    def _step_with_words(self, scenario: "Node", address: StepId) -> Optional["Node"]:
        """The step of scenario written with address's words, as many before it sharing them as before address's."""
        same = [step for step in self.tree.step_lines(scenario) if address.written_as(step.name)]
        return same[address.written_before] if address.written_before < len(same) else None


class SliceLinkRead:
    """One read of the slice in file settling each link whose other end graph no longer holds."""

    def __init__(self, graph: "Graph", file: str) -> None:
        self.graph = graph
        self.tree = StoryTree.of_graph(graph)
        self.links = SliceLinks(file)

    def child_for(self, kept: Edge[str]) -> Optional["Node"]:
        """The node kept's link reaches now: the step it is matched to, re-linked; none when it is kept stale or dropped."""
        step, matched_by = self._matched(kept)
        if step is not None:
            self.links.relinked.append((kept.child, step.node_id))
            self.links.warnings.append(f"Re-linked {kept.parent} from {kept.child}, which the graph no longer holds, to {step.node_id}, "
                                       f"matched by {matched_by}.")
            return step
        deleted = self._deleted_story_file(kept.child)
        if deleted:
            self.links.dropped.append(kept.child)
            self.links.warnings.append(f"Dropped the link from {kept.parent} to {kept.child}: its story's file {deleted} is deleted.")
            return None
        self.links.stale_edges.append(dict(kept.record))
        self.links.warnings.append(f"Kept the link from {kept.parent} to {kept.child} stale, under its old id: {self._unmatched(kept.child)}. "
                                   f"Link it to the step it shows in {self.links.file}, or remove it.")
        return None

    def _matched(self, kept: Edge[str]) -> tuple[Optional["Node"], str]:
        address = StepId.parse(kept.child)
        if kept.type.kind != _SHOWS_STEPS or self.tree is None or address is None:
            return None, ""
        identity = (kept.facts.get(STEP_IDENTITY_FACT) or [""])[0]
        place = (kept.facts.get(STEP_PLACE_FACT) or [""])[0]
        return StepMatch(self.tree).step_for(address, identity, int(place) if place.isdigit() else None)

    def _deleted_story_file(self, child: str) -> str:
        """The story file the step child names, when Stories is read and the file is not there; empty otherwise."""
        address = StepId.parse(child)
        if address is None or self.tree is None:
            return ""
        return "" if (Path(self.tree.stories.in_graph.source_root) / address.file).is_file() else address.file

    def _unmatched(self, child: str) -> str:
        """Why no node matched child."""
        address = StepId.parse(child)
        if self.tree is None:
            return "the graph reads no Stories"
        if address is None:
            return "the graph holds no such node"
        if not self.tree.holds_file(address.file):
            return f"story not loaded: the graph holds nothing read from {address.file}"
        return f"no step of scenario {address.scenario!r} in {address.file} carries its identity or stands at its place"
