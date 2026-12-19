"""An edit of a story map's nodes made on the session's knowledge graph as their own lines were written: a move, a
removal, an addition, a rename, a description, and an increment's stories, description or place, without reading any
file again."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from functools import cached_property
from pathlib import Path

from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file, story_path_in
from typing import TYPE_CHECKING

from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_names import NodeNames
from harness.graph.saved_graph import WRITTEN_IN_FACT

from cdd_guidance.practices.source_code import CODE_LANGUAGES, CodeBody
from cdd_guidance.practices.stories.model.example_links import ExampleLinks
from cdd_guidance.practices.stories.model.name_facts_in_graph import NameFactsInGraph
from cdd_guidance.practices.stories.model.said_otherwise import SAID_OTHERWISE_FACT
from cdd_guidance.practices.stories.model.story_recording import StoryRecording
from cdd_guidance.practices.stories.model.story_tree import EXAMPLE_TYPE, StepId
from cdd_guidance.practices.stories.model.term_links import term_targets

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes
    from harness.guidance.guidance import PracticeGuidance

    from cdd_guidance.practices.stories.model.story_map import StoryMap, StoryNode

# The edges a story map file's read records for a node: under its epic, and under the file it is read from.
_MOVED_KINDS = ("decomposedInto", "holds")
# The edges a read records from a node to the nodes written under it in its file: a story's scenarios, a scenario's
# background, steps and examples, and the steps a step continues with.
_UNDER_KINDS = ("decomposedInto", "scenarios", "background", "steps", "ands", "examples")
# The node types of an epic, at the top of the map and under another epic.
_EPIC_TYPES = ("Epic", "SubEpic")
# The fact a story map node keeps the paragraphs under its heading in.
_DESCRIPTION_FACT = "description_text"
# What a story or sub-epic's scenarios file writes under its heading, and where each domain term those notes link leads.
_NOTES_FACT = "notes"
_TERM_TARGETS_FACT = "term_targets"
# The relations a step and an example write as links, each with the one the node it leads to records it by.
_TERM_RELATIONS = {"names": "namedBy"}
_EXAMPLE_RELATIONS = {"demonstrates": "demonstratedThrough", "refersTo": ""}


class ScenarioNames(NodeNames):
    """The *NodeNames* of a Stories file: a scenario renamed to a name a scenario of another story of its file already
    holds is called under an id naming its story too, as a read names such a scenario (``StoryRecording.scenario_owner``),
    so each story keeps a scenario of that name of its own and the rename is taken (card d18279df00df); one renamed to a
    name no other scenario holds takes the id that name alone gives it. An example is called the same way
    (``StoryRecording.example_owner``, card 2944b1d6112c)."""

    def _id_once_called(self, node: Node, name: str) -> str:
        holder = self._nodes.graph.edges.direct_parent(node)
        if node.type not in ("Scenario", "Example") or node.source is None or holder is None:
            return super()._id_once_called(node, name)
        start = f"stories:{node.type}:{node.source.file}:"
        if node.type == "Example" and holder.type == "Scenario":
            owner = f"{holder.node_id.split(":", 3)[-1]}:"
            return f"{start}{owner}{name}" if node.node_id == f"{start}{owner}{node.name}" else super()._id_once_called(node, name)
        held = self._nodes.node(f"{start}{name}")
        return f"{start}{name}" if held is None or held is node else f"{start}{holder.name}/{name}"

    def named_as_read(self, files: set[str]) -> bool:
        """Call each scenario, background and example of each of files, and each step under one, by the id a fresh read
        of the file gives it (card 260305b8af37): a rename into or out of a name another story's scenario or example
        holds changes the ids of both, a story renamed changes the ids that name it, and every step's id names its
        scenario. All are let go of before any is held again, so two that trade ids never meet. Whether each could be:
        when two nodes would take one id, or another node holds one, as two scenarios of one name in one story do, every
        node keeps the id it had, since the second held would push the first out of the graph (card c303ed9298bd)."""
        called = [(node, node_id) for file in sorted(files) for node, node_id in self._ids_as_read(file)]
        called_again, taken = {id(node) for node, _ in called}, {node_id for _, node_id in called}
        held = (self._nodes.node(node_id) for node_id in taken)
        if len(taken) < len(called) or any(node is not None and id(node) not in called_again for node in held):
            return False
        for node, _ in called:
            self._nodes.release(node)
        for node, node_id in called:
            node.node_id = node_id
            self._nodes.hold(node)
            node.forget_rules()
        return True

    def called_as_before(self, before: list[tuple[Node, str, str]]) -> None:
        """Call each node of before by the id and the name it had, beside it, when the rename given it is refused."""
        for node, _, _ in before:
            self._nodes.release(node)
        for node, node_id, name in before:
            node.node_id, node.name = node_id, name
            self._nodes.hold(node)
            node.forget_rules()

    def files_of(self, renamed: list[Node]) -> set[str]:
        """The file each scenario of renamed, and each scenario, background and example of a story of renamed, is called
        by in its id."""
        named = [node for node in renamed if node.type in ("Scenario", "Example")]
        for story in (node for node in renamed if node.type == "Story"):
            named.extend(edge.child for kind in ("scenarios", "background", "examples") for edge in self._nodes.edge_index.from_parent(kind, story))
        return {node.node_id.split(":", 3)[2] for node in named}

    def _ids_as_read(self, file: str) -> list[tuple[Node, str]]:
        """Each scenario, background and example called by file in its id, and each step under one, beside the id a read
        of file gives it, where that is not the id it holds: a scenario's name after its story's when another story of
        the file holds a scenario of that name, as ``StoryRecording.scenario_owner`` names it."""
        edges = self._nodes.graph.edges
        here = {kind: [node for node in self._nodes.naming_lines_of(file) if node.type == kind and node.node_id.startswith(f"stories:{kind}:{file}:")] for kind in ("Scenario", "Background", "Example")}
        stories_of: dict[str, set[str]] = {}
        for scenario in here["Scenario"]:
            story = edges.direct_parent(scenario)
            stories_of.setdefault(scenario.name, set()).add(story.name if story is not None else "")
        called, owners = [], {}
        for scenario in here["Scenario"]:
            story = edges.direct_parent(scenario)
            owner = f"{story.name}/{scenario.name}" if story is not None and len(stories_of[scenario.name]) > 1 else scenario.name
            owners[id(scenario)] = owner
            called.append((scenario, f"stories:Scenario:{file}:{owner}"))
            called.extend(self._step_ids([edge.child for edge in self._nodes.edge_index.from_parent("steps", scenario)], owner))
        for background in here["Background"]:
            called.extend(self._background_ids(background, file))
        called.extend(self._example_ids(here["Example"], owners, file))
        return [(node, node_id) for node, node_id in called if node.node_id != node_id]

    def _background_ids(self, background: Node, file: str) -> list[tuple[Node, str]]:
        """background and each step under it, beside the id it takes of what it hangs under: its story, or its story and
        the scenario that alone starts from it (``Background.record``)."""
        holder = self._nodes.graph.edges.direct_parent(background)
        story = self._nodes.graph.edges.direct_parent(holder) if holder is not None and holder.type == "Scenario" else holder
        if story is None:
            return []
        owned = f"{holder.name}/{background.name}" if story is holder else f"{story.name}/{holder.name}/{background.name}"
        steps = self._step_ids([edge.child for edge in self._nodes.edge_index.from_parent("steps", background)], owned)
        return [(background, f"stories:Background:{file}:{owned}"), *steps]

    def _example_ids(self, examples: list[Node], owners: dict[int, str], file: str) -> list[tuple[Node, str]]:
        """Each of examples that is a row of a table of file, beside the id it takes, what it hangs under named by
        owners when it is a scenario (``Example.record``)."""
        rows = []
        for example in examples:
            holder = self._nodes.graph.edges.direct_parent(example)
            if holder is not None and (holder.type == "Story" or id(holder) in owners and (holder.get_fact("is_outline") or (example.get_fact("outline_row") and not example.get_fact("fixture")))):
                rows.append((example, holder))
        tables = Counter(example.name for example, holder in rows if not holder.get_fact("is_outline"))
        called = []
        for example, holder in rows:
            owner = f"{owners[id(holder)]}:" if holder.type == "Scenario" else f"{holder.name}/"
            named = holder.get_fact("is_outline") or tables[example.name] > 1
            called.append((example, f"stories:Example:{file}:{owner if named else ''}{example.name}"))
        return called

    def _step_ids(self, steps: list[Node], owner: str) -> list[tuple[Node, str]]:
        """Each of steps and the steps chained onto it, beside its id once it names owner as the scenario or background
        it sits in (*StepId*)."""
        called = []
        for step in steps:
            held = StepId.parse(step.node_id)
            if held is not None:
                called.append((step, replace(held, scenario=owner).text))
            called.extend(self._step_ids([edge.child for edge in self._nodes.edge_index.from_parent("ands", step)], owner))
        return called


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


@dataclass(frozen=True)
class _OfOtherFiles:
    """What the graph holds of a step from the files that write it besides the one an edit wrote: the facts that say
    where, and the code of its block in its story test."""

    places: dict
    code: CodeBody


def code_of(step: Node) -> CodeBody:
    """The code step's story test gives it, as the graph holds it: a node a saved graph made keeps its text alone."""
    if (body := getattr(step, "body", None)) is not None:
        return body
    written = step.data.get(WRITTEN_IN_FACT) or {}
    return CodeBody(str(step.data.get("body_text") or ""), next((language for language in CODE_LANGUAGES if language.name in written), None))


