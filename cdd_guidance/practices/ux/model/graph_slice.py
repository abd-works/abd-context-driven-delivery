"""UxGraphSlice. A UX map kept as its slice of the knowledge graph: the graph's own JSON (``graph.json``'s shape) holding
the UX practice alone, with the map's nodes and the edges that leave them.

A screen, region, control and interaction is a node with its facts; the edges that hold them (``screens``, ``regions``,
``controls``, ``interactions``) and the ones that point out of the map are edges, as the graph keeps them. ``shows``,
``showsScenarios`` and ``showsSteps`` point at the Stories nodes by node id, never by their text, and the state a screen
shows for the step group that ends on a step sits on that ``showsSteps`` edge (``ShownPlaces.STATE_FACT``). A node keeps no
place: the file it is read from is its place, and each node sits on the line of the file that names its id.

Reading a slice restores those nodes and edges onto the graph, after the practices its edges point into, and records
each edge back the way the UX reading links it (``shownOn``, ``runBy``, ``domainTerms``), so the graph holds what it
holds when the map is read from any other format. An edge whose other end the graph no longer holds, such as a step
removed from its scenario, is left out and named on the practice's root (``UNLINKED_EDGES_FACT``)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from cdd_guidance.practices.ux.model.nodes import screen_reference
from harness.graph.saved_graph import SAVED_SHAPE_VERSION, SavedNode, SavedPractice

if TYPE_CHECKING:
    from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
    from harness.graph.graph import Graph, Node, PracticeNodes

UX = "ux"
# What tells a UX map's JSON file that it is the graph's slice, not the nested map the json format reads.
PRACTICES = "practices"
# The facts a node keeps of the stories, scenarios and steps it shows by their text, which the slice keeps as edges.
_NAMED_BY_TEXT = ("story_keys", "scenario_keys", "step_keys", "step_states")
# The place a saved node keeps, which a slice leaves out: its file is the slice itself.
_PLACE = ("file", "line", "end_line")
# The edge each edge out of the map is recorded back with on the node it points at.
_BACK = {"shows": "shownOn", "showsScenarios": "shownOn", "showsSteps": "shownOn", "storySteps": "runBy", "domainTerms": "domainTerms"}
# The facts a map keeps of what the story canvas draws its screens with (``UxMap.theme``).
_CANVAS_FACTS = ("theme", "prototype_screen", "production_views")
UNLINKED_EDGES_FACT = "unlinked_edges"
"""The fact the UX practice's root keeps of each edge a slice holds whose other end the graph does not hold."""


def is_graph_slice(document: Any) -> bool:
    """Whether a decoded UX map file is the graph's slice rather than the nested map."""
    return isinstance(document, dict) and isinstance(document.get(PRACTICES), dict)


