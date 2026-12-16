"""SliceLinks. The links of a UX map kept as the knowledge graph's slice whose other end the graph no longer holds, as one
read of the slice settles each, so none leaves ``ux.json`` without being named.

A step is reworded more often than it is deleted, and its node id names a checksum of its words, so an interaction's ``whenStep`` or ``thenSteps``
edge written before the change names an id the graph no longer holds. Each such edge is matched again to the step at
the path the edge recorded (``STEP_PATH_FACT``), and **re-linked** to it: a step's path, its scenario's and its place
there, is what a reworded step keeps, and a step is never matched by its words. A step moved by hand to another place
is at another path, so its link is stale until a person mends it, as a rename by hand reads as removal and addition. A link naming a node's own id with its file named from another folder its practice
may be read from, such as Stories' scenarios fidelity's root, or the folder a script reads the domain model from where
the session's graph names files from the project's root, is **re-linked** to the node with that id once its file is
named as the graph names it, so a graph that reads the practice at another root keeps one link, never a second copy. A link to a step whose story file is deleted, so
that the graph holds nothing read from it and no folder Stories reads holds it, is **dropped**. Any other link, such as one
to a step no node is at the path of, is **stale**: kept in the slice under its old id with every fact it keeps, so the
next write of the slice holds it still and a person can mend it, and reported with the reason no step matched it, such
as a story the graph did not load. The rest of an interaction's pair that a stale link broke is linked to none of its
steps, as a broken pair is, and kept in the slice as it was (``unpaired_edges``), so the next write keeps it whole. A link
into a story file the graph has not read yet, as on a graph opened by names, **waits** (``waiting_edges``): nobody can say
yet what it reaches, so it is kept in the slice as it is, named nowhere and breaking no pair, until the file is read. The
practice's root keeps what each read settled, by file, and ``SliceLinks.of_file`` reads it back for whoever writes or
renders the map.

A stale link is named by ``step-links-reach-a-step`` and pointed at the step now at its place by
``ux-map.relink_stale_step`` (*StaleStepLink*): the scenario its old id names, and the place the edge kept or the one
the call names, so a step written before edges kept their place, as pml-web's old ``showsSteps`` were, is mended by
path identity too, never by its words."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Optional

from cdd_guidance.practices.stories.model.story_tree import StepId, StoryTree
from cdd_guidance.practices.ux.model.story_link import THEN_STEPS, WHEN_STEP
from harness.graph.edge import Edge
from harness.installation.context_config import ContextConfig

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.practice_reading import PracticeReading

STEP_PATH_FACT = "step_path"
"""The fact an edge to a step (*STEP_EDGES*) keeps of its step's path, which a reworded step keeps."""
SLICE_LINKS_FACT = "slice_links"
"""The fact the UX practice's root keeps of the links each read of a slice re-linked, kept stale or dropped, by file."""
STEP_EDGES = frozenset({WHEN_STEP, THEN_STEPS})
"""The edges of an interaction that lead to the steps of its pair: its ``whenStep`` and ``thenSteps``."""
RELINK_TOOL = "ux-map.relink_stale_step"
"""The node tool that points a stale link at the step now at its place."""


