"""Story map nodes: StoryNode, StoryMap, Epic, Story, Scenario, Step, Background, Example, Increment.

A nested epic is an epic whose parent is an epic. Each node keeps its fields in one list (`_copy_fields`), which `copy_of` and `clone` share.
"""

from __future__ import annotations

import functools
import json
import operator
from contextlib import nullcontext
import copy
import os
import re
from dataclasses import dataclass, replace
from pathlib import Path
from abc import ABC, abstractmethod
from enum import Enum
from typing import TYPE_CHECKING, Annotated, Any, Callable, ContextManager, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.annotations.annotation import hosted_only
from harness.graph.model_node import ChildMade, ModelChildren, ModelReferences
from harness.graph.model_node import ModelNode
from harness.graph.declared_tools import PLACING, AddedBy, Needed
from harness.graph.edit_write import EditWrite
from harness.graph.persistent_node import OwnLinesNotWritten, PersistentNode, persisted
from harness.graph.field_text import FieldText
from harness.graph.node_links import JoinedLinks, LinkEdit, LinkText
from harness.graph.change_log import FidelityFormat, FormatState, NodeChange
from harness.graph.drawn_again import DrawnBefore
from harness.markdown.format import Format
from harness.graph.graph import MARKDOWN_SUFFIXES, Graph, counted, listed
from harness.annotations.name import Name
from harness.installation.data_class import SourceFile, attribute_data, data_field, data_of, edits, identity, language_adapter
from harness.mcp.mcp_annotations import idempotent, mcp
from harness.process.whole_path import whole_path
from harness.graph.open_nodes import OpenNodes, OpenNodesHeld, page_of_file

from cdd_guidance.practices.source_code import CallGraph
from cdd_guidance.practices.stories.model.story_map_files import SCREEN_SPEC_STEMS, StoryMapFiles, is_screen_spec_file, is_story_map_file, map_files_beside, story_paths_in
from cdd_guidance.practices.stories.model.term_links import ModelLinkText, term_targets
from cdd_guidance.practices.source_code import CodeBody, CodeReadWith, WrittenBlock

from .estimate_line import as_estimate
from .name_facts import NameFacts, repeats_later, shared_opening
from .node_links import NodeLinks
from .opened_story_map import NodeNameRefused, OpenedStoryMap, StoryMapEditRefused, UnopenedStoryMap
from .shown_maps import SHOWN_MAPS
from .maps_kept_after_edits import MAPS_KEPT_AFTER_EDITS
from .step_terms import StepTerms, TermNotInStep
from .step_changes_waiting import StepChangesWaiting
from .step_left_in_linked_tests import StepLeftInLinkedTests
from .story_copies import StoryCopies
from .story_map_files import STORY_FILE_SUFFIXES, source_at
from .outline_runs import OutlineRuns, columns_named, scenario_path_of
from .written_in_every import written_in_every
from .story_names_in_code import StoryNamesInCode
from .story_notes import NotesListing
from .givens_in_code import SaidGiven
from .code_taken import CodeTaken, code_told
from .background_in_code import BackgroundInCode
from .givens_not_run import GivensNotRun
from .said_otherwise import OTHER_STEPS_FACT, SaidOtherwise, StepInCode, is_another_step, is_said
from .scenario_code_taken import ScenarioCodeTaken
from .story_calls import lines_with_code
from .story_test_left import StoryTestLeft
from .story_recording import RecordedPart, StoryRecording, StorySources, file_of
from .story_tree import StepId
from harness.guidance.practice_formats import FormatAdapter

if TYPE_CHECKING:
    from pathlib import Path

    from harness.graph.graph import Node, Source
    from harness.graph.location import Location

    from cdd_guidance.practices.stories.model.markdown.section_lines import ColumnsNamed

    from .scenarios_file_astray import ScenariosFileAstray
    from .story_file import StoryBlock
    from .story_test_blocks import StoryTestBlock
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance

    from space.session.practices.practice_session_output import FidelitySessionOutput

# The group of formats that draw a story map, such as drawio and whiteboard.
DRAWN_GROUP = "diagram"
# The fact an epic keeps of the estimate a shaping outline gives it, which a drawing of the map lays out.
ESTIMATE_FACT = "estimate"
# The fact a scenario keeps of what a person quotes after its steps.
NOTE_FACT = "note"
# The name the background the scenarios of a story share, and one a scenario alone starts from, is read under, which its
# heading does not say.
SHARED_BACKGROUND = "background"
# A step goes by its text, cut to this many characters, so a long step still reads as one name.
STEP_NAME_LENGTH = 80


def step_name(text: str) -> str:
    """The name a step saying text goes by: its words, each link read as the words it gives, cut to STEP_NAME_LENGTH, so
    a step linking a class is asked about and listed by what it says, never by a name cut inside a link's target; empty
    for a step saying nothing."""
    from cdd_guidance.practices.stories.model.markdown.links import unlink

    return unlink(text.strip())[:STEP_NAME_LENGTH]
# The name a change of an outline's row keeps of the scenario a story test ran the row as before the edit.
_RUN = "run"
# What each row of an outline whose columns an edit changes was called by before it, as a story test calls the scenario
# that runs the row alone, kept under this and the row's name.
_RUN_OF = "run of "
# What each step or example that links an example being renamed says before it, as a story test says it, kept under this
# and its path.
_LINKING = "linking "
# The edits of the columns of an examples table.
_COLUMN_EDITS = ("new_column", "rename_column", "move_column", "remove_column")
# What a story map says with the answer of one edit alone, each a text its opened story map keeps under the name.
_TOLD_WITH_ANSWER = ("text_left", "scenarios_left", "code_taken", "code_left", "givens_not_run", "text_taken")
# The line of a scenario, in its description or its note, that names the story tests it is tested by, and each file there.
_TEST_LINE = "Test:"
_TEST_FILE = re.compile(r"[\w./\\-]+\.\w+")
# A line a step is said on: its keyword, in italics or not, and its words.
_GIVEN_LINE = re.compile(r"^\*?(Given|And|But|When|Then)\*?\s+(.*)$", re.IGNORECASE)
# A markdown link, `[plan](domain-model.md#plan)`, whose words are its first group; and the marks markdown puts around
# words (`**Customer**`, `++empty cart++`, `*Add a line.*`, `` `code` ``), which code writes without.
# The fact a scenario both markdown and code write keeps: the story test its steps' bodies come from, by its path.
CODE_FILE_FACT = "code_file"
# The fact a scenario several files in code write keeps: each of them but that story test, by its path. One of them may
# give it an example, so a read of the scenario's files reads them all (*StoryPartFiles*).
OTHER_CODE_FILES_FACT = "other_code_files"

# What an example stands for: a field map, a class, an object whose fields are its cells, or its own name.
ExampleValue = Any

# Pairs the schema names with belongsTo. The facade does not grow a method for them.
_BELONGS = {
    ("Epic", "Epic"),
    ("Story", "Epic"),
    ("Background", "Story"),
    ("Step", "Scenario"),
}


# How a copy makes one part of the node it copies: from the part and the class the copying node holds that part as.
CopyPart = Callable[["StoryNode", type], "StoryNode"]


def _as_part_class(part: "StoryNode", part_class: type) -> "StoryNode":
    """part made as part_class: a copy into another format makes each part in that format."""
    return part_class.copy_of(part)


def _as_own_class(part: "StoryNode", part_class: type) -> "StoryNode":
    """part cloned as the class it has: a clone keeps each part's own class."""
    return part.clone()


# The row placeholder an outline's name may end with, in markdown or in code: ``: ${example}``, ``: ${row.example}``.
_ROW_PLACEHOLDER = re.compile(r":?\s*\$\{[^}]*\}\s*$")
# A row placeholder anywhere in an outline's name: ``{column}`` and ``<column>`` in markdown, ``${row.column}`` in code.
PLACEHOLDER_WITHIN = re.compile(r"\$?\{[^}]*\}|<[^>]*>")


@dataclass(frozen=True)
class ChildBand:
    """How many children a node of one layer of a story map holds: what its children are counted as, and the fewest
    and the most that read well."""

    label: str
    fewest: int
    most: int

    @property
    def written(self) -> str:
        """The band as a rule's text and a finding write it: ``3-9``."""
        return f"{self.fewest}-{self.most}"

    def holds(self, count: int) -> bool:
        """Whether count fits the band; a node with no children yet fits, since they are simply not written."""
        return count == 0 or self.fewest <= count <= self.most


@functools.lru_cache(maxsize=16384)
def _slug_of(name: str) -> str:
    """A name as a cell id or a folder spells it, worked out once for each name: a drawing asks it of every card
    beside each card it places, millions of times on this repository's story map (card c682c9808a5b)."""
    return Name(name).title_slug or "node"


@dataclass(frozen=True)
class LayerBands:
    """The band of each layer of a story map (`child-count-fits-layer`): a node holding sub-epics groups outcomes; a
    sub-epic holding only stories may hold few, since its sibling sub-epics carry the breadth; a top epic holding only
    stories needs more, since an epic of two or three stories is usually a sub-epic of a neighbouring epic."""

    holding_sub_epics: ChildBand
    sub_epic: ChildBand
    flat_epic: ChildBand

    def of_layer(self, holds_sub_epics: bool, is_sub_epic: bool) -> ChildBand:
        """The band the children of an epic fit, by whether a sub-epic sits under it and whether it is one itself."""
        if holds_sub_epics:
            return self.holding_sub_epics
        return self.sub_epic if is_sub_epic else self.flat_epic


# The one place the numbers of the story map's rules are written. The checks read them here, and the practice's
# document and templates carry a marker for each (``{{child_band.sub_epic}}``), filled when the guidance is read.
LAYER_BANDS = LayerBands(ChildBand("children", 2, 9), ChildBand("stories", 2, 9), ChildBand("stories", 4, 9))
# The most code scenarios a story holds before it is too big to be one interaction (`story-scenarios-at-most-seven`).
MOST_SCENARIOS = 7
NON_BREAKING_SPACE = "\xa0"


def _given_in(line: str, owner: "StoryNode", operation: str = "new_background") -> Tuple[str, str]:
    """The keyword and the words of a given written as line, ``Given an empty Cart``, ``*And* a Customer``, or its words
    alone, which are a Given's; refused with StoryMapEditRefused when it says nothing or opens with When or Then."""
    found = _GIVEN_LINE.match(line.strip())
    keyword, text = (found.group(1).capitalize(), found.group(2).strip()) if found is not None else ("Given", line.strip())
    if not text or keyword in ("When", "Then"):
        raise StoryMapEditRefused(owner, operation, f"{line!r} is no given: a background says only what is given")
    return keyword, text


# The kinds of story node said in plain words where their class name is not one.
_KINDS_SAID = {"StoryNode": "a node", "SubEpic": "a sub-epic"}


def kind_said(kind: str) -> str:
    """kind, a story node's type such as ``Epic``, ``SubEpic`` or ``ScenarioOutline``, as a person says one of them,
    each word of its name apart: ``an epic``, ``a sub-epic``, ``a scenario outline``."""
    return _KINDS_SAID.get(kind) or Name(kind).one_of_kind


def _missing(node: str, kind: str) -> str:
    """What the map lacks, in plain words: the top of the map, which the Knowledge Graph shows as the Story Map, named
    where a node of kind, a type such as ``Epic``, was wanted, or no node of kind at the path node."""
    said = kind_said(kind)
    if not node:
        return f"Story Map is the top of the map, not {said}: drop it on {said}"
    return f"there is no {said.split(' ', 1)[1]} named {node} on this story map"


def plain_name(name: str) -> str:
    """name as the map's files read a heading back: its non-breaking spaces, which a name typed into a page's
    content-editable field carries, made plain spaces, and its ends trimmed. A rename saved as typed would be refused,
    since the file reads back a name other than the one the edit holds."""
    return name.replace(NON_BREAKING_SPACE, " ").strip()


# The name a story map's change keeps what its thin slice's drawing drew before a rename or removal under
# (``RemovalPlaces.other_drawings``).
THIN_SLICE_DRAWING = "thin slice"


def _slice_before(change: NodeChange, format: str) -> DrawnBefore | None:
    """What the thin slice's drawing in format drew before change, as the change keeps it; none when it kept nothing."""
    kept = change.written_at.other_drawing(THIN_SLICE_DRAWING, format)
    return DrawnBefore.from_said(kept) if kept is not None else None


class StoryNodeNotFound(LookupError):
    """A tool call named a node its story map does not hold, or a node of another kind than the tool acts on; held_in
    names each file of the project the knowledge graph holds a node of that kind at that path from, such as the
    scenarios file a scenario is written in when a tool named it by the story map, which holds no scenario; astray names
    each scenarios file that holds the scenarios of the story the path lies under in a folder the story's path on the
    map does not lead to (*ScenariosFileAstray*), so the graph reads them as a story no map holds; not_read says the line
    its scenarios file writes a given of the background on in marks no step is read by (*GivenNotRead*)."""

    def __init__(self, node: str, kind: type, held_in: "List[str] | None" = None, astray: "List[ScenariosFileAstray] | None" = None,
                 nearest: "PathsUnderNearest | None" = None, not_read: str = "", said: str = "") -> None:
        held = ", ".join(held_in or [])
        told = [f"{held} holds it: name it by {held}"] if held else []
        near = [nearest.said] if nearest is not None and nearest.paths else []
        super().__init__("; ".join([said or _missing(node, kind.__name__), *told, *(each.said for each in astray or []), *([not_read] if not_read else near)]))
        self.node = node
        self.kind = kind
        self.held_in = list(held_in or [])
        self.astray = list(astray or [])
        self.nearest = nearest


class SessionHasNoStoryMap(StoryNodeNotFound):
    """The session open in the project has no story map where its story map fidelity writes one. Not a failure of the
    read: the Story UI shows that the session has no story map yet, with how to make one, and does not read again (card
    f346f7bd3d15)."""

    pass



class PathsUnderNearest:
    """The paths a story map holds right under the nearest parent of a path it does not hold: the deepest part of the
    path the map holds, or the map's top when it holds none of it, so a caller that named a node by a path it assumed
    corrects the path in one step instead of reading the graph to find it (GitHub #225)."""

    # The most paths a refusal names; a parent holding more says how many it leaves out.
    MOST_NAMED = 30

    def __init__(self, parent: str, paths: List[str]) -> None:
        self.parent = parent
        self.paths = list(paths)

    @classmethod
    def of(cls, read_path: str, held: List[str]) -> "PathsUnderNearest":
        """The paths of held right under the deepest parent of read_path that held holds, or under the map's top. A
        parent no node stands at but that paths of held lie under counts too, as increments, which every increment's
        path lies under, so an increment not found names the increments, not the epics at the map's top."""
        known = {"/".join(path.split("/")[:count]) for path in held for count in range(1, path.count("/") + 2)}
        segments = read_path.split("/")[:-1]
        parent = next(("/".join(segments[:count]) for count in range(len(segments), 0, -1) if "/".join(segments[:count]) in known), "")
        depth = parent.count("/") + 2 if parent else 1
        under = [path for path in held if path.count("/") + 1 == depth and (not parent or path.startswith(f"{parent}/"))]
        return cls(parent, under)

    @property
    def said(self) -> str:
        named = ", ".join(self.paths[:self.MOST_NAMED])
        more = f" and {len(self.paths) - self.MOST_NAMED} more" if len(self.paths) > self.MOST_NAMED else ""
        where = f"under {self.parent}" if self.parent else "at its top"
        return f"{where} the map holds {named}{more}"


