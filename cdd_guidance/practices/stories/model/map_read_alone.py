"""MapReadAlone and MapsParsed. A refresh that reads the story maps alone, such as one description changed on a map by
hand: the maps are parsed once, each node of them that reads as the graph holds it is kept with its edges, and only the
others are read again. Recording all 900 nodes of this repository's map again for one description took about a third of
the refresh (card 6a49c46a2354)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.file_lines import long_path
from harness.graph.file_node import FILE_NODE_TYPE
from harness.graph.graph import READ_AT_FIDELITY, WRITTEN_IN_FACT

from cdd_guidance.practices.stories.model.story_map import HEADED_IN_FACT
from cdd_guidance.practices.stories.model.story_map_files import THIN_SLICING_FILES, is_story_map_file
from cdd_guidance.practices.stories.model.story_recording import FACTS_OF_A_TESTED_STORY, StoryRecording

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.graph_reading import StoriesReading
    from cdd_guidance.practices.stories.model.stories_read_again import StoriesReadAgain
    from cdd_guidance.practices.stories.model.story_map import Epic, Story, StoryMap

_EPIC_TYPES = ("Epic", "SubEpic")
# The facts only a story's or an epic's story files give it, its own headings there and its notes, which the map alone
# reads none of, so a refresh of the map alone gives them back from the nodes it dropped (``give_back_facts``).
_FACTS_STORY_FILES_GIVE = (HEADED_IN_FACT, "notes", "front_matter", "term_targets", *FACTS_OF_A_TESTED_STORY)
# The facts a story takes from the scenarios its story files hold.
_FACTS_OF_A_STORY_S_SCENARIOS = ("scenario_count", "child_count")
# The facts a node takes once it is recorded: the drawings it is drawn in, compared apart, and the fidelity it was read
# at, which Stories records on every node after each read.
_FACTS_OF_THE_RECORDING = (WRITTEN_IN_FACT, READ_AT_FIDELITY)


class MapsParsed:
    """The story maps a refresh asks for, each parsed once while its file and the thin slices beside it stay as they
    were: which stories a map places is asked before the refresh and as it begins, and the map is read in between, three
    parses of this repository's map for one description changed by hand (card 6a49c46a2354)."""

    def __init__(self, reading: "StoriesReading") -> None:
        self._reading = reading
        self._held: dict[Path, tuple[list[str], "StoryMap"]] = {}

    def shown(self, path: Path) -> "StoryMap":
        """The map at path, read from that file alone with the thin slice beside it, for a caller that changes nothing
        of it."""
        path = Path(path).resolve()
        texts = self._texts(path)
        held = self._held.get(path)
        if held is None or held[0] != texts:
            project = self._reading.practice.story_files(self._reading.root).project
            held = self._held[path] = (texts, self._reading.practice.formats.for_file(path).opened_from(path, project))
        return held[1]

    def taken(self, path: Path) -> "StoryMap":
        """The map at path as ``shown`` answers it, for a caller that changes it as it reads it onto the graph: the next
        ask parses the file again."""
        story_map = self.shown(path)
        del self._held[Path(path).resolve()]
        return story_map

    def forget(self) -> None:
        self._held = {}

    def _texts(self, path: Path) -> list[str]:
        beside = [path.parent / name for name in THIN_SLICING_FILES]
        return [long_path(file).read_text(encoding="utf-8") for file in (path, *beside) if file == path or long_path(file).is_file()]