def code_kept(step: Node, code: CodeBody) -> None:
    """Give step, read again from its scenarios file alone, code, what its story test gave the node before it."""
    if not code.is_empty:
        step.body = code
        step.forget_rules()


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
        return [node for node in self._nodes.nodes("Story") if self._places_here(node)]

    def _places_here(self, node: Node) -> bool:
        """Whether the graph reads node from this file or heads it in this file."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import HEADED_IN_FACT

        read_here = node.source is not None and node.source.file == self._file
        return read_here or any(file == self._file for file, _line in node.get_fact(HEADED_IN_FACT) or [])

    def example_at(self, node: Node) -> StoryNode | None:
        """The example node is as the file now reads: the one at node's place among the examples of the scenario or the
        story that holds it, since a row written again may be called by another name."""
        edge = self._nodes.edge_index.direct_edge(node)
        if edge is None:
            return None
        place = next(at for at, held in enumerate(self._nodes.edge_index.from_parent(edge.kind, edge.parent)) if held.child is node)
        holder = self.part_at(self.story_map(), edge.parent.path)
        rows = list(getattr(holder, "example_rows", None) or [])
        return rows[place] if place < len(rows) else None


class StoryPartsAsRead:
    """*StoryPartsAsRead* are the *PartsAsRead* of a Stories file: the story map the file as it now reads makes
    (*FileAsItReads*), its part at a path, and that part recorded under a node as a read records it (*StoryRecording*)."""

    def __init__(self, as_read: FileAsItReads, practice: PracticeGuidance) -> None:
        self._as_read = as_read
        self._practice = practice

    @cached_property
    def read(self) -> StoryMap:
        """The file read as it is now, by itself, once."""
        return self._as_read.story_map()

    def part_at_line(self, line: int) -> StoryNode | None:
        """The epic, sub-epic or story whose heading the file as it now reads writes at line; none when none is there."""
        return next((part for part in self.read.written_parts if part.source is not None and part.source.start_line == line), None)

    def recorded(self, part: StoryNode, parent: Node) -> None:
        with self.read.batch_schema_sync():
            part.record(StoryRecording(self.read, self._practice, None), parent)


class StoryMovedInGraph(MovedInGraph):
    """*StoryMovedInGraph* is the *MovedInGraph* of a Stories file: besides a move, a removal and a rename, it records
    an addition read from the file as it now reads (*FileAsItReads*), a scenario's steps read again, an example's row,
    and an increment's stories, description and place."""

    under_kinds = _UNDER_KINDS
    shared_kinds = frozenset({"examples"})

    def __init__(self, nodes: PracticeNodes, file: str) -> None:
        super().__init__(nodes, file)
        self._names = ScenarioNames(nodes)
        self._as_read = FileAsItReads(nodes, file)
        self._facts = NameFactsInGraph(nodes)

    def _took_recorded(self, recorded: list[Node | None], parent: Node, practice: PracticeGuidance) -> bool:
        """Keep what ``_took`` keeps of recorded, nodes just recorded again under parent, once each step and example of
        them, and under them, leads to the classes and examples its lines link, as a read of the file leads it."""
        self._links_read_again([each for top in recorded if top is not None for each in self._read_here_under(top) if each.type == EXAMPLE_TYPE or practice.reading.story_tree.is_step(each)], practice)
        return self._took(parent)

    def _links_read_again(self, nodes: list[Node], practice: PracticeGuidance) -> None:
        """Lead each of nodes, steps and examples whose lines the edit wrote, to the classes and examples they now
        link."""
        tree = practice.reading.story_tree
        here = [node for node in self._nodes.naming_lines_of(self._file) if node.source is not None and node.source.file == self._file]
        # A step that links an example straight after a class links the two, so either's edit leads the other again.
        examples = [node for node in (here if any(tree.is_step(node) for node in nodes) else nodes) if node.type == EXAMPLE_TYPE]
        beside = [step for steps in ExampleLinks(tree).linking({node.path for node in examples}, here).values() for step in steps if tree.is_step(step)]
        again = list({id(node): node for node in [*nodes, *examples, *beside]}.values())
        for node in again:
            for relation, back in (_EXAMPLE_RELATIONS if node.type == EXAMPLE_TYPE else _TERM_RELATIONS).items():
                self.links_given(node, relation, [], back)
        if again:
            practice.reading.linked_again(again)

    def _fact_or_none(self, node: Node, fact: str, value) -> None:
        """Give node value as fact, and no such fact when value is empty, as a read records it."""
        if value:
            self.fact_given(node, fact, value)
        elif fact in node.graph_facts:
            self.fact_given(node, fact, value)
        else:
            node.data.pop(fact, None)
            node.forget_rules()

    def _count_children_of(self, parent: Node) -> None:
        """Give parent the facts the story map's rules read of it as its name and its children now give them
        (*NameFactsInGraph*), its count of children among them: a story is sized by its scenarios and a scenario by its
        steps, so counted by the epic's edge every story edited was held with none (card 74c5be121f19)."""
        self._facts.give(parent)

    def _took(self, parent: Node) -> bool:
        """Keep what ``MovedInGraph._took`` keeps, and each node of the file called by the id a fresh read gives it,
        since a scenario or an example added can name another story's alike; whether each could be."""
        return super()._took(parent) and self._names.named_as_read({self._file})

    def removed(self, path: str) -> bool:
        """Make the removal as *MovedInGraph* makes it, then call each node left in the file by the id a fresh read
        gives it, since the one left of two named alike is named alone again."""
        return super().removed(path) and self._names.named_as_read({self._file})

    def scenario_added(self, path: str, story: str, practice: PracticeGuidance) -> bool:
        """Make the addition of the scenario at path to the story at path story, as its heading was put in: the scenario
        read from the file as it is now and recorded under the story's node, as a read records it, placed among the
        story's scenarios this file writes as its lines stand (``_place_among_siblings``), and the file's heading
        sections read again. Whether the graph held the story, held no node at path, and the file writes the scenario,
        and so took the addition."""
        # A story is one node of the map and its scenarios file both, read from the map.
        read, story_node = self._as_read.story_map(), self._read_here(story) or next(iter(self._held(story)), None)
        if story_node is None or self._held(path):
            return False
        scenario = self._as_read.part_at(read, path)
        if scenario is None:
            return False
        recording = StoryRecording(read, practice, None)
        with read.batch_schema_sync():
            scenario.record(recording, scenario.parent, story_node)
        added = recording.node_of(scenario)
        if added is not None:
            self._place_among_siblings(added, story_node)
        return self._took_recorded([added], story_node, practice)

    def step_added(self, scenario: str, place: int, practice: PracticeGuidance) -> bool:
        """Make the addition of the step at place among the steps of the scenario carrying scenario, as its line was put
        in: the step read from the file as it is now and recorded under the scenario's node read from this file. Whether
        the graph held the scenario read from this file and the file writes a step there, and so took the addition."""
        read, scenario_node = self._as_read.story_map(), self._read_here(scenario)
        found = self._as_read.part_at(read, scenario)
        if scenario_node is None or found is None or place >= len(found.steps):
            return False
        recording = StoryRecording(read, practice, None)
        with read.batch_schema_sync():
            found.steps[place].record(recording, self._file, scenario_node)
        return self._took_recorded([recording.node_of(found.steps[place])], scenario_node, practice)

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
        self._drop(self._read_here_under(at.node))
        recording = StoryRecording(at.read, practice, None)
        with at.read.batch_schema_sync():
            at.step.record(recording, self._file, at.scenario_node)
        self._keep_written_elsewhere(written, [recording.node_of(each) for each in (at.step, *at.step.ands)])
        if place + 1 < len(at.held):
            self._nodes.edge_index.move_before("steps", recording.node_of(at.step), at.held[place + 1].child)
        return self._took_recorded([recording.node_of(at.step)], at.scenario_node, practice)

    def continuations_read_again(self, scenario: str, place: int, practice: PracticeGuidance) -> bool:
        """Take only the steps chained onto the step at place among the steps of the scenario carrying scenario as their
        lines now read. Whether the graph held the scenario read from this file and the file writes a step there, and
        so took the edit."""
        at = self._step_held_at(scenario, place)
        if at is None:
            return False
        written = self._written_elsewhere(self._chained_onto(at.node))
        self._drop([each for each in self._read_here_under(at.node) if each is not at.node])
        recording = StoryRecording(at.read, practice, None)
        with at.read.batch_schema_sync():
            for continuation in at.step.ands:
                continuation.record(recording, self._file, at.node)
        chained = [recording.node_of(each) for each in at.step.ands]
        self._keep_written_elsewhere(written, chained)
        return self._took_recorded(chained, at.scenario_node, practice)

    def steps_read_in_order(self, scenario: str, order: list[str], practice: PracticeGuidance, left: str = "") -> bool:
        """Take the steps of the scenario carrying scenario as its lines now read, once a step's lines moved among them
        or were taken out: each step, with the steps chained onto it, recorded again in the order the file now writes
        them, each given the places the step it was before the edit was written at besides this file, order naming the
        path each step was held at, in the order the steps now stand, and left the path of a step chained onto another
        whose lines were taken out, whose places go with it. Whether the graph held the scenario read from this file and
        the file writes as many steps as order names, and so took the edit."""
        read, scenario_node = self._as_read.story_map(), self._read_here(scenario)
        found = self._as_read.part_at(read, scenario)
        tops = [edge.child for edge in self._nodes.edge_index.from_parent("steps", scenario_node)] if scenario_node is not None else []
        if found is None or len(found.steps) != len(order):
            return False
        written = {top.path: self._written_elsewhere([top, *(each for each in self._chained_onto(top) if each.path != left)]) for top in tops}
        self._drop([each for top in tops for each in self._read_here_under(top)])
        recording = StoryRecording(read, practice, None)
        with read.batch_schema_sync():
            for step in found.steps:
                step.record(recording, self._file, scenario_node)
        for was, step in zip(order, found.steps):
            self._keep_written_elsewhere(written.get(was, []), [recording.node_of(each) for each in (step, *step.ands)])
        return self._took_recorded([recording.node_of(step) for step in found.steps], scenario_node, practice)

    def _chained_onto(self, step: Node) -> list[Node]:
        """The steps the graph holds chained onto step, read from this file, in the order the file writes them."""
        return [edge.child for edge in self._nodes.edge_index.from_parent("ands", step) if edge.child.source is not None and edge.child.source.file == self._file]

    def _written_elsewhere(self, nodes: list[Node]) -> list[_OfOtherFiles]:
        """What the graph holds of each of nodes from the other files that write it, such as a step's block in its story
        test, before the nodes are read again from this one: the facts that say where it is written there, the one of a
        second story test that writes it too, and that of a line which says another step
        (*SaidOtherwise*), among them, and the code of that block, which a step's links to the
        examples it runs on are read from (``_links_read_again``)."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import HEADED_IN_FACT

        return [_OfOtherFiles({fact: node.data[fact] for fact in (WRITTEN_IN_FACT, HEADED_IN_FACT, SAID_OTHERWISE_FACT) if node.data.get(fact)}, code_of(node)) for node in nodes]

    def _keep_written_elsewhere(self, written: list[_OfOtherFiles], nodes: list[Node | None]) -> None:
        """Give each of nodes, read again from this file, what its node before held from its other files
        (``_written_elsewhere``), in order, so a story test that writes a step keeps being written there; a node read
        again past those the graph held, such as a step just chained on, is written nowhere else yet."""
        for held, node in zip(written, nodes):
            if node is None:
                continue
            code_kept(node, held.code)
            if held.places:
                node.data.update(held.places)
                node.files_changed()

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

    def made_outline(self, path: str) -> bool:
        """Mark the scenario at path a Scenario Outline, as its heading now says: its node, and each step's under it,
        kept as they are, so every path and link to them still holds. Whether the graph held it read from this file and
        the file writes it an outline, and so took the edit."""
        node = self._read_here(path)
        found = self._as_read.part_at(self._as_read.story_map(), path) if node is not None else None
        if node is None or found is None or not found.is_outline:
            return False
        self.fact_given(node, "is_outline", True)
        if hasattr(node, "is_outline"):
            node.is_outline = True
        return self._names.named_as_read({self._file})

    def example_added(self, scenario: str, practice: PracticeGuidance) -> bool:
        """Make the addition of a row to the Examples table of the outline at path scenario, as its row was put in: the
        last example of the outline read from the file as it is now, recorded under the outline's node as a read of the
        whole file records it. Whether the graph held the outline read from this file and the file writes a row there,
        and so took the addition."""
        read, scenario_node = self._as_read.story_map(), self._read_here(scenario)
        found = self._as_read.part_at(read, scenario)
        if scenario_node is None or found is None or not found.examples:
            return False
        recording = StoryRecording(read, practice, None)
        recording.held_as(found, scenario_node)
        with read.batch_schema_sync():
            list(found.examples.values())[-1].record(recording, scenario_node, recording.span_of(found, self._file), found.parent)
        index = self._nodes.edge_index
        # A read records the outline's own rows before those its story's scenarios share.
        shared = [edge for edge in index.from_parent("examples", scenario_node) if index.direct_parent(edge.child) is not scenario_node]
        index.drop_edges(shared)
        for edge in shared:
            self._nodes.graph.edges.relate("examples", scenario_node, edge.child, edge.facts)
        return self._took_recorded([recording.node_of(list(found.examples.values())[-1])], scenario_node, practice)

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
        self._links_read_again([node], node.practice)
        self._tree_placed_again()
        return self._names.named_as_read({self._file})

    def _row_given(self, node: Node, found: StoryNode) -> None:
        """Give node the row found, an example as its file now reads: its cells, on the parsed example it is, from which
        its row is read, or its row's facts for a node a saved graph made."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import Example

        if isinstance(node, Example):
            node.value = dict(found.value) if isinstance(found.value, dict) else found.value
            node.forget_rules()
        else:
            for fact in ("row", "outline_row", "named_by_its_place"):
                self.fact_given(node, fact, getattr(found, fact))
        # An example read from its table in this process works its links out from the row it was read from.
        if hasattr(node, "read_row"):
            node.read, node.read_row = found.read, dict(found.read_row)
            return
        for fact in ("heading_links", "example_links"):
            self._fact_or_none(node, fact, getattr(found, fact, None))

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
        return self._epics_called_as_read(moved)

    def made(self, moved: str, before: str) -> bool:
        """Make the move as *MovedInGraph* makes it, then call an epic moved, and each epic under it, by the type and id
        a read of the file as it now reads gives it, since a sub-epic moved to the top is an Epic and a top epic moved
        among sub-epics a SubEpic (card d0a4d2f67de2)."""
        node = self._read_here(moved)
        return super().made(moved, before) and (node is None or self._epics_called_as_read(node))

    def _epics_called_as_read(self, moved: Node) -> bool:
        """Call moved, when it is an epic or a sub-epic, and each epic and sub-epic read from this file under it, by the
        type and id the file as it now reads records it under (``Epic.recorded_id``): its kind and the folder its place
        on the map names. Whether each could be: none is when another node holds the id it would take."""
        epics = [node for node in [moved, *self._read_here_under(moved)] if node.type in _EPIC_TYPES]
        if not epics:
            return True
        read = self._as_read.story_map()
        for node in epics:
            node_id = getattr(self._as_read.part_at(read, node.path), "recorded_id", None)
            if not node_id or node_id == node.node_id:
                continue
            held = self._nodes.node(node_id)
            if held is not None and held is not node:
                return False
            self._nodes.release(node)
            node.node_id, node.type = node_id, node_id.split(":")[1]
            self._nodes.hold(node)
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
            practice.reading.in_graph.edge_index.drop_touching([increment])
        self._nodes.drop([increment])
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

    def heading_given(self, path: str, actors: list[str], kind: str) -> bool:
        """Give the story at path, read from this file, the actors and the kind its heading now says, and have the rules
        of its scenarios, which read both, made again; whether the graph held it, and so took the edit."""
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import ACTORS_FACT, STORY_KIND_FACT

        node = self._read_here(path)
        if node is None:
            return False
        self.fact_given(node, ACTORS_FACT, list(actors))
        self.fact_given(node, STORY_KIND_FACT, kind)
        for edge in self._nodes.edge_index.from_parent("scenarios", node):
            edge.child.forget_rules()
        self._read_sections_of(self._file)
        return True

    def given_notes(self, path: str, notes: str) -> bool:
        """Give the story or sub-epic at path notes, the lines under the heading this scenarios file names it by, which
        the edit already wrote there, and the target each domain term they link names: on each node the graph holds at
        path, the one read from the story map among them, since a story keeps one set of notes; whether the graph held
        any, and so took the edit."""
        held = self._held(path)
        for node in held:
            self.fact_given(node, _NOTES_FACT, notes)
            self.fact_given(node, _TERM_TARGETS_FACT, term_targets(notes))
        return bool(held)

    def _describe(self, node: Node, description: str) -> None:
        """Give node description: on the parsed part it is, or among its facts for a node a saved graph made."""
        self.fact_given(node, _DESCRIPTION_FACT, description)

    def renamed(self, names: dict[str, str]) -> bool:
        """Make the rename as *MovedInGraph* makes it, then call each scenario of the files it reaches, and the nodes
        under them, by the ids a fresh read gives (``ScenarioNames.named_as_read``), so the graph and a read of the
        files agree without the files being read again. When two nodes would take one id, the rename is not taken and
        each node keeps its name."""
        held = [node for path in names for node in self._held(path)]
        before = [(node, node.node_id, node.name) for node in held]
        if not super().renamed(names):
            return False
        if not self._names.named_as_read(self._names.files_of(held)):
            self._names.called_as_before(before)
            return False
        for node in held:
            self._facts.give_renamed(node)
        return True