@hosted_only
@identity("file", "read_path")
class StoryNode(PersistentNode, ABC):
    """A story-map object and the graph node for that object.

    Subclasses declare `_semantic_type_name` so cross-format nodes
    (e.g. MarkdownEpic vs JsonEpic) share one semantic axis.
    Pass a graph the same way you pass another model. Omit it and this node
    keeps a graph of its own until a parent adopts it.
    """

    _semantic_type_name: str = "StoryNode"
    # An increment read from the thin slice is named by the story map, so loading it by the thin slice finds none.
    named_elsewhere = (StoryNodeNotFound,)
    # Whether a rename or removal of it changes the thin slice's drawing, whose lane cards draw its stories, so its change
    # keeps what that drawing drew before (``other_drawings_before``).
    on_the_thin_slice = True
    # Its description saves with the graph, so the Story UI shows it from the graph rather than from the file.
    graph_facts = ("evidence", "scenario_count", "description_text")
    _belongs = _BELONGS
    # Whether its formats write it in its file: every node but the epic a scenarios file read by itself is put under,
    # which holds the sub-epic the file's heading names and is written nowhere, so it never carries an identity.
    written = True
    # Whether a drawing of a story map or of its thin slice draws it: epics, sub-epics, stories and increments are
    # drawn, and a scenario, a step, an example or a background is not, so an edit of one changes no drawing.
    is_drawn = True

    @property
    def slug(self) -> str:
        """The node's name as a cell id or a folder spells it, `place-order`; `node` for a node whose name has no
        letters."""
        return _slug_of(self.name)

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None):
        super().__init__(name, sequential_order, graph)
        # The path the knowledge graph held this part's node at when the map was shown (``Node.path``); an edit renames
        # or moves the part, so it finds the graph's node by where the part was. No file writes it.
        self.read_path = ""
        # Shaping outline sizing (e.g. "approx 2-3 more stories (...)").
        # Meaningful on Epic; empty on Story and below.
        self.estimate: str = ""
        # What the story map says about this node in prose: the paragraphs under its heading in a story map. A save
        # writes it back unchanged.
        self.description_text: str = ""
        self.evidence: List[str] = []
        # Where the node of the knowledge graph this part was made from links it (*GraphStoryLinks*); none for a part
        # read from a file, which no node made.
        self.node_links = NodeLinks()

    def load_map_facts(self) -> None:
        """Keep the facts the story map's rules read about this node (*NameFacts*): a node of no layer holds no children
        it is sized by, and names a generic handler when its name opens with one."""
        facts = self._name_facts()
        facts.judge(generic_handler=facts.opens_with_generic_handler)
        self.set_facts(facts.facts)

    def _name_facts(self) -> NameFacts:
        """What the node's name and file say, before it counts its children and judges its place in the map."""
        return NameFacts(self.name, self.source.file or "")

    @property
    def recorded_name(self) -> str:
        """The name this object's graph node is called by."""
        return self.name

    # The node type this object's graph node takes: its semantic type, unless a kind of node records itself as another
    # (a step as Given, When or Then; an epic under another as SubEpic).
    recorded_type = property(ModelNode.semantic_type)

    @property
    def removed_with(self) -> str:
        """What goes with it when it is removed, as the question before a removal says it: nothing, unless its kind says
        what it holds, since only its kind knows which of its parts a person counts."""
        return ""

    @classmethod
    def copy_of(cls, source: "StoryNode") -> "StoryNode":
        """source made as this class, each of its parts made as the class this class holds that part as: how a story
        map is copied into another format, so a markdown epic copied from a plain one holds markdown stories. The copy
        keeps the path the graph held source at, so a drawing drawn from the copy says which node each cell draws."""
        copy = cls(source.name)
        copy._copy_fields(source, _as_part_class)
        copy.read_path = source.read_path
        return copy

    def clone(self) -> "StoryNode":
        """A copy of this node as its own class, each of its parts a clone keeping the class it has, so a markdown
        story under a plain epic stays a markdown story."""
        copy = type(self)(self.name)
        copy._copy_fields(self, _as_own_class)
        copy.read_path = self.read_path
        return copy

    @abstractmethod
    def _copy_fields(self, original: "StoryNode", copy_part: "CopyPart") -> None:
        """Take what original says, and each of its parts as copy_part copies it: the one list of a node's fields that
        a copy into another format and a clone share."""

    # -- edits a person or an agent makes through the story map's tools ---------------------------------------------
    # Every edit saves through its story map before it answers, and answers the story map, so the page shows the map as
    # its files now hold it. A tool names a node by the file its map was opened from and the path the knowledge graph
    # held its node at when the map was shown (``read_path``).

    @classmethod
    @tool_subject
    def load(cls, file: str, read_path: str, *, call: ToolCall) -> "StoryNode":
        """The node at read_path on the story map read from file now. A file that holds no such node is refused naming
        the files that do (*StoryNodeNotFound* ``held_in``): a scenario, its steps and its examples are written in its
        scenarios file, never on the story map that holds its story. The refusal also names each scenarios file of the
        story read_path lies under that sits in a folder the story's path on the map does not lead to (``astray``). On a
        graph opened by names, the files behind the node and the nodes above it are read first (``GraphReads.open_path``),
        since an edit of a story writes its scenarios file and story tests too. The node is looked for as the graph holds
        it, so a file changed by hand since is not read over before the edit, which takes the hand edit as it writes and
        tells the chat when they conflict; only a path the graph holds no node at has the file read again first when it
        changed on disk, as after a merge renamed the node (card 556ebd3823f5, card 33c0429ed024)."""
        session = call.session
        stories = session.graph.practices.of(cls.practice_class)
        named = session.paths.path_named(file)
        session.session_graph.current_of(stories.key, [named], call)
        reads = session.graph.reads
        reads.open_path(stories.key, read_path)
        if not stories.reading.in_graph.nodes_at_path(read_path) and reads.read_changed_by_hand([named]):
            reads.open_path(stories.key, read_path)
        shown = StoryMap.load(file, call=call)
        try:
            found = shown.part_with(read_path)
        except StoryNodeNotFound:
            found = None
        if not isinstance(found, cls):
            opened = shown.opened
            raise StoryNodeNotFound(read_path, cls, opened.files_holding(read_path, cls), opened.scenarios_files_astray(read_path), shown.paths_under_nearest(read_path), opened.given_not_read(read_path))
        return found

    @property
    def told_with_answer(self) -> dict[str, list[str]]:
        """What the edit left out, or took out, for the person to act on, which its map says (``StoryMap`` ``text_left``,
        ``scenarios_left``, ``code_taken``, ``code_left``, ``givens_not_run``, ``text_taken``): told for each edit of a batch, which answers the last edit's
        node alone."""
        opened = self.story_map.opened
        return {name: [left] for name in _TOLD_WITH_ANSWER if (left := getattr(opened, name))}

    def for_chat(self, call: ToolCall) -> object:
        """The node the call edited, as every edit sends a chat, with what the edit left out, left as it was, or took
        out, for the person to act on (``told_with_answer``), which its map alone says: a chat sent the story was never
        told of it. The map sent whole says it itself."""
        edited = super().for_chat(call)
        left = {name: text for name, (text,) in self.told_with_answer.items()}
        return {**data_of(edited), **left} if left and not isinstance(edited, StoryMap) else edited

    def child_saved(self, child: "StoryNode") -> "StoryMap":
        """Save child, the node this node's own add made and the base put in place (*ChildMade*), in one write of its
        story map, its heading put just before the next sibling's or after the one before it
        (``OpenedStoryMap.save_added``); answer the map."""
        return self.story_map.opened.save_added(child, self)

    @property
    def story_map(self) -> "StoryMap":
        """The story map at the top of its parent chain; for a node taken off its map, the map it left."""
        parent = getattr(self, "parent", None)
        if parent is not None:
            return parent.story_map
        return getattr(self, "_left_map", None) or self

    @property
    def parts(self) -> List["StoryNode"]:
        """The nodes a path goes through below this one; none for a node that holds no named parts."""
        return []

    def holding(self, part: "StoryNode") -> List["StoryNode"]:
        """The list of its own that holds part, which an edit inserts into and takes from."""
        raise StoryMapEditRefused(part, "move", f"{self.name} holds no {type(part).__name__}")

    def scenarios_edited(self) -> List["StoryNode"]:
        """The scenarios whose steps an edit of this node changes, which every practice linking those steps is told of
        (``OpenedStoryMap.saved_and_told``), as a UX interaction pairs a When with each Then that answers it: none for a node that is no
        step."""
        return []

    @property
    @data_field
    def file(self) -> Annotated[str, SourceFile]:
        """The file its story map was opened from, as a path from the project, which its tools read the map from; empty
        for a map read any other way."""
        return self.story_map.file

    # -- how an edit persists: its story map's session keeps the change, and its file's format writes it ------------

    @property
    def persisted_on(self) -> Graph:
        """The knowledge graph whose change log keeps its edits: the graph of the session its story map was opened in;
        for a node standing on the graph's node, that node's graph (``_stands_on_graph``)."""
        return super().persisted_on if self._stands_on_graph else self.story_map.opened.graph

    @property
    def change_file(self) -> str:
        """The file its story map was opened from; for a node standing on the graph's node, the file that node is read
        from."""
        return super().change_file if self._stands_on_graph else self.file

    @property
    def lines_format(self) -> str:
        """The format of the file its story map was opened from, whose node lines its edits write; for a node standing on
        the graph's node, the format of the file that node is read from."""
        return super().lines_format if self._stands_on_graph else self.story_map.opened.own_format.name

    @property
    def _stands_on_graph(self) -> bool:
        """Whether it was made to stand on a node of the knowledge graph (``standing_on``), as a format's kind of node
        rendered over that node's lines is, rather than held in a story map opened in a session."""
        return self._graph_node is not self

    @property
    def fidelities_writing(self) -> list[FidelityGuidance]:
        """The fidelities of the Stories practice, whose chosen formats write it: the story map's, and those of the
        scenarios and story tests that name it."""
        return self.story_map.opened.fidelities

    @property
    @data_field(key="practice")
    def practice_key(self) -> str:
        """The key of the Stories practice, its folder's name, for a node of a map opened in a session too, which no
        practice of the graph holds: the practice of the fidelities that write it. The Story UI matches the practice
        each edit the change log names against it; empty for a map read any other way."""
        return self._practice_key

    def code_files_in(self, format: str) -> list[Path]:
        """The files of format the knowledge graph read the nodes under it from: the story tests its scenarios were
        read from, which write its name in the shapes it declares (``code_shapes``)."""
        return self.story_map.opened.files_under(self, frozenset({Format(format).extension}))

    @property
    def written_file(self) -> Path:
        return self.story_map.opened.path

    def part_at(self, path: str) -> "StoryNode":
        """The part at path on its story map, else, for a story or a scenario another file writes, on that file's map."""
        try:
            return self.story_map.part_with(path)
        except StoryNodeNotFound:
            held = self.story_map.opened.part_elsewhere(path)
            if held is None:
                raise
            return held

    def again(self) -> "StoryNode":
        """This node on its story map shown again when another edit of the session's graph was made since the map was
        shown, found by the path it was shown at; this node otherwise."""
        opened = self.story_map.opened
        if not opened.file or opened.shown_at == opened.graph.changes.last_position:
            return self
        shown = opened.shown()
        return shown.part_with(self.read_path) if self.read_path else shown

    def unwritten(self) -> "StoryMap":
        """Its story map as the session's knowledge graph holds it, without the edit its format did not write."""
        return self.story_map.opened.shown()

    @classmethod
    def replayed_at(cls, change: NodeChange, call: ToolCall) -> "StoryNode":
        """The node at the change's path on the story map in its file, as the session's knowledge graph holds it now;
        refused, when no map holds it, naming each scenarios file left in the folder of the story's old path, as ``load``
        does. A replay only reads the map, so the map an edit kept for the next call is kept for it again
        (``OpenedStoryMap.kept_again``): each write of a batch's change in another format took it, and the next edit
        made the map from the graph again (card 33c0429ed024)."""
        shown = StoryMap.load(change.file, call=call)
        try:
            return shown.part_with(change.node_path)
        except StoryNodeNotFound as gone:
            raise StoryNodeNotFound(change.node_path, cls, astray=shown.opened.scenarios_files_astray(change.node_path)) from gone
        finally:
            shown.opened.kept_again()

    @classmethod
    def moved_to_file(cls, change: NodeChange, graph: Any, file: str) -> Optional[Tuple[str, str]]:
        """The scenarios file a move of a story's scenarios (``Story.move_scenarios_to``) put them in, the story keeping
        its path; none for any other change, and for a node its tools named by its story map, which stays there."""
        if change.operation != "move_scenarios_to" or not file.endswith(STORY_FILE_SUFFIXES):
            return None
        return change.arguments["into"], change.node_path

    @classmethod
    def written_where_left_in(cls, graph: Any, change: NodeChange, format: str, call: ToolCall) -> List[str]:
        """A scenarios file that still heads the node as it was, apart from the file change was made in, as one does
        after a person renamed the story by hand on the map: its heading written as the base kind writes a node left
        behind (*PersistentNode*). None in code: a story test that still names a story or a scenario as it was is
        written as the change is, on every block that names it, its own and a shared story file's
        (``left_over_written``)."""
        left = graph.left_in(change, format) if change.operation == "rename" and not Format(format).is_code else None
        if left is None:
            return []
        file = left.source.file
        if not cls.from_graph_node(left, left.practice, file).rendered_on(left, None, "rename", change.arguments):
            raise OwnLinesNotWritten(cls.from_graph_node(left, left.practice, file), "rename")
        graph.reads.refresh([str(Path(left.practice.reading.in_graph.source_root) / file)], checks=False)
        return [file]

    # -- the edits its kind declares (*DeclaredTools*), made on the part its story map holds and saved as every other edit
    # of the map is, so each format writes them the one way it writes the node

    def field_edited(self, field: str, text: str) -> "StoryNode":
        """Give field, one its kind declares (``editable_fields``), the value text writes, and save it
        (``_field_saved``); answer this node. Another field, or text that writes no value of its type, is refused
        (*FieldNotEditable*, *FieldTextUnreadable*)."""
        written = FieldText(self, field, text)
        written.checked()
        self._field_saved(field, written.value)
        return self.now()

    def _field_saved(self, field: str, value: Any) -> None:
        """Save field as value on this node's story map; refused for a kind that says not how."""
        raise StoryMapEditRefused(self, "edit_field", f"a {self.semantic_type()} has no way to save its {field}")

    def linked(self, relation: str, target: str) -> "StoryNode":
        """Link this node to target by relation, one the ``written:`` block of its type in the Stories schema names
        (``link_fields``); answer it. Each edit of a
        link is checked first, as every practice's is (*LinkEdit* ``checked``)."""
        self._link_checked(relation, "", target)
        self._link_saved(relation, "", target)
        return self.now()

    def unlinked(self, relation: str, target: str) -> "StoryNode":
        """Take the link of relation to target off this node; answer it."""
        self._link_checked(relation, target, "")
        self._link_saved(relation, target, "")
        return self.now()

    def relinked(self, relation: str, old: str, new: str) -> "StoryNode":
        """Link this node by relation to new in the place of old; answer it."""
        self._link_checked(relation, old, new)
        self._link_saved(relation, old, new)
        return self.now()

    def _link_checked(self, relation: str, taken_out: str, put_in: str) -> None:
        """Refuse the edit of relation that takes taken_out out and puts put_in in, either of them empty, where the
        knowledge graph's node of this one cannot have it (*LinkEdit* ``checked``)."""
        LinkEdit(type(self).named(self.name).standing_on(self.story_map.opened.node_in_graph(self)), relation, taken_out, put_in).checked()

    def _link_saved(self, relation: str, taken_out: str, put_in: str) -> None:
        """Save the link of relation taken out and the one put in, either of them empty, where the node's line writes it;
        refused for a kind that says not how."""
        raise NotImplementedError(f"a {self.semantic_type()} declares {relation} as a link and says not how it is written")

    def _class_targets(self, relation: str, taken_out: str, put_in: str) -> Tuple[str, str]:
        """The target its file writes the link of relation to the class taken_out names with, and the one it writes a link
        to the class put_in names with (*ModelLinks*), either of them empty when the edit names none. Refused when it
        holds no such link, or no one model document writes such a class."""
        node = self.story_map.opened.node_in_graph(self)
        links = type(self).named(self.name).standing_on(node).link_fields[relation]
        operation = "relink" if taken_out and put_in else "link" if put_in else "unlink"
        try:
            out = links.target_taken_out(node, taken_out) if taken_out else ""
        except TermNotInStep as missing:
            raise StoryMapEditRefused(self, operation, str(missing)) from missing
        into = links.target_put_in(node, put_in) if put_in else ""
        if put_in and not into:
            raise StoryMapEditRefused(self, operation, f"no model document writes a class at {ModelLinkText(put_in).path}")
        return out, into

    def now(self) -> "StoryNode":
        """This node as the knowledge graph holds it once an edit of it was saved, on its story map shown again."""
        return self.story_map.opened.shown().part_with(self.read_path)

    _description_text_data = attribute_data("description_text", str)

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> "StoryMap":
        """Rename this node of its story map, save the map, and return it. The name is saved as plain text
        (``plain_name``), as the map's files read it back: only the heading of each file that writes it is written
        (``OpenedStoryMap.save_renamed``). Each link from another practice's file to a path the rename changed is
        led to the new path by its holder's own relink (*LinksToMoved*). The folder of an epic or a story goes to the one its new path
        names (``moves_its_folder``)."""
        if self.moves_its_folder and (called := self._folder_called(name)) is not None:
            self.story_map.opened.folder_made_ready_to_move(self, called)
        left = self.story_tests_not_chosen()
        self.name = plain_name(name)
        return self.story_map.opened.tests_not_chosen_told(self.story_map.opened.save_renamed(self), self, left, "rename")

    @mcp
    @agent_tool
    @edits("description_text")
    @persisted
    def edit_description(self, description: str) -> "StoryMap":
        """Change what the story map says about this node under its heading, save the map, and return it: only the
        lines under its heading are written (``OpenedStoryMap.save_described``)."""
        self.description_text = description.strip()
        return self.story_map.opened.save_described(self)

    @property
    def said_name(self) -> str:
        """This node as a refusal names it to the person: its name."""
        return self.name

    def _not_beside(self, target: "StoryNode") -> str:
        """Why this node cannot go before target, a node of another kind, in plain words: the top of the map, which the
        Knowledge Graph shows as the Story Map, or target's own kind, each with where to drop this node instead."""
        if target.semantic_type() == "StoryMap":
            return _missing("", self.semantic_type())
        said = kind_said(self.semantic_type())
        return f"{target.name} is {kind_said(target.semantic_type())}, not {said}: drop it on {said}"

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: "StoryNode") -> "StoryMap":
        """Move this node to just before other, a node of its own kind on the same story map, under other's parent; save
        the map and return it. A node of another kind is refused with StoryMapEditRefused. Each link from another
        practice's file to a path the move changed, such as a step's place, is rewritten to the new path
        (*LinksToMoved*)."""
        target = self.story_map.part_with(other.read_path)
        if target.semantic_type() != self.semantic_type():
            raise StoryMapEditRefused(self, "move_before", self._not_beside(target))
        if target is not self and self._holds(target):
            raise StoryMapEditRefused(self, "move_before", f"{target.name} is under {self.name}, so {self.name} cannot go before it")
        edited = [*self.scenarios_edited(), *target.scenarios_edited()]
        siblings = target.parent.holding(target)
        self._blocks_before = self._code_blocks_of([self, *(each for each in siblings[siblings.index(target):] if each is not self)])
        self.leave()
        siblings = target.parent.holding(target)
        siblings.insert(siblings.index(target), self)
        _renumber(siblings)
        return self.story_map.opened.saved_and_told(lambda: self.story_map.opened.save_moved(self, target), edited)

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> "StoryMap":
        """Take this node, and everything under it, off its story map; save the map and return it. Each link from
        another practice's file to a path the removal changed, such as the place of a step after it, is rewritten to
        the new path (*LinksToMoved*); each link to the node removed, or to a node under it, is taken out of the file that
        holds it first (*LinksToRemoved*)."""
        story_map = self.story_map
        edited = self.scenarios_edited()
        left = self.story_tests_not_chosen()
        self._blocks_before = self._code_blocks_of([self])
        self.leave()
        return story_map.opened.tests_not_chosen_told(story_map.opened.saved_and_told(lambda: story_map.opened.save_removed(self), edited), self, left, "removal")

    def story_tests_not_chosen(self) -> List[Tuple[str, str]]:
        """Each story test, by its file and its language, in a language the session has not chosen that holds this node,
        which its rename or removal leaves as it is, as the person decided on 2026-12-16 (an edit writes the languages
        chosen; generate writes the others once chosen): a scenario's (*Scenario*) and a step's (*Step*); none of any
        other node yet."""
        return []

    def files_read_before(self, edit: str, arguments: Mapping[str, Any]) -> list[Path]:
        """The files of its own folder under story_tests the graph has not read yet, for its rename to a name that moves
        the folder (``moves_its_folder``), so the rename writes the new name at every heading there and moves every node
        read from them; they are read in the one read that finds the links to it (*LinksReaching*), where the rename
        read them in a second read of its own, 5.6 s of the first rename of an epic of this repository's map (card
        d0a4d2f67de2). None for any other edit."""
        if edit != "rename" or not self.moves_its_folder or self._folder_called(arguments.get("name", "")) is None:
            return []
        return self.story_map.opened.own_folder_files_unread(self)

    def _folder_called(self, name: str) -> str | None:
        """The name of the folder a rename to name gives this node's own folder; none when it keeps the folder's name."""
        called = Name(plain_name(name)).kebab
        return called if called != self.read_path.rpartition("/")[2] else None

    def path_moved_to(self, edit: str, arguments: Mapping[str, Any]) -> str | None:
        """The path a move gives this node, as any node's (``PersistentNode.path_moved_to``), once a move under the top
        of the map, which the Knowledge Graph shows as the Story Map, is refused saying where to drop it instead
        (*StoryMapEditRefused*): no node moves under the top, and its path is empty, which the base node's check reads
        as a move naming no parent."""
        parent = arguments.get("parent")
        if edit == "move_under" and isinstance(parent, StoryNode) and parent.semantic_type() == "StoryMap":
            raise StoryMapEditRefused(self, "move_under", _missing("", self.movable_under[0]))
        return super().path_moved_to(edit, arguments)

    def moved_to_end_of(self, parent: "StoryNode") -> "StoryMap":
        """Move this epic or story to be the last of its kind under parent, its ``move_under`` tool; save the map and
        return it. Refused (*StoryMapEditRefused*), with the edit and this node named as a move before another kind is,
        when parent is no epic, such as the top of the map the Knowledge Graph shows as the Story Map, or is under it."""
        holder = self.story_map.part_with(parent.read_path)
        if isinstance(holder, StoryMap):
            raise StoryMapEditRefused(self, "move_under", _missing("", "Epic"))
        if not isinstance(holder, Epic):
            raise StoryMapEditRefused(self, "move_under", f"{holder.name} is {kind_said(holder.semantic_type())}, not an epic or a sub-epic: drop it on an epic or a sub-epic")
        if self._holds(holder):
            raise StoryMapEditRefused(self, "move_under", f"{holder.name} is under {self.name}, so {self.name} cannot go under it")
        self.leave()
        siblings = holder.holding(self)
        siblings.append(self)
        _renumber(siblings)
        return self.story_map.opened.save_moved_under(self, holder)

    def _removed_with_code(self, paths: Dict[str, List[str]], with_code: bool, remove: Callable[[], "StoryMap"]) -> "StoryMap":
        """The map remove leaves, its answer naming the code it takes out of the story tests with the scenarios at paths,
        by code format (*ScenarioCodeTaken*). Refused (*StoryMapEditRefused*), unless with_code, when one of them holds a
        line a person wrote outside its steps."""
        taken = ScenarioCodeTaken(self.story_map.opened, paths)
        held = taken.outside_steps
        if held is not None and not with_code:
            raise StoryMapEditRefused(
                self, "remove", f"{held.file} line {held.number}, `{held.line.strip()}`, which a person wrote in the scenario outside its steps, would be lost: "
                "move what you keep out of the scenario, or ask again with with_code true to take it out too"
            )
        return self._code_taken(taken.by_file).told_by(remove())

    def _code_taken(self, losing: List[Tuple[str, List[Tuple[int, str]]]]) -> CodeTaken:
        """What an edit about to be made takes out of each story test of losing, by its lines' numbers there."""
        return CodeTaken(self.persisted_on.file_texts, self._source_root, losing)

    def leave(self) -> None:
        """Take this node, and everything under it, off its story map, without saving it."""
        self._refuse_leaving()
        parent = getattr(self, "parent", None)
        if parent is None:
            raise StoryMapEditRefused(self, "move", "the story map itself sits under nothing")
        # The map it left, which its removal is still saved and persisted on.
        self._left_map = parent.story_map
        siblings = parent.holding(self)
        siblings.pop(siblings.index(self))
        _renumber(siblings)

    def _refuse_leaving(self) -> None:
        """Refuse to take this node off its place, by name, for a kind that stands in a place nothing moves it from."""

    def _holds(self, node: "StoryNode") -> bool:
        """Whether node is this node or sits anywhere under it."""
        while node is not None:
            if node is self:
                return True
            node = getattr(node, "parent", None)
        return False

    def rendered_on(self, node: Node, place: Optional[Location], operation: str, arguments: Dict[str, Any]) -> bool:
        """Write operation's edit, with arguments, on node's own lines, node being the knowledge graph's node of this
        one: at place, a heading another file names it under, else in the file node is read from. This node as that
        file's format writes it (``kind_written_by``), standing on node, is rendered through the format's adapter over
        its span before and after the edit (*PersistentNode* ``_span_rendered``), only the lines the edit changed
        written, then each name those lines call declared in a story test that does not declare it
        (``names_declared``); whether it could."""
        format_name = Format.from_extension(Path((place or node.source).file).suffix).name
        written = self._as_written_by(node.practice.formats.adapter_class(format_name), node)
        try:
            rendered = written._span_rendered(format_name, place, operation, arguments)
        except StoryTestLeft as refused:
            raise refused.counted_in((place or node.source).file, written.span_lines(self.persisted_on.file_texts, place).location_of(0, 0).line)
        if not rendered:
            return False
        written.names_declared(place, operation)
        return True

    def _as_written_by(self, adapter: Any, node: Node) -> "StoryNode":
        """This node as adapter's format writes it (``kind_written_by``), standing on node."""
        return type(self).kind_written_by(adapter).named(self.name).standing_on(node)

    def code_taken_from(self, node: Node, place: Location, operation: str, arguments: Dict[str, Any]) -> List[Tuple[int, str]]:
        """The code people wrote that operation, which takes a background or a given of one out of its block in the story
        test at place, would lose (*SectionInCode* ``code_taken``), each line with its number in the story test."""
        adapter = node.practice.formats.adapter_class(Format.from_extension(Path(place.file).suffix).name)
        written = self._as_written_by(adapter, node)
        lines = written.span_lines(self.persisted_on.file_texts, place)
        read = written.span_read(lines.text, adapter)
        first = lines.location_of(0, 0).line
        return [(first + at, line) for at, line in read.code_taken(operation, arguments)] if read is not None else []

    def put_taken_by(self, holder: Node, at: Location, operation: str, arguments: Dict[str, Any]) -> bool:
        """Whether holder's block written at at, in a story test, takes operation's edit, which puts something in among
        its parts (``put_in_code``); nothing is written."""
        written, read = self._read_at(holder, at)
        try:
            if read is not None:
                written.span_edited(read, operation, arguments)
        except OwnLinesNotWritten:
            return False
        return read is not None

    def opens_at(self, holder: Node, at: Location) -> bool:
        """Whether holder's block written at at, in a story test, opens with the call this node's kind is written as
        there, such as a step's ``step(page, 'When ...'``; the statements of a browser story test's test that names no
        step open none, since the graph gives each such step the line its first statement starts on."""
        return self._read_at(holder, at)[1] is not None

    def _read_at(self, holder: Node, at: Location) -> Tuple["StoryNode", Optional["StoryNode"]]:
        """This node as the format of the story test at at writes it, standing on holder, and what it reads of holder's
        block there; none read when the block opens with no call of this node's kind."""
        adapter = holder.practice.formats.adapter_class(Format.from_extension(Path(at.file).suffix).name)
        written = self._as_written_by(adapter, holder)
        return written, written.span_read(written.span_lines(self.persisted_on.file_texts, at).text, adapter)

    def names_declared(self, place: Optional[Location], operation: str) -> None:
        """Declare each name its lines at place call once operation is written there, for a kind a story test in code
        writes (*StoryTestLines*); a kind another format writes calls none."""

    def rendered_in_code(self, path: str, format: str, operation: str, arguments: Dict[str, Any], skipping: Tuple[str, ...] = ()) -> bool:
        """Write operation's edit, with arguments, on the block of each node the knowledge graph holds at path in a story
        test of format, a code format, rendered through the format's adapter at each place the graph holds it written at
        there, a story's call among them when a scenarios file beside the story test names the story
        (``OpenedStoryMap.code_places_of``, ``rendered_on``); whether every block was written, a block that has no lines
        for the edit, such as a scenario's with no examples comment, being one not written. A node no story test writes
        has nothing to write. A story test that could not be written keeps no other from it, and the first is the file
        the failure is told for (``file_in``), with what it says of the line in its way (*StoryTestLeft*). A story test
        whose file name holds one of skipping is passed by, its block left as it is, as the edit's answer tells."""
        left, refused_for = [], {}
        self._not_written.pop(format, None)
        for node, place in self.story_map.opened.code_places_of(path, format):
            if any(each in place.file for each in skipping):
                continue
            try:
                written = self.rendered_on(node, place, operation, arguments)
            except StoryTestLeft as refused:
                written, refused_for[place.file] = False, refused
            except OwnLinesNotWritten:
                written = False
            if not written:
                left.append(place.file)
        if left:
            self._not_written[format] = left[0]
            if left[0] in refused_for:
                raise refused_for[left[0]]
        return not left

    @property
    def _not_written(self) -> Dict[str, str]:
        """The first story test of each format that the edit being written could not be written in."""
        return self.__dict__.setdefault("_left_unwritten", {})

    def left_unwritten_in(self, format: str, file: str) -> None:
        """Keep file, a story test of format, as the one the edit being written could not be written in (``file_in``)."""
        self._not_written[format] = file

    def put_in_code(self, holder: Node, at: Location, operation: str, arguments: Dict[str, Any], added: "StoryNode") -> bool:
        """Write operation's edit, which puts added in among the parts of holder's block written at at in a story test,
        by rendering this node, holder's kind, through the story test's adapter (``rendered_on``); and have the knowledge
        graph hold added written where the block, read again, now has it: the part after the one that begins at
        arguments' ``after``, counted from the block's first line, else its last part. Whether it was written."""
        try:
            if not self.rendered_on(holder, at, operation, arguments):
                return False
        except OwnLinesNotWritten:
            return False
        format = Format.from_extension(Path(at.file).suffix).name
        adapter = holder.practice.formats.adapter_class(format)
        written = type(self).kind_written_by(adapter).named(self.name).standing_on(holder)
        lines = written.span_lines_edited(self.persisted_on.file_texts, at, operation)
        parts = written.parts_placed(lines, adapter)
        if not parts:
            return False
        first, after = lines.location_of(0, 0).line, arguments.get("after")
        starts = [place.line - first for place in parts]
        placed = parts[starts.index(after) + 1] if after in starts[:-1] else parts[-1]
        self.story_map.opened.placed_in(added, format, placed)
        return True

    def parts_placed(self, lines: "StoryTestBlock", adapter: Any) -> List["Location"]:
        """Where each part of its block, lines, is written in a story test, as adapter reads the block; none for a kind
        whose format reads no block."""
        return []

    def placed_in_code(self, format: str) -> bool:
        """Write its add at a place in each story test of format that writes it: its block, put in after the last of
        its siblings', moved before the block of the first sibling after it the story test writes, as a move before
        writes it (``moved_in_code``), from the blocks the graph holds for it and those siblings now."""
        siblings = self.parent.holding(self)
        self._blocks_before = self._code_blocks_of(siblings[siblings.index(self):])
        return self.moved_in_code(format)

    def moved_in_code(self, format: str) -> bool:
        """Write its move in each story test of format that writes it: the block of its parent there rendered through
        the format's adapter with its block, and those of the steps chained onto it, moved before the block of the first
        node from the one it moved before on that the story test writes (``parts_moved_in_code``), since a story test
        need not write every scenario its scenarios file holds. A move whose block the story test holds just before
        that node's already is written there (``_just_before_in_code``), as is one whose block, where the story test
        writes none of them, stands after every other it writes, where it belongs (``_last_in_code``): python failed a
        move it had nothing to write for (issue #218). Whether each story test that writes it took the move, a move
        having nothing to write when no story test writes it (card 890959b3ddf7)."""
        held = self._blocks_held(format)
        moved, following = (held[0] if held else []), held[1:]
        written = True
        for file in dict.fromkeys(block.file for block in moved):
            blocks = [block for block in moved if block.file == file]
            lines = sorted({block.line for block in blocks})
            targets = next((found for found in ([block for block in each if block.file == file] for each in following) if found), [])
            if targets:
                before = min(block.line for block in targets)
                written = (
                    self._just_before_in_code(format, file, lines[-1], before)
                    or self.parent.parts_moved_in_code(format, file, (lines[0], lines[-1]), before)
                    or self._own_block_moved_in_code(blocks, targets)
                ) and written
            else:
                written = self._last_in_code(format, file, lines[-1]) and written
        return written

    def _own_block_moved_in_code(self, blocks: List["StoryTestBlock"], targets: List["StoryTestBlock"]) -> bool:
        """Move blocks, the one block a node is written as in a story test, before the first of targets, the blocks of
        the node it moved before there, where its parent's block takes no move of its parts, as in a shared story file,
        which writes each scenario as a function of its own and no block of its story (issue 286); whether it was one
        block to move. A node written as several blocks, a step with steps chained onto it, is not moved here."""
        if len(blocks) != 1:
            return False
        blocks[0].moved_before(min(targets, key=lambda block: block.line))
        return True

    def _just_before_in_code(self, format: str, file: str, line: int, before: int) -> bool:
        """Whether its block, whose last part begins on line in file, a story test of format, stands before the block
        that begins on line before, no other node under its parent written between them."""
        opened = self.story_map.opened
        others = (each for each in self.parent.holding(self) if each is not self)
        return line < before and not any(line < block.line < before for each in others for block in opened.story_test_blocks(each.read_path, format) if block.file == file)

    def _last_in_code(self, format: str, file: str, line: int) -> bool:
        """Whether no other node under its parent is written in file, a story test of format, below line."""
        opened = self.story_map.opened
        others = (each for each in self.parent.holding(self) if each is not self)
        return all(block.line < line for each in others for block in opened.story_test_blocks(each.read_path, format) if block.file == file)

    def parts_moved_in_code(self, format: str, file: str, moved: Tuple[int, int], before: int) -> bool:
        """Move the parts of its block in the story test file of format that begin on moved's first line through its
        last, with the lines up to the next part, before the part that begins on line before, by rendering it through
        the format's adapter with them moved (``rendered_on``); whether its block holds those parts, and so was
        written."""
        return self._parts_edited_in_code(format, file, moved[0], "parts_moved", {"first": moved[0], "last": moved[1], "before": before})

    def parts_taken_out_in_code(self, format: str, file: str, taken: Tuple[int, int]) -> bool:
        """Take out the parts of its block in the story test file of format that begin on taken's first line through
        its last, with the blank lines that parted them from the other parts, by rendering it through the format's
        adapter with them taken out (``rendered_on``); whether its block holds those parts, and so was written."""
        return self._parts_edited_in_code(format, file, taken[0], "parts_taken", {"first": taken[0], "last": taken[1]})

    def step_gone_from_code(self, format: str, file: str, place: str) -> bool:
        """Whether file, a story test of format, writes its block without the step that stood at place, which its
        scenarios file holds no more (``step_taken_out_in_code``), so a removal of the step has nothing left to take out
        there, as once a person took it out by hand: the block writes the steps the scenarios file does now, or none at
        place. A block file writes no step of, or no block at all, says nothing of the step."""
        chains = self.steps_written_in_code(format, file)
        if chains and [[chain[0].phase, len(chain)] for chain in chains] == [[step.phase, 1 + len(step.ands)] for step in self.steps]:
            return True
        first, _, chained = place.partition("/")
        at, under = _place_named(first), _place_named(chained) if chained else 0
        return bool(chains) and (at > len(chains) or under >= len(chains[at - 1]))

    def step_taken_out_in_code(self, format: str, file: str, place: str) -> bool:
        """Take the step at place, ``step-2``, with the steps chained onto it, or one chained step alone,
        ``step-2/step-1``, out of its block in file, a story test of format (``parts_taken_out_in_code``); whether file
        wrote a step there."""
        first, _, chained = place.partition("/")
        chain = Step.chain_at(self, format, file, _place_named(first))
        at = _place_named(chained) if chained else 0
        if not chain or at >= len(chain):
            return False
        return self.parts_taken_out_in_code(format, file, (chain[at], chain[at]) if chained else (chain[0], chain[-1]))

    def step_moved_in_code(self, format: str, file: str, place: str, before: str) -> bool:
        """Move the step at place, with the steps chained onto it, before the step at before, in its block in file, a
        story test of format (``parts_moved_in_code``); whether file wrote a step at both. A step chained onto another
        is not moved here, and fails loudly."""
        if not place or not before or "/" in place or "/" in before:
            return False
        moved, other = (Step.chain_at(self, format, file, _place_named(each)) for each in (place, before))
        return bool(moved and other) and self.parts_moved_in_code(format, file, (moved[0], moved[-1]), other[0])

    def step_chains_written_in_code(self, format: str, file: str) -> List[List[int]]:
        """The first line in file, a story test of format, of each step its block there writes, in order, each followed
        by the first line of each step chained onto it (``steps_written_in_code``)."""
        return [[step.line for step in chain] for chain in self.steps_written_in_code(format, file)]

    def steps_written_in_code(self, format: str, file: str) -> List[List[StepInCode]]:
        """Each step its block in file, a story test of format, writes, in order, each followed by each step chained onto it: each part of its block read as a
        step by the format's kind of step (``span_read``), a continuation, And or But, put in the chain of the step it
        continues. None when file writes no block of it, or holds it at no line (``span_lines_read``), or writes a step
        of it elsewhere than among those parts, such as under a helper of a person's: a step is found by its place
        among them, so each place would then be another step's."""
        held = [(node, place) for node, place in self.story_map.opened.code_places_of(self.read_path, format) if place.file == file]
        if not held:
            return []
        node, place = held[0]
        adapter = node.practice.formats.adapter_class(format)
        written = type(self).kind_written_by(adapter).named(self.name).standing_on(node)
        lines = written.span_lines_read(self.persisted_on.file_texts, place)
        read = written.span_read(lines.text, adapter) if lines is not None else None
        if read is None:
            return []
        chains = self._chains_of(read.span_as_read, lines.location_of(0, 0).line, Step.kind_written_by(adapter), adapter)
        among = {step.line for chain in chains for step in chain}
        return chains if all(block.line in among for block in self.story_map.opened.step_blocks_under(self.read_path, format) if block.file == file) else []

    def _chains_of(self, span: Any, top: int, step_kind: Any, adapter: Any) -> List[List[StepInCode]]:
        """Each part of span, whose first line is top, that its format reads as a step of step_kind, a continuation put
        in the chain of the step before it."""
        chains: List[List[StepInCode]] = []
        for start, end in span.placed:
            step = step_kind.named("").span_read(span.lines[start:end + 1], adapter)
            if step is None:
                continue
            read = StepInCode(top + start, step.phase, step.text)
            if step.continuation and chains:
                chains[-1].append(read)
            else:
                chains.append([read])
        return chains

    def _parts_edited_in_code(self, format: str, file: str, line: int, operation: str, lines: Dict[str, int]) -> bool:
        """Render its block in the story test file of format that holds line with operation's edit, lines its lines in
        the file counted from the block's first line; whether a block of it holds line and took the edit. A block held at
        no line of the file takes no edit (*OwnLinesNotWritten*), and answers that none was taken."""
        held = [(node, place) for node, place in self.story_map.opened.code_places_of(self.read_path, format) if place.file == file and place.line < line]
        if not held:
            return False
        holder, place = max(held, key=lambda each: each[1].line)
        written = type(self).kind_written_by(holder.practice.formats.adapter_class(format)).named(self.name).standing_on(holder)
        try:
            top = written.span_lines_edited(self.persisted_on.file_texts, place, operation).location_of(0, 0).line
            return self.rendered_on(holder, place, operation, {name: at - top for name, at in lines.items()})
        except OwnLinesNotWritten:
            return False

    def taken_out_of_code(self, blocks: List["StoryTestBlock"]) -> bool:
        """Take out each of blocks, the blocks it and the steps chained onto it were written as, the last first so the
        lines of those above stay where the graph placed them: each block rendered through its format's adapter with
        nothing left of it (``rendered_on``). Whether each was taken out."""
        return all([self.rendered_on(block.node, block.at, "remove", {}) for block in sorted(blocks, key=lambda block: block.line, reverse=True)])

    # -- how an edit is written in each other format active for its story map: its drawings and its story tests in code

    def incorporate(self, format: str, change: NodeChange) -> bool:
        """Write change in format, a format other than its story map's own file's; whether it could. A drawing draws
        the map (``drawn_in``), unless it writes nothing of the edit (``writes_edit_in``); a story test in code writes
        the stories' scenarios and steps (``written_in_code``)."""
        if Format(format).group == DRAWN_GROUP:
            return self.writes_edit_in(format, change.operation) is EditWrite.NOTHING or self.drawn_in(format, change)
        if Format(format).is_code:
            return self.written_in_code(format, change)
        return super().incorporate(format, change)

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit, the one answer the write of an edit (``incorporate``) and the coverage of the
        node tools read. A drawing of the story map or its thin slice, any format but its own file's, takes a removal off
        (*EditWrite* ``REMOVAL``), gives a rename the ids a render now gives (``RENAMED``) and draws any other edit again
        (``DRAWN_AGAIN``), a story's kind and actor and an increment's stories included; it writes nothing of a
        description, of story files a move left behind, or of a kind it does not draw (``is_drawn``). Any other format
        as every node's (``PersistentNode.writes_edit_in``)."""
        if Format(format).group != DRAWN_GROUP or format == self.lines_format:
            return super().writes_edit_in(format, edit)
        if not self.is_drawn or edit in ("edit_description", "move_story_tests"):
            return EditWrite.NOTHING
        return {"remove": EditWrite.REMOVAL, "rename": EditWrite.RENAMED}.get(edit, EditWrite.DRAWN_AGAIN)

    def keep_models_held_still(self) -> None:
        """Keep the story map this node stands on, when the graph took no edit since it was shown, as the map each
        drawing's render draws, before the edit or once the graph took it (``OpenedStoryMap.keep_held_still``)."""
        self.story_map.opened.keep_held_still()

    def drawn_before_kept(self, before: DrawnBefore) -> DrawnBefore:
        """Only the cells drawn for this node or a node under it, and those drawn for no node (*DrawnBefore*
        ``of_its_edit``): the drawings of a story map and of its thin slice give each cell an id made from the nodes its
        key names and the nodes above them, so every other cell keeps its id. Every cell of this repository's story map
        and thin slice took 0.4 to 1 MB in memory and in the Change Log for each rename (card 2f5349326f11)."""
        return before.of_its_edit()

    def other_drawings_before(self, operation: str) -> Dict[str, Dict[str, DrawnBefore]]:
        """What the thin slice's drawing beside its story map draws before operation on this node, by format
        (``OpenedStoryMap.slices_drawn_before``), kept on the change so the lane cards of its stories are renamed or taken
        off by whichever node the graph holds once the edit is answered (``_slice_before``); none for a kind whose
        drawings take nothing from the thin slice, such as a scenario, a step or an example."""
        if not self.on_the_thin_slice:
            return {}
        return {THIN_SLICE_DRAWING: self.story_map.opened.slices_drawn_before(self.read_path, operation)}

    def drawn_in(self, format: str, change: NodeChange) -> bool:
        """Write change in the drawing of its story map in format, which draws its epics and stories and leaves out
        their descriptions, and in the drawing of its thin slice when there is one: a rename gives the node's cells,
        and the lane cards of its stories, the ids a render now gives them, where a person placed them, and a removal
        takes off the cells a render no longer gives (*PersistentNode*, ``OpenedStoryMap.slice_renamed`` and
        ``slice_taken_out``); any other edit draws the map again over the drawing, keeping what only the drawing held
        (``OpenedStoryMap.drawn_again``). A story map with no drawing yet, its drawing just chosen, is drawn whole
        (``OpenedStoryMap.first_drawn``); another file the session keeps no drawing of, such as a scenarios file, draws
        only its thin slice. Whether it could."""
        opened = self.story_map.opened
        if change.operation not in ("rename", "remove"):
            if opened.draws_in(format):
                opened.drawn_again(format)
            elif not opened.first_drawn(format):
                opened.slice_drawn_again(format)
            return True
        # The thin slice's cells are paired or taken off before a map with no drawing yet is drawn whole, which draws the
        # slice again: drawn first, the cells under their old ids would lose the places a person gave them.
        written = super().incorporate(format, change)
        if change.operation == "remove":
            opened.slice_taken_out(format, _slice_before(change, format))
        elif written:
            opened.slice_renamed(format, _slice_before(change, format), opened.path_now(self))
        opened.first_drawn(format)
        return written

    @property
    def moves_its_folder(self) -> bool:
        """Whether the node's path names a folder under story_tests that holds its story files, so a rename moves it, as
        it does for an epic, a sub-epic and a story; no other kind has one."""
        return False

    def written_everywhere(self, change: NodeChange) -> None:
        """Move the folder change's path named under story_tests to the one the path change gives the node names, once
        every format has written change in the files there (``story_folder_moved``): the finish of a rename a person made
        by hand on the map, which the map held already, so no save of the map moved it. An edit made by its tool moved
        the folder as it saved the map, which leaves nothing to move."""
        now = change.path_after(change.node_path)
        if self.moves_its_folder and now is not None and now != change.node_path:
            self.story_map.opened.story_folder_moved(change.node_path, now)

    def written_in_code(self, format: str, change: NodeChange) -> bool:
        """Write change in the story tests of format, a code format, which write no description, so a description
        edit has nothing to write there (``code_edit_written``). Whether it could. An edit of a story, or of a node under
        it, that a story test still names as the map did before the story's rename is refused, since nothing is found
        there under the new name (*StoryNamesInCode* ``refuse_left``). A rename, and any edit replayed from the change
        log as the graph loads on story tests read with the old name in them, writes the new name there first
        (``left_over_written``)."""
        if change.operation == "edit_description":
            return True
        names = self.story_map.opened.story_names_in(format)
        if change.operation == "rename" or self.persisted_on.replaying_log:
            names.left_over_written(self)
        names.refuse_left(self, change.operation)
        return self.code_edit_written(format, change)

    def code_edit_written(self, format: str, change: NodeChange) -> bool:
        """Write change in the story tests of format: a rename writes the node's name in the shapes its kind declares
        (*PersistentNode*); a kind of node says how it writes each other edit, and an edit it does not write fails
        loudly."""
        if change.operation == "rename":
            return super().incorporate(format, change)
        return False

    def _code_blocks_of(self, parts: List["StoryNode"]) -> Dict[str, List[List["StoryTestBlock"]]]:
        """The blocks each of parts, and each step chained onto it, is written as in each code format active for the
        node, as the knowledge graph holds them before an edit moves or removes them, by format."""
        opened = self.story_map.opened
        formats = [format for format in self.formats_active if Format(format).is_code]
        return {format: [[block for each in (part, *getattr(part, "ands", [])) for path in each.paths_in_code(format) for block in opened.story_test_blocks(path, format)] for part in parts] for format in formats}

    def paths_in_code(self, format: str) -> List[str]:
        """The path of each node a story test of format writes it as: its own."""
        return [self.read_path]

    def _blocks_held(self, format: str) -> List[List["StoryTestBlock"]]:
        """The blocks the node, and the node it moved before, were written as in format before the edit moved or
        removed them (``_code_blocks_of``); none when it was not moved or removed."""
        return self.__dict__.get("_blocks_before", {}).get(format, [])

    def file_in(self, format: str) -> str:
        """The story test of format the write of its edit failed on (``rendered_in_code``); else the one its block was
        written in before a move or a removal took it out of the graph's places (``_blocks_held``); else the file the
        graph places it in."""
        if format in self._not_written:
            return self._not_written[format]
        held = self._blocks_held(format)
        if held and held[0]:
            return held[0][0].file
        return super().file_in(format)

    def took_over_from(self, edited: PersistentNode) -> None:
        """Hold the blocks edited, the node a move or a removal was made on, found its parts written as in each story
        test before the edit (``_code_blocks_of``), which the graph's node no longer finds once the edit moved or took
        them out, so a move or a removal made from a chat is written in each story test after its answer."""
        if "_blocks_before" in edited.__dict__:
            self._blocks_before = edited.__dict__["_blocks_before"]


class CodeHeld(StoryNode, CodeReadWith):
    """The code a node of the story map was read with in a language: the block it was written as and the code its
    scenarios or steps share (*CodeReadWith*), and the story file a story was read with (``file_written``, its path
    and its own code around its stories, which the stories read from one file share). An epic, a story, a background,
    a scenario, and a step hold it; an example and an increment are written with no code of their own."""

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None):
        super().__init__(name, sequential_order, graph)
        self.file_written: Optional[WrittenBlock] = None

    def take_code_from(self, source: "CodeHeld") -> None:
        """Keep the code the source was read with, so a copy in another channel can still write it back."""
        self.written = source.written
        self.file_written = source.file_written
        self.setup = source.setup
        if hasattr(self, "body"):
            self.body = getattr(source, "body", CodeBody())


# The fact an example a code story test takes from its examples module records with (``Example.is_fixture``).
FIXTURE_FACT = "fixture"


class CellLinks(JoinedLinks):
    """*CellLinks* are the links the cells of an example's row write to other examples. A link to the example itself
    relates it to nothing, so none is written."""

    def refused(self, node: PersistentNode, path: str) -> str:
        return super().refused(node, path) or ("it is this example itself" if path == node._graph_node.path else "")


