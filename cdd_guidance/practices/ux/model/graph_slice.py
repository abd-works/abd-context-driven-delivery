"""UxGraphSlice. A UX map kept as its slice of the knowledge graph: the graph's own JSON (``graph.json``'s shape) holding
the UX practice alone, with the map's nodes and the edges that leave them.

A screen, region, control and interaction is a node with its facts; the edges that hold them (``screens``, ``regions``,
``controls``, ``interactions``) and the ones that point out of the map are edges, as the graph keeps them. ``shows``
and ``shows_scenarios``, and an interaction's ``when`` and ``thens``, its When→Then pair, point at the Stories
nodes by node id, never by their text, each id naming its node's file from the folder the project's config names for
that practice (*LinkForm*), whichever folder this graph reads it from; where the screen is while the pair runs is the
interaction's own ``state`` fact.
A node keeps no place: the file it is read from is its place, and each node sits on the line of the file that names its
id.

Reading a slice restores those nodes and edges onto the graph, after the practices its edges point into, and records
each edge back the way the UX reading links it (``shownOn``, ``domain_terms``, ``pairedOn``), so the graph
holds what it holds when the map is read from any other format. Each edge to a step is written with where its step is (its
path, its scenario's and its place there), so an edge whose step was reworded since is matched again and re-linked
on the next read; an edge nothing matches is kept under its old id, stale, and one to a step of a deleted story is
dropped, each named for whoever writes or renders the map (*SliceLinks*); a stale link is pointed at the step now at
its place by ``stale_step_relinked``."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cdd_guidance.practices.stories.model.story_tree import StepId, StoryTree
from cdd_guidance.practices.ux.model.nodes import Control, Interaction, Screen, ServesStories, StoryDemoControl
from cdd_guidance.practices.ux.model.shown_links import SERVED_LINKS, SERVING_TYPES
from cdd_guidance.practices.ux.model.shown_steps import ShownSteps
from cdd_guidance.practices.ux.model.slice_links import STEP_EDGES, LinkForm, SliceLinkRead, SliceLinks, StaleStepLink, step_address
from cdd_guidance.practices.ux.model.story_link import PAIRED_ON, STEP_PAIR_BROKEN, THEN_STEPS, WHEN_STEP, NoStepPair, PairFit, StepPair, StoryLink, StoryLinkWithoutTarget
from harness.graph.edge import Edge, EdgeType
from harness.graph.saved_graph import SAVED_SHAPE_VERSION, SavedNode, SavedPractice
from harness.graph.location import Location

if TYPE_CHECKING:
    from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Graph, Node, PracticeNodes

UX = "ux"
# What tells a UX map's JSON file that it is the graph's slice, not the nested map the json format reads.
PRACTICES = "practices"
# The edges that hold a map's parts, whose order is the order a person sees them in.
_PARTS_IN_ORDER = frozenset({"screens", "regions", "controls", "interactions"})
# The facts a node keeps of the stories, scenarios and steps it shows by their text, which the slice keeps as edges.
_NAMED_BY_TEXT = ("shows", "shows_scenarios", "pair")
# The place a saved node keeps, which a slice leaves out: its file is the slice itself.
_PLACE = ("file", "line", "end_line")
# The edge each edge out of the map is recorded back with on the node it points at.
_BACK = {"shows": "shownOn", "shows_scenarios": "shownOn", "domain_terms": "domain_terms",
         WHEN_STEP: PAIRED_ON, THEN_STEPS: PAIRED_ON}
# The facts a map keeps of what the story canvas draws its screens with (``UxMap.theme``).
_CANVAS_FACTS = ("theme", "theme_tokens", "prototype_screen", "production_views")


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
        form = LinkForm(self.graph)
        edges = [self._addressed(edge, form) for edge in self.part.edge_index.of() if edge.parent.node_id in ids]
        links = self.links_of(file)
        edges += [{**edge, "child": form.kept(edge["child"])} for edge in links.stale_edges if edge["parent"] in ids]
        edges += [edge for edge in (*links.unpaired_edges, *links.waiting_edges) if edge["parent"] in ids]
        return {
            "version": SAVED_SHAPE_VERSION,
            "overlays": [],
            PRACTICES: {UX: {
                "source_root": "",
                "root_facts": {},
                "nodes": [self._record(node) for node in sorted(nodes, key=_written_order)],
                "edges": sorted(edges, key=_edge_order),
            }},
        }

    def ux_map_of(self, file: str) -> "JsonUxMap":
        """The map read from file as a UX map of the json format, made by following the graph's edges from the map's
        node (*FollowedMap*): its screens with their regions, controls and interactions, its transitions, content types,
        navigation components and context, each node with its facts and the stories, scenarios and steps its edges
        show, each step with the state on its edge. The json format writes it with its own records, so a map kept as a
        slice or written nested draws the same; a map with no screens when the graph holds none read from file."""
        from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap

        maps = [node for node in self.part.nodes("UxMap") if node.source is not None and node.source.file == file]
        return FollowedMap(self.graph, maps[0]).ux_map() if maps else JsonUxMap.create()

    def links_of(self, file: str) -> SliceLinks:
        """What the last read of the slice in file did with each link whose other end the graph no longer held."""
        return SliceLinks.of_file(self.graph, file)

    def links_lost(self, file: str, text: str) -> list[str]:
        """What writing the slice of file over text, the slice as the file holds it now, would lose, said before it is
        written: how many of the links text holds the write keeps, the file of each link dropped with its deleted story,
        and how many more no read of the map named; none when the write keeps as many links as text holds, or text is
        no slice."""
        held = json.loads(text)
        if not is_graph_slice(held):
            return []
        before, after = len(held[PRACTICES].get(UX, {}).get("edges") or []), len(self.of_file(file)[PRACTICES][UX]["edges"])
        if after >= before:
            return []
        dropped = self.links_of(file).dropped
        files = sorted({address.file for address in map(StepId.parse, dropped) if address is not None})
        unnamed = before - after - len(dropped)
        parts = [f"1 dropped, its story's file deleted: {files[0]}" if len(dropped) == 1 and files else
                 f"{len(dropped)} dropped, their story files deleted: {', '.join(files)}"] if dropped else []
        parts += [f"{unnamed} lost that no read of the map named"] if unnamed > 0 else []
        return [f"Writing {file} keeps {after} of the {before} links it holds: {'; '.join(parts)}."]

    @staticmethod
    def _addressed(edge, form: LinkForm) -> dict:
        """edge as the slice writes it: a link into another practice in the form the slice keeps (*LinkForm*), and an
        edge to a step with its step's path (*step_address*)."""
        record = edge.saved.record
        record["child"] = form.kept(record["child"])
        if StepId.parse(edge.child.node_id) is not None:
            record["facts"] = {**record.get("facts", {}), **step_address(edge.child)}
            if not record["facts"]:
                del record["facts"]
        return record

    def text_of(self, file: str) -> str:
        return json.dumps(self.of_file(file), indent=2, ensure_ascii=False) + "\n"

    def written(self, file: str, texts: FileTexts) -> None:
        """Write the slice of file, named from the UX practice's root, again from the graph once an edit of its map
        changed the graph, over the text the graph keeps of it (*FileTexts*, which refuses a file changed by hand since)
        in the line ending it has; a batch of edits writes it once, after the last (``FileTexts.write_drawn``)."""
        path = Path(self.part.source_root) / file
        ending = next((line[len(line.rstrip("\r\n")):] for line in texts.kept(path)[:1]), "") or "\n"
        texts.write_drawn(path, lambda: [line + ending for line in self._lines_placed(file)])

    def _lines_placed(self, file: str) -> list[str]:
        """The lines of the slice of file, each node of it placed on the line that names its id, as a read places it."""
        lines = self.text_of(file).splitlines()
        named = _lines_by_id(lines)
        for node in self.part.nodes():
            if node.source is not None and node.source.file == file:
                line = named.get(node.node_id, 1)
                node.place(Location(file, line, line))
        return lines

    def part_recorded(self, part: Node, parent: Node, kind: str) -> None:
        """Hold part, a new screen, region, control or interaction of a map kept as a slice, under parent by an edge of
        kind, called by the id a read of the slice gives it: its file named as parent's id names it, and its names from
        its screen down joined by dots; placed on parent's line until the slice is written again (``written``)."""
        _, _, file, local = parent.node_id.split(":", 3)
        above = [] if parent.type == "UxMap" else [local]
        part.node_id = f"{UX}:{part.type}:{file}:{'.'.join([*above, part.name])}"
        part.source = None
        reading = self.graph.practices.named(UX).reading
        reading.part_held_under(part, parent, kind)
        self.graph.paths.placed(part)
        part.place(Location(parent.source.file, parent.source.start_line, parent.source.start_line))

    @staticmethod
    def _record(node: Node) -> dict:
        record = dict(SavedNode.from_node(node).record)
        record["facts"] = {name: value for name, value in record["facts"].items() if name not in _NAMED_BY_TEXT}
        # A link that names no path makes no edge, so the slice keeps it as written, for the rule to report.
        for kind, fact in (("Story", "shows"), ("Scenario", "shows_scenarios")):
            without_path = [written for written in node.get_fact(fact) or [] if _names_no_path(kind, written)]
            if without_path:
                record["facts"][fact] = without_path
        return {name: value for name, value in record.items() if name not in _PLACE}

    def restore_nodes(self, file: str, text: str) -> SavedPractice:
        """Hold the nodes the slice in file keeps, each on the line of the file that names its id; the practice of
        them, whose edges ``restore_links`` records once every practice's nodes are held."""
        saved = self.saved_of(file, text)
        self.part.restore.nodes(saved)
        return saved

    def saved_of(self, file: str, text: str) -> SavedPractice:
        """The practice the slice text of file keeps, each node on the line of the file that names its id."""
        document = json.loads(text)
        lines = text.splitlines()
        record = dict(document[PRACTICES][UX])
        named = _lines_by_id(lines)
        record["nodes"] = [{**node, "file": file, "line": (line := named.get(node["node_id"], 1)), "end_line": line} for node in record.get("nodes") or []]
        saved = SavedPractice.from_record(UX, record)
        saved.source_root = ""
        return saved

    def map_files_held(self) -> list[str]:
        """Each file the graph holds a UX map's node read from, named from the UX practice's root."""
        return sorted({node.source.file for node in self.part.nodes("UxMap") if node.source is not None and node.source.file})

    def restore_links(self, file: str, saved: SavedPractice) -> None:
        """Record each edge the slice in file keeps, and each one back on the node it points at; an edge whose other end
        the graph does not hold is re-linked, kept stale or dropped, and named (*SliceLinkRead*)."""
        read = SliceLinkRead(self.graph, file)
        form = LinkForm(self.graph)
        for kept in saved.edges:
            parent, child = self.graph.node(kept.parent), self.graph.node(form.held(kept.child)) or self.graph.node(kept.child)
            if parent is not None and child is None:
                child = read.child_for(kept)
            if parent is None or child is None:
                continue
            self._recorded(kept.type, parent, child, kept.facts)
        for node in saved.nodes:
            if node.type == "UxMap":
                held = self.graph.node(node.node_id)
                if held is not None:
                    self.graph.edges.link("owns", self.part.root, held)
        self._check_pairs(file, saved, read.links)
        read.links.keep_on(self.part.root)
        self._written_links_given(saved)

    def stale_step_relinked(self, file: str, link: str, place: str) -> "Node":
        """Point the stale link of the slice in file that names link at the step now at place (*StaleStepLink*): record
        it on the graph with the step's path, and, for an interaction's When or Then, link its pair again once no link of
        it is stale and its steps are a When→Then pair, or keep it broken and say why; answer the node the link is
        from, its findings forgotten. A link the slice keeps no stale, or a place no step is at, is refused. A link that
        waits for its story file, on a graph opened by names, is settled first by reading that file (``_waiting_read``)."""
        links = self._waiting_read(file, link)
        record = StaleStepLink(self.graph, links, link).relinked(place)
        parent, step = self.graph.node(record["parent"]), self.graph.node(record["child"])
        self._recorded(Edge.from_record(record).type, parent, step, record["facts"])
        if parent.type == "Interaction":
            self._pair_mended(file, parent, links)
        links.keep_on(self.part.root)
        parent.forget_rules()
        return parent

    def _waiting_read(self, file: str, link: str) -> SliceLinks:
        """What the last read of the slice in file did with each link, once the story file the waiting link named link
        reaches into is read: nobody can say a link is stale until its file is read (*SliceLinks* ``waiting_edges``)."""
        links = self.links_of(file)
        form, read = LinkForm(self.graph), SliceLinkRead(self.graph, file)
        waited = [read.file_not_read(edge["child"]) for edge in links.waiting_edges if link in (edge["child"], form.kept(edge["child"]), form.held(edge["child"]))]
        unread = [found for found in waited if found is not None]
        if not unread:
            return links
        self.graph.reads.open_files_linked(unread)
        return self.links_of(file)

    def steps_forgotten(self, file: str, interaction: "Node") -> None:
        """Forget every stale or broken link of interaction, in the slice in file, to a step of its pair, once an edit
        gave it a pair of its own (``SliceLinks.steps_forgotten``)."""
        links = self.links_of(file)
        links.steps_forgotten(interaction.node_id)
        links.keep_on(self.part.root)

    def _recorded(self, edge_type: EdgeType, parent: "Node", child: "Node", facts: dict | None) -> None:
        """Record the edge of edge_type from parent to child, and the one back on child when it is of another practice."""
        self.graph.edges.record(edge_type, parent, child, facts)
        back = _BACK.get(edge_type.kind)
        if back is not None and child.practice is not parent.practice:
            self.graph.edges.relate(back, child, parent, facts or None)

    def _pair_mended(self, file: str, interaction: "Node", links: SliceLinks) -> None:
        """Link interaction's pair again from the steps its links reach once one was re-linked, those its pair kept
        broken among them, when none of them is stale any more; checked as a read checks it (``_pair_checked``)."""
        held = self._step_edges_of(interaction) + links.unpaired_of(interaction.node_id)
        stale = [edge for edge in links.stale_of(interaction.node_id) if edge["kind"] in STEP_EDGES]
        links.unpaired_edges = [edge for edge in links.unpaired_edges if edge["parent"] != interaction.node_id]
        self.graph.practices.named(UX).reading.pair_unlinked(interaction)
        form = LinkForm(self.graph)
        for record in held if not stale else []:
            step = self.graph.node(form.held(record["child"])) or self.graph.node(record["child"])
            if step is not None:
                self._recorded(Edge.from_record(record).type, interaction, step, record.get("facts"))
        if stale:
            links.unpaired_edges += held
        written = {kind: [edge["child"] for edge in held + stale if edge["kind"] == kind] for kind in (WHEN_STEP, THEN_STEPS)}
        tree = StoryTree.of_graph(self.graph)
        if tree is not None:
            self._pair_checked(file, interaction, written, links, PairFit(tree))
        self._pair_written(interaction)

    def _step_edges_of(self, interaction: "Node") -> list[dict]:
        """Each edge of interaction to a step of its pair, as the slice writes it."""
        form = LinkForm(self.graph)
        return [self._addressed(edge, form) for kind in (WHEN_STEP, THEN_STEPS) for edge in self.graph.edges.from_parent(kind, interaction)]

    def _written_links_given(self, saved: SavedPractice) -> None:
        """Give each node of the slice the stories and scenarios it shows and the pair it carries out as the formats
        write them (``shows``, ``shows_scenarios``, ``pair``), from the edges just recorded, beside each link it
        keeps that names no path: so an edit that reads them, such as a shown story pointed at another, finds on a node
        of a slice what it finds on a node of the nested map, and a link the read relinks from them is the edge it has."""
        for kept in saved.nodes:
            node = self.graph.node(kept.node_id)
            if node is None:
                continue
            for served in SERVED_LINKS if node.type in SERVING_TYPES else ():
                links = [served.text_of(edge.child) for edge in self.graph.edges.from_parent(served.relation, node)]
                # Given even when it shows none: a fact a control does not hold is read from its screen, so the control
                # would show what its screen does, and the next write of the slice would keep those links as its own.
                own = node.get_fact(served.fact) or [] if node.has_fact(served.fact) else []
                node.set_fact(served.fact, [*links, *(written for written in own if _names_no_path(served.kind, written))])
            self._pair_written(node)

    def _pair_written(self, node: "Node") -> None:
        """Give node, an interaction, the pair its step edges lead to as the formats write it (``pair``), when it
        has a When and a Then."""
        when = [edge.child for edge in self.graph.edges.from_parent(WHEN_STEP, node)]
        thens = [edge.child for edge in self.graph.edges.from_parent(THEN_STEPS, node)]
        if when and thens:
            node.set_fact("pair", StepPair.of(when[0], in_written_order(self.graph, thens)).as_record())

    def _check_pairs(self, file: str, saved: SavedPractice, links: SliceLinks) -> None:
        """Keep on each interaction of the slice in file whose pair a story change broke why, and link none of its steps:
        a step of it that its link reaches no more, unless it waits for a file the graph has not read yet, or steps re-linked by their places that are no When→Then pair any
        more, such as a When written between the When and its Then (*NoStepPair*, kept as ``step_pair_broken``, which a
        rule reports), each edge of it the read held kept in the slice as it was (``SliceLinks.unpaired_edges``). A pair
        is never dropped or kept broken quietly, and never stops the whole read."""
        tree = StoryTree.of_graph(self.graph)
        if tree is None:
            return
        fit = PairFit(tree)
        kept: dict[str, dict[str, list[str]]] = {}
        for edge in saved.edges:
            if edge.type.kind in STEP_EDGES:
                kept.setdefault(edge.parent, {}).setdefault(edge.type.kind, []).append(edge.child)
        for interaction_id, written in kept.items():
            interaction = self.graph.node(interaction_id)
            if interaction is not None and not links.waiting_of(interaction_id):
                self._pair_checked(file, interaction, written, links, fit)

    def _pair_checked(self, file: str, interaction: "Node", written: dict[str, list[str]], links: SliceLinks, fit: PairFit) -> None:
        """Keep on interaction why the pair it writes, written (its links by kind), is no whole When→Then pair, and link
        none of its steps then, each edge it held kept in the slice (``SliceLinks.unpaired_edges``); clear why when it is
        one."""
        whens = [edge.child for edge in self.graph.edges.from_parent(WHEN_STEP, interaction)]
        thens = [edge.child for edge in self.graph.edges.from_parent(THEN_STEPS, interaction)]
        where = f"{file}, interaction {interaction.name}"
        record = {"when": written.get(WHEN_STEP, []), "thens": written.get(THEN_STEPS, [])}
        why = "a step of its pair is no longer at the place its link names" if len(whens) != 1 or len(thens) != len(record["thens"]) else fit.why_not(whens[0], thens)
        interaction.set_fact(STEP_PAIR_BROKEN, str(NoStepPair(where, record, why)) if why else "")
        if why:
            links.unpaired_edges += self._step_edges_of(interaction)
            self.graph.practices.named(UX).reading.pair_unlinked(interaction)