def step_address(step: "Node") -> dict[str, list[str]]:
    """The facts an edge to a step keeps of it, so a read after the step is reworded matches it again: its path."""
    return {STEP_PATH_FACT: [step.path]}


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
    unpaired_edges: list[dict] = field(default_factory=list)
    """Each edge of an interaction's pair that a stale link broke, as the slice writes it: held by the read but linked
    to none of the pair's steps, as a broken pair is, so the slice still keeps it."""
    waiting_edges: list[dict] = field(default_factory=list)
    """Each link into a file the graph has not read yet, as the slice writes it."""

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
        return cls(file, [(old, new) for old, new in kept["relinked"]], list(kept["stale_edges"]), list(kept["dropped"]), list(kept["warnings"]),
                   list(kept.get("unpaired_edges") or []), list(kept.get("waiting_edges") or []))

    def keep_on(self, root: "Node") -> None:
        """Keep what this read settled on the UX practice's root, in place of what an earlier read of the file settled."""
        held = dict(root.get_fact(SLICE_LINKS_FACT) or {})
        held[self.file] = {"relinked": [list(pair) for pair in self.relinked], "stale_edges": self.stale_edges, "dropped": self.dropped,
                           "warnings": self.warnings, "unpaired_edges": self.unpaired_edges, "waiting_edges": self.waiting_edges}
        root.set_fact(SLICE_LINKS_FACT, held)

    def stale_of(self, parent: str) -> list[dict]:
        """Each stale link of the node whose id is parent."""
        return [edge for edge in self.stale_edges if edge["parent"] == parent]

    def unpaired_of(self, parent: str) -> list[dict]:
        """Each edge of the pair of the interaction whose id is parent that a stale link broke."""
        return [edge for edge in self.unpaired_edges if edge["parent"] == parent]

    def waiting_of(self, parent: str) -> list[dict]:
        """Each link of the node whose id is parent into a file the graph has not read yet."""
        return [edge for edge in self.waiting_edges if edge["parent"] == parent]

    def steps_forgotten(self, parent: str) -> None:
        """Forget every link of the interaction whose id is parent to a step of its pair, stale or broken, once it is
        given a pair of its own, so the slice keeps only the pair it now has."""
        self.stale_edges = [edge for edge in self.stale_edges if edge["parent"] != parent or edge["kind"] not in STEP_EDGES]
        self.unpaired_edges = [edge for edge in self.unpaired_edges if edge["parent"] != parent]
        self.waiting_edges = [edge for edge in self.waiting_edges if edge["parent"] != parent or edge["kind"] not in STEP_EDGES]
        self.warnings = [warning for warning in self.warnings if f"from {parent} to " not in warning]

    def taken_out(self, stale: dict) -> None:
        """Forget stale, a stale link, with its warning, so the slice keeps it no more."""
        self.stale_edges = [edge for edge in self.stale_edges if edge is not stale]
        self.warnings = [warning for warning in self.warnings if f"from {stale['parent']} to {stale['child']} stale" not in warning]

    def relinked_to(self, stale: dict, step: "Node", by: str) -> dict:
        """stale, a stale link, re-linked to step, matched by by: out of the stale links, with its warning, and named among
        those re-linked; the edge, as the slice writes it now, to step at its place."""
        self.taken_out(stale)
        self.relinked.append((stale["child"], step.node_id))
        self.warnings.append(f"Re-linked {stale['parent']} from {stale['child']}, which the graph no longer holds, to {step.node_id}, matched by {by}.")
        return {**stale, "child": step.node_id, "facts": {**(stale.get("facts") or {}), **step_address(step)}}


class LinkForm:
    """The one form the slice keeps a link into another practice in: the node's id with its file named from the folder
    the project's ``.context/config.json`` names for that practice (``practice_folders``), as pml-web names ``tests`` for
    Stories, so a step's link reads ``stories:When:story_tests/...`` whichever folder the graph that writes the slice reads
    the practice from: the session's graph names each file from the project's root, a canvas render script reads each
    practice at its own folder, and both write the same link. The form is worked out from the node's path alone, never
    from its words. A practice the config names no folder for keeps the id this graph gives it."""

    def __init__(self, graph: "Graph") -> None:
        self.graph = graph
        project = graph.scope.folder if graph.scope is not None else None
        self._project = Path(project).resolve() if project else None
        self._config = ContextConfig(self._project) if self._project is not None else None
        self._named: dict[str, Optional[Path]] = {}

    def kept(self, node_id: str) -> str:
        """node_id, as this graph names it, in the form the slice keeps."""
        return self._renamed(node_id, self._read_from, self._named_folder)

    def held(self, node_id: str) -> str:
        """node_id, in the form the slice keeps, as this graph names it."""
        return self._renamed(node_id, self._named_folder, self._read_from)

    def _renamed(self, node_id: str, named_from: Callable[[str], Optional[Path]], named_to: Callable[[str], Optional[Path]]) -> str:
        """node_id with its file, named from one folder of its practice, named from the other; node_id itself for a UX
        node, a practice with either folder unknown, or a file outside the other folder."""
        practice, node_type, file, rest = (node_id.split(":", 3) + ["", "", ""])[:4]
        if practice == "ux" or not rest:
            return node_id
        source, target = named_from(practice), named_to(practice)
        if source is None or target is None or source == target:
            return node_id
        path = os.path.normpath(source / file)
        if not _lies_in(path, target):
            return node_id
        return f"{practice}:{node_type}:{Path(os.path.relpath(path, target)).as_posix()}:{rest}"

    def _read_from(self, practice: str) -> Optional[Path]:
        """The folder this graph names the files of practice from, when it reads practice."""
        opened = self.graph.practices.opened.get(practice)
        root = opened.reading.in_graph.source_root if opened is not None else ""
        return Path(root).resolve() if root else None

    def _named_folder(self, practice: str) -> Optional[Path]:
        """The folder the project's config names for practice; none when it names none."""
        if practice not in self._named:
            folder = self._config.practice_folder(practice) if self._config is not None else None
            self._named[practice] = (self._project / folder).resolve() if folder else None
        return self._named[practice]