@language_adapter(language="typescript")
@agent_toolset
class Example(StoryNode):
    """One named example. `value` is any object and defaults to a field map.

    `scope` is the story node that shares this example: a background, a scenario,
    a sub-epic, an epic, or the story map.
    """

    _semantic_type_name = "Example"
    is_drawn = False
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    fact_tools = {"row": "edit_field"}
    facts_not_edited = {
        "decomposedInto": "an example holds no nodes under it",
        "belongsTo": "an example stays in its table: take it out with example.remove and add it to the other with scenario.new_example or story.new_example",
        "sequential_order": "an example keeps the place its table gives it",
        "description_text": "an example is one line of its table, which holds no description",
        "retrievedUsing": "derived: the operation the example's code in its examples module calls to fetch it, which that code changes",
    }
    tool_details = {
        "link": "demonstrates leads to the class its table holds the examples of, linked by the heading of the table's group, else by its "
                "first column's header, so every example of the table is linked alike, to one class; give the path alone to link all the "
                "heading says. refersTo leads to the example one of its cells names: the words of the link, else that example's name, are "
                "underlined and linked where a cell says them first.",
    }
    on_the_thin_slice = False
    # Its row and whether it is a row of an outline's own table save with the graph, so a view that shows examples, such
    # as the story explorer's example tables, reads them from the graph rather than from the story file.
    graph_facts = (*StoryNode.graph_facts, "row", "outline_row", "named_by_its_place")
    # The columns an example's row may name it by, in the order a table is read for its name.
    naming_columns = ("example", "name", "scenario")
    # Whether it is a fixture a code story test takes from its examples module, which every scenario naming it shares:
    # never a row of an outline's own Examples table, which a new row's columns are taken from (card 03e19af94b06).
    is_fixture = False

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type[PersistentNode]:
        """The example class adapter's format writes, held by the scenarios of its maps."""
        return adapter.epic_class.story_class.scenario_class.example_class

    def __init__(self, name: str, example_value: ExampleValue = None) -> None:
        super().__init__(name=name, sequential_order=0)
        self.value = {} if example_value is None else example_value
        self.scope: Optional["StoryNode"] = None

    def record(self, recording: StoryRecording, holder: "Node", lines: "Source", story: "Story") -> None:
        """Add this example to the graph under holder, at holder's lines, by a direct ``examples`` edge: under the scenario
        or story whose own Examples table holds its row (``examples``), as the Stories schema places an example, so its
        path is holder's path and its own name: a story's examples belong to the story, whether or not a Background
        names them. An example two scenarios of
        one file share is one node. A row of an outline's own Examples table is that outline's alone, so two outlines of
        one file that each name a row `example-1` keep a node each, with its own cells (card 260305b8af37); so is a row
        two tables of the file name alike, such as two stories' own (card 2944b1d6112c). story is the one it is
        recorded for, which its id then names (``StoryRecording.example_owner``)."""
        # The node the scope was recorded as, which is the scope itself unless the graph already held a node of its id.
        own_row = isinstance(self.scope, Scenario) and recording.node_of(self.scope) is holder
        owner = recording.example_owner(self, story, self.scope if own_row else None, lines.file)
        node = self._recorded_node(recording, f"stories:Example:{lines.file}:{owner}{self.name}", lines)
        recording.graph.edges.link("examples", holder, node)

    def record_used_by(self, recording: StoryRecording, scenario: "Node", lines: "Source", story: "Story") -> None:
        """Relate scenario to this example, which story, its own, holds and scenario uses (``examples``), without
        hanging the example under it: the story it is placed under names its path. An example an earlier scenario
        recorded keeps the node and the lines it was recorded at: a scenario only a story test in code writes, read after
        the scenarios file's, would otherwise place the story's own row at the same line of the story test, and the
        scenarios file would hold the example no longer, so a hand edit beside it took the example for removed."""
        node = recording.node_of(self)
        if node is None:
            owner = recording.example_owner(self, story, None, lines.file)
            node = self._recorded_node(recording, f"stories:Example:{lines.file}:{owner}{self.name}", lines)
        recording.graph.edges.relate("examples", scenario, node)

    def _recorded_node(self, recording: StoryRecording, key: str, lines: "Source") -> "Node":
        """This example's node at key, on its own row when its reader says which line that is (``read_at``), with the
        facts its story file gives it."""
        node = recording.add(self, key, source_at(lines.file, self.read_at) if self.read_at else lines)
        for fact, held in self.recorded_facts(recording, lines.file).items():
            node.set_fact(fact, held)
        return node

    def recorded_facts(self, recording: StoryRecording, file: str) -> dict:
        """The facts this example records with: those the story file at file gives the example of its name, read
        through the story test in code that writes its scope again when there is one, whose imports say which module
        declares it: a scenarios file in markdown imports nothing, and an example of its table took the declaration of
        whichever file the read held first, so a read of one story's files and a whole read disagreed (card
        3f1a7a65122c)."""
        code_file = getattr(self.scope, "code_file", "") if self.scope is not None else ""
        story = self.scope
        while story is not None and not isinstance(story, Story):
            story = story.parent
        headed = [heading for heading, _line in story.headings.facts.get(HEADED_IN_FACT, [])] if story is not None else []
        return recording.example_facts(list(dict.fromkeys([code_file or file, *headed])), self.name)

    @property
    def read_at(self) -> int:
        """The line of its scenarios file its row was read from; 0 for an example no table holds."""
        return 0

    @property
    def declaration(self) -> Optional[tuple]:
        """Where this example is defined apart from the story file that uses it, as (file, first line, last line); none
        for an example its story file writes or whose definition is found by name (``align_to_example_export``)."""
        return None

    def _copy_fields(self, original: "Example", copy_part: CopyPart) -> None:
        self.value = dict(original.value) if isinstance(original.value, dict) else original.value
        self.sequential_order, self.scope = original.sequential_order, original.scope

    def cells(self) -> Dict[str, Any]:
        """Columns for a table row, whether the value is a field map or an object."""
        value = self.value
        if isinstance(value, dict):
            return dict(value)
        if isinstance(value, type):
            return {name: "" for name in getattr(value, "__annotations__", {})}
        if isinstance(value, str):
            return {}
        try:
            items = vars(value).items()
        except TypeError:
            return {}
        return {
            name: item
            for name, item in items
            if not name.startswith("_")
        }

    @property
    def table_cells(self) -> Dict[str, Any]:
        """Its cells as its table writes them: a row that names it in a column of its own, such as `scenario`, keeps
        its columns as written; any other is named under `example`, before its cells. The heading its table is written
        under, when it has one, stays among them under `group`, which a table writes above itself, not as a column."""
        cells = self.cells()
        return cells if self.is_named_by_its_row else {"example": self.name, **cells}

    @property
    @data_field
    def row(self) -> Dict[str, str]:
        """Its row of its table, as its table writes it (``table_cells``), each cell as text."""
        return {column: "" if value is None else str(value) for column, value in self.table_cells.items()}

    def value_to_edit(self, fact: str) -> Any:
        """Of its row, the cells ``edit_field`` writes: the one that names it is its name, and the group its table is
        written under is every example's of the table."""
        held = super().value_to_edit(fact)
        if fact != "row":
            return held
        return {column: cell for column, cell in held.items() if column not in ("example", "group", self._cell_naming_it)}

    def is_editable(self, fact: str) -> bool:
        """No cell holds the name of an example its table names by its place, so there is none to write another in."""
        return super().is_editable(fact) and not (fact == "name" and self.named_by_its_place)

    @property
    @data_field
    def read_only_cells(self) -> List[str]:
        """The cells of its ``row`` its ``edit_field`` writes no text in, which a page shows but does not let a person
        change: the ``example`` cell its row shows its name in when its table names it by its place, since no cell its
        table writes holds that name (``is_editable``)."""
        return ["example"] if self.named_by_its_place else []

    @mcp
    @agent_tool
    @persisted
    def edit_field(self, field: str, text: str) -> "StoryMap":
        """Change what this example says under field, a column of its row, to text; the column it is named by renames
        it. Save its story map and return it. A column its row does not have is refused with StoryMapEditRefused."""
        if field not in self.row:
            raise StoryMapEditRefused(self, "edit_field", f"{self.name} has no {field} column")
        if self._is_named_by(field):
            return self.rename(text)
        if not isinstance(self.value, dict):
            raise StoryMapEditRefused(self, "edit_field", f"{self.name} keeps its fields in a {type(self.value).__name__}, not a table row")
        code = self._code_left_saying(field)
        self.value[field] = text
        return self._saved_with_code_left(field, code)

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> "StoryMap":
        """Rename this example, and the cell of its row that names it; save its story map and return it. Each link to it,
        in a step or in a cell of another example, leads to its new path, and says its new name where it said the old
        one. A row its table names by its place, as `example-1`, has no cell to write the name in, so its rename is
        refused with StoryMapEditRefused, as the name of another example of its story or outline is."""
        called, name = self.name, name.strip()
        if not name:
            raise StoryMapEditRefused(self, "rename", "an example is called by a name")
        if any(other is not self and other.name == name for other in self.scope.examples.values()):
            raise StoryMapEditRefused(self, "rename", f"{self.scope.name} already has an example called {name}")
        if self._is_shared:
            self.scope.examples.rename(self, name)
            return self.story_map.opened.save_section(self.scope, lambda lines: lines.example_called(called, name))
        column = self._column_naming_it() if isinstance(self.value, dict) else self.naming_columns[0]
        code = self._code_left_saying(column)
        if isinstance(self.value, str):
            self.value = name
        if isinstance(self.value, dict):
            self.value[column] = name
        self.scope.examples.rename(self, name)
        return self._saved_with_code_left(column, code)

    @property
    def _is_shared(self) -> bool:
        """Whether it is a row of its story's own Examples table, which the story's scenarios share."""
        return isinstance(self.scope, Story)

    def _link_saved(self, relation: str, taken_out: str, put_in: str) -> None:
        if relation == "demonstrates":
            led_out, led_in = self._class_targets(relation, taken_out, put_in)
            self.story_map.opened.save_section(self.scope, lambda lines: lines.table_linked(self.name, led_out, led_in, ModelLinkText(put_in).words))
            return
        out, into, opened = LinkText(taken_out), LinkText(put_in), self.story_map.opened
        words = into.words or (opened.example_at(into.path).name if put_in and not taken_out else "")
        opened.save_section(self.scope, lambda lines: lines.cell_linked(self.name, f"#{out.path}" if taken_out else "", f"#{into.path}" if put_in else "", words))

    @mcp
    @agent_tool
    @persisted
    def remove(self, with_code: bool = False) -> "StoryMap":
        """Take this example, its row, off its scenario's Examples table, and, where a story test writes each row of an
        outline as a scenario of its own, that scenario out of it; save its story map and return it, ``code_taken``
        naming each line of code a person wrote in that scenario's steps, by story test and line. Refused with
        StoryMapEditRefused, unless with_code is true, when that scenario holds a line a person wrote outside its steps,
        such as a helper or a comment, which the refusal names."""
        if not self.outline_row or not self.scope.is_outline:
            return super().remove()
        paths = {format: [self.scope.runs_in(format).scenario_of(self).read_path] for format in self.formats_active if Format(format).is_code}
        return self._removed_with_code(paths, with_code, super().remove)

    def _saved_with_code_left(self, column: str, code: List[str]) -> "StoryMap":
        """The map its cell under column is saved on, saying code, the lines of people the edit leaves as they were."""
        saved = self.story_map.opened.save_example_written(self, column)
        return saved.opened.code_left_told(code) if code else saved

    def _code_left_saying(self, column: str) -> List[str]:
        """The code people wrote in each step that says its cell under column, in each story test that writes this row of
        an outline as a scenario of its own (*OutlineRuns*), under the story test (``code_told``)."""
        if not self.outline_row or not self.scope.is_outline:
            return []
        formats = [format for format in self.formats_active if Format(format).is_code]
        steps = {format: self.scope.runs_in(format).steps_saying(self, column) for format in formats}
        return code_told(_code_written_in([block for format, saying in steps.items() for step in saying for block in self.story_map.opened.story_test_blocks(step.read_path, format)]))

    def edit_description(self, description: str) -> "StoryMap":
        """An example's row holds no description, so none is kept: refused with StoryMapEditRefused, and no tool offers
        it."""
        raise StoryMapEditRefused(self, "edit_description", f"{self.name} is a row of its table, which holds no description")

    def move_before(self, other: "StoryNode") -> "StoryMap":
        """An example keeps the place its table gives it: refused with StoryMapEditRefused, and no tool offers it."""
        raise StoryMapEditRefused(self, "move_before", "an example keeps the place its table gives it")

    @property
    def is_named_by_its_row(self) -> bool:
        """Whether a column of its own row holds its name, so a table of it needs no example column added."""
        cells = self.cells()
        return any(str(cells.get(column, "")) == self.name for column in self.naming_columns)

    @property
    @data_field
    def named_by_its_place(self) -> bool:
        """Whether no cell its table writes holds its name, so the table names it by its place, as `example-1`: its row
        then shows the name under an `example` column the table does not have, and a rename has no cell to write."""
        return isinstance(self.value, dict) and all(str(cell) != self.name for cell in self.cells().values())

    @property
    def outline_row(self) -> bool:
        """Whether it is a row of its scenario's own Examples table, an outline's, rather than an example its story, its
        epic or a background shares. A scenario that holds an example only by its name, such as a code story test that
        calls a name it imports from its examples module, refers to it and holds no row of it."""
        return isinstance(self.scope, Scenario) and not isinstance(self.value, str)

    def _column_naming_it(self) -> str:
        """The column whose cell holds its name: a naming column first, else the first column, which names an example
        its story's scenarios share. Refused with StoryMapEditRefused when no cell holds it."""
        column = self._cell_naming_it
        if column is None:
            raise StoryMapEditRefused(self, "rename", f"{self.name} is named by its place in its table, which has no column holding its name")
        return column

    @property
    def _cell_naming_it(self) -> Optional[str]:
        """The column ``_column_naming_it`` answers; none when no cell holds its name."""
        cells = self.cells()
        return next((each for each in (*self.naming_columns, *cells) if str(cells.get(each, "")) == self.name), None)

    def change(self, operation: str, arguments: Dict[str, str]) -> NodeChange:
        """The change operation makes on it; saying another name in the cell that names it is its rename, so the log has
        its path follow."""
        if operation == "edit_field" and self._is_named_by(arguments["field"]):
            return super().change("rename", {"name": arguments["text"]})
        return super().change(operation, arguments)

    def _is_named_by(self, field: str) -> bool:
        """Whether the cell of field names it: `example` always does, `name` while it says its name, and the first
        column of a table its story's scenarios share."""
        if self._is_shared:
            return field == self.story_map.opened.naming_column(self.scope, self.name)
        return field == "example" or (field in self.naming_columns and self.row.get(field) == self.name)

    def leave(self) -> None:
        """Take this node, and everything under it, off its story map, without saving it."""
        """An example leaves the examples of its scope; nothing holds its place, and each row of an outline after it that
        its table names by its place, as `example-2`, is called by the place it has now, as a read calls it."""
        self._left_map = self.story_map
        rows = self.scope._own_rows() if self.outline_row else []
        self.scope.examples.drop(self)
        for place, row in enumerate((row for row in rows if row is not self), start=1):
            if row.named_by_its_place:
                self.scope.examples.rename(row, f"example-{place}")
        self.parent = None

    def names_before_edit(self, operation: str, arguments: Dict[str, str]) -> Dict[str, str]:
        """What a story test calls the scenario that runs this row of an outline alone before the edit changes its cells
        or takes it out (*OutlineRuns*), which is how the edit is found there; none for any other example. For a rename,
        also what it calls the scenario of each other row a cell of which links this one, and the words of each step
        that does, by the path of each, since they say its new name after it."""
        run = {_RUN: OutlineRuns.called(self)} if self.outline_row and self.scope.is_outline else {}
        if operation != "rename":
            return run
        linking = self.story_map.opened.parts_linking(self.read_path)
        return {**run, **{f"{_LINKING}{part.read_path}": part.words_in_code if isinstance(part, Step) else OutlineRuns.called(part) for part in linking}}

    def code_edit_written(self, format: str, change: NodeChange) -> bool:
        """Write the examples of the scenario that holds this example over the comment lines its block carries them on
        in each story test of format, the scenario rendered through the format's adapter (``rendered_in_code``);
        whether every block carries them so; and, where a story test writes each row of an outline as a scenario of its
        own, call this row's by its cells now, its steps saying them too (``cell_written``), or take it out
        (*OutlineRuns*). A scenario no story test writes has
        nothing to write. One a story's scenarios share is written on the line the story's block carries them on
        (``Story.examples_written_in_code``); one an epic shares is not written yet, and fails loudly. A rename is also
        written where a step or a cell of another example links it (``_linking_written``)."""
        written = self._own_written(format, change)
        return (change.operation != "rename" or self._linking_written(format, change)) and written

    def _linking_written(self, format: str, change: NodeChange) -> bool:
        """Say its new name in the story tests of format, in each step whose words link it and in each other example a
        cell of which does, as an edit of that step or that cell is written there; whether each was written."""
        written = True
        for part in self.story_map.opened.parts_linking(self.read_path):
            before = change.named_before.get(f"{_LINKING}{part.read_path}")
            if before is None:
                continue
            if isinstance(part, Step):
                said = replace(change, node_path=part.read_path, arguments={"name": part.written_text}, named_before={f"{_GIVEN_KEPT} 1": before})
                written = part.code_edit_written(format, said) and written
                continue
            for column in (each for each, cell in part.row.items() if self.name in str(cell)):
                said = replace(change, node_path=part.read_path, operation="edit_field", arguments={"field": column}, named_before={_RUN: before} if part.outline_row and part.scope.is_outline else {})
                written = part.code_edit_written(format, said) and written
        return written

    def _own_written(self, format: str, change: NodeChange) -> bool:
        """Write its row as it stands after change in each story test of format, as ``code_edit_written`` says."""
        scope = self.scope
        if isinstance(scope, Story):
            return scope.examples_written_in_code(format)
        if not isinstance(scope, Scenario):
            return False
        written = scope.examples_written_in_code(format)
        run = change.named_before.get(_RUN)
        if run and change.operation == "remove":
            return scope.runs_in(format).taken_out(run, change, scope) and written
        if run and change.operation in ("edit_field", "rename"):
            column = change.arguments["field"] if change.operation == "edit_field" else self._column_naming_it()
            return scope.runs_in(format).cell_written(run, self, column) and written
        return written

    @classmethod
    def removal_replayed_in(cls, graph: Any, change: NodeChange, format: str, call: ToolCall) -> bool:
        """Write change, the removal of an example, in format, as graph replays its log: in a story test, on the comment
        lines that carry the rows left of its outline, and with the scenario that ran it taken out, as the removal is
        written at once (``code_edit_written``); in any other format as every node writes a removal."""
        if not Format(format).is_code or change.written_at.cards.get(format) or _RUN not in change.named_before:
            return super().removal_replayed_in(graph, change, format, call)
        outline_path = change.node_path.rpartition("/")[0]
        try:
            outline = Scenario.load(change.file, outline_path, call=call)
        except LookupError:
            # The outline was removed, renamed or moved after its row was: the story test still holds the row's scenario
            # under the outline's name then, and a later change of the log writes the outline's own edit there.
            story = outline_path.rpartition("/")[0]
            graph.reads.open_path(change.practice, story)
            return OutlineRuns(graph, change.practice, format, story).taken_out(change.named_before[_RUN], change)
        written = outline.examples_written_in_code(format)
        return outline.runs_in(format).taken_out(change.named_before[_RUN], change, outline) and written


class Examples(dict):
    """Example name to value. Iterates as a table and each value can be written as code.

    `scope` is the story node these examples belong to. Putting an example in the
    map sets `example.scope` to that node.
    """

    def __init__(self, scope: Optional["StoryNode"] = None) -> None:
        super().__init__()
        self.scope = scope

    def __setitem__(self, name: str, example: "Example | ExampleValue") -> None:
        if not isinstance(example, Example):
            example = Example(str(name), example)
        example.scope = self.scope
        super().__setitem__(name, example)
        if isinstance(self.scope, StoryNode):
            self.scope.attach(example, "examples")

    def rename(self, example: Example, name: str) -> None:
        """Keep example under name, in the place it stood."""
        held = [(name if each is example else key, each) for key, each in self.items()]
        example.name = name
        dict.clear(self)
        dict.update(self, held)

    def drop(self, example: Example) -> None:
        """Hold example no longer."""
        for key in [key for key, each in self.items() if each is example]:
            del self[key]

    def clone(self, scope: Optional["StoryNode"] = None) -> "Examples":
        copied = type(self)(self.scope if scope is None else scope)
        for name, example in self.items():
            copied[name] = example.clone()
        return copied

    def table(self) -> List[Dict[str, str]]:
        records: List[Dict[str, Any]] = []
        columns: List[str] = []
        for example in self.values():
            cells = example.table_cells
            for key in cells:
                if key not in columns:
                    columns.append(key)
            records.append(cells)
        return [
            {column: "" if record.get(column) is None else str(record.get(column, "")) for column in columns}
            for record in records
        ]


@language_adapter(language="typescript")
@agent_toolset
class Increment(StoryNode):
    """A thin slice of the story map: the stories one release delivers. The increment refers to the map's own Story
    objects, which stay under their epics. A story is mostly delivered by one increment; a thin slice may list it in
    several, a simple version first and a fuller one later, and an edit of one of them leaves the others as they are,
    but for the story it gives, which comes off them. An increment that changes
    existing behaviour also names the stories it retires (``retires``): stories an earlier increment delivered, which
    stay on the map as its spine until this increment replaces them."""

    _semantic_type_name = "Increment"
    # Its move of a story only orders the stories it delivers; every story keeps its path under its epic.
    moves_keeping_paths = StoryNode.moves_keeping_paths | {"move_story"}
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    fact_tools = {"stories": "add_story"}
    facts_not_edited = {
        "belongsTo": "an increment sits under its story map, the only one",
        "decomposedInto": "an increment lists stories (stories), it holds no nodes under it",
    }

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type[PersistentNode]:
        """The increment class adapter's format writes."""
        return adapter.increment_class

    @property
    def file_named_by_tools(self) -> str:
        """Its story map's file: its tools open the map, which reads the thin slice it is written in."""
        node = self._graph_node
        if node.practice is None:
            return super().file_named_by_tools
        project = whole_path(node.graph.folder)
        story_map = StoryMapFiles(whole_path(node.practice.reading.in_graph.source_root) / node.source.file, project).nearest()
        return story_map.relative_to(project).as_posix() if story_map is not None else super().file_named_by_tools

    def __init__(self, name: str, sequential_order: int = 0, stories: Optional[List["Story"]] = None) -> None:
        super().__init__(name=name, sequential_order=sequential_order)
        self.parent: Optional["StoryMap"] = None
        self.outcome: str = ""
        self.slicing_notes: str = ""
        self.decision_prompt: str = ""
        self.source: Optional["Source"] = None
        self._stories = ModelReferences(self, "stories")
        self.stories = stories or []
        self.retires: List["Story"] = []

    @property
    @data_field
    def removal_question(self) -> str:
        """The question before its removal says its stories stay, since it only names the stories it delivers, which
        stay under their epics."""
        return f'Delete the increment "{self.name}"? Its stories stay on the map. Are you sure?'

    def _copy_fields(self, original: "Increment", copy_part: CopyPart) -> None:
        """Its fields, delivering the same stories; a map that copies its stories as well hands the copy those."""
        self.sequential_order, self.description_text, self.source = original.sequential_order, original.description_text, original.source
        self.outcome, self.slicing_notes, self.decision_prompt = original.outcome, original.slicing_notes, original.decision_prompt
        self.stories = list(original.stories)
        self.retires = list(original.retires)

    def record(self, recording: StoryRecording, parent: "Node") -> None:
        """Add this increment under parent, the practice's root, at the line of its thin slice that heads it, related to
        each story it delivers (``stories``) and each it retires (``retires``), which stay under their own epics; a
        story the map recorded no node for is left out."""
        file = file_of(self)
        node = recording.add(self, f"stories:Increment:{file}:{self.name}", recording.span_of(self, file))
        recording.graph.edges.link("increments", parent, node)
        for story in self.stories:
            delivered = recording.node_of(story)
            if delivered is not None:
                recording.graph.edges.relate("stories", node, delivered)
        for story in self.retires:
            retired = recording.node_of(story)
            if retired is not None:
                recording.graph.edges.relate("retires", node, retired)

    @property
    @data_field(reference=True)
    def stories(self) -> List["Story"]:
        """The stories it delivers, each sent by its file and identity, since its epic sends it in full."""
        return self._stories

    @stories.setter
    def stories(self, stories: List["Story"]) -> None:
        self._stories.refill(stories)

    @mcp
    @agent_tool
    @persisted
    def add_story(self, story: "Story") -> "StoryMap":
        """Deliver story, a story of the same story map, in this increment, taking it off the increment that delivered
        it before; save the map and return it."""
        found = self.story_map.part_with(story.read_path)
        for increment in self.story_map.increments:
            increment.stories = [each for each in increment.stories if each is not found]
        self.stories = [*self.stories, found]
        return self.story_map.opened.save_delivered(found, self)

    @mcp
    @agent_tool
    @persisted
    def change_story(self, story: "Story", other: "Story") -> "StoryMap":
        """Deliver other in this increment in the place of story, which it delivers, taking other off the increment that
        delivered it before; save the map and return it. Refused with StoryMapEditRefused when this increment does not
        deliver story."""
        found, put = self._delivered(story, "change_story"), self.story_map.part_with(other.read_path)
        given = put if not any(each is put for each in self.stories) else None
        self.stories = [put if each is found else each for each in self.stories if each is not put]
        for increment in self.story_map.increments if given is not None else []:
            if increment is not self:
                increment.stories = [each for each in increment.stories if each is not given]
        return self.story_map.opened.save_stories_ordered(self, given)

    @mcp
    @agent_tool
    @persisted
    def move_story(self, story: "Story", before: str = "") -> "StoryMap":
        """Move story, one this increment delivers, just before the one it delivers at the path before, or last when
        before is empty, in the order its stories are built in; save the map and return it. Refused with
        StoryMapEditRefused for a story it does not deliver."""
        found = self._delivered(story, "move_story")
        rest = [each for each in self.stories if each is not found]
        at = len(rest) if not before else next((place for place, each in enumerate(rest) if each.read_path == before), None)
        if at is None:
            raise StoryMapEditRefused(self, "move_story", f"it delivers no other story at {before}")
        self.stories = [*rest[:at], found, *rest[at:]]
        return self.story_map.opened.save_stories_ordered(self)

    def _delivered(self, story: "Story", operation: str) -> "Story":
        found = next((each for each in self.stories if each.read_path == story.read_path), None)
        if found is None:
            raise StoryMapEditRefused(self, operation, f"it does not deliver {story.name}: a bullet of its thin slice names a story alone or in emphasis before what it says more, `- *{story.name}* (a note)`")
        return found

    def _link_saved(self, relation: str, taken_out: str, put_in: str) -> None:
        out, into = (self.story_map.part_with(LinkText(written).path) if written else None for written in (taken_out, put_in))
        kept = [into if each is out else each for each in self.retires if each is not out or into is not None]
        self.retires = [*kept, *([into] if into is not None and not any(each is into for each in kept) else [])]
        self.story_map.opened.save_retires(self, out, into)

    @mcp
    @agent_tool
    @persisted
    def remove_story(self, story: "Story") -> "StoryMap":
        """Stop delivering story in this increment; the story stays on its story map. Save the map and return it. Refused
        with StoryMapEditRefused for a story it does not deliver."""
        found = self._delivered(story, "remove_story")
        self.stories = [each for each in self.stories if each is not found]
        return self.story_map.opened.save_undelivered(found, self)

    def drawn_in(self, format: str, change: NodeChange) -> bool:
        """Draw the increments again in the drawing of the thin slice in format, when there is one: a story map's own
        drawing draws no increment. A rename keeps the lane and each of its cards where a person placed them, and a
        removal takes them off (``OpenedStoryMap.slice_renamed`` and ``slice_taken_out``)."""
        opened = self.story_map.opened
        if change.operation == "rename":
            opened.slice_renamed(format, _slice_before(change, format), opened.path_now(self))
        elif change.operation == "remove":
            opened.slice_taken_out(format, _slice_before(change, format))
        else:
            opened.slice_drawn_again(format)
        return True

    def written_in_code(self, format: str, change: NodeChange) -> bool:
        """A story test writes no increment, so an increment's edit has nothing to write there."""
        return True