def _names_no_path(kind: str, written: str) -> bool:
    """Whether written, a story or scenario link, names no path, so it reaches no node and makes no edge."""
    try:
        StoryLink.from_shown(kind, written)
    except StoryLinkWithoutTarget:
        return True
    return False


def in_written_order(graph: Graph, steps: list[Node]) -> list[Node]:
    """steps, the Then steps of one pair on graph, in the order their scenario writes them."""
    tree = StoryTree.of_graph(graph)
    scenario = tree.scenario_of(steps[0]) if tree is not None else None
    written = tree.written_steps(scenario) if scenario is not None else []
    ordered = [step for step in written if any(step is held for held in steps)]
    return ordered if len(ordered) == len(steps) else steps


def _written_order(node: Node) -> tuple:
    return (node.source.start_line if node.source is not None else 0, node.node_id)


def _edge_order(edge: dict) -> tuple:
    """Where the slice writes edge: by the node it leaves and its kind, then by the node it leads to, but for an edge to a
    part, which stays in the order the graph holds its siblings, so a read of the slice gives them in that order."""
    return edge["parent"], edge["kind"], "" if edge["kind"] in _PARTS_IN_ORDER else edge["child"]


def _lines_by_id(lines: list[str]) -> dict[str, int]:
    """The line of the slice that writes each node's id, by that id."""
    named: dict[str, int] = {}
    for number, line in enumerate(lines, start=1):
        key, _, value = line.strip().partition(": ")
        if key == '"node_id"':
            named.setdefault(json.loads(value.rstrip(",")), number)
    return named