def _lies_in(path: str, folder: Path) -> bool:
    """Whether path lies in folder; never for a path on another drive."""
    try:
        return os.path.commonpath([path, str(folder)]) == str(folder)
    except ValueError:
        return False


class StepMatch:
    """The step the graph holds now for a step it held once: the step at the path it was at, never one matched by its
    words. A link of the UX map kept under an old id is matched so."""

    def __init__(self, tree: StoryTree) -> None:
        self.tree = tree

    def step_for(self, path: str) -> tuple[Optional["Node"], str]:
        """The step at path, with how it was matched; none, with no reason, when no step is there."""
        same = self.tree.linked_at("Step", path)
        return (same, f"its path {path}") if same is not None else (None, "")


class SliceLinkRead:
    """One read of the slice in file settling each link whose other end graph no longer holds."""

    def __init__(self, graph: "Graph", file: str) -> None:
        self.graph = graph
        self.tree = StoryTree.of_graph(graph)
        self.links = SliceLinks(file)

    def child_for(self, kept: Edge[str]) -> Optional["Node"]:
        """The node kept's link reaches now: the step it is matched to, re-linked; none when it waits for a file to be read,
        or is kept stale or dropped."""
        if self.file_not_read(kept.child) is not None:
            self.links.waiting_edges.append(dict(kept.record))
            return None
        step, matched_by = self._matched(kept)
        if step is None:
            step, matched_by = self._rerooted(kept.child)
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
        self.links.warnings.append(f"Kept the link from {kept.parent} to {kept.child} stale, under its old id: {self.unmatched(kept.child, (kept.facts.get(STEP_PATH_FACT) or [''])[0])}. "
                                   f"Link it to the step it shows in {self.links.file}, or remove it.")
        return None

    def file_not_read(self, child: str) -> Path | None:
        """The story file child, a node's id as the slice names it, is written in, when the graph, opened by names, has not
        read it yet; none when it has, and for a file that is gone."""
        practice, _node_type, file = (child.split(":", 3) + ["", "", ""])[:3]
        reads = self.graph.reads
        if self.tree is None or practice != "stories" or not file or not reads.opened_by_names or self.tree.holds_file(file):
            return None
        root = Path(self.tree.stories.in_graph.source_root)
        there = next((root / named for named in [file, *self.tree.stories.files_named(file)] if (root / named).is_file()), None)
        # The read of the names itself keeps no manifest until it ends, and has read no story file.
        return there.resolve() if there is not None and (self.graph.manifest is None or not reads.has_read(there)) else None

    def _matched(self, kept: Edge[str]) -> tuple[Optional["Node"], str]:
        """The step at the path kept's edge keeps of its step, whatever its kind; none for an edge that keeps none."""
        path = (kept.facts.get(STEP_PATH_FACT) or [""])[0]
        if self.tree is None or StepId.parse(kept.child) is None or not path:
            return None, ""
        return StepMatch(self.tree).step_for(path)

    def _rerooted(self, child: str) -> tuple[Optional["Node"], str]:
        """The node of any practice whose own id child is, its file named from another folder the practice's files may
        be named from (*PracticeReading.folders_named_from*), such as Stories' scenarios fidelity's root or the folder a
        script reads the domain model from, rather than from the folder this graph names each node's file from: the node
        with child's id once its file is named as this graph names it. Never a node matched by its words or its place;
        none when the practice is not read or the file, so named, holds no node of that id."""
        practice, node_type, file, rest = (child.split(":", 3) + ["", "", ""])[:4]
        reading = self._reading_of(practice)
        if reading is None or not rest:
            return None, ""
        for named in reading.files_named(file):
            node = self.graph.node(f"{practice}:{node_type}:{named}:{rest}") if named != file else None
            if node is not None:
                return node, f"its own id, its file {file} named as the graph names it, {named}"
        return None, ""

    def _reading_of(self, practice: str) -> Optional["PracticeReading"]:
        """The reading of the practice keyed practice, when this graph reads it; none otherwise."""
        opened = self.graph.practices.opened.get(practice)
        return opened.reading if opened is not None else None

    def _deleted_story_file(self, child: str) -> str:
        """The story file the step child names, when Stories is read, the graph holds no node read from it, and it is
        under no folder Stories may be named from (*PracticeReading.folders_named_from*), nor, named from the folder the
        project's config names for Stories as the slice keeps it (*LinkForm*), as this graph names it; empty otherwise."""
        address = StepId.parse(child)
        if address is None or self.tree is None:
            return ""
        held = StepId.parse(LinkForm(self.graph).held(child))
        files = dict.fromkeys([address.file, *([held.file] if held is not None else [])])
        if any(self.tree.holds_file(file) or self.tree.stories.is_there(file) for file in files):
            return ""
        return address.file

    def unmatched(self, child: str, kept_path: str = "") -> str:
        """Why no node matched child, whose edge kept kept_path of its step, when it kept one."""
        address = StepId.parse(child)
        if self.tree is None:
            return "the graph reads no Stories"
        if address is None:
            return "the graph holds no such node"
        if not any(self.tree.holds_file(file) for file in [address.file, *self.tree.stories.files_named(address.file)]):
            return f"story not loaded: the graph holds nothing read from {address.file}"
        if kept_path:
            return f"no step of scenario {address.scenario!r} in {address.file} is at {kept_path}, the path the link kept"
        return f"its id names a checksum of words no step of scenario {address.scenario!r} in {address.file} has now"