@language_adapter(language="typescript")
@agent_toolset
class Step(CodeHeld):
    _semantic_type_name = "Step"
    is_drawn = False
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    schema_types = ("step", "given", "when", "then", "storyNode")
    fact_tools = {
        "text": "rename", "step_type": "edit_keyword", "actor": "change_actor", "ands": "new_continuation", "decomposedInto": "new_continuation",
        "pairedOn": "screen.set_interaction_pair",
    }
    facts_not_edited = {
        "given.invokes": "derived: read from the code its step test calls", "when.invokes": "derived: read from the code its step test calls",
        "then.invokes": "derived: read from the code its step test calls",
        "given.observes": "derived: read from the examples its text names", "when.observes": "derived: read from the examples its text names",
        "then.observes": "derived: read from the examples its step test checks",
        "description_text": "a step says only what its line says",
        "belongsTo": "a step stays in its scenario: take it out with step.remove and add it to the other with scenario.new_step or step.new_continuation",
    }
    tool_details = {
        "link": "Its words must say the class's name, or the words the link gives, [a full cart](#path), outside a link already, code marks and a column's name; they are underlined and linked to the class's heading in its model document. Where two model documents write a class at one path, name the document too, as [words](../.context/cart-model.md#cart).",
    }
    on_the_thin_slice = False
    # A step is at the path its place among its scenario's steps gives it, `step-2`, which a rename leaves as it was.
    path_names_it = False
    graph_facts = ("keyword", "text", "written_text", "phase", "concepts", "values", "linked_terms", "actor", "continuation", "callees", "body_text", "realization_calls", "realization_nested_calls", "realization")

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type[PersistentNode]:
        """The step class adapter's format writes, held by the scenarios of its maps."""
        return adapter.epic_class.story_class.scenario_class.step_class

    @classmethod
    def loaded_types(cls) -> tuple[str, ...]:
        """A step's tools name a step the knowledge graph holds as the Given, When or Then it is; none is held as a
        plain Step, whose rules each of them carries (``StoriesReading.rule_types``)."""
        return ("Given", "When", "Then")

    def __init__(self, text: str, step_type: "StepType | None" = None, sequential_order: int = 0) -> None:
        """A step saying text, of step_type, at sequential_order. What a format reads about the step beyond that, its
        keyword, the concepts, values and actor its line names, and where it sits, is set on the step afterwards."""
        super().__init__(name=step_name(text) or f"step-{sequential_order}", sequential_order=sequential_order)
        self.text = text
        self.step_type = step_type
        self._keyword = ""
        self._ands = ModelChildren(self, "ands")
        self.concepts: List[str] = []
        self.values: List[str] = []
        self.linked_terms: List[str] = []
        self.actor = ""
        self.source: Optional["Source"] = None
        self.call_graph = CallGraph([])
        self.body = CodeBody()
        # The step a story test writes again, and its file, when markdown writes this step and code gives its body.
        self.code_written: Optional["Step"] = None
        self.code_file = ""
        # The step as each other story test writes it, such as one in another language, each with its file.
        self.other_code: List[Tuple["Step", str]] = []
        # What each line given to it by its kind alone says, where those are other words, by its story test.
        self.said_otherwise: Dict[str, str] = {}

    def _copy_fields(self, original: "Step", copy_part: CopyPart) -> None:
        """Take what original says, with the links its words carry, and was read with, its code, and each step chained
        onto it."""
        self.name, self.text, self.step_type = original.name, original.written_text, original.step_type
        self.sequential_order, self._keyword = original.sequential_order, original._keyword
        self.concepts, self.values = list(original.concepts), list(original.values)
        self.linked_terms = list(original.linked_terms)
        self.actor, self.source = original.actor, original.source
        self.call_graph = CallGraph(getattr(original, "call_graph", None) or [])
        self.code_written, self.code_file = original.code_written, original.code_file
        self.other_code = list(original.other_code)
        self.said_otherwise = dict(original.said_otherwise)
        self.take_code_from(original)
        self.ands = [copy_part(extra, type(self)) for extra in original.ands]

    @property
    def written_text(self) -> str:
        """What the step says with the links to the model its words carry: its text, which holds them as written."""
        return self.text

    @property
    def parts(self) -> List["StoryNode"]:
        return self.ands

    def holding(self, part: "StoryNode") -> List["StoryNode"]:
        return self._ands

    def scenarios_edited(self) -> List["StoryNode"]:
        """The scenario or background it sits in, through the steps it continues: an edit of a step changes which Thens
        answer a When there."""
        owner = self.parent
        while isinstance(owner, Step):
            owner = owner.parent
        return [owner] if owner is not None else []

    _text_data = attribute_data("text", str)

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> "StoryMap":
        """Change what this step says, save its story map, and return it: a step's name is its words, so its line is
        written again through its scenario's render (``OpenedStoryMap.save_step_said``), its keyword and indent kept, in
        the scenarios file and in each story test of a language the session has chosen; ``code_left`` names each story
        test in a language it has not chosen that still says the old words (``story_tests_not_chosen``)."""
        alone, left = self._lines_left_alone([self]), self.story_tests_not_chosen()
        self.text = name
        self.name = step_name(name) or self.name
        opened = self.story_map.opened
        if isinstance(self._held_in, Background):
            return opened.tests_not_chosen_told(self._held_in.save_given_said(self), self, left, "rename")
        alone += self.browser_tests_saying_no_words()
        return opened.tests_not_chosen_told(_told_left_alone(opened.saved_and_told(lambda: opened.save_step_said(self), self.scenarios_edited()), alone), self, left, "rename")

    def browser_tests_saying_no_words(self) -> List[str]:
        """Each place a browser story test gives this step that holds only its code, under the story test, with the step
        for the person to check that code against: what it says is written in no line there, so an edit of its words
        writes nothing there (``_places_saying_no_words``)."""
        opened = self.story_map.opened
        return [
            f"{at.file}\n{at.line}: says no step's words, so CDD writes none there: check its code does this step: {self.keyword} {self.words_in_code}"
            for format in opened.code_formats_written(self)
            for at in self._places_saying_no_words(format)
        ]

    def _places_saying_no_words(self, format: str) -> List[Location]:
        """Each place a browser story test of format gives this step whose block opens with no step call, as in a test
        whose steps are read from its statements (*ScreenSpecFile*): the line its first statement starts on, which says
        none of the step's words. Issue #260: a rename waited there, holding back every later change of the test."""
        return [at for holder, at in self.story_map.opened.code_places_of(self.read_path, format) if is_screen_spec_file(at.file) and not self.opens_at(holder, at)]

    def _refuse_left_in_linked_tests(self, format: str, unsaid: List[Location]) -> None:
        """Refuse its edit, once each other story test took it, where a story test of format its scenario's Test: line
        links was left without its words (*StepLeftInLinkedTests*), so the change waits for graph.synch and the answer
        names that test; a step of a background, which no Test: line links, has none."""
        scenario = self._held_in
        if not isinstance(scenario, Scenario):
            return
        refused = StepLeftInLinkedTests(self, scenario, _step_lines(scenario.steps), format).refused(unsaid)
        if refused is not None:
            self.left_unwritten_in(format, refused.file)
            raise refused

    def story_tests_not_chosen(self) -> List[Tuple[str, str]]:
        """Each story test in a language the session has not chosen that runs this step, which its rename or removal
        leaves as it is (``OpenedStoryMap.story_tests_not_chosen``)."""
        return self.story_map.opened.story_tests_not_chosen(self)

    def _lines_left_alone(self, edited: List["Step"]) -> List[str]:
        """Each line of a story test an edit of edited, itself and the steps chained onto it that go with it, leaves as
        it is, under the story test: one the graph gave it by its kind alone, which says other words (*SaidOtherwise*), those of the scenarios
        a story test writes for the rows of its outline among them (*OutlineRuns* ``said_otherwise``)."""
        outline, opened = self._held_in, self.story_map.opened
        runs = []
        if isinstance(outline, Scenario) and outline.is_outline:
            runs = [each for format in self.formats_active if Format(format).is_code for each in outline.runs_in(format).said_otherwise(outline, edited)]
        return [*opened.lines_said_otherwise(edited), *code_told(runs)]

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: "StoryNode") -> "StoryMap":
        """Move this step, with the And and But lines chained onto it, to just before other, a step of its own scenario;
        save the map and return it. Each link from another practice's file to a path
        the move changed is led to the new path by its holder's own relink (*LinksToMoved*). ``code_left`` names each line of a story test
        left where it is, since it says another step than this one. A step of another scenario is refused with
        StoryMapEditRefused: the code of this step stays with its scenario, so take it out with ``step.remove`` and add it
        there with ``scenario.new_step`` or ``step.new_continuation``."""
        there = self.story_map.part_with(other.read_path)
        if isinstance(there, Step) and there._held_in is not self._held_in:
            raise StoryMapEditRefused(self, "move_before", f"{there.name} is a step of {there._held_in.name}, another scenario: take {self.name} out with step.remove, then add it there with scenario.new_step or step.new_continuation")
        alone = self._lines_left_alone([self, *self.ands])
        return _told_left_alone(super().move_before(other), alone)

    def code_files_in(self, format: str) -> List[Path]:
        """The story tests of format that write it, so that its removal, written once format can, is made in them: none
        whose line for it says other words (*SaidOtherwise*)."""
        files = {place.file for _, place in self.story_map.opened.code_places_of(self.read_path, format)}
        return sorted(Path(self._practice.reading.in_graph.source_root) / file for file in files)

    @mcp
    @agent_tool
    @persisted
    def change_actor(self, actor: str) -> "StoryMap":
        """Have this step name actor as who acts in it: in place of the bold term it names one by, else with actor in bold
        where its words say it first; with none in bold when actor is empty. Save its story map and return it. Refused
        with StoryMapEditRefused when its words name no actor in bold and do not say actor."""
        return self._words_saved("change_actor", lambda terms: terms.with_actor(actor.strip()))

    def _link_saved(self, relation: str, taken_out: str, put_in: str) -> None:
        out, into = self._class_targets(relation, taken_out, put_in)
        link = ModelLinkText(put_in)
        if not put_in:
            self._words_saved("unlink", lambda terms: terms.unlinked(out))
        elif not taken_out:
            self._words_saved("link", lambda terms: terms.linked(link.words_for(into), into))
        else:
            self._words_saved("relink", lambda terms: terms.relinked(out, into, link))

    def _words_saved(self, operation: str, said: Callable[[StepTerms], str]) -> "StoryMap":
        """Save the words said makes of what its line says now as what this step says, as its rename saves them."""
        try:
            words = said(StepTerms(self.written_text))
        except TermNotInStep as missing:
            raise StoryMapEditRefused(self, operation, str(missing)) from missing
        return self.rename(words)

    def _refuse_in_a_background(self, operation: str) -> None:
        """Refuse operation with StoryMapEditRefused on a given of a background, which keeps its place and its keyword."""
        if isinstance(self._held_in, Background):
            raise StoryMapEditRefused(self, operation, "a given of a background keeps its place and its keyword: step.rename says it anew, step.remove takes it out, and background.new_given or step.new_continuation adds one")

    def _refuse_leaving(self) -> None:
        self._refuse_in_a_background("move")

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> "StoryMap":
        """Take this step, with the And and But lines chained onto it, off its scenario or background, in its scenarios
        file and in each story test, the code of the other steps kept; return the story map. Each link from another
        practice's file to a step after it is rewritten to the step's new place. A given's realization block that sets up
        other givens too stays, and ``code_left`` names its lines: take out those that set up this one; it names too
        each line of a story test left as it is, since it says another step than this one. The only given of a
        background is refused with StoryMapEditRefused: background.remove takes the background out."""
        if isinstance(self._held_in, Background):
            return self._held_in.save_given_taken(self)
        taken, alone = self._code_taken(self._code_written_with_it()), self._lines_left_alone([self, *self.ands])
        return _told_left_alone(taken.told_by(super().remove()), alone)

    def _code_written_with_it(self) -> List[Tuple[str, List[Tuple[int, str]]]]:
        """The code people wrote in it, and in the steps chained onto it, in each story test that writes them, in each
        scenario one writes for a row of its outline's Examples table among them, under the story test: what a removal
        takes with it."""
        held = [block for parts in self._code_blocks_of([self]).values() for blocks in parts for block in blocks]
        outline = self._held_in
        if isinstance(outline, Scenario) and outline.is_outline:
            held += [block for format in self.formats_active if Format(format).is_code for block in outline.runs_in(format).blocks_of(outline, self)]
        return _code_written_in(held)

    def edit_description(self, description: str) -> "StoryMap":
        """A step is one line, so no description is kept: refused with StoryMapEditRefused, and no tool offers it."""
        raise StoryMapEditRefused(self, "edit_description", "a step says only what its line says")

    def value_to_edit(self, fact: str) -> Any:
        """Its words as its line writes them, with the links and the actor in bold, which its rename takes."""
        return self.written_text if fact == "text" else super().value_to_edit(fact)

    def choices_of(self, fact: str) -> tuple[str, ...]:
        """The keywords its line can open with where it stands (``keywords_allowed``)."""
        return tuple(self.keywords_allowed) if fact == "keyword" else super().choices_of(fact)

    @property
    @data_field
    def keywords_allowed(self) -> List[str]:
        """Given, When or Then for a step of its scenario; And or But for a line chained onto a step: what its
        ``edit_keyword`` takes, which a page offers it, since another would take it into or out of its chain."""
        return ["And", "But"] if isinstance(self.parent, Step) else ["Given", "When", "Then"]

    @mcp
    @agent_tool
    @persisted
    def edit_keyword(self, keyword: str) -> "StoryMap":
        """Change the keyword this step's line opens with, save its story map, and return it: Given, When or Then for a
        step of its scenario, And or But for a line chained onto a step. A keyword of the other kind is refused with
        StoryMapEditRefused, since it would take the step into, or out of, the chain it stands in."""
        word = keyword.strip().capitalize()
        allowed = self.keywords_allowed
        self._refuse_in_a_background("edit_keyword")
        if word not in allowed:
            raise StoryMapEditRefused(self, "edit_keyword", f"{self.name} takes {', '.join(allowed[:-1])} or {allowed[-1]}, not {word}")
        alone = self._lines_left_alone([self])
        self.keyword = word
        if word in ("Given", "When", "Then"):
            self.step_type = StepType(word.lower())
        alone += self.browser_tests_saying_no_words()
        return _told_left_alone(self.story_map.opened.saved_and_told(lambda: self.story_map.opened.save_step_said(self), self.scenarios_edited()), alone)

    @property
    def body_text(self) -> str:
        """The code its story test gives the step; it saves with the graph, so the step is linked to the operations it
        calls whichever process holds the graph."""
        return self.body.text

    @property
    def code_key(self) -> tuple:
        """What this step says in code: while it still says it, the lines it was read with stand."""
        return (self.keyword, self.text, self.body.text)

    def read_code(self, block: "StoryBlock") -> None:
        """The body of the step block found where this step sits in its file, when that block is this step's call, the
        lines it is written on, from the one its call opens on, wherever the call says the step's words, in the file its
        story names, and the realization its comments open with, as a story file writes it, so a scenarios file written
        from the step holds it again. The body keeps those comments, so code written from the step writes the
        realization once. A step whose text differs keeps none of them."""
        if self.text != block.name:
            return
        self.source = source_at("", block.opening_line + 1, block.line_span[1] + 1)
        self.body = block.body
        realization = block.realization()
        if realization:
            self.call_graph = realization

    @property
    @data_field
    def ands(self) -> List["Step"]:
        """And and But lines on this step, in order."""
        return sorted(self._ands, key=lambda step: step.sequential_order)

    @ands.setter
    def ands(self, ands: List["Step"]) -> None:
        self._ands.refill(ands)

    @property
    def removed_with(self) -> str:
        """The steps chained onto it, which go with it; nothing when none is."""
        return counted(len(self._ands), "step chained onto it", "steps chained onto it") if self._ands else ""

    @property
    def added_with(self) -> Dict[str, str]:
        """Its keyword and text, which its scenario's ``new_step`` takes as its step_type and a step's
        ``new_continuation`` as its keyword."""
        return {"step_type": self.keyword, "keyword": self.keyword, "text": self.text}

    @property
    def keyword(self) -> str:
        """Gherkin keyword on the line, as its line writes it: Given, When, Then, And, or But, which every format writes
        the step with; a story test may write And on a step of its scenario."""
        if self._keyword:
            return self._keyword[0].upper() + self._keyword[1:].lower()
        value = getattr(self.step_type, "value", self.step_type)
        return str(value).capitalize()

    @property
    @data_field(key="keyword")
    def allowed_keyword(self) -> str:
        """The keyword a page shows the step with, always one of its ``keywords_allowed``, which ``edit_keyword``
        takes: its own; for a line written with ``*``, a word it may not open with, or And on a step of its scenario as
        a story test writes it, the keyword it continues: And for a line chained onto a step, the keyword of its type
        for a step of its scenario (seventh judge of card 1fdf43015170, F8)."""
        allowed = self.keywords_allowed
        if self.keyword in allowed:
            return self.keyword
        typed = str(getattr(self.step_type, "value", self.step_type)).capitalize()
        return typed if typed in allowed else allowed[0]

    @keyword.setter
    def keyword(self, word: str) -> None:
        self._keyword = (word or "").strip()

    def continue_with(self, keyword: str, text: str) -> "Step":
        """Chain an And or But line saying text onto this step, of this step's type, after the lines chained onto it
        already, and answer it."""
        continued = type(self)(text, self.step_type, len(self.ands) + 1)
        continued.keyword = keyword
        self.ands = [*self.ands, continued]
        return continued

    @mcp
    @agent_tool
    @persisted
    def new_continuation(self, keyword: str, text: str) -> "StoryMap":
        """Chain an And or But line (keyword) saying text onto this step, after the lines chained onto it already; save
        its story map and return it. Every practice linking its scenario's steps is told (``OpenedStoryMap.saved_and_told``), so a UX
        interaction pairing the When this step answers takes the new line among its Thens."""
        if isinstance(self._held_in, Background):
            return self._held_in.save_given_continued(self, keyword, text)
        alone = [*self.story_map.opened.lines_said_otherwise([self]), *self._held_in.steps_not_continued(self)]
        continued = self.continue_with(keyword, text)
        alone.extend(self._held_in.browser_tests_not_taking(continued))
        return _told_left_alone(self.story_map.opened.saved_and_told(lambda: self.story_map.opened.save_continued(continued), self.scenarios_edited()), alone)

    def code_edit_written(self, format: str, change: NodeChange) -> bool:
        """Write the step's edit in each story test of format that writes it (``_edit_put_in_code``), and, for a step of
        an outline, in the scenario a story test writes for each row of its Examples table (*OutlineRuns*
        ``step_edited``); whether it was written in each. A removal or a move, which a second write would make on the
        step that now stands there, is written in all of them or in none (*WrittenInEvery*)."""
        outline = next((each for each in self.scenarios_edited() if isinstance(each, Scenario) and each.is_outline), None)

        def write() -> bool:
            written = self._edit_put_in_code(format, change)
            return (outline is None or outline.runs_in(format).step_edited(outline, change, self)) and written

        return written_in_every(self.persisted_on, write) if change.operation in ("remove", "move_before") else write()

    @property
    def _not_written(self) -> Dict[str, str]:
        """Those of the background it is a given of, whose owner's block its edits are written on; else its own."""
        return self._held_in._not_written if isinstance(self._held_in, Background) else super()._not_written

    def _edit_put_in_code(self, format: str, change: NodeChange) -> bool:
        """Write the step's edit in each block the story tests of format write it as: what it says (``rename``) or the
        keyword it opens with, the step rendered through the format's adapter (``rendered_in_code``); its block, and
        those of the steps chained onto it, taken out of its scenario (``_taken_out_of_its_scenario``) or moved before the step it
        moved before, its scenario rendered (``moved_in_code``); a step chained onto it put in after the last one, its scenario rendered (``put_in_code``). A step
        no story test writes has nothing to write there."""
        if change.operation in ("rename", "edit_keyword", "change_actor", "link", "unlink", "relink"):
            background = self._held_in
            if isinstance(background, Background):
                said = {"name": background.recorded_name, "given": self._said_before(change), "text": self._said_by(change), "others": givens_said(change, _BESIDE_KEPT) or background.words_beside([self])}
                return BackgroundInCode(background.parent).written(format, "given_said", said)
            SaidOtherwise(self._graph_node).drop_said_before(change.node_name)
            unsaid = self._places_saying_no_words(format)
            written = self.rendered_in_code(self.read_path, format, "step_said", {"keyword": self.keyword, "text": self.words_in_code}, skipping=tuple(at.file for at in unsaid))
            self._refuse_left_in_linked_tests(format, unsaid)
            return written
        if isinstance(self._held_in, Background) and change.operation == "new_continuation":
            return self._held_in.given_written_in_code(format, change.arguments["keyword"].strip().capitalize(), change.arguments["text"].strip(), [*givens_said(change), *givens_said(change, _BESIDE_KEPT)], self._said_before(change))
        if isinstance(self._held_in, Background) and change.operation == "remove":
            return self._held_in.given_taken_in_code(format, change, _step_lines([self]))
        if change.operation == "new_continuation":
            return self._continuation_written_in_code(format, change)
        if change.operation == "remove":
            return self._taken_out_of_its_scenario(format)
        if change.operation == "move_before":
            return self.moved_in_code(format)
        return super().code_edit_written(format, change)

    @property
    def words_in_code(self) -> str:
        """What it says, as a story test in code says it (*markup* ``words_in_code``), without its links."""
        # The markdown of a story map imports the story map's module, which is this one.
        from cdd_guidance.practices.stories.model.markdown.markup import words_in_code

        return words_in_code(self.text)

    def said_in_code(self) -> "Step":
        """A copy of it that says its words as a story test in code does (``words_in_code``)."""
        said = self.clone()
        said.text = self.words_in_code
        return said

    def names_before_edit(self, operation: str, arguments: Dict[str, str]) -> Dict[str, str]:
        """The words of a given of a background as a story test says them before the edit, with those chained onto it and
        those of the background's others (*givens_before*), which a story test written later finds it by."""
        if not isinstance(self._held_in, Background):
            return super().names_before_edit(operation, arguments)
        return {**super().names_before_edit(operation, arguments), **givens_before(_step_lines([self]), self._held_in.words_beside(_step_lines([self])))}

    def _said_by(self, change: NodeChange) -> str:
        """What change has this given of a background say: the words a rename gives, since a change written later, such as
        through ``graph.synch``, may find another given where this one stood."""
        if change.operation != "rename":
            return self.words_in_code
        said = self.clone()
        said.text = change.arguments["name"].strip()
        return said.words_in_code

    def _said_before(self, change: NodeChange) -> SaidGiven:
        """This given of a background as it was said before change."""
        said = givens_said(change)
        return SaidGiven(said[0] if said else self.words_in_code, _given_place(change.node_path))

    def _taken_out_of_its_scenario(self, format: str) -> bool:
        """Take its block, and those of the steps chained onto it, out of each scenario block of format that writes
        them, the scenario rendered with those parts taken out (``parts_taken_out_in_code``), so the blank lines that
        parted them from the other steps, as a shared story file parts its steps' functions, go with them. Whether each
        scenario block held them, a removal having nothing to write when no story test writes it."""
        blocks = [block for held in self._blocks_held(format)[:1] for block in held]
        written = True
        for file in dict.fromkeys(block.file for block in blocks):
            # Each on its own, the last first: a line between two of them may be another step's.
            for line in sorted({block.line for block in blocks if block.file == file}, reverse=True):
                written = self._held_in.parts_taken_out_in_code(format, file, (line, line)) and written
        return written

    @classmethod
    def removal_replayed_in(cls, graph: Any, change: NodeChange, format: str, call: ToolCall) -> bool:
        """Write change, the removal of a step, in format, as graph replays its log: in a story test, its block taken
        out of each story test the change keeps it declared in (``_block_replayed_out``); in any other format as every
        node writes a removal (*PersistentNode*). A story test reads its steps onto the scenarios file's nodes by their
        path, so no node of the story test's own stands at the step's path for ``removed_from_code`` to take out (card
        d5c47813ab39)."""
        if not Format(format).is_code or change.written_at.cards.get(format):
            return super().removal_replayed_in(graph, change, format, call)
        if Background.holds_given_of(graph, change, call):
            return Background.given_replayed_out(graph, change, format, call)
        outline = Scenario.load(change.file, scenario_path_of(change.node_path), call=call)

        def write() -> bool:
            written = all([cls._block_replayed_out(graph, change, format, file, call) for file in change.written_at.code.get(format, [])])
            return (not outline.is_outline or outline.runs_in(format).step_edited(outline, change)) and written

        return written_in_every(graph, write)

    @classmethod
    def written_where_left_in(cls, graph: Any, change: NodeChange, format: str, call: ToolCall) -> List[str]:
        """A change of a step, written in each story test of format behind on it on the step that stood at its place when
        it was made (*StepChangesWaiting*)."""
        return StepChangesWaiting(graph, change, format, call).written()

    @classmethod
    def _block_replayed_out(cls, graph: Any, change: NodeChange, format: str, file: str, call: ToolCall) -> bool:
        """Take the step at the removed step's place among its scenario's steps out of file, a story test of format read
        again, with the steps chained onto it (``parts_taken_out_in_code``); whether it was. The place is the one its
        path gives it, ``step-2``, counted among the steps the scenario's block in file writes
        (``step_chains_written_in_code``), never the step the graph holds at that path now: the scenarios file, read
        without the step, has the next step at its place, and the graph pairs the story test's steps with it by their
        kind. The log writes each format's changes in order, so until format writes the removal, file writes the
        scenario's steps as the scenarios file did when the step was removed. An And or But step removed on its own is
        held by the step it continues, ``step-1/step-2``, and only its own block is taken out, at its place in that
        step's chain (card d38c48929817). A block that has no step there holds the removal already
        (``step_gone_from_code``)."""
        graph.reads.refresh([str(Path(graph.practices.named(change.practice).reading.in_graph.source_root) / file)], checks=False)
        holder_path, _, leaf = change.node_path.rpartition("/")
        holder = StoryMap.load(change.file, call=call).part_with(holder_path)
        if isinstance(holder, Step):
            holder, leaf = holder.parent, f"{holder_path.rpartition('/')[2]}/{leaf}"
        if holder.step_gone_from_code(format, file, leaf):
            return True
        said = cls._said_at(holder, format, file, change.node_name)
        return holder.step_taken_out_in_code(format, file, leaf) if said is None else not said or holder.parts_taken_out_in_code(format, file, (said[0], said[-1]))

    @classmethod
    def _said_at(cls, holder: "StoryNode", format: str, file: str, name: str) -> Optional[List[int]]:
        """The line of the step named name, before it was removed, in holder's block in file, a story test of format,
        that writes more or fewer steps than its scenarios file did, so that a place there is not the step's: the one
        line that says those words, else none, since the others are other steps'. None at all, where both wrote as many,
        each step at its place whatever the story test calls it, or where file writes no block of holder."""
        written = [step for chain in holder.steps_written_in_code(format, file) for step in chain]
        if not written or len(written) == len(_step_lines(holder.steps)) + 1:
            return None
        saying = [step.line for step in written if is_said(name, step.words)]
        return saying if len(saying) == 1 else []

    @classmethod
    def chain_at(cls, scenario: "StoryNode", format: str, file: str, place: int) -> List[int]:
        """The first lines of the step at place among scenario's steps in file and of the steps chained onto it
        (``step_chains_written_in_code``); empty when file writes no step there."""
        chains = scenario.step_chains_written_in_code(format, file)
        return chains[place - 1] if 1 <= place <= len(chains) else []

    def _continuation_written_in_code(self, format: str, change: NodeChange) -> bool:
        """Put the step last chained onto it in each scenario block of format that writes it, just after the block of
        the last step of its chain there, the scenario rendered through the format's adapter, as its scenario puts each
        step a story test lacks at its path (*Scenario* ``steps_put_in_code``)."""
        return self.parent.steps_put_in_code(format, change.arguments["text"])

    @property
    def continuation(self) -> bool:
        """An And or But line continues the clause before it."""
        if self._keyword:
            return self._keyword.casefold() in ("and", "but")
        return self.text.strip().startswith(("And ", "But "))

    @property
    def phase(self) -> str:
        """given, when, or then from the step type; empty when the step has none."""
        return self.step_type.value if self.step_type is not None else ""

    @property
    def callees(self) -> List[str]:
        """The capitalized concepts the step names: the domain classes it reaches."""
        found: List[str] = []
        for concept in self.concepts or []:
            token = concept.strip()
            if token and token[0].isupper() and token not in found:
                found.append(token)
        return found

    @property
    def realization_calls(self) -> List[str]:
        """The calls its realization's call graph names, at every depth, each once and as written (``Cart.addBook(book,
        1)``, ``line = cart.addLine(plan)``); a return line (``<- CartLine``) and a comment are no call. It saves with
        the graph, so the step is linked to the model operations its realization names whichever process holds it."""
        found: List[str] = []
        for entry in self.call_graph:
            if entry.kind in ("call", "out") and entry.text not in found:
                found.append(entry.text)
        return found

    @property
    def realization(self) -> str:
        """Its realization's call graph as the indented block a scenarios file writes under it; empty when it has none.
        It saves with the graph, so a view that shows the realization, such as the story explorer, reads it there."""
        return self.call_graph.block() if self.call_graph else ""

    @property
    def realization_nested_calls(self) -> List[str]:
        """The calls its realization writes under another call, each once and as written: what a domain operation calls
        in turn (``-> Book.reserve(1)``), never a statement of the flow itself. The rule
        repositories-called-only-by-the-flow reads it, since only the flow loads and stores an aggregate."""
        found: List[str] = []
        for entry in self.call_graph:
            nested = entry.kind == "out" or (entry.kind == "call" and entry.depth > 0)
            if nested and entry.text not in found:
                found.append(entry.text)
        return found

    @property
    def recorded_name(self) -> str:
        """`given a cart`: the keyword and the text, which is what a screen and a rule read a step by."""
        return f"{self.keyword.lower()} {self.text}".strip()

    @property
    def recorded_type(self) -> str:
        """Given, When, or Then from the step's phase, else from its keyword; a step with neither is a Step."""
        phase = self.phase or (self.keyword or "").casefold()
        return phase.capitalize() if phase in ("given", "when", "then") else "Step"

    def record(self, recording: StoryRecording, file: str, parent: "Node", owner: str = "") -> None:
        """Add this step under parent, its scenario's or background's node (``steps``) or the step it continues
        (``ands``), then the steps chained onto it; owner names what it sits in for its id, a background by its story
        (``Background.record``), else its scenario as the scenario's own id names it (``_owner_in``)."""
        lines = recording.span_of(self, file, fallback_text=self.text)
        continuations = list(self.ands)
        owner = owner or self._owner_in(recording)
        # Read before the step is added: once on the graph, its parent is the node the graph's tree places it under,
        # which a step read again into a graph already placed has not got yet.
        kind = "ands" if isinstance(self._parent, Step) else "steps"
        node = recording.add(self, self._node_id(lines, owner), lines)
        if self.code_written is not None:
            recording.written_again(node, self.code_written, self.code_file)
            for code, code_file in self.other_code:
                recording.written_again(node, code, code_file)
        for code_file, words in self.said_otherwise.items():
            SaidOtherwise(node).keep(code_file, words)
        recording.graph.edges.link(kind, parent, node)
        for continuation in continuations:
            continuation.record(recording, file, node, owner)

    def _node_id(self, lines: "Source", owner: str) -> str:
        """Its graph id: its kind, file, owner, the scenario or background it sits in, and a checksum of its name, with
        its count among the scenario's steps of the same name when it is not the first, so it keeps the same id in every
        process and while lines are added above it; a UX map refers to a step by this id."""
        return StepId(self.recorded_type, lines.file, owner, self._name_checksum, self._same_named_before()).text

    def _owner_in(self, recording: StoryRecording) -> str:
        """What the step's id names the scenario or background it sits in by: a scenario as its own id names it
        (``StoryRecording.scenario_owner``), a background by its name."""
        held = self._held_in
        if isinstance(held, Scenario):
            return recording.scenario_owner(held, held.parent if isinstance(held.parent, Story) else None)
        return self._scenario_name

    @property
    def _scenario_name(self) -> str:
        """The name of the scenario or background the step sits in, through the steps it continues."""
        return getattr(self._held_in, "name", "") or ""

    @property
    def _held_in(self) -> "StoryNode | None":
        """The scenario or background the step sits in, through the steps it continues, by the parents the map read
        gave them: asking the graph for a recorded step's parent placed every practice's explorer tree, 4 s of a story
        test refreshed on this repository (card 2f5349326f11)."""
        owner = self._parent
        while isinstance(owner, Step):
            owner = owner._parent
        return owner

    def _same_named_before(self) -> int:
        """How many of its scenario's steps before it have its recorded name."""
        count = 0
        for step in _step_lines(list(getattr(self._held_in, "steps", []) or [])):
            if step is self:
                return count
            if step.recorded_name == self.recorded_name and step.recorded_type == self.recorded_type:
                count += 1
        return count

    @property
    def _name_checksum(self) -> int:
        """A checksum of the step's recorded name for its graph id. A checksum, never ``hash``: Python salts ``hash``
        per process, and a step must keep its id in the worker that refreshes the graph and in the server."""
        return StepId.checksum_of(self.recorded_name)


def _step_lines(steps: List["Step"]) -> List["Step"]:
    """steps and every line chained onto each, in the order they are written."""
    return [line for step in steps for line in (step, *_step_lines(step.ands))]


def _place_named(local_name: str) -> int:
    """The place a step's local name gives it among its holder's steps, 2 for ``step-2``; 0 for a name that counts none."""
    counted = local_name.rpartition("-")[2]
    return int(counted) if counted.isdigit() else 0


def _paired_steps(own: List["Step"], again: List["Step"]) -> List[tuple]:
    """Each of own beside the step of again that is its code: the one at its place, when both write as many, as a step's
    path is its place; else the first step of again of its kind (given, when or then) no step has taken, so a line more
    on one side leaves no step without its code. What the steps say never pairs them: a step reworded in either file
    keeps its code."""
    if len(own) == len(again):
        return list(zip(own, again))
    unpaired = list(again)
    paired = {}
    for step in own:
        if id(step) not in paired:
            same_kind = next((code for code in unpaired if code.phase == step.phase), None)
            if same_kind is not None:
                unpaired.remove(same_kind)
                paired[id(step)] = (step, same_kind)
    return [paired[id(step)] for step in own if id(step) in paired]


def _told_left_alone(saved: "StoryMap", alone: List[str]) -> "StoryMap":
    """saved, the map an edit of a step left, its answer naming alone, the lines of its story tests the edit left."""
    return saved.opened.code_left_told(alone) if alone else saved


def _words_told_apart(step: "Step") -> str:
    """What step says, as a scenarios file and a story test are compared: without its links, marks and case, and with
    each placeholder of a row left out, which either names its way."""
    return _without_placeholders(step.words_in_code)


def _steps_key(steps: List["Step"]) -> tuple:
    return tuple(line.code_key for step in steps for line in (step, *step.ands))


def _held_by_all(background: "Background", keys: List[set]) -> bool:
    """Whether background writes something, steps or examples, and every scenario holds a copy of it (each of keys is
    the code keys of one scenario's Backgrounds)."""
    return bool(background.steps or background.examples) and all(background.code_key in each for each in keys)


# The edits of a story's or a scenario's Examples table's columns.
_COLUMN_EDITS = ("new_column", "rename_column", "move_column", "remove_column")


@hosted_only
class Grounded(CodeHeld):
    """A story or a scenario: what a background and an examples table are written under, in its section of a scenarios
    file."""

    # Its move of a column only orders the columns of its Examples table.
    moves_keeping_paths = CodeHeld.moves_keeping_paths | {"move_column"}

    @mcp
    @agent_tool
    @persisted
    def new_column(self, name: str, cells: Optional[Dict[str, str]] = None, before: str = "", table: str = "") -> "StoryMap":
        """Put a column called name in this node's own Examples table, just before the column before, else last, cells
        giving what it says for each example, by the example's name, and every other cell of it empty; save its story
        map and return it. A story's is the table its scenarios share, a Scenario
        Outline's the one its steps run through; table names the heading of its group where the node writes several.
        Each story test that carries its rows carries the column too, and one that writes each row of an outline as a
        scenario of its own calls it by its cells as they then stand. Refused with StoryMapEditRefused when the table
        has a column of that name or holds no example cells names, or an example would be called by another name."""
        return self.story_map.opened.save_section(self, self._column_change("new_column", {"name": name, "cells": cells, "before": before, "table": table}))

    @mcp
    @agent_tool
    @persisted
    def rename_column(self, column: str, name: str, table: str = "") -> "StoryMap":
        """Call column, a column of this node's own Examples table, name; save its story map and return it. Each step of
        a Scenario Outline that takes its value from it, ``<copies>``, names it so too, in its scenarios file and in its
        story tests. Each other line of the scenarios file that still says the old name is told (``text_left``), and
        each line of code people wrote that does (``code_left``), which no tool changes. table and what is refused are
        as for new_column."""
        was, now = column.strip(), name.strip()
        return self._column_told(was, f"{was}, now called {now}", self._column_change("rename_column", {"column": column, "name": name, "table": table}))

    @mcp
    @agent_tool
    @persisted
    def move_column(self, column: str, before: str = "", table: str = "") -> "StoryMap":
        """Move column, a column of this node's own Examples table, with its cells, just before the column before, else
        last; save its story map and return it. It is written in its story tests as new_column is, which says what table
        is. Refused with StoryMapEditRefused when an example would then be called by another name, as when another
        column is moved before the first one, which names the examples a story's scenarios share."""
        return self.story_map.opened.save_section(self, self._column_change("move_column", {"column": column, "before": before, "table": table}))

    @mcp
    @agent_tool
    @persisted
    def remove_column(self, column: str, table: str = "") -> "StoryMap":
        """Take column, with its cells, out of this node's own Examples table; save its story map and return it, telling
        what still says it as rename_column does. It is written in its story tests as new_column is, which says what
        table is. Refused with StoryMapEditRefused when a step of the scenario takes its value from it, when it names
        the examples, when it is the only one, or when a story test writes two rows as scenarios that nothing else
        tells apart."""
        gone = column.strip()
        self._refuse_rows_alike(gone)
        return self._column_told(gone, f"{gone}, taken out", self._column_change("remove_column", {"column": column, "table": table}))

    def refused_before_logging(self, edit: str, arguments: Mapping[str, Any]) -> None:
        """Refuse a column edit of its Examples table (``new_column``, ``rename_column``, ``move_column``,
        ``remove_column``) before it is kept in the change log, when the lines of its scenarios file would not take it
        (``OpenedSections.refused_section_change``), as a column of a name the table has already; nothing for any other
        edit."""
        if edit not in _COLUMN_EDITS:
            return
        if edit == "remove_column":
            self._refuse_rows_alike(str(arguments["column"]).strip())
        self.story_map.opened.refused_section_change(self, self._column_change(edit, arguments))

    def _column_change(self, edit: str, arguments: Mapping[str, Any]) -> Callable[[Any], None]:
        """The change edit, one of ``_COLUMN_EDITS`` called with arguments, makes on the lines its node is written on."""
        table = str(arguments.get("table") or "").strip()
        if edit == "new_column":
            said = {example: str(text) for example, text in (arguments.get("cells") or {}).items()}
            return lambda lines: lines.column_put(table, str(arguments["name"]).strip(), str(arguments.get("before") or "").strip(), said)
        column = str(arguments["column"]).strip()
        if edit == "rename_column":
            return lambda lines: lines.column_renamed(table, column, str(arguments["name"]).strip())
        if edit == "move_column":
            return lambda lines: lines.column_moved(table, column, str(arguments.get("before") or "").strip())
        return lambda lines: lines.column_taken(table, column)

    def _refuse_rows_alike(self, column: str) -> None:
        """Refuse an edit that would leave two rows of it nothing to tell them apart by once column is gone; a story's
        examples are each called by their own name."""

    def _column_told(self, column: str, said: str, edit: Callable[[Any], None]) -> "StoryMap":
        """The map edit, of the lines this node is written on, is saved on, saying what still names column, of which
        said says what became."""
        named: List["ColumnsNamed"] = []

        def edited(lines: Any) -> None:
            edit(lines)
            named.extend(lines.naming(column))

        saved = self.story_map.opened.save_section(self, edited)
        says = re.compile("|".join(rf"\b{re.escape(word)}\b" for word in dict.fromkeys((column, Name(column).snake, Name(column).camel)) if word))
        code = [(file, kept) for file, lines in _code_written_in(self._blocks_run_through(column)) if (kept := [(number, line) for number, line in lines if says.search(line)])]
        return saved.opened.column_told(said, named, code_told(code))

    @property
    def _code_formats_active(self) -> List[str]:
        return [format for format in self.formats_active if Format(format).is_code]

    @abstractmethod
    def _blocks_run_through(self, column: str) -> List["StoryTestBlock"]:
        """The block of each step that may take its value from column, a column of its Examples table, in each story
        test that writes it."""

    def added(self, kind: str, name: str, before: str = "", fields: Optional[Dict[str, Any]] = None) -> "StoryNode":
        """Add a background called name, its givens each a line such as ``Given an empty Cart`` or ``And a Customer``, to
        this node, the only one it starts from, in its scenarios file and in each story test that writes it; answer this
        node. A background its scenarios share, or a scenario's own, is called background. Refused with
        StoryMapEditRefused when it has no given, or the node has a background of its own already, since a read of the
        file takes one for each story and each scenario."""
        if before:
            raise StoryMapEditRefused(self, "new_background", "a background is written after the ones its node holds already")
        said = [_given_in(line, self) for line in (fields or {}).get("givens", [])]
        if not said:
            raise StoryMapEditRefused(self, "new_background", "a background says what is given: name at least one given")
        called = name.strip().lower() if isinstance(self, Scenario) or name.strip().lower() == SHARED_BACKGROUND else name.strip()
        if isinstance(self, Scenario) and called != SHARED_BACKGROUND:
            raise StoryMapEditRefused(self, "new_background", f"a scenario's own background has no name of its own: call it {SHARED_BACKGROUND}")
        shown = next((background for background in self.story_map.opened.grounds_of(self) if background.steps), None)
        if shown is not None:
            raise StoryMapEditRefused(self, "new_background", f"{self.name} already starts from a background called {shown.recorded_name}, and has one at most: add each given to that one with background.new_given")
        self._background_told(self.story_map.opened.save_section(self, lambda lines: lines.background_put(called, said)))
        return self.now()

    def _background_told(self, saved: "StoryMap") -> "StoryMap":
        """saved, the map an edit of this node's background left, its answer naming the story tests that do not run it."""
        files = BackgroundInCode(self).files + (self.story_map.opened.browser_tests_of(self) if isinstance(self, Story) else [])
        return saved.opened.givens_not_run_told(GivensNotRun(self.persisted_on.file_texts, self._source_root, files)) if files else saved

    def background_written_in_code(self, format: str, change: NodeChange) -> bool:
        """Put the background change added first in this node's block in each story test of format
        (*BackgroundInCode*); whether each took it."""
        added = type(self).background_class(change.arguments["name"].strip())
        added.give([_given_in(line, self) for line in json.loads(change.arguments.get("givens") or "[]")])
        return BackgroundInCode(self).written(format, "background_put", {"background": added.said_in_code()})