class UxGraphSlice:
    """The UX map slices of one graph."""

    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.part: PracticeNodes = graph.practices.named(UX).reading.in_graph

    def of_file(self, file: str) -> dict:
        """The slice of the map read from file, named from the UX practice's root: its nodes and the edges that leave
        them, as the graph's JSON writes them."""
        nodes = [node for node in self.part.nodes() if node.source is not None and node.source.file == file]
        ids = {node.node_id for node in nodes}
        edges = [edge.saved.record for edge in self.part.edge_index.of() if edge.parent.node_id in ids]
        return {
            "version": SAVED_SHAPE_VERSION,
            "overlays": [],
            PRACTICES: {UX: {
                "source_root": "",
                "root_facts": {},
                "nodes": [self._record(node) for node in sorted(nodes, key=_written_order)],
                "edges": sorted(edges, key=lambda edge: (edge["parent"], edge["kind"], edge["child"])),
            }},
        }

    def ux_map_of(self, file: str) -> "JsonUxMap":
        """The map read from file as a UX map, followed from its node on the graph (``map_document``); a map with no
        screens when the graph holds none read from file."""
        from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap

        return JsonUxMap().parse(self.map_document(file))

    def map_document(self, file: str) -> dict:
        """The map read from file as the json format's nested document, made by following the graph's edges from the
        map's node: each screen (``screens``) with its facts and the stories, scenarios and steps its edges show, each
        step with the state on its edge, then its regions, controls and interactions. The canvas draws a map from it, so
        a map kept as a slice or written nested draws the same."""
        maps = [node for node in self.part.nodes("UxMap") if node.source is not None and node.source.file == file]
        if not maps:
            return {}
        ux_map = maps[0]
        document = {"name": ux_map.name, "scope": ux_map.get_fact("scope") or "",
                    "position_settings": list(ux_map.get_fact("position_settings") or []),
                    **{name: ux_map.get_fact(name) for name in _CANVAS_FACTS if ux_map.get_fact(name)},
                    "screens": [self._screen_record(screen) for screen in self._children("screens", ux_map)]}
        return document

    def _children(self, kind: str, node: Node) -> list:
        return sorted((edge.child for edge in self.graph.edges.from_parent(kind, node)), key=_written_order)

    def _screen_record(self, screen: Node) -> dict:
        facts = screen.facts
        record = {name: facts.get(name) for name in ("slug", "layout", "description", "image", "prototype", "view") if facts.get(name)}
        record.update({"type": screen.type, "identity": screen.identity, "name": screen.name, **self._served(screen)})
        if facts.get("state"):
            record["state"] = dict(facts["state"])
        record["domain_terms"] = list(facts.get("domain_terms") or [])
        record["regions"] = [{"type": region.type, "identity": region.identity, "name": region.name, "area": region.get_fact("area") or "",
                              "controls": [self._control_record(control) for control in self._children("controls", region)]}
                             for region in self._children("regions", screen)]
        return record

    def _control_record(self, control: Node) -> dict:
        facts = control.facts
        record = {"type": control.type, "identity": control.identity, "name": control.name,
                  "control_type": facts.get("control_type") or "", "label": facts.get("label") or "",
                  "bound_field": facts.get("bound_field") or "", "states": list(facts.get("states") or []), **self._served(control)}
        record["interactions"] = [{"type": interaction.type, "identity": interaction.identity, "name": interaction.name,
                                   "trigger": interaction.get_fact("trigger") or "", "effect": interaction.get_fact("effect") or "",
                                   "destination": screen_reference(next((edge.child for edge in self.graph.edges.from_parent("destination", interaction)), None))}
                                  for interaction in self._children("interactions", control)]
        return record

    def _served(self, node: Node) -> dict:
        """What node shows, by the key every json map writes, from its edges; each state a step's edge keeps."""
        from cdd_guidance.practices.stories.model.story_tree import StoryTree

        def keys(kind: str) -> list:
            return [StoryTree.key_of(edge.child) for edge in self.graph.edges.from_parent(kind, node)]

        states = []
        for edge in self.graph.edges.from_parent("showsSteps", node):
            state = json.loads(edge.facts["state"][0]) if "state" in edge.facts else None
            examples = json.loads(edge.facts["example_states"][0]) if "example_states" in edge.facts else {}
            rows = {row.name: kept for row_id, kept in examples.items() for row in [self.graph.node(row_id)] if row is not None}
            entry = {"step": StoryTree.key_of(edge.child), **({"state": state} if state is not None else {}), **({"examples": rows} if rows else {})}
            if len(entry) > 1:
                states.append(entry)
        return {"story_keys": keys("shows"), "scenario_keys": keys("showsScenarios"), "step_keys": keys("showsSteps"), "step_states": states}

    def text_of(self, file: str) -> str:
        return json.dumps(self.of_file(file), indent=2, ensure_ascii=False) + "\n"

    @staticmethod
    def _record(node: Node) -> dict:
        record = dict(SavedNode.from_node(node).record)
        record["facts"] = {name: value for name, value in record["facts"].items() if name not in _NAMED_BY_TEXT}
        return {name: value for name, value in record.items() if name not in _PLACE}

    def restore_nodes(self, file: str, text: str) -> SavedPractice:
        """Hold the nodes the slice in file keeps, each on the line of the file that names its id; the practice of
        them, whose edges ``restore_links`` records once every practice's nodes are held."""
        document = json.loads(text)
        lines = text.splitlines()
        record = dict(document[PRACTICES][UX])
        record["nodes"] = [{**node, "file": file, "line": _line_naming(lines, node["node_id"]),
                            "end_line": _line_naming(lines, node["node_id"])} for node in record.get("nodes") or []]
        saved = SavedPractice.from_record(UX, record)
        saved.source_root = ""
        self.part.restore.nodes(saved)
        return saved

    def restore_links(self, saved: SavedPractice) -> None:
        """Record each edge the slice keeps, and each one back on the node it points at; name the edges whose other end
        the graph does not hold."""
        unlinked = []
        for kept in saved.edges:
            parent, child = self.graph.node(kept.parent), self.graph.node(kept.child)
            if parent is None or child is None:
                unlinked.append({"kind": kept.type.kind, "parent": kept.parent, "child": kept.child})
                continue
            self.graph.edges.record(kept.type, parent, child, kept.facts)
            back = _BACK.get(kept.type.kind)
            if back is not None and child.practice is not parent.practice:
                self.graph.edges.relate(back, child, parent, kept.facts or None)
        for node in saved.nodes:
            if node.type == "UxMap":
                held = self.graph.node(node.node_id)
                if held is not None:
                    self.graph.edges.link("owns", self.part.root, held)
        if unlinked:
            self.part.root.set_fact(UNLINKED_EDGES_FACT, [*(self.part.root.get_fact(UNLINKED_EDGES_FACT) or []), *unlinked])


def _written_order(node: Node) -> tuple:
    return (node.source.start_line if node.source is not None else 0, node.node_id)


def _line_naming(lines: list[str], node_id: str) -> int:
    """The line of the slice that writes node_id as a node's id; the first line when none does."""
    written = f'"node_id": {json.dumps(node_id, ensure_ascii=False)}'
    return next((number for number, line in enumerate(lines, start=1) if written in line), 1)