class StepLinkNotStale(ValueError):
    """A relink names a link the slice keeps no stale: one it holds, or one it never had."""

    def __init__(self, file: str, link: str, stale: list[str]) -> None:
        super().__init__(f"{file} keeps no stale link to {link}, so there is nothing to relink; the stale links it keeps are: {', '.join(stale) or 'none'}")
        self.link = link


class PlaceNotKept(ValueError):
    """A relink names no place for a stale link that keeps none of its step, as an edge written before edges kept
    their step's place."""

    def __init__(self, stale: dict, scenario: str) -> None:
        super().__init__(f"The link from {stale['parent']} to {stale['child']} keeps no place of its step: name the step's place in {scenario}, "
                         f"such as step-2, or the step's whole path")
        self.stale = stale


class NoStepAtPlace(ValueError):
    """A relink names a place no step is at."""

    def __init__(self, stale: dict, where: str) -> None:
        super().__init__(f"Cannot relink {stale['child']}: {where}")
        self.stale = stale


class StaleStepLink:
    """One stale link of the slice in a file, found by the old id it names, and the step now at its place: the step at
    the place the call names, such as step-2, in the scenario the old id names, or at the place its edge kept when the
    call names none; a place may be a step's whole path too, for a scenario renamed or moved since. Matched by path
    alone, never by the step's words."""

    def __init__(self, graph: "Graph", links: SliceLinks, link: str) -> None:
        form = LinkForm(graph)
        found = [edge for edge in links.stale_edges if link in (edge["child"], form.kept(edge["child"]), form.held(edge["child"]))]
        if not found:
            raise StepLinkNotStale(links.file, link, links.stale)
        self.graph = graph
        self.links = links
        self.edge = found[0]
        self.form = form
        self.tree = StoryTree.of_graph(graph)

    def relinked(self, place: str) -> dict:
        """The link re-linked to the step at place (``SliceLinks.relinked_to``), as the slice writes it now."""
        place = place or self._kept_place()
        scenario = self._scenario()
        paths = ([f"{scenario.path}/{place}"] if scenario is not None else []) + ([place] if "/" in place else [])
        for path in paths:
            step = self.tree.linked_at("Step", path) if self.tree is not None else None
            if step is not None:
                return self.links.relinked_to(self.edge, step, f"the place named for it, {path}")
        if scenario is None:
            address = StepId.parse(self.edge["child"])
            named = f"scenario {address.scenario!r} in {address.file}" if address is not None else "the scenario of a step"
            raise NoStepAtPlace(self.edge, f"the graph holds no {named}, and no step is at {place}; name the step's whole path, such as epic/story/scenario/step-2")
        raise NoStepAtPlace(self.edge, f"no step is at {place} in {scenario.path}{self._places_said(scenario)}")

    def _kept_place(self) -> str:
        """The path the edge kept of its step; refused when it keeps none (*PlaceNotKept*)."""
        kept = ((self.edge.get("facts") or {}).get(STEP_PATH_FACT) or [""])[0]
        if not kept:
            address = StepId.parse(self.edge["child"])
            raise PlaceNotKept(self.edge, f"scenario {address.scenario!r} of {address.file}" if address is not None else "its scenario")
        return kept

    def _scenario(self) -> Optional["Node"]:
        """The scenario the link's old id names, its file named as this graph names it."""
        address = StepId.parse(self.form.held(self.edge["child"])) or StepId.parse(self.edge["child"])
        if address is None or self.tree is None:
            return None
        for file in [address.file, *self.tree.stories.files_named(address.file)]:
            scenario = self.graph.node(f"stories:Scenario:{file}:{address.scenario}")
            if scenario is not None:
                return scenario
        return None

    def _places_said(self, scenario: "Node") -> str:
        """The places of scenario's steps, as a refusal names them."""
        places = [step.path[len(scenario.path) + 1:] for step in self.tree.written_steps(scenario)]
        return f"; its steps are at {', '.join(places)}" if places else ""