# What the change log keeps the givens of a background an edit is made on by, ``given 1``, ``given 2``, and those beside
# them, ``beside 1``, each in order.
_GIVEN_KEPT, _BESIDE_KEPT = "given", "beside"


def givens_before(steps: List[Step], beside: Sequence[str] = ()) -> Dict[str, str]:
    """The words of steps, givens of a background, as a story test says them, and those beside them, as the change log
    keeps them (``NodeChange.named_before``)."""
    kept = {f"{_GIVEN_KEPT} {at}": step.words_in_code for at, step in enumerate(steps, start=1)}
    return {**kept, **{f"{_BESIDE_KEPT} {at}": words for at, words in enumerate(beside, start=1)}}


def givens_said(change: NodeChange, kept_as: str = _GIVEN_KEPT) -> List[str]:
    """The words of the givens change was made on, or of those beside them, as it found them, in order; none for a change
    logged before the log kept them."""
    kept = {int(name.rpartition(" ")[2]): words for name, words in change.named_before.items() if re.fullmatch(rf"{kept_as} \d+", name)}
    return [kept[at] for at in sorted(kept)]


def _given_place(path: str) -> Tuple[int, int]:
    """The place of the given at path, ``.../background/step-1/step-2`` for the second chained onto the first."""
    places = [_place_named(part) for part in path[len(scenario_path_of(path)):].strip("/").split("/")]
    return places[0], places[1] if len(places) > 1 else 0


def _background_said(change: NodeChange) -> Dict[str, Any]:
    """The background change took out, as a story test is told it: its name and its givens."""
    return {"name": change.node_name, "givens": [SaidGiven(words) for words in givens_said(change)]}


# What opens a scenario a story test writes once for each row of a list, its name saying the row.
# A browser story test's test called by each row of a loop over an outline's examples, test(`Open by kind | ${row.kind}`.
_TESTED_BY_ROW = re.compile(r"\btest\(\s*`[^`]*\$\{")
_CALLED_BY_ROW = re.compile(r"\bscenario(?:\.\w+)?\(\s*(?:`[^`]*\$\{|f[\"'][^\"']*\{)")


def _code_written_in(blocks: List["StoryTestBlock"]) -> List[Tuple[str, List[Tuple[int, str]]]]:
    """Each story test that writes one of blocks, each a step, beside the code people wrote in them, by its lines'
    numbers there."""
    written: Dict[str, Dict[int, str]] = {}
    for block in blocks:
        written.setdefault(block.file, {}).update({block.line + at: block.text[at] for at in lines_with_code(block.text)})
    return [(file, sorted(lines.items())) for file, lines in written.items()]


@language_adapter(language="typescript")
@agent_toolset
class Background(CodeHeld):
    """The state the scenarios of a story share, or one scenario starts from: its givens, each a step ``step.rename``
    says anew, ``step.new_continuation`` chains an And or a But onto and ``step.remove`` takes out."""

    _semantic_type_name = "Background"
    is_drawn = False
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    fact_tools = {"decomposedInto": "new_given"}
    facts_not_edited = {
        "given": "derived: the Given steps written under it, which step.rename, step.new_continuation and step.remove change",
        "steps": "derived: the Given steps written under it, as its given list holds them",
        "belongsTo": "a background is written under the story or scenario it was added to; add it there instead",
        "sequential_order": "a background stands above the steps or scenarios that start from it",
        "description_text": "a background says only what is given",
        "names": "a background's givens link the classes they name, each by step.link",
    }
    on_the_thin_slice = False
    step_class = Step
    """The step class this format's backgrounds are made of; a background copied into this format makes its steps of
    it."""

    def __init__(self, name: str = "background", sequential_order: int = 1) -> None:
        super().__init__(name=name, sequential_order=sequential_order)
        self._steps = ModelChildren(self, "steps")
        self.examples = Examples(self)

    def holding(self, part: "StoryNode") -> List["StoryNode"]:
        return self._steps

    @property
    def parts(self) -> List["StoryNode"]:
        return list(self.steps)

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> "StoryMap":
        """Rename this background, one its story heads by a name of its own, ``### Story Background: A full cart``, in its
        scenarios file and in each story test; return the story map. The background the scenarios of a story share, and
        one a scenario starts from, have no name to change: refused with StoryMapEditRefused."""
        if self.recorded_name == SHARED_BACKGROUND:
            raise StoryMapEditRefused(self, "rename", "only a background its story heads by a name of its own can be renamed")
        return self._save_in_its_section(lambda lines: lines.renamed(plain_name(name)))

    def edit_description(self, description: str) -> "StoryMap":
        """A background's lines hold only what is given, so no description is kept: refused with StoryMapEditRefused, and
        no tool offers it."""
        raise StoryMapEditRefused(self, "edit_description", "a background says only what is given")

    def move_before(self, other: "StoryNode") -> "StoryMap":
        """A background stands above what starts from it, so nothing moves it: refused with StoryMapEditRefused, and no
        tool offers it."""
        raise StoryMapEditRefused(self, "move_before", "a background stands above the steps or scenarios that start from it")

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> "StoryMap":
        """Take this background, with its givens, off the story or scenario that starts from it, in its scenarios file and
        in each story test; return the story map."""
        givens = _step_lines(self.steps)
        said = [SaidGiven(step.words_in_code, self.place_of(step)) for step in givens]
        taken = self._code_taken(self._code_lost("background_taken", {"name": self.recorded_name, "givens": said}))
        return taken.told_by(self._save_in_its_section(lambda lines: lines.taken()))

    @mcp
    @agent_tool
    @persisted
    def new_given(self, given: str) -> "StoryMap":
        """Add given, a line such as ``Given an open till``, or ``And a Clerk`` for one that continues the last, to this
        background, after the ones it has, in its scenarios file and in each story test, the code of its other givens
        kept; return the story map. Refused with StoryMapEditRefused when it says a When or a Then."""
        return self._given_saved(len(_step_lines(self.steps)) - 1, *_given_in(given, self, "new_given"))

    def save_given_continued(self, given: "Step", keyword: str, text: str) -> "StoryMap":
        """Save an And or a But (keyword) saying text chained onto given, one of its steps or a line chained onto one,
        after the lines chained onto it already."""
        word = keyword.strip().capitalize()
        if word not in ("And", "But"):
            raise StoryMapEditRefused(given, "new_continuation", f"a line that continues a given opens with And or But, not {word}")
        top = self.steps[self.place_of(given)[0] - 1]
        return self._given_saved(_step_lines(self.steps).index(_step_lines([top])[-1]), word, text.strip())

    def _given_saved(self, after: int, keyword: str, text: str) -> "StoryMap":
        return self._save_in_its_section(lambda lines: lines.given_put(after, keyword, text))

    def save_given_taken(self, given: "Step") -> "StoryMap":
        """Save given, one of its steps or a line chained onto one, taken out with what is chained onto it; refused for
        the only given it has."""
        lines, taken = _step_lines(self.steps), _step_lines([given])
        if len(taken) == len(lines):
            raise StoryMapEditRefused(given, "remove", "a background says at least one given, and this is its only one: background.remove takes the background out")
        code = self._code_taken(self._code_of(given))
        left: List[Tuple[int, str]] = []
        saved = self._save_in_its_section(lambda written: left.extend(written.givens_taken(lines.index(given), len(taken))))
        told = code.told_by(saved)
        # The set-up of several givens is one block, so no tool knows which of its lines set up the one taken out.
        return told.opened.code_left_told(code_told([(self.file, left)])) if left else told

    def _code_of(self, given: "Step") -> List[Tuple[str, List[Tuple[int, str]]]]:
        """The code people wrote in given, and in what is chained onto it, in each story test its removal is written in:
        each story test with the lines it loses, by their numbers there."""
        taken = _step_lines([given])
        words = [step.words_in_code for step in taken]
        return self._code_lost("given_taken", self._taking(SaidGiven(words[0], self.place_of(given)), words[1:], self.words_beside(taken)))

    def _code_lost(self, operation: str, arguments: Dict[str, Any]) -> List[Tuple[str, List[Tuple[int, str]]]]:
        """The code people wrote that operation would take out of each story test it is written in, under the story test."""
        return BackgroundInCode(self.parent).code_taken(operation, arguments)

    def place_of(self, given: "Step") -> Tuple[int, int]:
        """The given of its own that given is, or is chained onto, counted from 1, and given's place in its chain, 0 for
        the given itself."""
        top, chain = next((at, chain) for at, step in enumerate(self.steps, start=1) if given in (chain := _step_lines([step])))
        return top, chain.index(given)

    def give(self, givens: List[Tuple[str, str]]) -> None:
        """Take givens, each a keyword and what it says, as the steps it says last, an And or a But chained onto the one
        before it."""
        for keyword, text in givens:
            if keyword == "Given":
                self.steps = [*self.steps, type(self).step_class(text, StepType.GIVEN, len(self.steps) + 1)]
            else:
                self.steps[-1].continue_with(keyword, text)

    @classmethod
    def removal_replayed_in(cls, graph: Any, change: NodeChange, format: str, call: ToolCall) -> bool:
        """Write change, the removal of a background, in format, as graph replays its log: in a story test, its block
        taken out of the story's or the scenario's that starts from it (``rendered_in_code``), wherever later changes
        left that one; in any other format as every node writes a removal. A story test's background is held on the
        scenarios file's node, so the change keeps no place in code for ``removed_from_code``."""
        if not Format(format).is_code or change.written_at.cards.get(format):
            return super().removal_replayed_in(graph, change, format, call)
        owner = cls._part_since(graph, change, change.node_path.rpartition("/")[0], call)
        return owner is None or BackgroundInCode(owner).written(format, "background_taken", _background_said(change))

    @classmethod
    def holds_given_of(cls, graph: Any, change: NodeChange, call: ToolCall) -> bool:
        """Whether change is of a given of a background: one its story heads by a name, or one called background."""
        holder = scenario_path_of(change.node_path)
        return holder.rpartition("/")[2] == SHARED_BACKGROUND or isinstance(cls._part_since(graph, change, holder, call), cls)

    @classmethod
    def given_replayed_out(cls, graph: Any, change: NodeChange, format: str, call: ToolCall) -> bool:
        """Write change, the removal of a given, in each story test of format that writes its background; one whose
        background was taken out later goes with it."""
        holder = scenario_path_of(change.node_path)
        background = cls._part_since(graph, change, holder, call)
        return background is None or background.given_taken_in_code(format, change)

    @staticmethod
    def _part_since(graph: Any, change: NodeChange, path: str, call: ToolCall) -> "StoryNode | None":
        """The part that stood at path when change was made, where later changes left it; none once one removed it."""
        now = graph.where_since(path, change.file, change.position)
        if now is None:
            return None
        graph.reads.open_path(change.practice, now[0])
        return StoryMap.load(now[1], call=call).part_with(now[0])

    @property
    def _not_written(self) -> Dict[str, str]:
        """Those of its owner, whose block its edits are written on."""
        return self.parent._not_written

    def said_in_code(self) -> "Background":
        """A copy of it whose givens say their words as a story test in code does, without their links."""
        said = self.clone()
        for step in _step_lines(said.steps):
            step.text = step.words_in_code
        return said

    def names_before_edit(self, operation: str, arguments: Dict[str, str]) -> Dict[str, str]:
        """The words of its givens as a story test says them before the edit (*givens_before*), which a story test
        written later finds it by."""
        return {**super().names_before_edit(operation, arguments), **givens_before(_step_lines(self.steps))}

    def words_beside(self, given: Sequence["Step"]) -> List[str]:
        """What its givens say in a story test, given left out."""
        return [step.words_in_code for step in _step_lines(self.steps) if step not in given]

    def given_written_in_code(self, format: str, keyword: str, text: str, others: Sequence[str], onto: Optional[SaidGiven] = None) -> bool:
        """Put a given saying text in it in each story test of format that writes it (``rendered_in_code``): a Given
        after the others, an And or a But after the chain of onto, the last given when none is named; whether each took
        it. others are what its givens said before."""
        if keyword != "Given" and onto is None:
            last = [step for step in self.steps if step.words_in_code != text or len(self.steps) == 1][-1]
            onto = SaidGiven(last.words_in_code, (self.steps.index(last) + 1, 0))
        written = type(self)(self.recorded_name)
        written.give([("Given", text)] if keyword == "Given" else [("Given", "what it continues"), (keyword, text)])
        return BackgroundInCode(self.parent).written(format, "given_put", {"name": self.recorded_name, "background": written.said_in_code(), "onto": onto if keyword != "Given" else None, "others": list(others) or self.words_beside([])})

    def given_taken_in_code(self, format: str, change: NodeChange, taken: Sequence["Step"] = ()) -> bool:
        """Take the given change removed, with what was chained onto it, out of it in each story test of format that
        writes it, taken those of its givens it still holds that go; whether each did."""
        said = givens_said(change)
        return BackgroundInCode(self.parent).written(format, "given_taken", self._taking(SaidGiven(said[0] if said else change.node_name, _given_place(change.node_path)), said[1:], self.words_beside(taken)))

    def _taking(self, given: SaidGiven, chained: List[str], kept: List[str]) -> Dict[str, Any]:
        return {"name": self.recorded_name, "given": given, "chained": chained, "kept": kept}

    def save_given_said(self, given: "Step") -> "StoryMap":
        """Save what given, one of its steps or a line chained onto one, now says."""
        at = _step_lines(self.steps).index(given)
        return self._save_in_its_section(lambda lines: lines.given_said(at, given.text))

    def _save_in_its_section(self, change: Callable[[Any], None]) -> "StoryMap":
        """Save change, an edit of the lines its scenarios file writes it on (*BackgroundLines*)."""
        owner, opened = self.parent, self.story_map.opened
        return owner._background_told(opened.save_section(owner, lambda lines: change(lines.background_at(opened.line_of_background(self)))))

    def code_edit_written(self, format: str, change: NodeChange) -> bool:
        """Write the background's edit in the block of its story or scenario in each story test of format: taken out, or
        called by its new name, or given one more (``rendered_in_code``)."""
        if change.operation == "remove":
            return BackgroundInCode(self.parent).written(format, "background_taken", _background_said(change))
        if change.operation == "new_given":
            return self.given_written_in_code(format, *_given_in(change.arguments["given"], self, "new_given"), givens_said(change))
        if change.operation == "rename":
            # A story test names a background by what it starts, not by its heading, so its name is written nowhere there.
            return True
        return super().code_edit_written(format, change)

    def _copy_fields(self, original: "Background", copy_part: CopyPart) -> None:
        self.sequential_order = original.sequential_order
        self.source = original.source
        self.steps = [copy_part(step, type(self).step_class) for step in original.steps]
        self.examples = original.examples.clone(self)
        self.take_code_from(original)

    @property
    def steps(self) -> List["Step"]:
        return sorted(self._steps, key=lambda step: step.sequential_order)

    @steps.setter
    def steps(self, steps: List["Step"]) -> None:
        self._steps.refill(steps)

    @property
    def code_key(self) -> tuple:
        return (self.name, _steps_key(self.steps))

    @property
    def recorded_name(self) -> str:
        return self.name or "background"

    def record(self, recording: StoryRecording, file: str, parent: "Node", owner: str = "") -> None:
        """Add this background under parent, its story's node or, for one a scenario alone starts from, that scenario's,
        owner then naming its story too, then its steps. The examples its table holds are its
        story's, recorded under the story (``Story.record``). Its id, and its steps', name the node it is recorded
        under (``Record Pass/background``), so each story's Background is a node of its own, at ``<story>/background``:
        a story's shared Background is copied to each of its scenarios, so the story it belongs to is the node it is
        recorded under, never a parent of its own."""
        owned = f"{owner or parent.name}/{self.recorded_name}"
        lines = recording.background_span(self, file)
        recording.place(self, lines)
        self.load_map_facts()
        node = recording.add(self, f"stories:Background:{file}:{owned}", lines)
        recording.graph.edges.link("background", parent, node)
        for step in self.steps:
            step.record(recording, file, node, owned)


class StepType(str, Enum):
    """Given, When, or Then. A step's list is this type."""

    GIVEN = "given"
    WHEN = "when"
    THEN = "then"


# The words a line chained onto a step opens with: a scenario given one adds it to its last step (Scenario.new_step).
CONTINUATION_KEYWORDS = ("and", "but")