class FollowedMap:
    """A UX map of the json format made from one map's node on a graph by following its edges, each node made as the
    json format's own node with the facts the graph keeps on it."""

    def __init__(self, graph: Graph, map_node: Node) -> None:
        self.graph = graph
        self.map_node = map_node
        self.screens: dict[str, Screen] = {}

    def ux_map(self) -> "JsonUxMap":
        from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap

        node = self.map_node
        ux_map = JsonUxMap.create(name=node.name)
        ux_map.scope = node.get_fact("scope") or ""
        for name in ("position_settings", "story_references", "object_references"):
            setattr(ux_map, name, list(node.get_fact(name) or []))
        for name in _CANVAS_FACTS:
            setattr(ux_map, name, node.get_fact(name) or ({} if name not in ("theme", "theme_tokens") else ""))
        for context in self._children("context", node):
            ux_map.context.name = context.name
            ux_map.context.notes = list(context.get_fact("notes") or [])
            ux_map.context.invariants = list(context.get_fact("invariants") or [])
        screen_nodes = self._children("screens", node)
        for order, screen_node in enumerate(screen_nodes):
            screen = self._made(ux_map.screen_type, screen_node, order)
            self.screens[screen_node.node_id] = screen
            ux_map.append_screen(screen)
        for screen_node in screen_nodes:
            self._fill_screen(self.screens[screen_node.node_id], screen_node, ux_map)
        for order, transition_node in enumerate(self._children("transitions", node)):
            transition = self._made(ux_map.transition_type, transition_node, order)
            transition.trigger, transition.nav_type = transition_node.get_fact("trigger") or "", transition_node.get_fact("nav_type") or "action"
            ux_map.transitions.append(transition.joining(self._screen_at("from_screen", transition_node), self._screen_at("to_screen", transition_node)))
        for order, content_node in enumerate(self._children("content_types", node)):
            content_type = self._made(ux_map.content_type_type, content_node, order)
            content_type.hierarchy = content_node.get_fact("hierarchy") or ""
            content_type.key_actions = list(content_node.get_fact("key_actions") or [])
            ux_map.content_types.append(content_type)
        for order, nav_node in enumerate(self._children("nav_components", node)):
            nav = self._made(ux_map.nav_component_type, nav_node, order)
            nav.ux_type = nav_node.get_fact("ux_type") or ""
            nav.destinations = [self.screens[edge.child.node_id] for edge in self.graph.edges.from_parent("destinations", nav_node)
                                if edge.child.node_id in self.screens]
            ux_map.nav_components.append(nav)
        return ux_map

    def _fill_screen(self, screen: Screen, node: Node, ux_map: "JsonUxMap") -> None:
        for name in ("slug", "layout", "description", "image", "prototype", "view"):
            setattr(screen, name, node.get_fact(name) or "")
        screen.state = dict(node.get_fact("state") or {})
        for name in ("domain_terms", "domain_concepts", "inactive_tabs"):
            setattr(screen, name, list(node.get_fact(name) or []))
        screen.chrome_of = self._screen_at("chrome_of", node)
        self._show(screen, node)
        for order, region_node in enumerate(self._children("regions", node)):
            region = self._made(ux_map.region_type, region_node, order)
            region.area = region_node.get_fact("area") or ""
            region.view = region_node.get_fact("view") or ""
            for control_order, control_node in enumerate(self._children("controls", region_node)):
                region.append_control(self._control(control_node, control_order, ux_map))
            screen.append_region(region)
        self._interactions(screen, node, ux_map)

    def _control(self, node: Node, order: int, ux_map: "JsonUxMap") -> Control:
        control_type = ux_map.story_demo_control_type if node.type == StoryDemoControl._semantic_type_name else ux_map.control_type
        control = self._made(control_type, node, order)
        control.control_type, control.label = node.get_fact("control_type") or "", node.get_fact("label") or ""
        control.bound_field, control.bound_property = node.get_fact("bound_field") or "", node.get_fact("bound_property") or ""
        control.states = list(node.get_fact("states") or [])
        if isinstance(control, StoryDemoControl):
            control.set_input, control.item_value, control.item_label = (node.get_fact(name) or "" for name in Control.STORY_DEMO_FIELDS)
        self._show(control, node)
        self._interactions(control, node, ux_map)
        return control

    def _interactions(self, holder: Screen | Control, node: Node, ux_map: "JsonUxMap") -> None:
        """Carry out on holder each interaction node holds: its trigger, effect, destination, pair and states."""
        for interaction_order, interaction_node in enumerate(self._children("interactions", node)):
            interaction = self._made(ux_map.interaction_type, interaction_node, interaction_order)
            interaction.trigger, interaction.effect = interaction_node.get_fact("trigger") or "", interaction_node.get_fact("effect") or ""
            interaction.destination = self._screen_at("destination", interaction_node)
            state = interaction_node.get_fact("state")
            interaction.state = dict(state) if state is not None else None
            interaction.example_states = dict(interaction_node.get_fact("example_states") or {})
            self._pair(interaction, interaction_node)
            holder.append_interaction(interaction)

    def _pair(self, interaction: Interaction, node: Node) -> None:
        """Carry out the When and the Thens node's edges lead to, the Thens in the order their scenario writes them;
        none while node has no such edges."""
        when = [edge.child for edge in self.graph.edges.from_parent(WHEN_STEP, node)]
        thens = [edge.child for edge in self.graph.edges.from_parent(THEN_STEPS, node)]
        if when and thens:
            interaction.pair_with(when[0], in_written_order(self.graph, thens))

    def _show(self, served: ServesStories, node: Node) -> None:
        """Serve the stories and scenarios node's edges show, keeping each step it still serves on its own."""
        served.steps_served_alone = dict(node.get_fact("steps_served_alone") or {})
        for edge in self.graph.edges.from_parent("shows", node):
            served.show_story(edge.child)
        for edge in self.graph.edges.from_parent("shows_scenarios", node):
            served.show_scenario(edge.child)
        served.unwritten_links += [f"Left out the step {step} {node.name} shows: no interaction of it carries the step out, and a map "
                                   "that is no slice of the knowledge graph holds a step only in an interaction's pair" for step in ShownSteps(node).unpaired]
        for kind, fact in (("Story", "shows"), ("Scenario", "shows_scenarios")):
            for written in node.get_fact(fact) or []:
                if _names_no_path(kind, written):
                    served.keep_without_path(kind, written)

    def _made[Made: Node](self, node_type: type[Made], node: Node, order: int) -> Made:
        made = node_type(node.name, order)
        made.node_id = node.node_id
        return made

    def _children(self, kind: str, node: Node) -> list[Node]:
        return sorted((edge.child for edge in self.graph.edges.from_parent(kind, node)), key=_written_order)

    def _screen_at(self, kind: str, node: Node) -> Screen | None:
        """The screen node's edge of kind leads to; none when it has none."""
        return next((self.screens[edge.child.node_id] for edge in self.graph.edges.from_parent(kind, node)
                     if edge.child.node_id in self.screens), None)
