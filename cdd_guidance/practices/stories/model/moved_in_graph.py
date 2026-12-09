"""An edit of a story map's nodes made on the session's knowledge graph as their own lines were written: a move, a
removal, an addition, a rename, a description, and an increment's stories, description or place, without reading any
file again."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file, story_path_in
from typing import TYPE_CHECKING

from harness.graph.file_lines import long_path
from harness.graph.node_names import NodeNames
from harness.graph.saved_graph import WRITTEN_IN_FACT, FactValue
from harness.markdown.markdown import MarkdownText

from cdd_guidance.practices.stories.model.story_recording import StoryRecording

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes
    from harness.guidance.guidance import PracticeGuidance

    from cdd_guidance.practices.stories.model.story_map import StoryMap, StoryNode

# The edges a story map file's read records for a node: under its epic, and under the file it is read from.
_MOVED_KINDS = ("decomposedInto", "holds")
# The edges a read records from a node to the nodes written under it in its file: a story's scenarios, a scenario's
# background, steps and examples, and the steps a step continues with.
_UNDER_KINDS = ("decomposedInto", "scenarios", "background", "steps", "ands", "examples")
# The facts a story map file's File node keeps of each heading's lines.
_SECTIONS_FACT = "sections"
_CHILD_COUNT_FACT = "child_count"
# The fact a story map node keeps the paragraphs under its heading in.
_DESCRIPTION_FACT = "description_text"


@dataclass(frozen=True)
class _HeldStep:
    """A step of a scenario, as the file read now writes it (step, in found, the scenario parsed) and as the graph holds
    it (held, the scenario's step edges, under scenario_node)."""

    read: StoryMap
    scenario_node: Node
    found: StoryNode
    step: StoryNode
    node: Node
    held: list


class FileAsItReads:
    """*FileAsItReads* is a Stories file as it reads now, by itself, once an edit wrote its lines: the story map its
    read makes, each part of it at the path the knowledge graph holds that part at once read, and the example at a
    node's place in its scenario's table. *MovedInGraph* asks it what a read of the file would give a node."""

    def __init__(self, nodes: PracticeNodes, file: str) -> None:
        self._nodes = nodes
        self._file = file

    def story_map(self) -> StoryMap:
        """The file read as it is now, by itself."""
        # The markdown story map imports the story map's module, which imports this one.
        from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap

        root = Path(self._nodes.source_root)
        # The file is read from disk, so a batch of edits holding its writes writes them first.
        self._nodes.graph.file_texts.write_held()
        return MarkdownStoryMap().opened_from(root / self._file, root)

    def part_at(self, read: StoryMap, path: str) -> StoryNode | None:
        """The part of read, the file as it now reads, at path on the knowledge graph (``path_of``); none when the
        file writes none there."""
        return next((part for part in read.written_parts if self.path_of(part) == path), None)

    def path_of(self, part: StoryNode) -> str:
        """The path the knowledge graph holds part at once read: the path its parser's tree gives it, by the Stories
        schema; below a story the graph read from this file, after the path the graph holds that story at, the story
        at the same place among the file's stories (``_stories_read``), since a scenarios file writes none of the epics
        above its story."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Story

        schema, story = self._nodes.root.schema, part
        while story is not None and not isinstance(story, Story):
            story = story.parent
        full = part.path_by(schema)
        held_at = self._held_path_of(story) if story is not None else ""
        if not held_at:
            return full
        own = story.path_by(schema)
        return held_at + full[len(own):] if full.startswith(own) else full

    def _held_path_of(self, story: StoryNode) -> str:
        """The path the knowledge graph holds story, a story of the file as it now reads, at: the path of the story the
        graph read from this file, or heads in it while its story map holds it, whose path ends in story's own path's
        last name; for a story the graph places in no such way, the path the folders the file sits in below
        ``story_tests`` give (``story_path_in``); empty for a story map, whose stories the file places under their epics
        itself."""
        own = story.path_by(self._nodes.root.schema).rsplit("/", 1)[-1]
        placed = next((node.path for node in self._stories_held if node.path.rsplit("/", 1)[-1] == own), None)
        return placed if placed is not None else story_path_in(self._file, story.name)

    @cached_property
    def _stories_held(self) -> list[Node]:
        """The stories the knowledge graph places in this file, a scenarios file or a story test: read from it, or
        headed in it while the story map holds them; none for a story map file, which writes the epics above its
        stories."""
        if is_story_map_file(Path(self._file)):
            return []
        return [node for node in self._nodes.nodes() if node.type == "Story" and self._places_here(node)]

    def _places_here(self, node: Node) -> bool:
        """Whether the graph reads node from this file or heads it in this file."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import HEADED_IN_FACT

        read_here = node.source is not None and node.source.file == self._file
        return read_here or any(file == self._file for file, _line in node.get_fact(HEADED_IN_FACT) or [])

    def example_at(self, node: Node) -> StoryNode | None:
        """The example node is as the file now reads: the one at node's place among the examples of the scenario that
        holds it, since a row written again may be called by another name."""
        edge = self._nodes.edge_index.direct_edge(node)
        if edge is None:
            return None
        place = next(at for at, held in enumerate(self._nodes.edge_index.from_parent(edge.kind, edge.parent)) if held.child is node)
        scenario = self.part_at(self.story_map(), edge.parent.path)
        rows = list(getattr(scenario, "example_rows", None) or [])
        return rows[place] if place < len(rows) else None


class MovedInGraph:
    """*MovedInGraph* is an edit to a Stories file made on what the knowledge graph holds of it, once the node's own
    lines were written (*NodeLines*), which moved every line the graph names in the file: a move puts the node's edges
    before the other node's, under its parent, a removal drops the node and the nodes under it, an addition records
    the node read from the file, a rename calls it by its new name, and each parent's count of children is counted
    again. Reading the file again reads every story file of the map with it, which on a real map takes a minute, while
    an edit changes only one node."""

    def __init__(self, nodes: PracticeNodes, file: str) -> None:
        self._nodes = nodes
        self._file = file
        self._as_read = FileAsItReads(nodes, file)
        self._names = NodeNames(nodes)

    def made(self, moved: str, before: str) -> bool:
        """Make the move of the node at path moved to just before the node at path before; whether
        the graph held both, read from this file, and so took the move."""
        child, other = self._read_here(moved), self._read_here(before)
        if child is None or other is None:
            return False
        parents = {self._nodes.edge_index.direct_parent(child), self._nodes.edge_index.direct_parent(other)}
        if not self._nodes.edge_index.move_before(_MOVED_KINDS[0], child, other):
            return False
        self._nodes.edge_index.move_before(_MOVED_KINDS[1], child, other)
        for parent in parents - {None}:
            self._count_children_of(parent)
        self._tree_placed_again()
        return True

    def removed(self, path: str) -> bool:
        """Make the removal of the node at path, as its lines were taken out (*NodeLines*): it
        and every node under it read from this file dropped, with every edge of every practice joining one of them, every
        line the graph names in the file after them moved up, and its parent's count of children counted again; a node
        under it read from another file, such as a scenario of its scenarios file, keeps what that file says. Whether
        the graph held it, read from this file, and so took the removal."""
        node = self._read_here(path)
        if node is None:
            return False
        parent = self._nodes.edge_index.direct_parent(node)
        dropped = {id(each) for each in self._read_here_under(node)}
        for practice in self._nodes.graph.practices.opened.values():
            practice.reading.in_graph.edge_index.drop(lambda edge: id(edge.parent) in dropped or id(edge.child) in dropped)
        self._nodes.drop(dropped)
        if parent is not None:
            self._count_children_of(parent)
        self._tree_placed_again()
        return True

    def added(self, path: str, parent: str | None, practice: PracticeGuidance) -> bool:
        """Make the addition of the node at path under the node at path parent (``_parent_node``), the map's root when
        none, as its lines were put in (*NodeLines*), which moved every line the graph names in the file after them down:
        the node read from the file as it is now and recorded under its parent as a read records it (*StoryRecording*),
        put among the nodes the file holds where its heading is, its parent's count of children counted again and the
        file's heading sections read again. Whether the graph held the parent, read from this file, held no node at
        path read from it, and the file writes the node, and so took the addition."""
        if self._read_here(path) is not None:
            return False
        read = self._as_read.story_map()
        made = self._as_read.part_at(read, path)
        if made is None:
            return False
        parent_node = self._parent_node(read, made, parent)
        if parent_node is None:
            return False
        with read.batch_schema_sync():
            made.record(StoryRecording(read, practice, None), parent_node)
        node = self._read_here(path)
        if node is None:
            return False
        self._place_among_held(node)
        self._count_children_of(parent_node)
        self._tree_placed_again()
        return True

    def scenario_added(self, path: str, story: str, practice: PracticeGuidance) -> bool:
        """Make the addition of the scenario at path to the story at path story, as its heading was put in: the scenario
        read from the file as it is now and recorded under the story's node, as a read records it, and the file's heading
        sections read again. Whether the graph held the story, held no node at path, and the file writes the scenario,
        and so took the addition."""
        # A story is one node of the map and its scenarios file both, read from the map.
        read, story_node = self._as_read.story_map(), self._read_here(story) or next(iter(self._held(story)), None)
        if story_node is None or self._held(path):
            return False
        scenario = self._as_read.part_at(read, path)
        if scenario is None:
            return False
        with read.batch_schema_sync():
            scenario.record(StoryRecording(read, practice, None), scenario.parent, story_node)
        return self._took(story_node)

    def step_added(self, scenario: str, place: int, practice: PracticeGuidance) -> bool:
        """Make the addition of the step at place among the steps of the scenario carrying scenario, as its line was put
        in: the step read from the file as it is now and recorded under the scenario's node read from this file. Whether
        the graph held the scenario read from this file and the file writes a step there, and so took the addition."""
        read, scenario_node = self._as_read.story_map(), self._read_here(scenario)
        found = self._as_read.part_at(read, scenario)
        if scenario_node is None or found is None or place >= len(found.steps):
            return False
        with read.batch_schema_sync():
            found.steps[place].record(StoryRecording(read, practice, None), self._file, scenario_node)
        return self._took(scenario_node)

    def step_read_again(self, scenario: str, place: int, practice: PracticeGuidance) -> bool:
        """Take the step at place among the steps of the scenario carrying scenario as its lines now read, with the
        steps chained onto it, recorded again where it was among the scenario's steps. Whether the graph held the
        scenario read from this file, the file writes a step there, and no other step of the scenario is called as the
        step was or now is, since a step's id counts the steps of its name before it; and so the graph took the edit."""
        at = self._step_held_at(scenario, place)
        if at is None:
            return False
        others = [each.recorded_name for top in at.found.steps for each in (top, *top.ands) if top is not at.step]
        if at.node.name in others or at.step.recorded_name in others:
            return False
        written = self._written_elsewhere([at.node, *self._chained_onto(at.node)])
        self._drop({id(each) for each in self._read_here_under(at.node)})
        recording = StoryRecording(at.read, practice, None)
        with at.read.batch_schema_sync():
            at.step.record(recording, self._file, at.scenario_node)
        self._keep_written_elsewhere(written, [recording.node_of(each) for each in (at.step, *at.step.ands)])
        if place + 1 < len(at.held):
            self._nodes.edge_index.move_before("steps", recording.node_of(at.step), at.held[place + 1].child)
        return self._took(at.scenario_node)

    def continuations_read_again(self, scenario: str, place: int, practice: PracticeGuidance) -> bool:
        """Take only the steps chained onto the step at place among the steps of the scenario carrying scenario as their
        lines now read. Whether the graph held the scenario read from this file and the file writes a step there, and
        so took the edit."""
        at = self._step_held_at(scenario, place)
        if at is None:
            return False
        written = self._written_elsewhere(self._chained_onto(at.node))
        self._drop({id(each) for each in self._read_here_under(at.node) if each is not at.node})
        recording = StoryRecording(at.read, practice, None)
        with at.read.batch_schema_sync():
            for continuation in at.step.ands:
                continuation.record(recording, self._file, at.node)
        self._keep_written_elsewhere(written, [recording.node_of(each) for each in at.step.ands])
        return self._took(at.scenario_node)

    def steps_read_in_order(self, scenario: str, order: list[str], practice: PracticeGuidance) -> bool:
        """Take the steps of the scenario carrying scenario as its lines now read, once a step's lines moved among them
        or were taken out: each step, with the steps chained onto it, recorded again in the order the file now writes
        them, each given the places the step it was before the edit was written at besides this file, order naming the
        path each step was held at, in the order the steps now stand. Whether the graph held the scenario read from this
        file and the file writes as many steps as order names, and so took the edit."""
        read, scenario_node = self._as_read.story_map(), self._read_here(scenario)
        found = self._as_read.part_at(read, scenario)
        tops = [edge.child for edge in self._nodes.edge_index.from_parent("steps", scenario_node)] if scenario_node is not None else []
        if found is None or len(found.steps) != len(order):
            return False
        written = {top.path: self._written_elsewhere([top, *self._chained_onto(top)]) for top in tops}
        self._drop({id(each) for top in tops for each in self._read_here_under(top)})
        recording = StoryRecording(read, practice, None)
        with read.batch_schema_sync():
            for step in found.steps:
                step.record(recording, self._file, scenario_node)
        for was, step in zip(order, found.steps):
            self._keep_written_elsewhere(written.get(was, []), [recording.node_of(each) for each in (step, *step.ands)])
        return self._took(scenario_node)

    def _chained_onto(self, step: Node) -> list[Node]:
        """The steps the graph holds chained onto step, read from this file, in the order the file writes them."""
        return [edge.child for edge in self._nodes.edge_index.from_parent("ands", step) if edge.child.source is not None and edge.child.source.file == self._file]

    def _written_elsewhere(self, nodes: list[Node]) -> list[dict | None]:
        """Where each of nodes is written besides this file, such as a step's block in its story test, as the graph
        holds it before the nodes are read again."""
        return [node.data.get(WRITTEN_IN_FACT) for node in nodes]

    def _keep_written_elsewhere(self, written: list[dict | None], nodes: list[Node | None]) -> None:
        """Give each of nodes, read again from this file, the places its node before was written in besides this file,
        in order, so a story test that writes a step keeps being written there; a node read again past those the
        graph held, such as a step just chained on, is written nowhere else yet."""
        for places, node in zip(written, nodes):
            if places and node is not None:
                node.data[WRITTEN_IN_FACT] = places

    def _step_held_at(self, scenario: str, place: int) -> _HeldStep | None:
        """The step at place among the steps of the scenario carrying scenario, as the file now reads it and as the
        graph holds it read from this file; none when the graph holds no such scenario or the file writes no step
        there."""
        read, scenario_node = self._as_read.story_map(), self._read_here(scenario)
        found = self._as_read.part_at(read, scenario)
        held = self._nodes.edge_index.from_parent("steps", scenario_node) if scenario_node is not None else []
        if found is None or place >= len(found.steps) or place >= len(held):
            return None
        return _HeldStep(read, scenario_node, found, found.steps[place], held[place].child, held)

    def _drop(self, dropped: set[int]) -> None:
        """Drop the nodes whose ids are in dropped from the graph, with every edge of any practice to or from one."""
        for practice_opened in self._nodes.graph.practices.opened.values():
            practice_opened.reading.in_graph.edge_index.drop(lambda edge: id(edge.parent) in dropped or id(edge.child) in dropped)
        self._nodes.drop(dropped)

    def example_written(self, path: str) -> bool:
        """Take the example at path as its row now reads: its name, under the graph id that name gives it, and its row's
        facts as the file read now gives them, the example at its place in its scenario's table. Whether the graph held
        it read from this file and the file writes it, and so took the edit."""
        node = self._read_here(path)
        found = self._as_read.example_at(node) if node is not None else None
        if node is None or found is None:
            return False
        if found.recorded_name != node.name:
            if self._names.taken(node, found.recorded_name):
                return False
            self._names.call(node, found.recorded_name)
        self._row_given(node, found)
        self._tree_placed_again()
        return True

    def _row_given(self, node: Node, found: StoryNode) -> None:
        """Give node the row found, an example as its file now reads: its cells, on the parsed example it is, from which
        its row is read, or its row's facts for a node a saved graph made."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Example

        if isinstance(node, Example):
            node.value = dict(found.value) if isinstance(found.value, dict) else found.value
            node.forget_rules()
            return
        for fact in ("row", "outline_row", "named_by_its_place"):
            self._fact_given(node, fact, getattr(found, fact))

    def kept_as_read(self, parents: list[Node]) -> None:
        """Keep the file's text, its heading sections, the order its nodes sit in under its File node and each of
        parents' count of children as the file now reads, and the tree with them, once the file was read again in place:
        a read of its links after then finds the files it now links to."""
        held = self._nodes.file_node(self._file)
        if held is not None:
            self._whole_file_kept(held)
            nodes = sorted((edge.child for edge in self._nodes.edge_index.from_parent(_MOVED_KINDS[1], held) if edge.child.source is not None and edge.child.source.start_line), key=lambda node: node.source.start_line)
            for at in range(len(nodes) - 2, -1, -1):
                self._nodes.edge_index.move_before(_MOVED_KINDS[1], nodes[at], nodes[at + 1])
        self._read_sections_of(self._file)
        for parent in parents:
            self._count_children_of(parent)
        self._tree_placed_again()

    def _whole_file_kept(self, held: Node) -> None:
        """Have the File node held stand for every line its file now holds, its text read again when next asked."""
        text = long_path(Path(self._nodes.source_root) / self._file).read_text(encoding="utf-8")
        held.source.end_line = max(1, len(text.splitlines()))
        held.source.forget_text()

    def _took(self, parent: Node) -> bool:
        """Keep the file's heading sections and parent's count of children as the file now reads, and the tree with
        them; the addition was taken."""
        self._read_sections_of(self._file)
        self._count_children_of(parent)
        self._tree_placed_again()
        return True

    def moved_under(self, moved: Node, parent: Node, node_id: str) -> bool:
        """Make the move of moved to be the last epic under parent, as its lines were moved: its edge from the epic it
        left taken to parent, its node called by node_id, the id an epic recorded where it now is takes, since an epic
        under another is a SubEpic, each node read from this file under it put among the file's nodes where its heading
        now is, and each parent's count of children counted again. Whether no other node already holds node_id, and so
        the graph took the move."""
        held = self._nodes.node(node_id)
        if held is not None and held is not moved:
            return False
        left = self._nodes.edge_index.direct_parent(moved)
        self._nodes.edge_index.drop(lambda edge: edge.kind == _MOVED_KINDS[0] and edge.child is moved)
        self._nodes.graph.edges.link(_MOVED_KINDS[0], parent, moved)
        self._nodes.release(moved)
        moved.node_id, moved.type = node_id, node_id.split(":")[1]
        self._nodes.hold(moved)
        for each in sorted(self._read_here_under(moved), key=lambda node: node.source.start_line):
            self._place_among_held(each)
        for counted in {left, parent} - {None}:
            self._count_children_of(counted)
        self._tree_placed_again()
        return True

    def delivered(self, story: Node, increment: Node, delivers: bool) -> bool:
        """Make story delivered by increment and by no other increment, or, when not delivers, no longer delivered by
        increment, on the increments' ``stories`` relations, as the thin slice's bullets were written; the relation is
        taken."""
        self._nodes.edge_index.drop(lambda edge: edge.kind == "stories" and edge.child is story and (delivers or edge.parent is increment))
        if delivers:
            self._nodes.graph.edges.relate("stories", increment, story)
        self._tree_placed_again()
        return True

    def increment_removed(self, increment: Node) -> bool:
        """Drop the increment, with every edge of every practice joining it, as its lines were taken out of the thin
        slice; the removal is taken."""
        for practice in self._nodes.graph.practices.opened.values():
            practice.reading.in_graph.edge_index.drop(lambda edge: edge.parent is increment or edge.child is increment)
        self._nodes.drop({id(increment)})
        self._tree_placed_again()
        return True

    def increment_added(self, path: str, slice_file: str, practice: PracticeGuidance) -> bool:
        """Record the increment at path under the map's root, as a read records it, read from the map as its files are
        now, its lines already put in the thin slice, and keep the thin slice's heading sections as it now reads; whether
        the thin slice writes it, and so the graph took the addition."""
        if self._held(path):
            return False
        read = self._as_read.story_map()
        made = next((increment for increment in read.increments if increment.path_by(self._nodes.root.schema) == path), None)
        if made is None:
            return False
        with read.batch_schema_sync():
            made.record(StoryRecording(read, practice, None), self._nodes.root)
        self._read_sections_of(slice_file)
        self._tree_placed_again()
        return bool(self._held(path))

    def increment_described(self, increment: Node, description: str) -> bool:
        """Give the increment its new description, as its lines in the thin slice were written; the edit is taken."""
        self._describe(increment, description)
        self._tree_placed_again()
        return True

    def increment_moved(self, moved: Node, before: Node) -> bool:
        """Put the increment moved just before the increment before among the map's increments, as its lines were moved
        in the thin slice; whether the graph held both as increments of the map."""
        if not self._nodes.edge_index.move_before("increments", moved, before):
            return False
        self._tree_placed_again()
        return True

    def renamed(self, names: dict[str, str]) -> bool:
        """Make the rename of each node at a path in names, as the files written for it now name it: every node at that
        path, read from any file (the map, a story's scenarios file, the thin slice), called by its new
        name under a graph id made anew, since the id ends in the name, and the heading sections of each file holding
        one read again. A rename writes no line more or fewer, so no other node moves; a name that breaks onto another
        line writes more, which only a read of the files takes. Whether the graph held a node at each path, no name
        breaks a line, and no other node already holds the new id, and so took the rename."""
        held = self._held_for_renames(names)
        if held is None:
            return False
        files = set()
        for path, nodes in held.items():
            for node in nodes:
                self._names.call(node, names[path])
                files.add(node.source.file if node.source is not None else "")
        for file in files - {""}:
            self._read_sections_of(file)
        self._tree_placed_again()
        return True

    def _held_for_renames(self, names: dict[str, str]) -> dict[str, list[Node]] | None:
        """The nodes the graph holds at each path in names; none when a name breaks onto another line, the graph holds
        no node at a path, or another node already holds the id a node takes once renamed."""
        if any(len(name.splitlines()) > 1 for name in names.values()):
            return None
        held = {path: self._held(path) for path in names}
        if not all(held.values()) or any(self._names.taken(node, names[path]) for path, nodes in held.items() for node in nodes):
            return None
        return held

    def given_descriptions(self, descriptions: dict[str, str]) -> bool:
        """Give each node at a path in descriptions, read from this file, its new description, the lines
        under its heading already written by the node's own lines (*OutlineNodeLines*), which moved every other node of
        the file; whether the graph held each, read from this file, and so took the edit."""
        held = {path: self._read_here(path) for path in descriptions}
        if not all(held.values()):
            return False
        for path, node in held.items():
            self._describe(node, descriptions[path])
        self._tree_placed_again()
        return True

    def _describe(self, node: Node, description: str) -> None:
        """Give node description: on the parsed part it is, or among its facts for a node a saved graph made."""
        self._fact_given(node, _DESCRIPTION_FACT, description)

    def _fact_given(self, node: Node, fact: str, value: FactValue) -> None:
        """Give node value as fact: on the parsed part it is, or among its facts for a node a saved graph made."""
        if fact in node.graph_facts:
            setattr(node, fact, value)
        else:
            node.set_fact(fact, value)
        node.forget_rules()

    def _parent_node(self, read: StoryMap, made: StoryNode, parent: str | None) -> Node | None:
        """The node made goes under: the one the node written just before it among its siblings is under, since a
        sub-epic whose stories are read from a scenarios file is recorded as the node of that file's folder; else the
        node at path parent read from this file, or the map's root for an epic."""
        holder = self._as_read.part_at(read, parent) if parent is not None else read
        if holder is None:
            return None
        siblings = holder.holding(made)
        place = next(at for at, each in enumerate(siblings) if each is made)
        previous = self._read_here(self._as_read.path_of(siblings[place - 1])) if place else None
        if previous is not None:
            return self._nodes.edge_index.direct_parent(previous)
        return self._nodes.root if parent is None else self._read_here(parent)

    def _place_among_held(self, node: Node) -> None:
        """Put node among the nodes its file's File node holds just before the first one written below it, and keep the
        file's heading sections as the file now reads, as a read of the file would."""
        held = self._nodes.file_node(self._file)
        if held is None:
            return
        below = [edge.child for edge in self._nodes.edge_index.from_parent(_MOVED_KINDS[1], held) if edge.child is not node and edge.child.source is not None and edge.child.source.start_line > node.source.start_line]
        if below:
            self._nodes.edge_index.move_before(_MOVED_KINDS[1], node, min(below, key=lambda each: each.source.start_line))
        self._read_sections_of(self._file)

    def _tree_placed_again(self) -> None:
        """Have the practice's explorer tree placed again from its edges before it is next read (``rebuild_trees``),
        not while the edit is answered: the edit's answer reads no tree, and placing every node of a map the size of
        this repository's took a seventh of a second."""
        self._nodes.graph.practices.rebuild_trees([self._nodes.root.practice])

    def _read_sections_of(self, file: str) -> None:
        """Keep the heading sections of the File node of file as the file now reads, as a read of the file would."""
        held = self._nodes.file_node(file)
        if held is not None and held.has_fact(_SECTIONS_FACT):
            text = long_path(Path(self._nodes.source_root) / file).read_text(encoding="utf-8")
            held.data[_SECTIONS_FACT] = [list(section) for section in MarkdownText(text).sections()]

    def _read_here_under(self, node: Node) -> list[Node]:
        """node and every node under it that the graph read from this file."""
        found, pending = [], [node]
        while pending:
            each = pending.pop()
            found.append(each)
            pending.extend(edge.child for kind in _UNDER_KINDS for edge in self._nodes.edge_index.from_parent(kind, each) if edge.display == "direct" and edge.child.source is not None and edge.child.source.file == self._file and self._held_only_by(edge.child, kind, each))
        return found

    def _held_only_by(self, child: Node, kind: str, parent: Node) -> bool:
        """Whether parent is the only node holding child by kind, as an example two scenarios share is not."""
        return kind != "examples" or all(edge.parent is parent for edge in self._nodes.edge_index.of(kind) if edge.child is child)

    def _read_here(self, path: str) -> Node | None:
        """The node at path (``_held``), when the graph read it from this file."""
        return next((node for node in self._held(path) if node.source is not None and node.source.file == self._file), None)

    def _held(self, path: str) -> list[Node]:
        """The nodes at path (``Node.path``), the path an edit read its part at: one for each file it is written in."""
        return self._nodes.nodes_at_path(path)

    def _count_children_of(self, parent: Node) -> None:
        if parent.has_fact(_CHILD_COUNT_FACT):
            parent.data[_CHILD_COUNT_FACT] = len(self._nodes.edge_index.from_parent(_MOVED_KINDS[0], parent))