@language_adapter(language="typescript")
@agent_toolset
class Scenario(Grounded):
    """Behaviour walk-through under a story.

    Tree children: Background, Step, Example.
    """

    _semantic_type_name = "Scenario"
    is_drawn = False
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    fact_tools = {"decomposedInto": "new_step", "shownOn": "screen.link", "is_outline": "make_outline"}
    facts_not_edited = {
        "invokes": "derived: the union of its steps' invokes",
        "specifiedBy": "a spec's observation writes the link to the scenario it specifies, in the spec's file: observation.link changes it",
    }
    editable_fields = {"note": str}
    child_kinds = {"Background": {"givens": Needed(list)}}
    # Each step type a person adds by its text alone, through new_step, which is written by hand: a Given, When or Then,
    # and an And or But, which new_step chains onto the scenario's last step.
    child_added_by = {word.title(): AddedBy("new_step", "text", step_type=word) for word in [*(kind.value for kind in StepType), *CONTINUATION_KEYWORDS]}
    # The name a step of any type takes when the person types none (*NodeKind*).
    child_new_names = {word.title(): "New step" for word in [*(kind.value for kind in StepType), *CONTINUATION_KEYWORDS]}
    # Its move_under is its own, written by hand, so no tool is made for it (*DeclaredTools*).
    movable_under = ("Story",)
    tool_details = {
        "edit_field": "The note is what is quoted after the scenario's steps, such as that it was asked for and is not built yet; empty text takes it out.",
        "new_background": "Each given is the line it is written as, such as Given an empty Cart, or And a Customer for one that continues it. A scenario's own background is called background.",
    }
    on_the_thin_slice = False
    step_class = Step
    background_class = Background
    """The step and background classes this format's scenarios are made of; a scenario copied into this format makes
    its parts of them."""
    example_class = Example
    """The example class this format's scenarios hold."""

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type[PersistentNode]:
        """The scenario class adapter's format writes, held by the stories of its maps."""
        return adapter.epic_class.story_class.scenario_class

    def __init__(self, name: str = "", sequential_order: int = 0) -> None:
        super().__init__(name=name, sequential_order=sequential_order)
        self._backgrounds = ModelChildren(self, "background")
        self._steps = ModelChildren(self, "steps")
        self.examples = Examples(self)
        self.is_outline: bool = False
        # What a person quotes after its steps about the scenario itself, such as that it is asked for and not built.
        self.note = ""
        self.evidence: List[str] = []
        self.source: Optional["Source"] = None
        # The scenario a story test writes again, and its file, when markdown writes this one and code gives its bodies.
        self.code_written: Optional["Scenario"] = None
        self.code_file = ""
        # The scenario as each other story test writes it, such as one in another language, each with its file.
        self.other_code: List[Tuple["Scenario", str]] = []
        # What each step says whose line in a story test says another step, by the story test.
        self.other_steps: Dict[str, List[str]] = {}

    def _copy_fields(self, original: "Scenario", copy_part: CopyPart) -> None:
        self.sequential_order, self.is_outline, self.note = original.sequential_order, original.is_outline, original.note
        self.description_text = original.description_text
        self.evidence, self.source = list(original.evidence), original.source
        self.code_written, self.code_file = original.code_written, original.code_file
        self.other_code = list(original.other_code)
        self.other_steps = {file: list(steps) for file, steps in original.other_steps.items()}
        self.backgrounds = [copy_part(background, type(self).background_class) for background in original.backgrounds]
        self.steps = [copy_part(step, type(self).step_class) for step in original.steps]
        self.examples = original.examples.clone(self)
        self.take_code_from(original)

    @property
    def backgrounds(self) -> List[Background]:
        return self._backgrounds

    @backgrounds.setter
    def backgrounds(self, backgrounds: List[Background]) -> None:
        self._backgrounds.refill(backgrounds)

    @property
    @data_field
    def steps(self) -> List[Step]:
        return self._steps

    @steps.setter
    def steps(self, steps: List[Step]) -> None:
        self._steps.refill(steps)

    @property
    @data_field(key="examples")
    def example_rows(self) -> List[Example]:
        """Its examples, a row each, in the order its table gives them; each is edited through its own tools."""
        return list(self.examples.values())

    @property
    def removed_with(self) -> str:
        """Its steps and its examples, which go with it."""
        return listed([counted(len(self.steps), "step", "steps"), counted(len(self.examples), "example", "examples")])

    @property
    def parts(self) -> List["StoryNode"]:
        return [*self.steps, *self.examples.values()]

    def holding(self, part: "StoryNode") -> List["StoryNode"]:
        return self._steps

    @mcp
    @agent_tool
    @persisted
    def new_step(self, step_type: str, text: str) -> "StoryMap":
        """Add a step saying text, of step_type (given, when, then, and or but, in any case), after this scenario's
        steps; save its story map and return it. A step of the type its last step has continues that step: it is chained
        onto it as an And, as ``Step.new_continuation`` chains one, so a second Given or Then is never written with its
        keyword again (the scenarios' ``and-chaining`` rule). An And or But is chained onto the last step the same way,
        and is a Given while the scenario has no step, so a page offering every keyword decides none of this (card
        1fdf43015170, F8). Any other step_type is refused with StoryMapEditRefused. Every practice linking the scenario's steps is told (``OpenedStoryMap.saved_and_told``), so a UX interaction
        pairing the When a new Then answers takes it among its Thens."""
        word = step_type.strip().lower()
        if word in CONTINUATION_KEYWORDS and self.steps:
            return self.steps[-1].new_continuation(word.capitalize(), text)
        if word not in [kind.value for kind in StepType] + list(CONTINUATION_KEYWORDS):
            raise StoryMapEditRefused(self, "new_step", f"a step is a Given, When, Then, And or But, not {step_type}")
        kind = StepType.GIVEN if word in CONTINUATION_KEYWORDS else StepType(word)
        if self.steps and self.steps[-1].step_type == kind:
            return self.steps[-1].new_continuation("And", text)
        added = type(self).step_class(text, kind, len(self.steps) + 1)
        self.steps.append(added)
        left = self.browser_tests_not_taking(added)
        return _told_left_alone(self.story_map.opened.saved_and_told(lambda: self.story_map.opened.save_added(added, self), [self]), left)

    @mcp
    @agent_tool
    @persisted
    def make_outline(self) -> "StoryMap":
        """Make this scenario a Scenario Outline, whose steps run once for each row of its Examples table, which
        ``new_example`` adds; save its story map and return it. Only its heading is written: its steps, their lines and
        their paths stay as they are, so every link to a step still finds it. A scenario that is an outline already is
        refused with StoryMapEditRefused."""
        if self.is_outline:
            raise StoryMapEditRefused(self, "make_outline", f"{self.name} is a Scenario Outline already")
        self.is_outline = True
        return self.story_map.opened.save_made_outline(self)

    @mcp
    @agent_tool
    @persisted
    def new_example(self, cells: Dict[str, str], name: str = "") -> "StoryMap":
        """Add a row to this Scenario Outline's Examples table, cells giving the text of each column; save its story map
        and return it. Its first row writes the table under an Examples heading, its columns those cells names, in that
        order, and the row named name in an example column put first, or by its place, as `example-1`, when name is
        empty. A later row takes the table's columns: a column cells does not name is left empty, and one the table
        does not have is refused. A table that names each row in a column of its own, such as `example`, takes the
        row's name there from name, or from cells; one that names its rows by their place refuses a name. Refused with
        StoryMapEditRefused for a scenario that is not an outline, or a name another of its rows has."""
        if not self.is_outline:
            raise StoryMapEditRefused(self, "new_example", f"{self.name} is not a Scenario Outline, whose rows run through its steps: make it one first (scenario.make_outline)")
        row, named = self._example_row(dict(cells), name.strip())
        if named in self.examples:
            raise StoryMapEditRefused(self, "new_example", f"{self.name} already has a row called {named}")
        added = Example(named, row)
        added.sequential_order = len(self.examples) + 1
        self.examples[named] = added
        return _told_left_alone(self.story_map.opened.save_example_added(self, added), self.browser_tests_left_without(added))

    @mcp
    @agent_tool
    @persisted
    def make_plain(self) -> "StoryMap":
        """Make this Scenario Outline a plain scenario again, whose steps run once; save its story map and return it.
        Its heading is written, and its Examples heading and tables, which hold no row by now, are taken out. Each line
        that still names a column of them is told (``text_left``), with the code people wrote in those steps and what
        runs the scenario once for each row in its story tests (``code_left``), and each story test that does not hold
        the scenario, as when it wrote the rows as scenarios of their own (``scenarios_left``). Refused with
        StoryMapEditRefused for a scenario that is no outline, and for one whose Examples table holds a row: the steps
        would no longer run through it, so remove each example first."""
        if not self.is_outline:
            raise StoryMapEditRefused(self, "make_plain", f"{self.name} is no Scenario Outline")
        if self._own_rows():
            raise StoryMapEditRefused(self, "make_plain", f"{self.name} runs through {len(self._own_rows())} examples: remove them first (example.remove)")
        named: List["ColumnsNamed"] = []
        saved = self.story_map.opened.save_section(self, lambda lines: named.extend(lines.made_plain()))
        return saved.opened.made_plain_told(self, named, code_told(self._code_of_rows({column for each in named for column in each.columns})), self._story_tests_without_it())

    def _code_of_rows(self, columns: Set[str]) -> List[Tuple[str, List[Tuple[int, str]]]]:
        """What its story tests still write for the rows of its Examples table, once those are gone: the lines that open
        a scenario called by each row in turn, and the code people wrote in each step that names one of columns."""
        opened, lines = self.story_map.opened, {}
        steps = [each for step in self.steps for each in (step, *step.ands) if columns & columns_named(each.text)]
        for format in self._code_formats_active:
            for block in opened.story_test_blocks(self.read_path, format):
                text = "\n".join(block.text)
                if called := _CALLED_BY_ROW.search(text):
                    # A call a formatter wrapped says its name on a line of its own.
                    said = range(text.count("\n", 0, called.start()), text.count("\n", 0, called.end()) + 1)
                    lines.setdefault(block.file, {}).update({block.line + at: block.text[at] for at in said})
            for file, written in _code_written_in([block for step in steps for block in opened.story_test_blocks(step.read_path, format)]):
                lines.setdefault(file, {}).update(written)
        return [(file, sorted(written.items())) for file, written in lines.items()]

    def _story_tests_without_it(self) -> List[str]:
        """Each story test that writes its story in a format no story test holds this scenario in, its ``Test:`` line
        naming none in another language."""
        opened = self.story_map.opened
        lacking = [format for format in self._code_formats_active if not self.tested_apart_from(format) and not opened.code_places_of(self.read_path, format)]
        return list(dict.fromkeys(place.file for format in lacking for _, place in opened.code_places_of(self.read_path.rpartition("/")[0], format)))

    def _blocks_run_through(self, column: str) -> List["StoryTestBlock"]:
        """Each of its steps in each story test, those of the scenario each row is written as among them."""
        opened, blocks = self.story_map.opened, []
        for format in self._code_formats_active:
            rows = [example for example in self._own_rows() if example.outline_row] if self.is_outline else []
            for scenario in (self, *map(self.runs_in(format).scenario_of, rows)):
                blocks += [block for step in scenario.steps for each in (step, *step.ands) for block in opened.story_test_blocks(each.read_path, format)]
        return blocks

    def _refuse_rows_alike(self, column: str) -> None:
        """Refused where a story test writes each row as a scenario of its own, called by the row's cells."""
        told_apart = [tuple(cell for name, cell in example.cells().items() if name != column) for example in self._own_rows()]
        alike = next((example.name for at, example in enumerate(self._own_rows()) if told_apart[at] in told_apart[:at]), None)
        if alike and any(self.runs_in(format).of(self.name) for format in self._code_formats_active):
            raise StoryMapEditRefused(self, "remove_column", f"its story tests write each row as a scenario called by its cells, and nothing but {column} tells {alike} from another row")

    def names_before_edit(self, operation: str, arguments: Dict[str, str]) -> Dict[str, str]:
        """What a story test calls the scenario that runs each row alone before an edit of the columns of its table."""
        if operation not in _COLUMN_EDITS or not self.is_outline:
            return super().names_before_edit(operation, arguments)
        return {f"{_RUN_OF}{row}": called for row, called in OutlineRuns.called_by_row(self).items()}

    def _columns_written_in_code(self, format: str, change: NodeChange) -> bool:
        """Write its rows, as an edit of its table's columns leaves them, in each story test of format: on the comment
        lines that carry them, in each step and each given of its own Background that names the column a rename gave
        its name, and in the name of each scenario a row is written as (*OutlineRuns* ``columns_written``); whether each was written."""
        before = {name[len(_RUN_OF):]: called for name, called in change.named_before.items() if name.startswith(_RUN_OF)}
        runs = self.runs_in(format).columns_written(before, self) if self.is_outline else True
        saying = [each for step in self.steps for each in (step, *step.ands) if change.operation == "rename_column" and columns_named(each.text)]
        said = [step.rendered_in_code(step.read_path, format, "step_said", {"keyword": step.keyword, "text": step.words_in_code}) for step in saying]
        if change.operation == "rename_column":
            said.append(BackgroundInCode(self).column_written(format, change.arguments["column"].strip(), change.arguments["name"].strip()))
        return all([not self._own_rows() or self.examples_written_in_code(format), runs, *said])

    def _field_saved(self, field: str, value: Any) -> None:
        self.story_map.opened.save_section(self, lambda lines: lines.note_written(value))

    def own_backgrounds(self) -> List[Background]:
        """The backgrounds it alone starts from: those written under its own heading, where the one its story's scenarios
        share, which the reader gives each of them, is written above it. On a story map drawn from the graph, where a
        node's path says what holds it, those whose path is under its own."""
        if self.read_path:
            return [each for each in self.backgrounds if each.steps and each.read_path.startswith(f"{self.read_path}/")]
        if self.source is None:
            return []
        return [each for each in self.backgrounds if each.steps and each.source is not None and each.source.file == self.source.file and each.source.start_line > self.source.start_line]

    def _example_row(self, cells: Dict[str, str], name: str) -> Tuple[Dict[str, str], str]:
        """The row a new example of cells writes under this outline's Examples table, and the name it is kept under:
        under the table's columns once it has rows, its name in the column that names each row, else by its place."""
        columns = self._example_columns()
        if not columns:
            return ({"example": name, **cells} if name else cells), name or f"example-{len(self._own_rows()) + 1}"
        unknown = [column for column in cells if column not in columns]
        if unknown:
            raise StoryMapEditRefused(self, "new_example", f"the Examples table of {self.name} has no column {', '.join(unknown)}; its columns are {', '.join(columns)}")
        row = {column: cells.get(column, "") for column in columns}
        naming = next((column for column in Example.naming_columns if column in columns), None)
        if naming is None:
            if name:
                raise StoryMapEditRefused(self, "new_example", f"the Examples table of {self.name} names its rows by their place, so a row takes no name")
            return row, f"example-{len(self._own_rows()) + 1}"
        row[naming] = name or row[naming]
        if not row[naming]:
            raise StoryMapEditRefused(self, "new_example", f"the Examples table of {self.name} names each row in its {naming} column: give the row a name")
        return row, row[naming]

    def _own_rows(self) -> List["Example"]:
        """The rows of its own Examples table: every example it holds but a fixture a code story test takes from its
        examples module (``Example.is_fixture``), whose fields are no columns of the table."""
        return [example for example in self.examples.values() if not example.is_fixture]

    def _example_columns(self) -> List[str]:
        """The columns of its own Examples table, as its first row writes them, the heading of a group left out; none
        when it has no row of its own."""
        first = next(iter(self._own_rows()), None)
        if first is None:
            return []
        if isinstance(first.value, str):
            return ["example"]
        return [column for column in first.cells() if column != "group"]

    def code_edit_written(self, format: str, change: NodeChange) -> bool:
        """Write the scenario's edit in each block the story tests of format write it as: its name, the scenario
        rendered through the format's adapter (``rendered_in_code``); a step added put in after its last step
        (``put_in_code``); its block taken out the same way (``taken_out_of_code``), or moved before the scenario it
        moved before, its story rendered (``moved_in_code``); a row added to its Examples table, or its making an outline
        once it has rows, written on its examples comment lines (``examples_written_in_code``). A scenario no story test
        writes has nothing to write there."""
        opened = self.story_map.opened
        if change.operation == "rename":
            return self.name_written_in_code(format, change)
        if change.operation == "new_step":
            return self.steps_put_in_code(format, change.arguments["text"]) and (not self.is_outline or self.runs_in(format).step_edited(self, change))
        if change.operation == "remove":
            blocks = [block for held in self._blocks_held(format)[:1] for block in held]
            files = {block.file for block in blocks}
            for block in blocks:
                # A block held at a name from before a rename is listed at that name, under the scenario's story.
                held_as = f"{change.node_path.rpartition('/')[0]}/{block.node.path.rpartition('/')[2]}"
                opened.story_names_in(format).replayed_as(block.file, held_as, "")
            taken_out = self.taken_out_of_code(blocks)
            if self.is_outline:
                # The scenarios its rows were written as are in no scenarios file, so only a read of the code drops them.
                opened.story_tests_read_again(files)
            return taken_out
        if change.operation in ("move_before", "move_under"):
            before = str(change.arguments.get("other", ""))
            if before and before.rpartition("/")[0] == change.node_path.rpartition("/")[0]:
                return self.moved_in_code(format)
            return self._moved_to_story_in_code(format, change, before)
        if change.operation == "make_outline":
            return not self._own_rows() or self.examples_written_in_code(format)
        if change.operation in _COLUMN_EDITS:
            return self._columns_written_in_code(format, change)
        if change.operation in ("new_example", "make_plain"):
            return self.examples_written_in_code(format) and self.parent.runs_lacking_put_in_code(self, format)
        if change.operation == "new_background":
            return self.background_written_in_code(format, change)
        if change.operation == "edit_field":
            # A story test writes no note about its scenario.
            return True
        return super().code_edit_written(format, change)

    def _moved_to_story_in_code(self, format: str, change: NodeChange, before: str) -> bool:
        """Move its block in each story test of format into the story change, a move, took it to, just before the
        scenario then at before (``OpenedStoryMap.scenario_moved_in_code``); whether it could. A move replayed once a
        later change renamed the scenario, or moved it on, is written where and as it is now."""
        story = (before or f"{change.arguments.get('parent', '')}/").rpartition("/")[0]
        if self.read_path != change.node_path:
            story = self.read_path.rpartition("/")[0]
        moved = f"{story}/{change.node_path.rpartition('/')[2]}"
        try:
            self.story_map.opened.scenario_moved_in_code(change.node_name or self.name, (change.node_path, moved), before, format)
        except StoryTestLeft as left:
            self.left_unwritten_in(format, left.file)
            raise
        return change.node_name in ("", self.name) or self.name_written_in_code(format, replace(change, node_path=moved))

    @classmethod
    def written_where_left_in(cls, graph: Any, change: NodeChange, format: str, call: ToolCall) -> List[str]:
        """A step added to a scenario, written in each story test of format behind on it after the steps it then had
        (*StepChangesWaiting*); no other change of a scenario."""
        return StepChangesWaiting(graph, change, format, call).written() if change.operation == "new_step" else []

    def name_written_in_code(self, format: str, change: NodeChange) -> bool:
        """Write the scenario's name, which change, its rename, gave it, in each story test of format that writes it, in
        the lists beside them that name it, and in the scenario each row of an outline is written as; whether each was
        written. A story test read with the old name in it, as when the rename is replayed from the change log, holds
        the scenario at the path that name gives it (*StoryNamesInCode* ``scenario_left_at``): it is written there, and
        read again."""
        opened = self.story_map.opened
        left = opened.story_names_in(format).scenario_left_at(self, change.node_path.rpartition("/")[2])
        path = left or opened.path_now(self)
        files = [place.file for _, place in opened.code_places_of(path, format)]
        story = path.rpartition("/")[0]
        self._replayed_as(files, format, f"{story}/{change.node_path.rpartition('/')[2]}", f"{story}/{Name(self.name).title_slug}")
        self.runs_in(format).outline_renamed(change.node_name, self.name)
        written = self.rendered_in_code(path, format, "rename", {"name": self.name})
        if left:
            root = Path(self.persisted_on.practices.named(change.practice).reading.in_graph.source_root)
            self.persisted_on.reads.refresh([str(root / file) for file in dict.fromkeys(files)], checks=False)
        return written

    def _replayed_as(self, files: Iterable[str], format: str, old: str, new: str) -> None:
        """Have the lists that name this scenario at the path old beside each of files, its story tests of format, name
        it at the path new, or no more when new is empty (*StoryNamesInCode* ``replayed_as``)."""
        for file in dict.fromkeys(files):
            self.story_map.opened.story_names_in(format).replayed_as(file, old, new)

    @classmethod
    def removed_from_code(cls, graph: Any, change: NodeChange, format: str) -> bool:
        """Take the scenario change removed out of each story test of format that declared it, as every node
        (*PersistentNode*), and first out of each list beside it that names the scenario (*StoryNamesInCode*
        ``replayed_as``)."""
        for file in change.written_at.code.get(format, []):
            StoryNamesInCode(graph, graph.practices.named(change.practice), format).replayed_as(file, change.node_path, "")
        story = change.node_path.rpartition("/")[0]
        # A graph opened by names has read no story test of the story yet, and would find none of its rows' scenarios.
        graph.reads.open_path(change.practice, story)
        rows_out = OutlineRuns(graph, change.practice, format, story).outline_taken_out(change)
        return super().removed_from_code(graph, cls._taken_first_where_held(graph, change, format), format) and rows_out

    @classmethod
    def _taken_first_where_held(cls, graph: Any, change: NodeChange, format: str) -> NodeChange:
        """change, its story tests of format in the order its scenario is taken out of them: first the one the graph
        holds the scenario read from, since only once that one no longer writes it is it read from the next."""
        files = change.written_at.code.get(format, [])
        if len(files) < 2:
            return change
        in_graph = graph.practices.named(change.practice).reading.in_graph
        graph.reads.refresh([str(Path(in_graph.source_root) / file) for file in files], checks=False)
        held_in = {node.source_file for node in in_graph.nodes_at_path(change.node_path)}
        ordered = sorted(files, key=lambda file: file not in held_in)
        return replace(change, written_at=replace(change.written_at, code={**change.written_at.code, format: ordered}))

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: "Scenario") -> "StoryMap":
        """Move this scenario to just before other, a scenario of its own story or of another, in its scenarios file or
        another; save the map and return it. Into another story it goes as ``move_under`` takes it there, in its
        scenarios file and in each story test. Each link from another practice's file to a path the move changed is
        led to the new path by its holder's own relink (*LinksToMoved*)."""
        target = other.parent
        if not isinstance(other, Scenario) or target.read_path == self.parent.read_path:
            return super().move_before(other)
        return self._moved_to_story(target, other, "move_before")

    @mcp
    @agent_tool
    @persisted
    def move_under(self, parent: "Story") -> "StoryMap":
        """Move this scenario to be the last scenario of parent, a story that need hold none yet, named by its scenarios
        file or by its story map; save the map and return it. Its section goes, as it is written, with its steps and its
        examples, into the scenarios file that writes parent, or a new one in parent's own folder, and its block, with
        the code in it, into parent's story test of the same kind, or a new one, with each import and helper of the file it
        leaves that the code uses. ``text_left`` names the Background or the Examples table it shared with the story it
        leaves. Each link from another practice's file to a path the move changed is rewritten to the new path
        (*LinksToMoved*). Refused with StoryMapEditRefused when parent has a scenario of its name."""
        return self._moved_to_story(parent, None, "move_under")

    # The path a move to another story just gave it; none until one does.
    _moved_to: str = ""

    @classmethod
    def moved_to_file(cls, change: NodeChange, graph: Any, file: str) -> Optional[Tuple[str, str]]:
        """The scenarios file a move under another story, or before a scenario of one, put the scenario in, and its path
        there, found where the changes after it left it; none for any other change."""
        if change.operation not in ("move_under", "move_before") or not file.endswith(STORY_FILE_SUFFIXES):
            return None
        there = now = change.path_after(change.node_path)
        for later in graph.changes.after(change.position):
            now = later.path_after(now) if now else now
        held = graph.practices.named(change.practice).reading.in_graph.nodes_at_path(now) if now else []
        files = [node.source.file for node in held if node.source is not None and node.source.file.endswith(STORY_FILE_SUFFIXES)]
        return (files[0], there) if files and there != change.node_path else None

    def _moved_to_story(self, story: "Story", before: Optional["Scenario"], operation: str) -> "StoryMap":
        """Move this scenario to story, just before before, or last when none, and save it (``save_scenario_moved``)."""
        if not isinstance(story, Story):
            raise StoryMapEditRefused(self, operation, f"{story.name} is {kind_said(story.semantic_type())}, not a story")
        opened = self.story_map.opened
        new_path = f"{story.read_path}/{self.read_path.rpartition('/')[2]}"
        if new_path != self.read_path and opened.holds_at(new_path):
            raise StoryMapEditRefused(self, operation, f"{story.name} has a scenario called {self.name} already: rename one of them first")
        saved = opened.save_scenario_moved(self, story, before)
        self._moved_to = new_path
        return saved

    def as_answered(self) -> object:
        """This scenario as its edit answers it, read from the scenarios file a move to another story put it in."""
        moved = self.story_map.opened.part_elsewhere(self._moved_to) if self._moved_to else None
        return moved if moved is not None else super().as_answered()

    @mcp
    @agent_tool
    @persisted
    def remove(self, with_code: bool = False) -> "StoryMap":
        """Take this scenario off its story, in its scenarios file and in each story test, with the scenario a story test
        writes for each row of its Examples table; save the map and return it, ``code_taken`` naming each line of code a
        person wrote in its steps, by story test and line. Each link from another practice's file to a path the removal
        changed is rewritten. Refused with StoryMapEditRefused, unless with_code is true, when it holds a line a person
        wrote outside its steps, such as a helper or a comment, which the refusal names."""
        paths = {format: self.paths_in_code(format) for format in self.formats_active if Format(format).is_code}
        return self._removed_with_code(paths, with_code, super().remove)

    @mcp
    @agent_tool
    def leave_out_of_tier(self, tier: str, reason: str) -> str:
        """Leave this scenario out of the Python story test tier called tier, such as domain or server, for reason, such
        as the page tier alone running it: its path under its sub-epic and the reason are written last in the table of
        reasons the tier's spec file beside its shared story file gives ``replay``, or a new ``LEFT_OUT`` table, and
        taken out of the scenarios that tier runs alone; answers that spec file, named from the source root. Its steps
        stay in the shared story file, so its story test still writes each step the scenario writes, and nothing is
        taken out that a later read could report lost. Refused with StoryMapEditRefused for an empty reason or a scenario
        no shared story file holds, and with TierNotFound when no spec file of that tier replays it."""
        if not reason.strip():
            raise StoryMapEditRefused(self, "leave_out_of_tier", "say why the tier leaves the scenario out, such as the page tier alone running it")
        opened = self.story_map.opened
        shared = [place.file for _, place in opened.code_places_of(self.read_path, "python") if place.file.endswith(".story.shared.py")]
        if not shared:
            raise StoryMapEditRefused(self, "leave_out_of_tier", f"no shared story file holds {self.name}, so no tier replays it")
        return opened.story_names_in("python").left_out_of_tier(shared[0], tier, self.read_path, reason.strip())

    def story_tests_not_chosen(self) -> List[Tuple[str, str]]:
        """Each story test in a language the session has not chosen that holds this scenario, which its rename or
        removal leaves as it is (``OpenedStoryMap.story_tests_not_chosen``)."""
        return self.story_map.opened.story_tests_not_chosen(self)

    @property
    def test_files(self) -> List[str]:
        """The story tests its ``Test:`` line, in its description or its note, names; none when it has no such line."""
        lines = [line.lstrip("> ") for text in (self.description_text, self.note) for line in text.splitlines()]
        return [file for line in lines if line.startswith(_TEST_LINE) for file in _TEST_FILE.findall(line)]

    def tested_apart_from(self, format: str) -> bool:
        """Whether its ``Test:`` line names the story tests it is tested by, and none of them is in format."""
        files = self.test_files
        return bool(files) and not any(file.endswith(Format(format).extension) for file in files)

    def paths_in_code(self, format: str) -> List[str]:
        """Its own path, and that of the scenario each row of its Examples table is written as, for an outline."""
        return [self.read_path, *dict.fromkeys(run.path for run in self.runs_in(format).of(self.name))] if self.is_outline else [self.read_path]

    def runs_in(self, format: str) -> OutlineRuns:
        """The scenarios the story tests of format write each row of its Examples table as, for an outline."""
        return OutlineRuns(self.persisted_on, self._practice_key, format, self.read_path.rpartition("/")[0])

    def without_steps(self) -> "Scenario":
        """This scenario, at its path, with none of its steps: what a story test writes for it before its steps are put
        in one by one."""
        shell = self.clone()
        shell.steps = []
        return shell

    def steps_put_in_code(self, format: str, text: str = "") -> bool:
        """Put each of its steps, and each step chained onto one, that a story test of format does not hold at its path
        in among the parts of its block there, just after the part before it, else after its last part, the scenario
        rendered through the format's adapter (``put_in_code``); whether each was put. A step the story test holds at its
        path is written on its own lines already, so a change written again, as a replay of the change log writes one
        from the map as it now stands, puts no step twice and still puts each one it lacks. Where the story test leaves
        out other steps too, or says others, only the step an edit added, saying text, is put, and an And or a But only
        where the step it continues is written (``steps_not_continued``): the rest are left out on purpose. A scenario with no steps, such as one made
        again from its change alone, has none to put. A browser story test with no step to write one like is left as it
        is and holds back no later edit: the answer names it (``browser_tests_not_taking``)."""
        if not self.steps:
            return True
        opened = self.story_map.opened
        written = True
        for holder, at in opened.code_places_of(self.read_path, format):
            before, parts = None, _step_lines(self.steps)
            holding = [part for part in parts if opened.lines_holding(part, format, at.file)]
            alone = [part for part in parts if opened.says_otherwise(part, at.file)]
            added = [part for part in parts if part not in (*holding, *alone) and (not part.read_path or is_said(text, part.text))]
            put = [part for part in added if not part.continuation or part.parent in (*holding, *added)] if added and (holding or alone) else parts
            for part in parts:
                if part in alone:
                    # Its line says another step, so a step put after it has no place of its own there.
                    before = None
                    continue
                held = opened.lines_holding(part, format, at.file)
                if not held and part in put and not self._left_by_browser_test(holder, at, part):
                    after = None if before is None else before - at.line
                    if not self.put_in_code(holder, at, "step_put", {"step": part.said_in_code(), "after": after}, part):
                        written = False
                        self.left_unwritten_in(format, at.file)
                    held = opened.lines_holding(part, format, at.file)
                before = max(held) if held else before
        return written

    def _left_by_browser_test(self, holder: Node, at: Location, step: Step) -> bool:
        """Whether its block at at is of a browser story test that has no place CDD can write step in."""
        return is_screen_spec_file(at.file) and not self.put_taken_by(holder, at, "step_put", {"step": step.said_in_code(), "after": None})

    def browser_tests_not_taking(self, step: Step) -> List[str]:
        """Each browser story test that holds this scenario and has no place CDD can write step in, with the step for
        the person to write there, under which an edit's answer says so: one that calls no step of the scenario, or
        says none of the values the step names."""
        opened = self.story_map.opened
        return [
            f"{at.file}\n{at.line}: holds no step CDD can write one like, so write this one there yourself: {step.keyword} {step.words_in_code}"
            for format in opened.code_formats_written(self)
            for holder, at in opened.code_places_of(self.read_path, format)
            if self._left_by_browser_test(holder, at, step)
        ]

    def browser_tests_left_without(self, example: "Example") -> List[str]:
        """Each browser story test that holds this outline, under which a new example's answer says the test was left as
        it is, with example for the person to add: to the rows its own code holds, where it runs the outline in a loop
        over them, its test's name saying a row's value (``${row.kind}``), else to the test of the outline that runs it
        once. Each test is told once, whichever formats write it."""
        opened, cells = self.story_map.opened, ", ".join(f"{column}={cell}" for column, cell in example.cells().items()) or example.name
        told: Dict[Tuple[str, int], str] = {}
        for format in opened.code_formats_written(self):
            for block in opened.story_test_blocks(self.read_path, format):
                if not is_screen_spec_file(block.file):
                    continue
                if _TESTED_BY_ROW.search("\n".join(block.text)):
                    said = f"runs {self.name} in a loop over rows its own code holds, so add this example to them yourself: {cells}"
                else:
                    said = f"holds one test of {self.name}, no loop over its rows, so CDD writes no example there: add this one yourself: {cells}"
                told.setdefault((block.file, block.line), f"{block.file}\n{block.line}: {said}")
        return list(told.values())

    def steps_not_continued(self, step: Step) -> List[str]:
        """Each story test that writes steps of this scenario but none for step, under which an edit's answer says that
        a step just chained onto it is not put there (``steps_put_in_code``)."""
        opened, told = self.story_map.opened, []
        for format in opened.code_formats_written(self):
            for _, at in opened.code_places_of(self.read_path, format):
                parts = [part for part in _step_lines(self.steps) if opened.lines_holding(part, format, at.file) or opened.says_otherwise(part, at.file)]
                if parts and step not in parts:
                    told.append(f"{at.file}\nwrites no step saying {step.words_in_code}, so what continues it is not put there")
        return told

    def examples_written_in_code(self, format: str) -> bool:
        """Write its own examples, and whether it is an outline, over the comment lines its block carries them on in
        each story test of format, or first in its block when it carries none, the scenario rendered through the
        format's adapter (``rendered_in_code``); whether every block was written. A fixture its story test takes from
        its examples module is written there already, in the import that names it, so it is none of them. A scenario no
        story test writes has nothing to write. A browser story test carries no examples on comment lines, so its block
        is left as it is and holds back no later edit; a new example's answer says what the person adds there
        (``browser_tests_left_without``)."""
        examples = {example.name: example.cells() or example.name for example in self._own_rows()}
        return self.rendered_in_code(self.read_path, format, "examples_written", {"examples": examples, "is_outline": self.is_outline}, skipping=SCREEN_SPEC_STEMS)

    def steps_in(self, step_type: StepType) -> List[Step]:
        return [step for step in self.steps if step.step_type == step_type]

    def when_then_runs(self) -> List[tuple]:
        """Walk steps. A When after a Then starts the next run."""
        runs: List[tuple] = []
        run: tuple = ([], [])
        for step in self.steps:
            if step.step_type == StepType.WHEN and run[1]:
                runs.append(run)
                run = ([], [])
            if step.step_type == StepType.WHEN:
                run[0].append(step)
            elif step.step_type == StepType.THEN:
                run[1].append(step)
        return runs + [run] if run[0] or run[1] else runs

    def take_code_of(self, written_again: "Scenario", file: str) -> None:
        """Take the code of written_again, this scenario as the story test file writes it: each step of written_again
        gives the step of this one it is paired with (``_paired_steps``) its body and, when this one writes no
        realization, its realization, a step paired by its kind alone with one that says other words keeping what that
        one says (*SaidOtherwise*), and taking no code from one that is another step (``is_another_step``), which this
        scenario keeps (``other_steps``); and, unless this one is an
        outline, each example it uses that this one does not. An outline's examples are the rows of its Examples table,
        so the fixtures its code calls would read as rows of it. This scenario keeps its own name, steps and place."""
        if self.code_file and self.code_file != file:
            self.other_code.append((self.code_written, self.code_file))
        self.code_written, self.code_file = written_again, file
        own, again = _step_lines(self.steps), _step_lines(written_again.steps)
        for step, code in _paired_steps(own, again):
            if len(own) != len(again) and _words_told_apart(step) != _words_told_apart(code):
                step.said_otherwise[file] = code.text
                if is_another_step(step.words_in_code, code.words_in_code):
                    self.other_steps.setdefault(file, []).append(step.words_in_code)
                    continue
            if step.code_written is not None and step.code_file != file:
                step.other_code.append((step.code_written, step.code_file))
            step.code_written, step.code_file = code, file
            step.body = code.body
            if not step.call_graph:
                step.call_graph = code.call_graph
        if self.is_outline:
            return
        for name, example in written_again.examples.items():
            if name not in self.examples:
                self.examples[name] = example

    def load_map_facts(self) -> None:
        """A scenario is sized by its steps, against no band."""
        facts = self._name_facts()
        facts.count(len(self.steps), label="steps")
        self.set_facts(facts.facts)

    @property
    def code_key(self) -> tuple:
        """What this scenario says in code: its name, examples, backgrounds, and every step with its body."""
        backgrounds = tuple(background.code_key for background in self.backgrounds)
        return (self.name, tuple(self.examples), backgrounds, _steps_key(self.steps))

    def record(self, recording: StoryRecording, story: "Story", parent: "Node") -> None:
        """Add this scenario under parent, the node of story, the Story walking it, with its steps and the examples it
        uses: its own, those its own Background holds, and those story's Background holds. A scenario read from a story
        test sits in that file, not in the story map its Story came from, and is shared by every Story of that name, so
        the story walking it is handed in rather than read from its parent."""
        file = file_of(self) or file_of(story)
        lines = recording.span_of(self, file)
        recording.place(self, lines)
        self.load_map_facts()
        owner = recording.scenario_owner(self, story)
        node = recording.add(self, f"stories:Scenario:{file}:{owner}", lines)
        node.set_fact("is_outline", bool(self.is_outline))
        if self.note:
            node.set_fact(NOTE_FACT, self.note)
        if self.other_steps:
            node.set_fact(OTHER_STEPS_FACT, self.other_steps)
        self._take_facts_of_files(recording, node, story)
        recording.graph.edges.link("scenarios", parent, node)
        for background in self.own_backgrounds():
            background.record(recording, file, node, f"{story.name}/{self.name}")
        for step in self.steps:
            step.record(recording, file, node, owner)
        for example in self.examples.values():
            example.record(recording, node, lines, story)
        for example in self._examples_used(story):
            example.record_used_by(recording, node, lines, story)

    def _take_facts_of_files(self, recording: StoryRecording, node: "Node", story: "Story") -> None:
        """Give node the facts of the file that writes this scenario when it is not story's, and of its story test's
        code when it has one."""
        file = file_of(self) or file_of(story)
        if file != file_of(story):
            # Its steps and examples read the facts of the file that writes them, not of the story map its Story is in.
            node.set_facts(recording.source_of(file).facts)
        if self.code_file:
            # Its steps' bodies are the story test's code, which calls what that file imports.
            node.set_facts(recording.source_of(self.code_file).facts)
            node.set_fact(CODE_FILE_FACT, self.code_file)
            if self.other_code:
                node.set_fact(OTHER_CODE_FILES_FACT, [file for _, file in self.other_code])
            recording.written_again(node, self.code_written, self.code_file)
            for code, code_file in self.other_code:
                recording.written_again(node, code, code_file)

    def _examples_used(self, story: "Story") -> List["Example"]:
        """The examples this scenario uses and does not hold: those its own Background holds, then those story's
        Background holds, one of each name."""
        own = self.examples
        held = [example for background in [*self.backgrounds, *story.backgrounds] for example in background.examples.values()]
        return list({example.name: example for example in held if example.name not in own}.values())


class StoryType(str, Enum):
    """What kind of story it is. The outline notations (story-map.md, the sketch) mark a story ``(S)`` and add the
    kind only when it is not a user story, ``(S:system)`` or ``(S:technical)``, so a map of user stories reads as it
    always has and the kind survives every format."""

    USER = "user"
    SYSTEM = "system"
    TECHNICAL = "technical"

    @property
    def outline_mark(self) -> str:
        return "(S)" if self is StoryType.USER else f"(S:{self.value})"

    @classmethod
    def from_mark(cls, kind: Optional[str]) -> "StoryType":
        """The kind an outline mark names; no kind is a user story."""
        return cls((kind or cls.USER.value).strip().lower())


def _story_kind(kind: str, node: "StoryNode", operation: str) -> StoryType:
    """The kind of story kind names, a user story when it names none; refused (*StoryMapEditRefused*) for a word that
    names no kind of story, naming the kinds there are, so the edit is not made with a kind no format can mark."""
    try:
        return StoryType.from_mark(kind)
    except ValueError:
        raise StoryMapEditRefused(node, operation, f"{kind!r} is no kind of story: name one of {', '.join(each.value for each in StoryType)}") from None


# The fact a story's graph node carries when a scenarios file specifies it and the story map does not hold it.
NOT_ON_STORY_MAP = "not_on_story_map"
# The facts a story's node keeps of the actors it serves and of its kind: user, system or technical.
ACTORS_FACT = "actors"
STORY_KIND_FACT = "story_type"
# The heading a story's notes hold each list of theirs under, by the field that edits it.
_NOTES_HEADINGS = {"domain_terms": "Domain terms", "evidence": "Evidence"}
# The fact a story's or epic's node keeps of each heading it is written under in a scenarios file other than the place
# it was read from: a story's ``Story:`` heading in markdown or its story call in a story test in code, the
# ``Sub-epic:`` heading a sub-epic's scenarios file opens with. A view opens that file at the heading from the fact,
# without reading the file again to look for the name.
HEADED_IN_FACT = "headed_in"


# What parts the actors a heading, a card or a story test's comment names, one after another.
_ACTORS_PARTED = ", "


def actors_in(words: str) -> List[str]:
    """The actors words names, as each format writes them on one line: ``Customer, Clerk`` names two; none for no
    words."""
    return [actor.strip() for actor in words.split(_ACTORS_PARTED.strip()) if actor.strip()]


class Headings(list):
    """The headings a story or an epic is written under in scenarios files, a markdown heading or a story test's story
    call, each the Source of its line, once each, in the order they were read."""

    def add(self, file: str, line: int) -> None:
        """Keep the heading on line of file, unless it is already kept or names no line."""
        if line > 0 and all((held.file, held.start_line) != (file, line) for held in self):
            self.append(source_at(file, line))

    @property
    def facts(self) -> dict:
        """The headings as the HEADED_IN_FACT of the node written under them, each a file and a line; no fact for none."""
        return {HEADED_IN_FACT: [[held.file, held.start_line] for held in self]} if self else {}