class MapReadAlone:
    """The story maps among the files of one refresh, read by themselves: the map they hold (``story_map``), what the
    graph held of them that only story files give, and the nodes the refresh keeps (``nodes_kept``), each of which reads
    from the map just as the graph holds it but for its lines. It is made as the refresh begins, before the nodes read
    from the maps are dropped."""

    def __init__(self, reading: "StoriesReading", again: "StoriesReadAgain", files: list[Path]) -> None:
        self._reading = reading
        self._in_graph = reading.in_graph
        self._edges = reading.graph.edges
        maps = [path for path in files if is_story_map_file(path)]
        held = again.held_from_maps(maps)
        # The facts the story files gave each node read from the maps, by its id, and the parts only story tests hold
        # under each epic, by the epic's names from the top.
        self._given = {node.node_id: _facts_given(node) for node in held}
        self._held_elsewhere = {again.chain_held(node): self._parts_held_elsewhere(node) for node in held if node.type in _EPIC_TYPES}
        self.story_map = reading.practice.story_files(reading.root).maps_alone([reading.maps_parsed.taken(path) for path in maps])
        self._take_parts_held_elsewhere(self.story_map.epics, ())
        self._recording = StoryRecording(self.story_map, reading.practice, None)
        self._recording.keep(self._parts_held_as_read(held))

    @property
    def nodes_kept(self) -> list["Node"]:
        """The nodes of the maps the refresh keeps with their edges."""
        return self._recording.nodes_kept

    def record(self) -> None:
        """Write the maps' nodes and increments onto the graph beside the nodes kept, lead each edge the refresh left to
        the node read again, and give each node back what its story files gave it."""
        self.story_map.record_with(self._recording)
        # The map alone was read: each story takes back its scenarios, backgrounds and examples before Stories links them.
        self._in_graph.loading.carry_edges()
        self._put_sub_epics_first()
        self._give_back_facts()

    def _put_sub_epics_first(self) -> None:
        """Put each sub-epic only story tests give before the stories of the epic it is under, where a whole read writes
        it: its edge was led from that epic's node only once the map's own parts were written under it."""
        for epic in (node for kind in _EPIC_TYPES for node in self._in_graph.nodes(kind)):
            parts = self._edges.direct_children(epic)
            first_story = next((at for at, part in enumerate(parts) if part.type == "Story"), len(parts))
            for sub_epic in [part for part in parts[first_story:] if part.type == "SubEpic"]:
                self._in_graph.edge_index.move_before("decomposedInto", sub_epic, parts[first_story])

    def _parts_held_as_read(self, held: list["Node"]) -> dict[int, "Node"]:
        """Each epic, sub-epic and story of the maps that reads as the graph holds it, with the node that holds it, by
        the part's ``id``. None when the maps hold other parts, or in another order, than the graph read from them, as
        with a story added, since each part then takes another place among its siblings; or when a map holds scenarios of
        its own, which are read again with it."""
        parts, nodes = (sorted(found, key=lambda each: (each.source.file, each.source.start_line)) for found in ([*self.story_map.descendants.epics(), *self.story_map.descendants.stories()], held))
        if self.story_map.unplaced_stories or any(part.scenarios or part.backgrounds for part in self.story_map.descendants.stories()):
            return {}
        if [self._recording.recorded_as(part).node_id for part in parts] != [node.node_id for node in nodes] or self._holds_other_nodes(nodes):
            return {}
        return {id(part): node for part, node in zip(parts, nodes) if self._reads_as_held(part, node)}

    def _holds_other_nodes(self, nodes: list["Node"]) -> bool:
        """Whether the graph read nodes of another type from the files of nodes, beside the file nodes and increments."""
        known = {id(node) for node in nodes}
        files = {node.source.file for node in nodes}
        return any(node.source.file == file and id(node) not in known and node.type not in (FILE_NODE_TYPE, "Increment") for file in files for node in self._in_graph.naming_lines_of(file))

    def _reads_as_held(self, part: "Epic | Story", node: "Node") -> bool:
        """Whether a read of part gives the node the graph holds: under the same node, drawn in the same drawings, with
        the same facts, but for those only its story files give. A graph opened from its saved file holds plain nodes,
        which hold no epics and stories of their own, so the first read of the map after it records every node."""
        if not isinstance(node, type(part)):
            return False
        recorded = self._recording.recorded_as(part)
        above = self._edges.direct_parent(node)
        under = self._recording.recorded_as(part.parent).node_id if part.parent is not self.story_map else self._in_graph.root.node_id
        if above is None or above.node_id != under or [place.file for place in node.other_places] != self._recording.drawings_of(node.source.file):
            return False
        given = {*self._given[node.node_id], *_FACTS_OF_THE_RECORDING}
        read, held = ({key: fact for key, fact in facts.items() if key not in given} for facts in ({**part.facts, **recorded.facts}, node.facts))
        return read == held

    def _parts_held_elsewhere(self, epic: "Node") -> tuple[tuple[str, str], ...]:
        """The sub-epics and stories under epic, a node read from a story map, that only story tests hold: a whole read
        puts them among the epic's parts, so a read of the map alone sizes the epic with them."""
        children = self._edges.direct_children(epic)
        return tuple((child.type, child.name) for child in children if child.type in (*_EPIC_TYPES, "Story") and not is_story_map_file(child.source.file or ""))

    def _take_parts_held_elsewhere(self, epics: list["Epic"], above: tuple[str, ...]) -> None:
        """Give each of epics, and every epic under them, the parts only story tests hold under the node it is read into
        again, by its names from the top; above, the names of the epics over them."""
        for epic in epics:
            chain = (*above, epic.name)
            epic.parts_held_elsewhere = self._held_elsewhere.get(chain, ())
            self._take_parts_held_elsewhere(epic.epics, chain)

    def _give_back_facts(self) -> None:
        """Give each node read again the facts its story files gave the node the refresh dropped under its identity: the
        map's own read reads none of those files."""
        kept = {node.node_id for node in self.nodes_kept}
        for node_id, given in self._given.items():
            node = self._in_graph.node(node_id) if node_id not in kept else None
            if node is None:
                continue
            held = node.facts
            for key, fact in given.items():
                if held.get(key) != fact:
                    node.keep_fact(key, fact)


def _facts_given(node: "Node") -> dict:
    """The facts node, read from a story map, holds that only its story files give."""
    keys = (*_FACTS_STORY_FILES_GIVE, *(_FACTS_OF_A_STORY_S_SCENARIOS if node.type == "Story" else ()))
    held = node.facts
    return {key: held[key] for key in keys if key in held}