@language_adapter(language="typescript")
@agent_toolset
class Story(Grounded):
    _semantic_type_name = "Story"
    # Its move of its scenarios to another scenarios file keeps the story and each scenario at its path.
    moves_keeping_paths = Grounded.moves_keeping_paths | {"move_scenarios_to"}
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    fact_tools = {"story_type": "change_kind", "decomposedInto": "new_scenario", "shownOn": "screen.link"}
    facts_not_edited = {"invokes": "derived: the union of its steps' invokes"}
    editable_fields = {"notes": str, "front_matter": str, "domain_terms": list, "evidence": list}
    # new_scenario and move_under are its own, written by hand, so no tool is made for them (*DeclaredTools*).
    child_kinds = {"Scenario": {}, "Background": {"givens": Needed(list)}}
    movable_under = ("Epic", "SubEpic")
    tool_details = {
        "edit_field": "Each is written in the scenarios file that holds the story: notes are what it says under the story's heading, "
                      "domain_terms and evidence the lists the notes hold under headings of those names, a term the list holds already "
                      "keeping its line and an empty list [] taking its heading out, and front_matter what the file opens with, "
                      "empty text taking it out. Each story test that writes the story carries them on its comment.",
        "new_background": "Each given is the line it is written as, such as Given an empty Cart, or And a Customer for one that continues it. "
                          "The one its scenarios share is called background; any other name heads a Story Background of that name.",
    }
    # Its notes and front matter save with the graph, so a view drawn from the graph shows them as its file writes them.
    graph_facts = (*StoryNode.graph_facts, "notes", "front_matter", "term_targets")
    scenario_class = Scenario
    background_class = Background
    """The scenario and background classes this format's stories are made of; a story copied into this format makes
    its parts of them."""

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type[PersistentNode]:
        """The story class adapter's format writes, held by the epics of its maps."""
        return adapter.epic_class.story_class

    def __init__(self, name: str, sequential_order: int = 0, story_type: StoryType = StoryType.USER):
        super().__init__(name, sequential_order)
        self.story_type = story_type
        self.actors: List[str] = []
        self.domain_terms: List[str] = []
        self.evidence: List[str] = []
        # What a person wrote about the story in its scenarios file that no scenario, step or example holds: the front
        # matter above its heading, and the lines under the heading before its examples, backgrounds and scenarios,
        # such as its kind, a link to the story map, its domain terms and prose. Each format carries them as written.
        self.front_matter = ""
        self.notes = ""
        # The target each domain term the notes link names (``term_targets``), read with the notes, so a scenarios file
        # written from the story links each underlined term its steps name.
        self.term_targets: Dict[str, str] = {}
        self.headings = Headings()
        self._backgrounds = ModelChildren(self, "background")
        self._scenarios = ModelChildren(self, "scenarios")
        # The examples its scenarios share, the rows of its own Examples tables, as the knowledge graph holds them
        # (*GraphStoryMap*); none on a story read from its file, whose shared Background holds them (``example_rows``).
        self.examples = Examples(self)
        # The story tests in code that write its scenarios, as paths from the project: the knowledge graph places them
        # (*GraphStoryMap*); none on a story read from its file.
        self.story_test_files: List[str] = []
        # The markdown scenarios files that hold its scenarios, as paths from the project: the knowledge graph places
        # them by the story's node (*GraphStoryMap*); none on a story read from its file.
        self.scenarios_file_paths: List[str] = []

    def _copy_fields(self, original: "Story", copy_part: CopyPart) -> None:
        self.sequential_order, self.story_type = original.sequential_order, original.story_type
        self.node_links = original.node_links
        self.actors, self.domain_terms, self.evidence = list(original.actors), list(original.domain_terms), list(original.evidence)
        self.description_text = original.description_text
        self.front_matter, self.notes = original.front_matter, original.notes
        self.term_targets = dict(original.term_targets)
        self.headings = Headings(original.headings)
        self.story_test_files = list(original.story_test_files)
        self.scenarios_file_paths = list(original.scenarios_file_paths)
        self.backgrounds = [copy_part(background, type(self).background_class) for background in original.backgrounds]
        self.scenarios = [copy_part(scenario, type(self).scenario_class) for scenario in original.scenarios]
        self.take_code_from(original)

    @property
    def backgrounds(self) -> List["Background"]:
        return self._backgrounds

    @backgrounds.setter
    def backgrounds(self, backgrounds: List["Background"]) -> None:
        self._backgrounds.refill(backgrounds)

    @property
    def example_rows(self) -> List["Example"]:
        """The examples its scenarios share, in the order its file writes them."""
        return list(self.examples.values()) or [example for background in self.backgrounds_recorded()[0] for example in background.examples.values()]

    @property
    @data_field
    def scenarios(self) -> List["Scenario"]:
        return self._scenarios

    @scenarios.setter
    def scenarios(self, scenarios: List["Scenario"]) -> None:
        self._scenarios.refill(scenarios)

    @property
    def removed_with(self) -> str:
        """Its scenarios, which go with it."""
        return counted(len(self.scenarios), "scenario", "scenarios")

    @property
    @data_field(key="story_type")
    def kind(self) -> str:
        """user, system or technical."""
        return StoryType(self.story_type).value

    def value_to_edit(self, fact: str) -> Any:
        """Its actors on one line, as ``change_actor`` takes them, and the lists its notes hold under their headings."""
        if fact in _NOTES_HEADINGS:
            return NotesListing(self.notes, _NOTES_HEADINGS[fact]).items
        held = super().value_to_edit(fact)
        return _ACTORS_PARTED.join(held) if fact == ACTORS_FACT and held else held

    @property
    @data_field
    def actor(self) -> str:
        """Who the story's heading points from, such as Customer in ``(S) Customer --> Search Books``, or every one of
        several, as each format names them on one line, ``Customer, Clerk``, which a view shows and changes through
        ``change_actor``; empty for a story no one is named for."""
        return _ACTORS_PARTED.join(self.actors)

    @property
    @data_field
    def acceptance_tests(self) -> List[str]:
        """The story tests in code that write its scenarios, as paths from the project, which the knowledge graph places
        them in: they are read, not edited, through the story map; none for a story read from its file alone."""
        return list(self.story_test_files)

    @property
    @data_field
    def scenarios_files(self) -> List[str]:
        """The markdown scenarios files that hold its scenarios, as paths from the project, read from the knowledge graph
        by the story's node: the story map shows only the scenarios written in its own file, so a view opens each of
        these to show and edit the rest. None for a story read from its file alone, or whose scenarios only the map or
        code writes."""
        return list(self.scenarios_file_paths)

    @property
    def parts(self) -> List["StoryNode"]:
        return list(self.scenarios)

    def holding(self, part: "StoryNode") -> List["StoryNode"]:
        return self._backgrounds if isinstance(part, Background) else self._scenarios

    def _field_saved(self, field: str, value: Any) -> None:
        opened = self.story_map.opened
        if field == "front_matter":
            opened.save_front_matter(self, value)
            return
        opened.save_notes(self, value if field == "notes" else NotesListing(self.notes, _NOTES_HEADINGS[field]).written([str(item) for item in value]))

    @mcp
    @agent_tool
    @persisted
    def move_under(self, parent: "StoryNode") -> "StoryMap":
        """Move this story, with its scenarios and its story tests, to be the last story of parent, an epic or sub-epic
        of the same story map that need hold no stories yet; save the map and return it. Its story files move to the
        folder its new path names, and a file it shares with the stories it leaves gives up its section and its block to
        files of its own there, as for move_before. Each link from another practice's file to a path the move changed is
        led to the new path by its holder's own relink (*LinksToMoved*)."""
        return self.moved_to_end_of(parent)

    def new_scenario(self, name: str) -> ChildMade:
        """Add a scenario called name to this story; save its story map and return it. A scenario of that
        name only a story test of the story writes is taken in with its steps and examples, the story test left as it is.
        A browser story test of the story is not written, since only the person knows how a page shows the scenario:
        ``code_left`` names it. A name a scenario of this story has already is refused in plain words
        (*NodeNameRefused*): the knowledge graph names a scenario by its story's path and its name, so a second would be
        at the first one's path (card 967f33d57d1f)."""
        held = next((scenario for scenario in self.scenarios if Name(scenario.name).kebab == Name(name).kebab), None)
        if held is not None:
            raise NodeNameRefused(self, "new_scenario", f"{self.said_name} already holds a scenario called {held.name}")
        return self.scenarios.made(type(self).scenario_class(name, len(self.scenarios) + 1))

    def child_saved(self, child: "Scenario") -> "StoryMap":
        """Save child, the scenario its add made and the base put in place, in one write of the scenarios file, telling
        each browser story test of the story that holds no test of it (``browser_tests_lacking``)."""
        left = self.browser_tests_lacking([child])
        return _told_left_alone(self.story_map.opened.save_added(child, self), left)

    def browser_tests_lacking(self, scenarios: List["Scenario"]) -> List[str]:
        """Each browser story test of the story that holds no test of some of scenarios, nor one for each of their rows,
        with those for the person to write there, under which an edit's answer says so: CDD writes no scenario in one."""
        opened, told = self.story_map.opened, []
        for format in opened.code_formats_written(self):
            for file in opened.story_names_in(format).browser_tests_of(self.read_path):
                runs = OutlineRuns(self.persisted_on, self._practice_key, format, self.read_path)
                owed = [scenario for scenario in scenarios if not runs.of(scenario.name)]
                lacking = [each.name for each in owed if not any(at.file == file for _, at in opened.code_places_of(f"{self.read_path}/{Name(each.name).kebab}", format))]
                if lacking:
                    told.append(f"{file}\nholds no test of {', '.join(lacking)}, and CDD writes no scenario in a browser story test: write it there yourself")
        return told

    @mcp
    @agent_tool
    @persisted
    def new_example(self, cells: Dict[str, str], name: str = "", table: str = "") -> "StoryMap":
        """Add an example this story's scenarios share, cells giving the text of each column, to its own Examples table
        of the group table names, or to its only table when table is empty; save its story map and return it. The row
        goes after the table's last row, under its columns, a column cells does not name left empty; a table of a group
        it has none of goes after its last table, under a heading of the group; its first table under an Examples
        heading of its own after its notes, its columns those cells names, with an example column first when name is
        given and no cell says it. name, when given, is written in the column that names each row (``example`` or
        ``name``, else the first). Each story test that writes the story carries it on the line it carries the story's
        examples on; a | in a cell is written \\| and reads back as typed. Refused with StoryMapEditRefused for several tables
        and none named, a column the table does not have, an example with no name, a name the column that names each row
        says otherwise, or the name of another of its examples."""
        return self.story_map.opened.save_section(self, lambda lines: lines.example_put(table.strip(), name.strip(), {column: str(text) for column, text in dict(cells).items()}))

    def _blocks_run_through(self, column: str) -> List["StoryTestBlock"]:
        """Each step of its scenarios in each story test, but of those whose own Examples table has that column."""
        opened = self.story_map.opened
        scenarios = [scenario for scenario in self.scenarios if not any(column in example.cells() for example in scenario.examples.values() if example.outline_row)]
        steps = [each for scenario in scenarios for step in scenario.steps for each in (step, *step.ands)]
        return [block for format in self._code_formats_active for step in steps for block in opened.story_test_blocks(step.read_path, format)]

    def examples_written_in_code(self, format: str) -> bool:
        """Write the examples this story's scenarios share, as the knowledge graph holds them once its scenarios file was
        written, on the line each story test of format carries them on above the story's block (``rendered_in_code``);
        whether each took them."""
        rows = self.story_map.opened.examples_shared_by(self)
        return self.rendered_in_code(self.read_path, format, "shared_examples_written", {"rows": rows})

    def load_map_facts(self) -> None:
        """A story is sized by its scenarios, against no band; its name may hide a generic handler or repeat a later
        sibling's."""
        self.scenario_count = len(self.scenarios)
        facts = self._name_facts()
        facts.count(self.scenario_count, label="scenarios")
        facts.judge(facts.opens_with_generic_handler, self.repeats_later_sibling)
        self.set_facts(facts.facts)

    @property
    def is_off_the_map(self) -> bool:
        """Whether only a story file holds this story, the map having none for it."""
        return self.has_fact(NOT_ON_STORY_MAP)

    @property
    def repeats_later_sibling(self) -> bool:
        """Whether a story after it under its epic, those only story tests hold among them (``parts_held_elsewhere``),
        has nearly its name."""
        siblings = list(self.parent.stories) if isinstance(self.parent, Epic) else []
        if self not in siblings:
            return False
        held_elsewhere = [name for kind, name in self.parent.parts_held_elsewhere if kind == "Story"]
        return repeats_later([*(story.name for story in siblings), *held_elsewhere], siblings.index(self))

    @property
    def code_key(self) -> tuple:
        """What this story says in code apart from its scenarios, which keep their own keys."""
        backgrounds = tuple(background.code_key for background in self.backgrounds)
        return (self.name, tuple(self.actors), tuple(self.evidence), backgrounds)

    def take_notes(self, notes: str) -> None:
        """Keep notes as the story's own, read from whichever format holds them, with the target each domain term they
        link names (``term_targets``)."""
        self.notes = notes
        self.term_targets = term_targets(notes)

    @property
    def top_epic(self) -> Optional[Epic]:
        """The epic of the story map this story sits under; none for a story under no epic."""
        return self.parent.top_epic if isinstance(self.parent, Epic) else None

    def record(self, recording: StoryRecording, parent: "Node | None") -> None:
        """Add this story under parent, its epic's node, with the facts of the file it was read from, then its
        backgrounds and its scenarios. A story the map does not hold is marked as not on the story map, and added
        under parent, the epic its scenarios file's folders name, or under none when they name none."""
        recording.announce(self)
        node = recording.add_part(self)
        if parent is None:
            node.set_fact(NOT_ON_STORY_MAP, True)
        else:
            recording.graph.edges.link("decomposedInto", parent, node)
        self.record_backgrounds(recording, node)
        for scenario in self.scenarios:
            scenario.record(recording, self, node)

    def recorded_as(self, recording: StoryRecording) -> RecordedPart:
        """This story as recording writes it: on its own heading, with the facts of the file it was read from, who it
        serves and whether it is a user, system or technical story, which the scenario rules read."""
        file = file_of(self)
        self.load_map_facts()
        facts = {**recording.source_of(file).facts, ACTORS_FACT: list(self.actors), STORY_KIND_FACT: self.kind, **self.headings.facts}
        return RecordedPart(f"stories:Story:{file}:{self.name}", recording.span_of(self, file), facts)

    def record_backgrounds(self, recording: StoryRecording, node: "Node") -> None:
        """Record under node, this story's, each Background it holds that has steps, and the examples of each
        Background's own Examples table."""
        held, held_in = self.backgrounds_recorded()
        for background in held:
            if background.steps:
                background.record(recording, held_in, node)
            # The story's own Examples table, whether or not a Background names them: its examples belong to the story.
            lines = recording.background_span(background, held_in)
            for example in background.examples.values():
                example.record(recording, node, lines, self)

    def backgrounds_recorded(self) -> tuple[List["Background"], str]:
        """The Backgrounds recorded under this story, and the file they are read from: its own that have steps, read
        from the story test that writes them when no markdown does, else the Background its scenarios share, read from
        the scenarios file."""
        file = file_of(self)
        # A Background with no step is the place a reader keeps for one, not a Background anybody wrote.
        own = [background for background in self.backgrounds if background.steps]
        if own:
            return own, file_of(own[0]) or file
        # The shared Background is read from the scenarios file, which may not be the story map the story is in.
        shared = self.shared_backgrounds()
        return shared, file_of(shared[0] if shared and shared[0].has_source_file else self.scenarios[0]) or file if self.scenarios else file

    def shared_backgrounds(self) -> List["Background"]:
        """The Background every one of this story's scenarios holds a copy of: a Background above the scenarios is the
        state they share, which the reader gives each scenario. It belongs to the story, so it is recorded once there,
        and its steps are in the graph with the scenarios'. A Background under one scenario's heading is that
        scenario's alone and is not one of them. A scenario only a story test writes holds no copy of the one its
        scenarios file writes, so it is asked only when no markdown writes a scenario of the story."""
        scenarios = [scenario for scenario in self.scenarios if _written_in_markdown(scenario)] or self.scenarios
        held = [scenario.backgrounds for scenario in scenarios]
        if not held or not all(held):
            return []
        keys = [{background.code_key for background in backgrounds} for backgrounds in held]
        own = scenarios[0].own_backgrounds()
        return [background for background in held[0] if _held_by_all(background, keys) and not any(background is each for each in own)]

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> "StoryMap":
        """Rename this story, save its story map and return it. The story's own folder under ``story_tests`` goes to the
        one its new path names, with every file in it, since the folder alone gives each file its path; a file it shares
        with its sub-epic's other stories stays where it is. A name another story on the map has is refused with
        StoryMapEditRefused (``StoryMap.refuse_story_named``), as is a rename to the name of a folder that is there already,
        and one that would move a file changed outside this session since the graph read it
        (``OpenedStoryMap.folder_made_ready_to_move``)."""
        self.story_map.refuse_story_named(plain_name(name), self, "rename")
        return super().rename(name)

    @mcp
    @agent_tool
    @edits("actor")
    @persisted
    def change_actor(self, actor: str) -> "StoryMap":
        """Make actor the one this story's heading points from, such as Chat Bar in ``(S) Chat Bar --> Open Board``,
        or each of several, ``Customer, Clerk``, in place of every one it had; none when actor is empty. Save its story
        map and return it: only the story's heading on the map is written (``OpenedStoryMap.save_heading_changed``)."""
        self.actors = actors_in(actor)
        return self.story_map.opened.save_heading_changed(self, "change_actor", {"actor": self.actor})

    @mcp
    @agent_tool
    @persisted
    def change_kind(self, kind: str) -> "StoryMap":
        """Make this story the kind named: user, system or technical, marked on its heading as ``(S)``, ``(S:system)`` or
        ``(S:technical)``. Save its story map and return it: only the story's heading on the map is written
        (``OpenedStoryMap.save_heading_changed``). Any other kind is refused with StoryMapEditRefused."""
        self.story_type = _story_kind(kind, self, "change_kind")
        return self.story_map.opened.save_heading_changed(self, "change_kind", {"kind": self.kind})

    @mcp
    @agent_tool
    @persisted
    def remove(self, with_code: bool = False) -> "StoryMap":
        """Take this story off its story map and out of every other format the session keeps it in: its section of each
        scenarios file that heads it, or the file when it heads no other story, and each story test of a chosen language
        that writes it, the whole file when it writes no other story, else the story's block. Save the map and return
        it. Refused with StoryMapEditRefused when a shared story file holds its scenarios, which the tier files beside it
        replay: remove each of its scenarios first (scenario.remove); and, unless with_code is true, when one of its own
        story tests holds a line a person wrote outside its steps, such as a helper or an import, which the refusal
        names."""
        opened = self.story_map.opened
        self._story_tests_before = {format: opened.story_removal_checked(self, format, with_code) for format in self.formats_active if Format(format).is_code}
        return super().remove()

    def took_over_from(self, edited: PersistentNode) -> None:
        """Hold the story tests edited, the story a removal was made on, wrote it in before the removal took it off the
        graph (``remove``), beside its blocks there (``StoryNode.took_over_from``)."""
        super().took_over_from(edited)
        if "_story_tests_before" in edited.__dict__:
            self._story_tests_before = edited.__dict__["_story_tests_before"]

    @mcp
    @agent_tool
    @persisted
    def move_scenarios_to(self, into: str) -> "StoryMap":
        """Move this story's scenarios, with its heading and notes, out of the scenarios file of its sub-epic that holds
        them into into, another scenarios file of the same sub-epic's folder or of the story's own folder under it,
        named from the project: put in after the stories it holds, or making it when it is not there; and with them
        what the file they leave writes above its stories that they use, each domain term, Examples table and the
        Background (``OpenedStoryMap.scenarios_moved_to``). Save and return the story map. The story keeps its path,
        so its story tests stay in their folder; a file the move leaves heading no story is taken away, the notes,
        domain terms and examples it still writes put above into's stories, and each story test named for it is given
        the name of into, naming into where it named that file. When it writes text into has no place for, such as a
        Background or a term into words otherwise, it is kept as it is and ``text_left`` names it and that text. A file
        outside those folders is refused with StoryMapEditRefused, and so is into when it heads this story already,
        since the story would then be headed twice there."""
        return self.story_map.opened.scenarios_moved_to(self, into)

    def refused_before_logging(self, edit: str, arguments: Mapping[str, Any]) -> None:
        """Refuse a move of its scenarios (``move_scenarios_to``) before it is kept in the change log, as the move
        refuses it (``OpenedStoryMap.refused_scenarios_move``), and a column edit as a story or scenario refuses it."""
        if edit == "move_scenarios_to":
            self.story_map.opened.refused_scenarios_move(self, str(arguments["into"]))
            return
        super().refused_before_logging(edit, arguments)

    @mcp
    @agent_tool
    @persisted
    def write_missing_scenarios(self) -> "StoryMap":
        """Write in this story's story tests each scenario, and each step of one, its scenarios file holds and they
        lack, for a story whose scenarios its story tests never received. Open the story from its scenarios file. Each
        scenario goes after the story's last one, or, where a story test names the sub-epic's other stories and not
        this one, after those of the story before it; each step raises NotImplementedError until its code is written,
        and no line already there changes. The scenarios file is left as it is. A scenario whose ``Test:`` line names a
        test in another language is left out, and ``scenarios_left`` names it; a browser story test is left as it is,
        and ``code_left`` names it with each scenario it lacks; written once, asking again changes
        nothing. Returns the story map. A story no story test of its sub-epic could hold is refused with
        StoryMapEditRefused."""
        return self.story_map.opened.missing_scenarios_told(self)

    @mcp
    @agent_tool
    @persisted
    def make_story_test(self, language: str = "python") -> "StoryMap":
        """Make this story's own story test in language (python, typescript or javascript), for a story no story test
        writes: one file in the story's folder under ``story_tests``, holding each of its scenarios, each step failing
        until its code is written. Open the story from its scenarios file. A scenario whose ``Test:`` line names a test
        in another language is left out, and ``scenarios_left`` names it. Returns the story map. Refused with
        StoryMapEditRefused when a story test in language writes the story already, or the session has it switched off."""
        return self.story_map.opened.story_test_told(self, language)

    @mcp
    @agent_tool
    @persisted
    def remove_story_test(self, language: str = "python", with_code: bool = False) -> "StoryMap":
        """Remove this story's own story test in language from the disk; its scenarios file is left as it is. Returns the
        story map. Refused with StoryMapEditRefused when no story test in language writes the story, when the file
        writes another story too, and, unless with_code is true, when it holds anything a person wrote, which would be
        lost where no commit holds it: the code of a step, a helper, an import, a set-up outside the steps, a comment or a
        test of their own. The refusal names the first such line. Open the story from its scenarios file: the story map
        shows none of its scenarios, so it is refused there."""
        return self.story_map.opened.story_test_removal_told(self, language, with_code)

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit: a move of the story's scenarios to another file is written in the scenarios files
        alone, as it is made, and nothing else changes, since the story keeps its path and its story tests their
        blocks; its missing scenarios are written in its story tests alone; any other edit as every node's
        (``PersistentNode.writes_edit_in``)."""
        if edit == "move_scenarios_to" or (edit in ("write_missing_scenarios", "make_story_test", "remove_story_test") and not Format(format).is_code):
            return EditWrite.OWN_LINES if format == self.lines_format else EditWrite.NOTHING
        return super().writes_edit_in(format, edit)

    def code_edit_written(self, format: str, change: NodeChange) -> bool:
        """Write the story's edit in the story tests of format: its name on its block's opening line and the comment
        line above it that names it, or on the decorator of each of its scenarios in a shared story file, which writes no
        block of the story (*StoryNamesInCode*), its actor on the comment line that names it, the story rendered through the format's adapter (``rendered_in_code``); a scenario added put in after
        the block of its last scenario in a story test that writes one, whether or not a scenarios file names that
        scenario (``put_in_code``). A move writes nothing in code, which keeps no order of
        stories; a removal takes away each story test that wrote the story alone, and its block out of one that writes
        another story too (``OpenedStoryMap.story_taken_out_of_code``); a move of its scenarios to another scenarios file writes nothing in code either (``writes_edit_in``), since
        the move itself gives each story test named for the file it leaves its new name. A move under another epic, or before a story of one, moves its block out of a story test of format it shares with its
        sub-epic's other stories into its own, in the folder its new path names (``story_blocks_moved``); its own folder
        went there when the move was made (``OpenedStoryMap.story_folder_moved``). A story no story test
        writes has nothing to write there; a story test that writes none of its scenarios has no place for a new one,
        and fails loudly."""
        if change.operation in ("move_under", "move_before"):
            self.story_map.opened.story_blocks_moved(self, change.node_path, self.read_path, format)
            return True
        opened = self.story_map.opened
        if change.operation in ("make_story_test", "remove_story_test"):
            if format != change.arguments.get("language", "python"):
                return True
            if change.operation == "make_story_test":
                return opened.story_test_made(self, format)
            return opened.story_test_taken_away(self, format, bool(change.arguments.get("with_code", False)))
        if change.operation == "remove":
            files = self.__dict__.get("_story_tests_before", {}).get(format, [])
            return opened.story_taken_out_of_code(self, format, files, bool(change.arguments.get("with_code", False)))
        if change.operation == "move_scenarios_to":
            return True
        if change.operation == "rename":
            return self._renamed_in_code(format, change)
        if change.operation == "change_actor":
            return self.rendered_in_code(self.read_path, format, "change_actor", {"actor": self.actor})
        if change.operation in ("change_kind", "edit_field"):
            return self.rendered_in_code(self.read_path, format, "described", {"story": self.now()})
        if change.operation == "new_background":
            return self.background_written_in_code(format, change)
        if change.operation == "new_example" or change.operation in _COLUMN_EDITS:
            return self.examples_written_in_code(format)
        if change.operation == "new_scenario":
            # Put in after the story's last block, then, for an add given a place, moved before the block of the sibling
            # it went before, as a move before writes it, so each story test holds the scenarios in the scenarios file's order.
            path = f"{self.read_path}/{Name(change.arguments.get('name', '')).kebab}"
            added = self._scenario_added_at(path, change)
            return self._scenario_written_in_code(format, added) and (not change.arguments.get(PLACING) or added.placed_in_code(format))
        if change.operation == "write_missing_scenarios":
            return all([self._missing_put_in_code(format, scenario) for scenario in self.scenarios if not scenario.tested_apart_from(format)])
        return super().code_edit_written(format, change)

    def _renamed_in_code(self, format: str, change: NodeChange) -> bool:
        """Write the story's new name, which change, its rename, gave it, in each list beside a story test of format that
        names its scenarios, on the blocks of its scenarios there that name it and on its own block; whether each was
        written. The lists are written first, so a tier file never names the story by a name its shared story file
        lacks once the rename is written, and put back as they were when the rename is not written, as a scenario's
        rename puts them back (``OpenedStoryMap._save_renamed_in_code``): a list naming scenarios the shared file does not
        hold stops the whole tier file loading (card 1ee90075b39c)."""
        opened = self.story_map.opened
        now = opened.path_now(self)
        names = opened.story_names_in(format)
        files = names.files_naming(now)
        for file in files:
            names.story_replayed_as(file, change.node_path, now)
        written = False
        try:
            named = names.named(now, self.name)
            written = self.rendered_in_code(now, format, "rename", {"name": self.name}) and named
        finally:
            if not written:
                for file in files:
                    names.story_replayed_as(file, now, change.node_path)
        return written

    @property
    def moves_its_folder(self) -> bool:
        return True

    def _missing_put_in_code(self, format: str, scenario: "Scenario") -> bool:
        """Put what the story tests of format lack of scenario in them: the scenario of each row of an outline whose
        other rows they write so (``runs_lacking_put_in_code``), else the scenario itself."""
        if scenario.runs_in(format).of(scenario.name):
            return self.runs_lacking_put_in_code(scenario, format)
        return self._scenario_written_in_code(format, scenario)

    def runs_lacking_put_in_code(self, outline: "Scenario", format: str) -> bool:
        """Put in each story test of format that writes the story a scenario for each row of outline that none runs,
        where others of its rows are written so (*OutlineRuns* ``lacking``), and read the story tests again, since no
        scenarios file holds those scenarios; whether each was put. A shared story file, which writes no block of the
        story, has no place for one."""
        opened, runs = self.story_map.opened, outline.runs_in(format)
        lacking = runs.lacking(outline)
        if not lacking:
            return True
        places = opened.code_places_of(self.read_path, format)
        put = [self.put_in_code(holder, at, "scenario_put", {"scenario": run}, run) for run in map(runs.scenario_of, lacking) for holder, at in places]
        opened.story_tests_read_again({at.file for _, at in places})
        return bool(put) and all(put)

    def _scenario_written_in_code(self, format: str, added: "Scenario") -> bool:
        """Put added, a scenario of the story, in after the block of the story's last scenario at each place a story
        test of format writes the story (``put_in_code``), or, where none writes a block of the story, in each shared
        story file that writes its scenarios, or else the one that writes those of the stories beside it
        (*StoryNamesInCode* ``last_naming``, ``last_beside``, ``scenario_put``), so the scenario is written once and
        each later edit of it finds it there, with none of its steps, then each step it has, each put at its own
        path (``steps_put_in_code``), so a change written again, as a replay writes one from the map as it now stands,
        puts no scenario or step twice. A story no story test of format could hold has nothing to write there,
        and passes, a tier test a pattern overlay reads under it being no story test (``story_tests_under``), as does
        one only a browser story test holds, which the answer names (``browser_tests_lacking``); a
        story test that writes none of its scenarios has no place for a new one."""
        opened = self.story_map.opened
        names = opened.story_names_in(format)
        path = added.read_path
        if opened.code_places_of(path, format):
            return added.steps_put_in_code(format)
        places = opened.code_places_of(self.read_path, format)
        beside = [] if places else names.last_naming(self.read_path, path) or names.last_beside(self)
        if not beside and (not places or not any(block.path != path for block in opened.scenario_blocks_under(self.read_path, format))):
            return all(is_screen_spec_file(file) for file in opened.story_tests_under(self, format))
        shell = added.without_steps()
        put = all([self.put_in_code(holder, at, "scenario_put", {"scenario": shell}, shell) for holder, at in places])
        for block in beside:
            opened.placed_in(shell, format, names.scenario_put(shell, self.name, block))
        return put and added.steps_put_in_code(format)

    @classmethod
    def names_left_written(cls, graph: Any, renames: List[NodeChange], format: str) -> Iterator[list[str]]:
        """Write the name each story has on its story map in each story test of format that still names it as the map did
        before one of renames (*StoryNamesInCode* ``left_written``)."""
        return StoryNamesInCode(graph, graph.practices.named(renames[-1].practice), format).left_written(renames)

    def _scenario_added_at(self, path: str, change: NodeChange) -> "Scenario":
        """The scenario change added, at path under the story: the one its map holds there, else, for a story shown
        from a story map, which shows none of the scenarios its scenarios files hold, the new scenario the change
        names, made again at path with no steps, as the change made it; its steps are changes of their own."""
        opened = self.story_map.opened
        held = next((scenario for scenario in self.scenarios if opened.path_now(scenario) == path), None)
        if held is not None:
            return held
        made = type(self).scenario_class(change.arguments.get("name", ""), len(self.scenarios) + 1)
        made.read_path = path
        return made


@language_adapter(language="typescript")
@agent_toolset
class Epic(CodeHeld):
    # A story test names the epic and the sub-epic its story sits in, in its comments.
    code_shapes = ("# Epic: {name}", "# Sub-epic: {name}", "* Epic: {name}", "* Sub-epic: {name}")
    """An epic. A nested epic is an epic whose parent is an epic."""

    _semantic_type_name = "Epic"
    # What its own new_epic, new_story and move_under add and move it under, written by hand, so no tool is made for
    # them (*DeclaredTools*); the Knowledge Graph's + and drop read them (*NodeKind*).
    child_kinds = {"Epic": {}, "Story": {}}
    child_labels = {"Epic": "Sub-epic"}
    # The name an epic's sub-epic takes when the person types none; its story takes New Story (*NodeKind*).
    child_new_names = {"Epic": "New SubEpic"}
    movable_under = ("Epic", "SubEpic")
    # Its move of its story tests follows the epic to its folder and keeps every path on the story map.
    moves_keeping_paths = CodeHeld.moves_keeping_paths | {"move_story_tests"}
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    schema_types = ("epic", "subEpic", "storyNode")
    fact_tools = {"decomposedInto": "new_story"}
    facts_not_edited = {"uses": "derived: the home modules of what its stories demonstrate and invoke"}
    editable_fields = {"estimate": str}

    @classmethod
    def loaded_types(cls) -> tuple[str, ...]:
        """An epic's tools name an epic under the story map and one under another epic, a sub-epic, alike."""
        return ("Epic", "SubEpic")

    tool_details = {
        "edit_field": "An estimate is kept on a line of its own that opens with approx, such as `* approx 4-5 more stories`, which tells it from a person's bullets: 3 sprints is written approx 3 sprints.",
    }
    story_class = Story
    """The story class this format's epics hold; an epic copied into this format makes its stories of it, and its
    story map makes a new story of it."""

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type[PersistentNode]:
        """The epic class adapter's format makes its maps of."""
        return adapter.epic_class

    def __init__(self, name: str, sequential_order: int = 0):
        super().__init__(name, sequential_order)
        self._epics = ModelChildren(self, "decomposedInto")
        self._stories = ModelChildren(self, "decomposedInto")
        self.examples = Examples(self)
        self.descendants = Descendants(self)
        self.headings = Headings()
        # The sub-epics and stories under it that only story tests hold, each its node type and name, which a read of
        # the story map alone takes from the graph rather than reading the story tests (``held_elsewhere``).
        self.parts_held_elsewhere: Tuple[Tuple[str, str], ...] = ()

    def _copy_fields(self, original: "Epic", copy_part: CopyPart) -> None:
        self.sequential_order, self.estimate = original.sequential_order, original.estimate or ""
        self.written = original.written
        self.node_links = original.node_links
        self.headings = Headings(original.headings)
        self.description_text = original.description_text
        self.epics = [copy_part(child, type(self)) for child in original.epics]
        self.stories = [copy_part(story, type(self).story_class) for story in original.stories]
        self.examples = original.examples.clone(self)
        self.take_code_from(original)

    @property
    @data_field
    def epics(self) -> List["Epic"]:
        return self._epics

    @epics.setter
    def epics(self, epics: List["Epic"]) -> None:
        self._epics.refill(epics)

    @property
    @data_field
    def stories(self) -> List["Story"]:
        return self._stories

    @stories.setter
    def stories(self, stories: List["Story"]) -> None:
        self._stories.refill(stories)

    @property
    def parts(self) -> List["StoryNode"]:
        return [*self.epics, *self.stories]

    def holding(self, part: "StoryNode") -> List["StoryNode"]:
        return self._epics if isinstance(part, Epic) else self._stories

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> "StoryMap":
        """Rename this epic or sub-epic, save its story map and return it. Its folder under ``story_tests`` goes to the
        one its new path names, with the story files of every story under it, since the folder alone gives each file its
        path. Refused with StoryMapEditRefused: a name that names a folder that is there already, and a rename that would
        move a file changed outside this session since the graph read it
        (``OpenedStoryMap.folder_made_ready_to_move``)."""
        return super().rename(name)

    def new_epic(self, name: str) -> ChildMade:
        """Add a sub-epic called name to this epic; save its story map and return it. A name that gives the path of a
        sub-epic this epic holds already is refused with StoryMapEditRefused (``StoryMap.refuse_epic_named``), as is no
        name."""
        self.story_map.refuse_epic_named(name, self, "new_epic")
        return self.epics.made(type(self)(name, len(self.epics) + 1))

    def new_story(self, name: str, actor: str = "", kind: str = "") -> ChildMade:
        """Add a story called name to this epic, for actor, the one its heading points from, when one is given, of the
        kind named: user (the default), system or technical; save its story map and return it. A name another story on
        the map has is refused with StoryMapEditRefused (``StoryMap.refuse_story_named``), as is any other kind."""
        self.story_map.refuse_story_named(name, self, "new_story")
        story_type = _story_kind(kind, self, "new_story")
        added = self.story_map.story_class(name, len(self.stories) + 1)
        added.story_type = story_type
        added.actors = actors_in(actor)
        return self.stories.made(added)

    @mcp
    @agent_tool
    @persisted
    def move_under(self, parent: "StoryNode") -> "StoryMap":
        """Move this epic or sub-epic, with every node under it, to be the last sub-epic of parent, an epic or sub-epic
        of the same story map that need hold no sub-epics yet; save the map and return it. A parent under this epic is
        refused with StoryMapEditRefused. Each link from another practice's file to a path the move changed is rewritten
        to the new path (*LinksToMoved*)."""
        return self.moved_to_end_of(parent)

    @mcp
    @agent_tool
    @persisted
    def move_story_tests(self, old_path: str) -> "StoryMap":
        """Move the story files a move left in the folder old_path names under story_tests, this epic's path before the
        move, to the folder its path names now, as a move under another epic now moves them
        (``OpenedStoryMap.story_folder_moved``); save the map and return it. A folder that holds none of them, as once
        they moved, changes nothing."""
        return self.story_map.opened.save_story_tests_moved(self, old_path)

    def refused_before_logging(self, edit: str, arguments: Mapping[str, Any]) -> None:
        """Refuse a move of its story tests (``move_story_tests``) before it is kept in the change log, as the move
        refuses it (``OpenedStoryMap.refused_story_tests_move``), and any other edit as a story map node refuses it."""
        if edit == "move_story_tests":
            self.story_map.opened.refused_story_tests_move(self, str(arguments["old_path"]))
            return
        super().refused_before_logging(edit, arguments)

    def _field_saved(self, field: str, value: Any) -> None:
        self.estimate = as_estimate(value)
        self.story_map.opened.save_estimated(self)

    def code_edit_written(self, format: str, change: NodeChange) -> bool:
        """Write the epic's edit in the story tests of format, which write no estimate: a new sub-epic or story has no story test yet, and a
        removal leaves the story tests under it for the person to keep or delete, so neither writes anything; a move of
        the epic, or of story files a move left behind, took its story tests with its folder when it was made
        (``OpenedStoryMap.story_folder_moved``). A rename writes the epic's new name where they name it."""
        if change.operation in ("new_epic", "new_story", "remove", "edit_field", "move_under", "move_before", "move_story_tests"):
            return True
        return super().code_edit_written(format, change)

    @property
    def moves_its_folder(self) -> bool:
        return True

    @property
    def is_off_the_map(self) -> bool:
        """Whether only story tests give this epic, read from one of them or from its folder, no story map naming it."""
        return not is_story_map_file(file_of(self))

    @property
    def stories_on_the_map(self) -> List["Story"]:
        """This epic's stories the story map writes, in order: every one but those only a scenarios file or a story
        test writes, which sit under it as their files' folders place them (``NOT_ON_STORY_MAP``, issue 296), and which a
        write of the map leaves out."""
        return [story for story in self.stories if not story.is_off_the_map]

    @property
    def is_sub_epic(self) -> bool:
        """An epic nested under another epic."""
        return isinstance(self.parent, Epic)

    @property
    def removal_kind(self) -> str:
        return "sub-epic" if self.is_sub_epic else "epic"

    @property
    def removed_with(self) -> str:
        """Its sub-epics and stories at any depth, which go with it, as its folded lane says them too."""
        return listed([counted(len(self.descendants.epics()), "sub-epic", "sub-epics"), counted(len(self.descendants.stories()), "story", "stories")])

    @property
    def recorded_type(self) -> str:
        return "SubEpic" if self.is_sub_epic else "Epic"

    @property
    def top_epic(self) -> "Epic":
        """The epic of the story map this epic sits under: itself when it is one."""
        return self.parent.top_epic if self.is_sub_epic else self

    def record(self, recording: StoryRecording, parent: "Node") -> None:
        """Add this epic or sub-epic under parent, the practice's root or its epic's node, then its sub-epics and its
        stories."""
        node = recording.add_part(self)
        recording.graph.edges.link("decomposedInto", parent, node)
        for child in self.epics:
            child.record(recording, node)
        for story in self.stories:
            story.record(recording, node)

    def recorded_as(self, recording: StoryRecording) -> RecordedPart:
        """This epic as recording writes it. An epic sits on its own heading when it was read from the first file any story under it was read from,
        such as a story map's `# (E)` line; else on the line that names it in that file. Prose above the headings that
        names an epic never places it there, so the epics keep the order the map writes them in."""
        story_file = self._first_story_file() or file_of(self)
        folder = self._folder_above(story_file)
        read_here = file_of(self) == story_file and bool(self.source.start_line)
        self.source = self.source if read_here else recording.name_span(story_file, self.name, folder)
        self.load_map_facts()
        self.evidence = self._evidence_in(recording, story_file)
        return RecordedPart(self.recorded_id, self.source, {**({ESTIMATE_FACT: self.estimate} if self.estimate else {}), **self.headings.facts})

    @property
    def recorded_id(self) -> str:
        """The graph id its node is recorded under: its kind, Epic or SubEpic, the folder it is recorded in, and its
        name. An epic the story map holds, and no story test, is recorded in its map's folder under the path of the
        epics above it (``_folder_on_map``), whether its stories are on the map or it has none yet: by its folder and
        name alone, an empty sub-epic added under one epic was the node of an empty one of its name under another, so
        the add was refused and the next one under that epic was written under the other (card d14c73431a2e); and a
        sub-epic just added took another id once a read found a story under it, so a page that drew it by the id its
        add answered opened a node the graph no longer held, and its stories and scenarios were gone from the
        Knowledge Graph (card e7d17b341253). An epic whose own heading is in a story test, one the
        map does not write, is recorded in that test's folder, as a whole read records it: the epics above it differ
        between a whole read and a read of the map alone (card e969c8dd9a52)."""
        read_from = next((file for file in (self._first_story_file(), file_of(self)) if file and not is_story_map_file(file)), "")
        folder = self._folder_above(read_from) if read_from else self._folder_on_map()
        return f"stories:{self.recorded_type}:{folder}:{self.name}"

    def _folder_on_map(self) -> str:
        """The folder an epic no story file is read for is recorded in: its map's, then the kebab path of each epic
        above it, so it is named by its place on the map, as its path names it."""
        above: List[str] = []
        holder = self.parent
        while isinstance(holder, Epic):
            above.insert(0, Name(holder.name).kebab)
            holder = holder.parent
        return "/".join([self._folder_above(file_of(self)), *above])

    def _folder_above(self, story_file: str) -> str:
        """The folder this epic is recorded in: the one story_file sits in, and for a top epic that holds sub-epics the
        folder above that, since its first story file sits in a sub-epic's folder."""
        parts = [part for part in story_file.split("/") if part][:-1]
        if not self.is_sub_epic and self._holds_sub_epics and parts:
            parts = parts[:-1]
        return "/".join(parts) or "."

    def _first_story_file(self) -> str:
        """The first file any story under this epic was read from, a story the story map holds before one only a story
        test holds (``NOT_ON_STORY_MAP``); empty when none names a file. A story test that holds a story the map does
        not puts that story under the epic its folder names, so an epic the map declares would otherwise be placed on
        the test's lines, and a view of the map, which keeps only what the map writes, would drop the epic and all
        under it. For the same reason an epic the map writes with no story of its own on the map, which holds only such
        stories, is placed on its own heading, not on a story test: empty here, so its own file places it."""
        stories = self.descendants.stories()
        on_map = [story for story in stories if not story.get_fact(NOT_ON_STORY_MAP)]
        if not on_map and self.has_source_file and self.source.start_line:
            return ""
        ordered = on_map + [story for story in stories if story.get_fact(NOT_ON_STORY_MAP)]
        return next((file for story in ordered for file in [file_of(story)] if file), "")

    def _evidence_in(self, recording: StoryRecording, story_file: str) -> List[str]:
        """What this epic declares, else its sub-epic file's opening docblock, else the labels its children carry."""
        if self.evidence:
            return list(self.evidence)
        declared = recording.source_of(story_file).evidence if self.is_sub_epic else []
        if declared:
            return declared
        labels: List[str] = []
        for child in self.epics:
            labels.extend(child._evidence_in(recording, child._first_story_file()))
        for story in self.stories:
            labels.extend(story.evidence)
        return list(dict.fromkeys(labels))

    def load_map_facts(self) -> None:
        """Keep the facts the story map's rules read about this epic (``map_facts``)."""
        self.set_facts(self.map_facts)

    @property
    def map_facts(self) -> Dict[str, Any]:
        """The facts the story map's rules read about this epic, as the parts it holds now give them. An epic
        is sized by its sub-epics and stories, against the band of its layer, and may name the verb all its stories open
        with: those it holds, and those only story tests hold under it (``parts_held_elsewhere``)."""
        facts = self._name_facts()
        held_elsewhere = self.parts_held_elsewhere
        facts.count(len(self.epics) + len(self.stories) + len(held_elsewhere), LAYER_BANDS.of_layer(self._holds_sub_epics, self.is_sub_epic))
        story_names = [*(story.name for story in self.stories), *(name for kind, name in held_elsewhere if kind == "Story")]
        facts.judge(shared_verb=shared_opening(story_names))
        return facts.facts

    @property
    def _holds_sub_epics(self) -> bool:
        """Whether a sub-epic sits under this epic: one it holds, or one only story tests hold (``parts_held_elsewhere``)."""
        return bool(self.epics) or any(kind != "Story" for kind, _name in self.parts_held_elsewhere)

    @property
    def depth(self) -> int:
        parent = self.parent
        if not isinstance(parent, Epic):
            return 0
        if not isinstance(parent.parent, Epic):
            return 0
        return parent.depth + 1

    def leaf_epics(self) -> List["Epic"]:
        """The epics whose stories sit in columns under this epic: its innermost sub-epics, or itself when it has none."""
        if not self.epics:
            return [self]
        return [leaf for child in self.epics for leaf in child.leaf_epics()]


@identity("file")
@language_adapter(language="typescript")
@agent_toolset
class StoryMap(StoryNode, FormatAdapter):
    """A story map: its epics, and the increments that deliver its stories. One opened in a session through its tools
    (``load``) holds the file it was read from (an *OpenedStoryMap*) and saves itself there after every edit."""

    @property
    def said_name(self) -> str:
        """The map as a refusal names it to the person: the story map, never the name of its class a map with no title
        is given."""
        return "the story map"

    # A story map opened in a session writes only its own file and the formats chosen beside it, under the session's
    # roots.

    _semantic_type_name = "StoryMap"
    # What its own new_epic and new_increment add, written by hand, so no tool is made for them (*DeclaredTools*).
    child_kinds = {"Epic": {}, "Increment": {}}
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    fact_tools = {"decomposedInto": "new_epic"}
    facts_not_edited = {"belongsTo": "the story map is the root"}
    epic_class = Epic
    """The epic class this format's maps are made of; a map copied into this format makes its epics of it."""
    increment_class = Increment
    """The increment class this format's maps are sliced by."""

    def __init__(self, graph: Optional[Graph] = None) -> None:
        super().__init__(name="StoryMap", sequential_order=0, graph=graph)
        self._epics = NumberedChildren(self, "decomposedInto")
        self._increments = NumberedChildren(self, "increments")
        self.examples = Examples(self)
        self.descendants = Descendants(self)
        self.test_scenarios = StoryTestScenarios(self)
        # The stories a scenarios file specifies that this map does not hold and whose file's folders name no epic of
        # it. Each is recorded on a graph with its scenarios, under no epic and marked ``not_on_story_map``, so a file
        # that names a story the map lacks is seen rather than left out; one whose folders name an epic of the map sits
        # under that epic instead (``MarkdownStoryMap._keep_unplaced``, issue 296).
        self.unplaced_stories: List[Story] = []
        # The files this map was read from, so recording the map on a graph finds each node's lines without reading a
        # file again.
        self.sources = StorySources()
        # Where each node links in the folder this map was placed in to be drawn; none until a render places it.
        self.links = None
        # The file it was opened from in a session, which saves it after every edit; nowhere for a map read any other
        # way, which saves no edit.
        self.opened: "OpenedStoryMap | UnopenedStoryMap" = UnopenedStoryMap(self)
        # The file that keeps its increments and writes them on a save (``write(increments)``), such as the thin slice
        # beside a markdown story map; None for a map that keeps none.
        self.slicing = None

    @property
    def story_class(self) -> type:
        """The story class this format's maps hold: the one its epics hold."""
        return self.epic_class.story_class

    def blank(self) -> "StoryMap":
        """A map of this format holding nothing, made with this map's settings, such as a code map's tests root."""
        return type(self)()

    def copy_of(self, source: "StoryMap") -> "StoryMap":
        """source copied into this format's node classes, with this map's settings, so this format's nodes write it. It
        is asked of a map, not its class, because a code format copies with its own settings."""
        copy = self.blank()
        copy._copy_fields(source, _as_part_class)
        return copy

    def clone(self) -> "StoryMap":
        """A copy of this map with its settings, each epic and increment a clone keeping the class it has."""
        copy = self.blank()
        copy._copy_fields(self, _as_own_class)
        return copy

    def _copy_fields(self, original: "StoryMap", copy_part: CopyPart) -> None:
        """Take original's description and examples, its epics as copy_part copies them, and its increments, each
        delivering the copies of the stories it delivered."""
        self.description_text = original.description_text
        self.examples = original.examples.clone(self)
        for epic in original.epics:
            self.epics.append(copy_part(epic, self.epic_class))
        StoryCopies(original, self).copy_increments(lambda increment: copy_part(increment, self.increment_class))

    def placed_in(self, file: str, text: str) -> "StoryMap":
        """This map, read from text, the file called file: it keeps the text as one of its sources, and each epic and
        everything under it names the file."""
        self.sources.add(file, text)
        self.descendants.place_in(file)
        return self

    def opened_from(self, path: Path, project: Path) -> "StoryMap":
        """The story map an edit to the file at path writes back, each node naming the file from project: the file
        read by this format."""
        return self.read_file(path, project)

    def with_scenarios_of(self, path: Path, project: Path, files: List[Path]) -> "StoryMap":
        """The story map in the file at path, each story given the scenarios files give it: what a refresh that reads
        some stories' files again takes their places and scenarios from. This format reads the map as a whole read
        does; the markdown map reads only those of files beside it."""
        return self.read_file(path, project)
    @classmethod
    @tool_subject
    def load(cls, file: str, *, call: ToolCall) -> "StoryMap":
        """The story map in file, a Stories file named from the project: a story map, a scenario file, or a story test,
        as the knowledge graph of the session the call works in holds it, which the tools edit and save there. A file
        outside the session's roots is refused (PathOutsideRootsError). Two nodes one call names in the file, as a move
        names the story moved and the story it goes before, are loaded from one map, made once
        (``ToolCall.made_once_while_loading``): the second load made the map from the graph again, 85-90 ms on this
        repository's story map (card 2f5349326f11)."""
        session = call.session
        path = session.paths.path_named(file)

        def shown() -> StoryMap:
            files = session.session_files.file_manager
            files.read(os.path.relpath(path, files.workpath))
            return (MAPS_KEPT_AFTER_EDITS.taken(path, session) or OpenedStoryMap(path, session)).shown(call)

        return call.made_once_while_loading(f"story map {path.resolve()}", shown)

    @classmethod
    @mcp
    @agent_tool
    def open_in_session(cls, *, pages: list[str] | None = None, call: ToolCall) -> "StoryMap":
        """Return the story map of the session open in the project: the file the session's story map fidelity
        writes (its session output), markdown before drawio, never another map that lies under the session's roots.
        The map's file and the drawings and thin slice beside it are read again first when a hand changed them since
        the graph read them, so the Story UI shows a hand edit at its next poll. pages names the pages the map is shown
        on, such as story-ui for its cards and story-ui-lanes for its lanes, whose kept open and closed nodes the map
        answers with it (pages_open_nodes), each followed through every rename and move since (OpenNodes), so a page
        draws its nodes as the person left them with no call of its own."""
        session = call.session
        stories = session.graph.practices.of(cls.practice_class)
        # The declared paths alone: listing the fidelity's files places every file of the practice, which took the
        # server seconds on each poll after the graph changed.
        declared = stories.fidelities.entries["story_map"].session_output.written.output_paths()
        there = [path for format in ("markdown", "drawio") for path in declared.get(format, []) if (session.checkout.root / path).is_file()]
        if not there:
            raise SessionHasNoStoryMap(session.name, cls, said=f"{session.name} has no story map where the session writes its story map")
        file = session.checkout.root / there[0]
        session.graph.reads.read_changed_by_hand([file, *map_files_beside(file)])

        def made() -> StoryMap:
            session.session_files.file_manager.read(os.path.relpath(file, session.session_files.file_manager.workpath))
            return OpenedStoryMap(file, session).shown()

        # The Story UI asks every two seconds; a map nothing changed since is answered as it was last shown.
        shown = SHOWN_MAPS.shown_for(session, made)
        return shown.shown_on(session.pages_kept_nodes(pages)) if pages else shown

    # The open and closed nodes of the pages a read named, answered with the map (shown_on); none for any other read.
    _pages_open_nodes: tuple["OpenNodesHeld", ...] = ()

    def shown_on(self, kept: list["OpenNodes"]) -> "StoryMap":
        """This map as answered to the pages kept names, carrying the nodes each keeps open and closed, each with the id
        of this map's own part at its path: found among the parts the map holds, never in the graph, so the Story UI's
        read is answered at once while an edit or a whole read holds the graph's reads, as the map itself is
        (*ShownMaps*). A copy that shares every node, so the map held for the next read answers no page's nodes."""
        ids = {part.read_path: part.node_id for part in self.written_parts if part.read_path and part.node_id}
        practice = self.practice_key
        answered = copy.copy(self)
        answered._pages_open_nodes = tuple(OpenNodesHeld.of(page, lambda node: ids.get(node.path) if node.practice == practice else None) for page in kept)
        return answered

    @property
    @data_field
    def pages_open_nodes(self) -> list["OpenNodesHeld"]:
        """The open and closed nodes of each page the read named (open_in_session's pages), in the order named; none for
        a read that named none."""
        return list(self._pages_open_nodes)

    @property
    @data_field
    def file(self) -> Annotated[str, SourceFile]:
        """The file it was opened from, as a path from the project; empty for a map read any other way."""
        return self.opened.file

    @property
    @data_field
    def file_version(self) -> str:
        """The version of its file's content as the map is answered (``OpenedStoryMap.file_version``): a page showing the
        map whole sends it with its wait for the graph's edits (``Session.graph_changes_after``'s shown_whole), and reads
        the map whole once told that a hand changed the file, which no node tool wrote, so the change log never names it
        (card d0f0765cf550); empty for a map read any other way."""
        return self.opened.file_version

    @property
    @data_field
    def position(self) -> int:
        """The session graph's change log's last position when the map was made from the graph: a page told of an edit
        past it reads the map again until a map holds it (*ShownMaps*); 0 for a map read any other way."""
        return self.opened.shown_at

    @property
    @data_field
    def formats(self) -> "FidelitySessionOutput":
        """What the fidelity declaring its file keeps in the session: the formats it offers, and the ones chosen, which
        a save renders beside its file."""
        return self.opened.fidelity.session_output

    @property
    @data_field
    def format_states(self) -> List[FormatState]:
        """Where each format its fidelity offers stands against the session graph's change log for that fidelity:
        switched on or off for it, how many of the practice's changes it has not written for it, and what failed on its
        last write; whether its edits wait (``edits_wait``) is read from them."""
        if not self.opened.file:
            return []
        fidelity, graph = self.opened.fidelity, self.opened.graph
        chosen = self.formats.chosen_formats
        return [graph.format_state(FidelityFormat.of(fidelity, format), format in chosen) for format in self.formats.offered_formats]

    @property
    @data_field
    def edits_wait(self) -> bool:
        """Whether the edits made wait in the session graph's change log, a format switched on for the map having failed
        its last write, as on a file changed by hand: a page says they wait there until a press on that format's count in
        the guidance panel writes them (``Session.synch_format``), and never that they are saved."""
        return any(state.active and state.failure for state in self.format_states)

    @property
    @data_field
    def refusal(self) -> str:
        """Why an edit to it is not saved, such as a scenario file opened to be read, or two of its stories a person
        gave one name (``same_named_stories``); empty when edits are saved."""
        return self.opened.refusal or next((self._called_alike(held, copy) for held, copy in self.same_named_stories), "")

    @property
    @data_field
    def text_left(self) -> str:
        """The scenarios file a move of a story's scenarios (``Story.move_scenarios_to``) left heading no story yet kept,
        and the text in it the other file has no place for; and each line of a scenario made plain
        (``Scenario.make_plain``) that still names a column of its Examples table; empty on every other answer."""
        return self.opened.text_left

    @property
    @data_field
    def scenarios_left(self) -> str:
        """Each scenario a write of a story's missing scenarios (``Story.write_missing_scenarios``) left out of its story
        tests, with the test in another language its ``Test:`` line names; and a scenario made plain
        (``Scenario.make_plain``) that a story test of its story does not hold; empty on every other answer."""
        return self.opened.scenarios_left

    @property
    @data_field
    def code_taken(self) -> str:
        """Each line of code a person wrote in a step, a scenario or an example's scenario that its removal (``remove``)
        took out with it, under its story test and its line there; empty on every other answer."""
        return self.opened.code_taken

    @property
    @data_field
    def code_left(self) -> str:
        """Each line of code a person wrote in a step whose words a cell of an example changed (``Example.edit_field``),
        under its story test and its line there, since no tool changes it and it may still use the value the cell held;
        and each line of the realization block that set up several givens together, under its scenarios file, when one of
        them is taken out (``Step.remove``), since it may set up that one; each line of a story test an edit of a step
        left as it is, since it says another step (*SaidOtherwise*); and, of a scenario made plain
        (``Scenario.make_plain``), each line that still runs it for each row or stands in a step that names a column;
        and each browser story test that cannot take a step or a scenario the edit puts in, with what to write there;
        empty on every other answer."""
        return self.opened.code_left

    @property
    @data_field
    def givens_not_run(self) -> str:
        """Each story test an edit of a background (``new_background``, ``new_given``, a given's ``rename``, ``remove`` or
        ``new_continuation``) is written in whose project never runs that background, such as one whose own copy of
        ``story_test.py`` is older than the template, with what to do about it; empty on every other answer."""
        return self.opened.givens_not_run

    @property
    @data_field
    def text_taken(self) -> str:
        """Each bullet of the thin slice a removed story (``remove``) took out with it; and, of a story an increment
        delivers or retires no more, what its bullet said besides its name; empty on every other answer."""
        return self.opened.text_taken

    @idempotent
    @mcp
    @agent_tool
    def show(self, pages: list[str] | None = None, *, call: ToolCall) -> "StoryMap":
        """Return the story map as the session's knowledge graph holds its file now, with the formats chosen for its
        fidelity and, when an edit would not be saved, why, its file and the drawings and thin slice beside it read again
        first when a hand changed them since the graph read them (``OpenedStoryMap.shown_with_hand_edits``). Showing it
        writes nothing; every tool names the part it edits by its path on the knowledge graph. pages names the pages the
        map is shown on, as open_in_session's do; a map read by its file is shown on pages of its own, each named for its
        file (``page_of_file``), whose kept open and closed nodes the map answers with it (pages_open_nodes), so a page
        opened on a map's file draws its cards and folds as the person left them with no call of its own."""
        shown = self.opened.shown_with_hand_edits()
        if not pages:
            return shown
        return shown.shown_on(call.session.pages_kept_nodes([page_of_file(page, shown.file, call.session.checkout.root) for page in pages]))

    @mcp
    @agent_tool
    def activate_format(self, format: str, *, call: ToolCall) -> "StoryMap":
        """Make format active for the fidelity declaring the map's file, saved in the session, and write in it every
        change of the session graph's change log it has not written (graph.synch); return the map. A format the
        fidelity does not write is refused."""
        self.formats.choose_format(format, True)
        self.opened.graph.synch(call)
        return self.opened.shown()

    def new_epic(self, name: str) -> ChildMade:
        """Add an epic called name to the map; save the map and return it. A name that gives the path of an epic the
        map holds already, or no name, is refused with StoryMapEditRefused (``refuse_epic_named``)."""
        self.refuse_epic_named(name, self, "new_epic")
        return self.epics.made(self.epic_class(name, len(self.epics) + 1))

    def new_increment(self, name: str) -> ChildMade:
        """Add an increment called name to the map, delivering no story yet; save the map and return it. A map that
        keeps no increments, such as a scenario file, refuses it with StoryMapEditRefused, as does no name or one an
        increment of the map has (``refuse_increment_named``)."""
        if not self.opened.keeps_increments:
            raise StoryMapEditRefused(self, "new_increment", f"{self.file} keeps no increments")
        self.refuse_increment_named(name)
        return self._increments.made(self.increment_class(name, len(self.increments) + 1))


    def code_edit_written(self, format: str, change: NodeChange) -> bool:
        """A new epic or increment has no story test, so it has nothing to write in code."""
        if change.operation in ("new_epic", "new_increment"):
            return True
        return super().code_edit_written(format, change)

    @property
    @data_field(reference=True)
    def scope(self) -> List["StoryNode"]:
        """The part of this map the ticket of the session it was opened in covers, in map order: each story the ticket
        links and each epic above one, at the paths the graph's filter keeps them at (``OpenedStoryMap.in_scope``), each
        sent by its file and path. None when the session links no story, or the map was opened in no session."""
        kept = self.opened.in_scope
        return [part for part in self.written_parts if isinstance(part, (Epic, Story)) and part.read_path in kept]

    @property
    def parts(self) -> List["StoryNode"]:
        return [*self.epics, *self.increments]

    @property
    def written_parts(self) -> List["StoryNode"]:
        """Every part its formats write: each epic, story, background, scenario, step, example and
        increment, in map order."""
        found: List[StoryNode] = []
        pending: List[StoryNode] = list(self.parts)
        while pending:
            part = pending.pop(0)
            found.append(part)
            held = [*part.parts, *part.examples.values()] if isinstance(part, Epic) else list(part.parts)
            if isinstance(part, Story):
                held = [*part.examples.values(), *part.backgrounds, *held]
            if isinstance(part, Scenario):
                held = [*part.backgrounds, *held]
            if isinstance(part, Background):
                held = [*part.steps, *part.examples.values()]
            pending[:0] = held
        return found

    def refuse_same_named_stories(self, operation: str) -> None:
        """Refuse operation with StoryMapEditRefused when two stories under one epic of this map carry one name: they
        are at one path, which the knowledge graph names a story by, so it reads the two as one node."""
        for held, copy in self.same_named_stories[:1]:
            raise StoryMapEditRefused(self, operation, self._called_alike(held, copy))

    @property
    def same_named_stories(self) -> List[tuple]:
        """Each two stories under one epic of this map a person gave one name, as (above, below): they are at one path,
        which the knowledge graph names a story by, so it reads them as one node, shown in both places, and the second
        is not reachable until one is renamed in the file. Two stories of one name under two epics are at two paths."""
        first: Dict[tuple, Story] = {}
        pairs: List[tuple] = []
        for part in self.written_parts:
            if isinstance(part, Story):
                held = first.setdefault((id(part.parent), part.name), part)
                if held is not part:
                    pairs.append((held, part))
        return pairs

    def _called_alike(self, held: "Story", copy: "Story") -> str:
        """Why two stories called alike under one epic stop an edit, naming their name and the epic they sit under."""
        return (f"two stories of {self.file} under {held.parent.name} are called {held.name}: they are at one path, which the "
                f"knowledge graph names a story by, so it reads them as one; rename one of them in the file")

    def refuse_story_named(self, name: str, node: StoryNode, operation: str) -> None:
        """Refuse operation on node with StoryMapEditRefused when a story of this map other than node is called name:
        the knowledge graph names a story by its file and its name, so two stories of one name in one file would be
        read as one, and the second would no longer be reachable."""
        if any(isinstance(part, Story) and part is not node and part.name == name for part in self.written_parts):
            raise StoryMapEditRefused(node, operation, f"another story on {self.file} is called {name}: the knowledge graph names a story by its file and its name, so two stories of one name would be read as one")

    def refuse_epic_named(self, name: str, holder: "StoryNode", operation: str) -> None:
        """Refuse operation on holder, this map or one of its epics, in plain words (*NodeNameRefused*) when name gives
        no path, or the path of an epic holder already holds: the knowledge graph names an epic by its path, so a second
        one there would be read as the first, and its stories would land under it."""
        kind = "an epic" if holder is self else "a sub-epic"
        if not Name(name).kebab:
            raise NodeNameRefused(holder, operation, f"{kind} needs a name")
        held = next((epic for epic in holder.epics if Name(epic.name).kebab == Name(name).kebab), None)
        if held is None:
            return
        raise NodeNameRefused(holder, operation, f"{holder.said_name} already holds {kind} called {held.name}")

    def refuse_increment_named(self, name: str) -> None:
        """Refuse a new increment called name in plain words (*NodeNameRefused*) when it gives no path, or one an
        increment of this map has already: the knowledge graph names an increment by its path, as it does an epic."""
        if not Name(name).kebab:
            raise NodeNameRefused(self, "new_increment", "an increment needs a name")
        held = next((increment for increment in self.increments if Name(increment.name).kebab == Name(name).kebab), None)
        if held is not None:
            raise NodeNameRefused(self, "new_increment", f"{self.said_name} already holds an increment called {held.name}")

    def part_with(self, read_path: str) -> StoryNode:
        """The part of this map the knowledge graph held at read_path when the map was shown, the map itself for its
        own path; StoryNodeNotFound when none was."""
        found = next((part for part in [self, *self.written_parts] if part.read_path == read_path), None)
        if found is None:
            raise StoryNodeNotFound(read_path, StoryNode)
        return found

    def paths_under_nearest(self, read_path: str) -> PathsUnderNearest:
        """The paths this map holds right under the nearest parent of read_path it holds (*PathsUnderNearest*)."""
        return PathsUnderNearest.of(read_path, [part.read_path for part in self.written_parts if part.read_path])

    def holding(self, part: "StoryNode") -> List["StoryNode"]:
        return self._increments if isinstance(part, Increment) else self._epics

    @property
    @data_field
    def epics(self) -> List[Epic]:
        return self._epics

    @epics.setter
    def epics(self, epics: List[Epic]) -> None:
        self._epics.refill(epics)

    @property
    @data_field
    def increments(self) -> List[Increment]:
        return self._increments

    @increments.setter
    def increments(self, increments: List[Increment]) -> None:
        self._increments.refill(increments)

    def record(self, practice: "PracticeGuidance", *, on_node: Optional[Callable[[str], None]] = None) -> None:
        """Write this map's epics, stories, backgrounds, scenarios, steps, and examples onto practice, the practice
        that holds Stories in a graph; on_node hears each story as it is written. The graph's schema edges are synced
        once, after the last node, not each time a node is placed: this map is not on the graph, so holding its own
        syncs holds nothing, and syncing at every node made a recording grow with the square of the map's size."""
        self.record_with(StoryRecording(self, practice, on_node))

    def record_with(self, recording: StoryRecording) -> None:
        """Write this map onto the graph as recording writes it, beside the nodes it keeps (``StoryRecording.keep``)."""
        with _schema_edges_held_on(recording.practice):
            recording.write()

    def record_stories_read_again(self, practice: "PracticeGuidance", counted_again: List["Node"]) -> None:
        """Write onto practice only the stories of this map whose parts a refresh dropped, each onto the story node the
        graph holds, and the stories off the map it dropped, the parts of counted_again, the top epics they sat under,
        counted again (``StoryRecording.write_stories_read_again``)."""
        with _schema_edges_held_on(practice):
            StoryRecording(self, practice, None).write_stories_read_again(counted_again)

    def record_increments(self, practice: "PracticeGuidance", node_of: Callable[["StoryNode"], Optional["Node"]]) -> None:
        """Write only this map's increments onto practice, each delivering the story nodes the graph already holds for
        its stories (node_of), as a read of the thin slice alone does."""
        with _schema_edges_held_on(practice):
            StoryRecording(self, practice, None).write_increments(node_of)


def _schema_edges_held_on(practice: "PracticeGuidance") -> ContextManager[None]:
    """Hold the schema edges of the graph practice is on until a recording onto it is finished; nothing to hold for a
    practice on no graph."""
    graph = practice.reading.graph
    return graph.schema_edges.held() if graph is not None else nullcontext()


class NumberedChildren(ModelChildren):
    """The epics or increments of a story map, numbered in the order they stand: one appended takes the next number."""

    def append(self, held: StoryNode) -> None:
        super().append(held)
        _renumber(self)

    def insert(self, place: int, held: StoryNode) -> None:
        """Hold held at place, as an add at a place puts it (``ModelChildren.put``), every part numbered again in the
        order it now stands."""
        super().insert(place, held)
        _renumber(self)


class Descendants:
    """The epics and stories under an epic or a story map, at any depth, in map order, and the node a path names
    among them: what a story map is searched and placed by."""

    def __init__(self, holder: "Epic | StoryMap") -> None:
        self._holder = holder

    def epics(self) -> List[Epic]:
        """Every epic nested under its holder, each before its own children."""
        return [found for epic in self._holder.epics for found in (epic, *epic.descendants.epics())]

    def stories(self) -> List["Story"]:
        """Every Story its holder and its nested epics hold, in map order."""
        return [story for epic in self._holding_stories() for story in epic.stories]

    def stories_named(self, names: List[str]) -> List["Story"]:
        """Its stories that names name, in the order names gives them; a name no story has adds nothing. A thin slice
        names the stories it delivers, so an increment read from one takes the map's stories through this."""
        first = self.stories_by_name()
        return [first[name] for name in names if name in first]

    def stories_by_name(self) -> Dict[str, "Story"]:
        """Each name one of its stories has, mapped to the first story in map order that has it."""
        first: Dict[str, "Story"] = {}
        for story in self.stories():
            first.setdefault(story.name, story)
        return first

    def place_in(self, file: str) -> None:
        """Name file on every epic and story under its holder, and on an epic holder itself, that names no file yet;
        the line stays unknown."""
        for node in [*self._holding_stories(), *self.stories()]:
            if not node.has_source_file:
                node.source = source_at(file)

    def _holding_stories(self) -> List[Epic]:
        """The epics whose own stories are its stories: an epic holder itself, then every epic under it."""
        own = [self._holder] if isinstance(self._holder, Epic) else []
        return [*own, *self.epics()]


class StoryTestScenarios:
    """The scenarios a story map's stories take from the story tests that specify them. A story test names the Story
    it specifies, and the markdown and the drawio of one story map each hold that Story, so every Story of that name
    takes its scenarios. A Story the map does not have takes nothing.

    Markdown and code that write the same story write the same scenarios, so they merge, whatever file the markdown is:
    the map's markdown gives each scenario and its steps, and a story test's scenario of the same name gives that
    scenario's steps their bodies and, where the markdown writes none, their realizations, and the examples it uses; a
    scenario only the code writes is added after the story's own. No scenario the markdown writes is lost to the code. A
    scenario the map only lists, with no steps, is the code's scenario of its name."""

    def __init__(self, story_map: "StoryMap") -> None:
        self._story_map = story_map
        # The map's stories by path, with the stories it was made from (``_stories_by_path``).
        self._by_path: tuple[List["Story"], Dict[str, List["Story"]]] | None = None

    def take(self, stories: List["Story"], file: str) -> None:
        """Merge the scenarios of each of stories, read from the story test file, into every Story of the same name,
        each scenario only the story test writes keeping it as its source; the story's backgrounds are the story test's
        when neither the map nor the story's scenarios file gives it one with steps, each read from that story test. A
        Background the scenarios file writes is the one every edit of it names, so the story test's, which says it
        again, is never recorded in its place. The line of file that writes the story itself, its story call, is kept among the
        story's headings, so a view opens the story there from its node."""
        for read, story in self._same_stories(stories, file):
            if not story.backgrounds and not any(background.steps for background in story.shared_backgrounds()):
                story.backgrounds = list(read.backgrounds)
                for background in story.backgrounds:
                    read_at = background.source or source_at(file)
                    background.source = source_at(file, read_at.start_line, read_at.end_line)
            story.scenarios = self._merged(list(story.scenarios), read.scenarios, file)
            if read.source is not None and read.source.file == file:
                story.headings.add(file, read.source.start_line)

    def drop(self) -> None:
        """Take every story's scenarios and backgrounds away, leaving the map: at a fidelity whose scenarios come from
        other files, the ones the map's own story tests hold are not read."""
        for story in self._story_map.descendants.stories():
            story.scenarios = []
            story.backgrounds = []

    def _merged(self, held: List["Scenario"], read: List["Scenario"], file: str) -> List["Scenario"]:
        """held, a story's scenarios, with each of read, a story test's, merged into the one the map's markdown writes
        of its name (``_same_scenario``), put in the place of one that writes no steps when the story test writes some,
        or added after them. Where neither writes a step, as just after story.new_scenario, the markdown's is kept, so the
        tools that name it by its scenarios file find it there (card 21d0ecf4fc85). Two story files in code that write one
        scenario, such as a shared story and its screen spec, each keep their own."""
        for scenario in read:
            index = next((at for at, own in enumerate(held) if _written_in_markdown(own) and _same_scenario(own, scenario)), None)
            if index is None:
                held.append(scenario)
            elif not held[index].steps and scenario.steps:
                held[index] = scenario
            else:
                held[index].take_code_of(scenario, file)
        return held

    def _same_stories(self, stories: List["Story"], file: str) -> List[tuple]:
        """Each read story beside each Story of the map at the first of its paths the map holds (``story_paths_in``); its
        scenarios placed in file at the lines they were read from."""
        for read in stories:
            for scenario in read.scenarios:
                read_at = scenario.source or source_at(file)
                scenario.source = source_at(file, read_at.start_line, read_at.end_line)
        # Each read story is at one path, so it is looked up there rather than compared with every story of the map.
        by_path = self._stories_by_path()
        held = (next((path for path in story_paths_in(file, read.name) if path in by_path), "") for read in stories)
        return [(read, story) for read, path in zip(stories, held) if path for story in by_path[path]]

    def _stories_by_path(self) -> Dict[str, List["Story"]]:
        """The map's stories by their path, worked out again only when the map holds other stories than when it was last
        worked out: a whole read takes every story test's scenarios onto one map, and working out every story's path for
        each story test was 143 walks of about 800 stories on this repository (card f872a04f3ef5)."""
        stories = self._story_map.descendants.stories()
        if self._by_path is not None and len(self._by_path[0]) == len(stories) and all(map(operator.is_, self._by_path[0], stories)):
            return self._by_path[1]
        by_path: Dict[str, List["Story"]] = {}
        for story in stories:
            by_path.setdefault(story.path_by(None), []).append(story)
        self._by_path = (stories, by_path)
        return by_path


def _written_in_markdown(scenario: "Scenario") -> bool:
    """Whether scenario was read from a markdown file: a story map or a scenarios file, not a story file in code."""
    return scenario.source is not None and Path(scenario.source.file or "").suffix.lower() in MARKDOWN_SUFFIXES


def _same_scenario(own: "Scenario", written_again: "Scenario") -> bool:
    """Whether written_again, a story test's scenario, writes own again: it has own's name under the same story, its
    local name in the story's path (``Node.local_name``), however either writes its words' case, and an outline's
    name without the row placeholder either writes after it (``: ${example}``) or within it, where markdown names the
    column (``Leave {selection} unchanged``) and code the row (``Leave ${row.example} unchanged``)."""
    return _without_placeholders(own.name) == _without_placeholders(written_again.name)


def _without_placeholders(written: str) -> str:
    """The local name of a scenario written as written (*scenario_local_name*), with every placeholder of a row within
    it left out too, ``{column}``, ``${row.column}`` or ``<column>``, as markdown and code each name the row their way."""
    return scenario_local_name(PLACEHOLDER_WITHIN.sub(" ", written))


def scenario_local_name(written: str) -> str:
    """The kebab name of a scenario written as written, with the row placeholder an outline's name may end with left
    out: ``Port the number: ${example}`` is ``port-the-number``."""
    return Name(_ROW_PLACEHOLDER.sub("", written)).kebab


def _renumber(nodes: List[StoryNode]) -> None:
    """Number nodes in the order they stand, from 1."""
    for i, node in enumerate(nodes, start=1):
        node.sequential_order = i
