"""PersistentNode. The base node a practice's node class extends, whose edits persist themselves: each edit is kept in
the graph's change log before it is made, and then written in the node's own lines in its format; a write the format
refuses is told to the chat and the change waits in the log for ``graph.synch``."""

from __future__ import annotations

import functools
import inspect
import json
import logging
import os
import typing
from collections import ChainMap
from collections.abc import Callable, Iterator, Mapping
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, Self, TypeVar

from harness.agent_tools import agent_tool
from harness.agent_tools.agent_tools import tool_subject
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.annotations.annotation import hosted_only
from harness.annotations.name import Name
from harness.graph.change_log import HAND_EDITS_MAKING, ChangeSource, FidelityFormat, NodeChange
from harness.graph.declared_tools import AddedBy, DeclaredTools, Needed
from harness.graph.edit_write import EditWrite
from harness.graph.field_text import FieldText
from harness.graph.files_of_edit import FilesOfEdit, edit_whole
from harness.graph.file_lines import SearchedTexts, long_path
from harness.graph.file_texts import FileChangedOutside, FileTexts
from harness.graph.files_of_change import held_back
from harness.graph.graph_reads import GraphLetGo
from harness.graph.model_node import ChildMade, ModelNode
from harness.graph.drawn_again import DrawnAgain, DrawnBefore
from harness.graph.practice_drawings import PracticeDrawings
from harness.graph.removal_places import RemovalPlaces
from harness.graph.held_still import HeldStill
from harness.graph.removal_written import RemovalWritten
from harness.graph.heading_links import HeadingLinks
from harness.graph.heading_node_lines import MARKED_LEVELS, HeadingNodeLines
from harness.graph.links_to_moved import LinksToMoved, LinksToRenumbered
from harness.graph.links_to_removed import LinksToRemoved
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_add import NodeAdd
from harness.graph.node_move import NodeMove, NodeMovedOnto, NodeNotMovable
from harness.graph.node_rename import NodeRename
from harness.graph.settled_heap import SETTLED_HEAP
from harness.graph.writes_put_off import WRITES_PUT_OFF
from harness.graph.named_lines import NamedLines
from harness.graph.node_lines import NodeLines
from harness.graph.node_links import LEADING_LINKS_TO_MOVED, LINK_EDITS, LinkEdit, WrittenLinks
from harness.graph.node_names import NodeNames
from harness.graph.write_failures import CodeFilesInConflict, EditNotSaved, EditWaitsInChangeLog, FailedWrite, HandEdit, HandEditConflict, NodeLeftAsItWas
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER, WritesAfterAnswer
from harness.installation.data_class import DataField, SourceFile, data_field, data_of, identity
from harness.markdown.format import Format
from harness.mcp.mcp_annotations import idempotent, mcp
from harness.process.whole_path import whole_path, whole_paths_kept

if TYPE_CHECKING:
    from harness.graph.change_log import ChangeLog
    from harness.graph.graph import Graph, Node, PracticeNodes
    from harness.graph.location import Location
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
    from harness.guidance.schema import SchemaType

Answer = TypeVar("Answer")

_LOG = logging.getLogger(__name__)


class NodeNotReplayable(LookupError):
    """A change in the log names a kind of node that cannot be found again to replay it, so the change stays in the log
    and the format it waits for stays behind."""

    def __init__(self, change: NodeChange) -> None:
        self.change = change
        super().__init__(f"change {change.position} ({change.operation} on {change.node_path} in {change.file}) names a {change.node_type}, which cannot be found again to replay it")


def persisted(edit: Callable[..., Answer]) -> Callable[..., Answer]:
    """edit, an edit tool of a persistent node, made to persist itself: kept in the graph's change log with the
    arguments it was called with, each node handed to it named by its path, then made (``PersistentNode.persist``) on
    the node as the graph holds it now (``again``), while no other edit of the graph is made and no read of files
    changes it (``GraphReads.unchanging``). A rename to a name another child of the node's parent has is refused before
    it is logged (*NodeRename*), whichever kind's rename it is, and so is a move to a path another node stands at
    (*NodeMovedOnto*), whichever kind's move it is, each kind saying the path its move gives (``path_moved_to``), and
    any edit its kind can tell it refuses before it is made (``refused_before_logging``)."""

    @functools.wraps(edit)
    def logged(read: PersistentNode, *arguments: Any, **named: Any) -> Answer:
        log = read.persisted_on.changes
        if log.is_making:
            return edit(read, *arguments, **named)
        with read.persisted_on.reads.unchanging([read.practice_key]):
            try:
                node, handed, said = _checked_before_logging(read, edit, arguments, named)
            except FileChangedOutside as refused:
                # A check reading lines from a file changed by hand reads the hand edit in first, as the edit's own write
                # does (``_after_hand_edit``), then checks the node the graph holds then; one it cannot read in, or that
                # is changed by hand again while it is read, is left to the edit, whose write tells the hand edit and
                # keeps the change waiting.
                node, handed, said = _checked_after_hand_edit(read, edit, arguments, named, refused)
            persisted = lambda: node.persist(node.change(edit.__name__, said), lambda: edit(node, **handed))
            renumbered = _renumbering(node, edit.__name__, handed)
            # One edit in the change log with the links of markdown documents to each heading it rewords (*HeadingLinks*).
            # The project's files it searches for links to what it moves or rewords are read from disk once for the whole
            # edit (*SearchedTexts*): a story's rename searched every markdown file four times, 0.3 s of 0.55 s on this
            # repository's story map (card c682c9808a5b).
            # The collector waits while the edit is made (``SettledHeap.paused_while_editing``), and the disk is asked
            # for each file's whole path once (``whole_paths_kept``): the change log names a file the edit reads or writes
            # by it at every turn, 900 asks of 0.1 ms each in the rename of the class with the most arrows (card 80a52d31028f).
            with SETTLED_HEAP.paused_while_editing(), whole_paths_kept(), SearchedTexts(), edit_whole(node.persisted_on), HeadingLinks(node.persisted_on, node._source_root).led_on():
                if edit.__name__ == _REMOVE:
                    answer = _with_links_to_removed_taken_out(node, (lambda: _with_links_led_on(renumbered, persisted)) if renumbered else persisted)
                elif edit.__name__ in _MOVES:
                    answer = _with_links_led_on(LinksToMoved(node, node.files_read_before(edit.__name__, handed)), persisted)
                else:
                    answer = _with_links_led_on(renumbered, persisted) if renumbered else persisted()
        # Once the edit is over and the reads let go of, so the edit can be undone and its files read again.
        node.refused_if_own_code_left()
        return answer

    return logged


def _checked_before_logging(read: PersistentNode, edit: Callable[..., Answer], arguments: tuple[Any, ...], named: dict[str, Any], checking: bool = True) -> tuple[PersistentNode, dict[str, Any], dict[str, str]]:
    """The node edit is made on, as the graph holds read now, what it is handed, each node as the graph holds it, and
    what the change log keeps of that, once checked: a rename to a name another child of its parent has
    (*NodeRename*), a move onto a path another node stands at (*NodeMovedOnto*), and what its kind tells it refuses
    (``refused_before_logging``), each refused before anything is kept. Its kind's check is left to the edit when
    checking is false or an earlier change of its file waits in the log, since the lines it would read are not those
    the edit is made on."""
    node = read.again()
    bound = inspect.signature(edit).bind(node, *arguments, **named)
    if edit.__name__ == _RENAME:
        NodeRename(node, bound.arguments["name"]).checked()
    handed = {name: node.part_at(value.change_path) if isinstance(value, PersistentNode) and node is not read else value for name, value in list(bound.arguments.items())[1:]}
    moved_to = node.path_moved_to(edit.__name__, handed)
    if moved_to is not None:
        NodeMovedOnto(node, _place_said(edit.__name__, handed), moved_to).checked()
    said = {name: _said(value) for name, value in handed.items()}
    if checking and node.checks_before_logging and not node.waits_behind_earlier(node.change(edit.__name__, said)):
        # The edit's own defaults beside what it was handed, as the edit itself is called with them.
        node.refused_before_logging(edit.__name__, {**_defaults_of(edit), **handed})
    return node, handed, said


def _checked_after_hand_edit(read: PersistentNode, edit: Callable[..., Answer], arguments: tuple[Any, ...], named: dict[str, Any], refused: FileChangedOutside) -> tuple[PersistentNode, dict[str, Any], dict[str, str]]:
    """What ``_checked_before_logging`` answers once the file refused names, changed by hand, is read in: its kind's
    check made again on the node the graph holds then, else left to the edit when the file could not be read in or a
    file is found changed by hand again, as one edited while it was read, whose bare refusal would reach the chat."""
    if read.hand_edit_read_in(refused):
        try:
            return _checked_before_logging(read, edit, arguments, named)
        except FileChangedOutside:
            pass
    return _checked_before_logging(read, edit, arguments, named, checking=False)


def _defaults_of(edit: Callable[..., Answer]) -> dict[str, Any]:
    """Each parameter of edit that has a default, with that default."""
    return {name: parameter.default for name, parameter in inspect.signature(edit).parameters.items() if parameter.default is not inspect.Parameter.empty}


def _with_links_to_removed_taken_out(node: PersistentNode, removal: Callable[[], Answer]) -> Answer:
    """What removal, node's removal, answers, once every link that reaches node or a node under it from a node it
    leaves is taken out of the file that holds it, each by its holder's own link edit (*LinksToRemoved*). The links and
    the removal are one edit: when the removal is refused or fails, every link is put back as it was (*FilesOfEdit*)."""
    links = LinksToRemoved(node)
    held = links.held
    if not held:
        return removal()
    with FilesOfEdit(node.persisted_on).or_taken_back():
        left = links.taken_out(held)
        answer = removal()
        links.left_checked(left)
        return answer


def _renumbering(node: PersistentNode, edit: str, handed: dict[str, Any]) -> LinksToRenumbered | None:
    """For edit, a move before another sibling or a removal of node, whose path is its place among its siblings, as a
    step's ``step-2`` (``path_names_it``), the links reaching the siblings it gives other places (*LinksToRenumbered*);
    none for any other edit or kind."""
    if type(node).path_names_it or edit not in (_MOVE_BEFORE, _REMOVE):
        return None
    other = handed.get("other")
    return LinksToRenumbered(node, other if isinstance(other, PersistentNode) else None)


def _with_links_led_on(links: LinksToMoved, move: Callable[[], Answer]) -> Answer:
    """What move, a rename, a move or a removal, answers, once every link that reaches a node whose path it changes, or
    a node under it, from a node it leaves where it is, is led to its new path, each by its holder's own relink edit
    (links, *LinksToMoved*). The links and the move are one edit: when the move or a relink fails, every file is put
    back as it was (*FilesOfEdit*); each is made in its own format first, and every other format writes them in order
    once the last is made (*WritesPutOff*), since a file holding the node and a link to it names a path no node is
    at until then. The call is answered with the node moved, not the last holder relinked."""
    held = links.held
    graph = links.graph
    if not held:
        with graph.changes.appended_here() as appended:
            answer = move()
        if appended:
            links.told(appended[0])
        return answer
    with FilesOfEdit(graph).or_taken_back(), graph.changes.appended_here() as appended, WRITES_PUT_OFF.held():
        answer = move()
        call = CALLS_BEING_ANSWERED.current
        edited = call.edited if call is not None else None
        links.led_on(held, appended[0])
        if call is not None:
            # Each relink notes its holder as the node its call edited; the call edited the node moved.
            call.edited = edited
        return answer


def _noted(made: Callable[[], Answer], taken: list[bool]) -> Answer:
    """What made answers, noting in taken that the graph took the edit, whether or not its own file then wrote it."""
    answer = made()
    taken.append(True)
    return answer


def _place_said(edit: str, handed: Mapping[str, Any]) -> str:
    """Where edit, a move, takes a node, as its refusal says it: under the parent it names, or to the file or folder."""
    parent = handed.get("parent")
    if isinstance(parent, PersistentNode):
        return f"under {parent.graph_path}"
    return f"under {parent}" if edit == _MOVE_UNDER else f"to {handed.get('to', '')}"


def _said(value: Any) -> str:
    """value as a change keeps it: a node by its path, a string as it is, anything else as JSON."""
    if isinstance(value, PersistentNode):
        return value.change_path
    return value if isinstance(value, str) else json.dumps(value)



def _held_in(in_graph: PracticeNodes, node: ModelNode) -> bool:
    """Whether the practice's graph holds node, a persistent node of a model, at the path it is held at in its file:
    never for one of the model's own scaffolding, such as a story map, which stands on no node of the graph."""
    if not isinstance(node, PersistentNode):
        return False
    return any(_written_in(held, node.file) for held in in_graph.nodes_at_path(node.path_held))


def _written_in(node: Node, file: str) -> bool:
    """Whether node is written in file: the file it was read from, or another it is written in (``Node.places``)."""
    return node.source is not None and node.place_in(file) is not None


def _files_named(held: Path) -> list[Path]:
    """The files a tool naming held, a file or a folder, reads to find its node: the file itself, or each file directly
    in the folder, as a package or a module named by its folder is found once a file of it is read. Files another tool
    wrote in a folder after the graph read the project, such as an overlay's node tools, are then taken in when the
    folder is named, as a file is when it is named itself (card f9aae68cb36b)."""
    if not held.is_dir():
        return [held]
    return sorted(each for each in held.iterdir() if each.is_file())

# The formats that draw a node: a draw.io file's cells, a board's elements, each drawn again from the graph's model.
DRAWN_FORMATS = ("drawio", "claude_artifact")
# The edits neither a drawing nor code writes anything of: neither keeps an order of a model's nodes, each where a
# person or a render put it, nor a description.
_NEITHER_DRAWN_NOR_CODED = ("move_before", "edit_description")
# The edits only a heading's lines write: a markdown file besides the node's own writes them on its card's heading,
# while code writes no line of a move or a description, and takes out a node it declares as a format of its own.
_HEADING_EDITS = ("move_before", "edit_description", "remove")
# The edit that moves a node under another parent, which its heading's lines write in markdown and each drawing draws
# again; code declares a node in the file of its parent, so a move there is its own kind's to write.
_MOVE_UNDER = "move_under"
# The edit that calls a node by a new name, which a name another child of its parent has refuses (*NodeRename*).
_RENAME = "rename"
# How the name of every move edit starts, each one saying the path it gives a node (``path_moved_to``).
_MOVE = "move_"
# The edits that give a node, and every node under it, another path: each link to one of them is led to its new path
# (*LinksToMoved*).
_MOVES = (_RENAME, "move_under", "move_to")
# The edit that moves a node before a sibling, which gives the siblings between their places new paths when a node's
# path is its place (*LinksToRenumbered*).
_MOVE_BEFORE = "move_before"
# The edit that takes a node and every node under it out, with every link that reaches one of them (*LinksToRemoved*).
_REMOVE = "remove"
# The link edit a rename or a move makes on each node linking the node it moved, leading the link to its new path
# (*LinksToMoved*).
_RELINK = "relink"
# The one fact each edit every kind of node has changes, as a format's adapter names the facts it leaves out.
_FACT_EDITED = {"edit_description": "description", "move_before": "order"}
# The edit every kind of node writes any of its ``editable_fields`` by.
_FIELD_EDIT = "edit_field"
# The ways the file its tools named a node by writes an edit as the edit is made, when it is code.
_WRITTEN_AS_MADE = (EditWrite.OWN_LINES, EditWrite.RENDERED)


class PersistentNodeNotFound(LookupError):
    """A tool named a node of a model by a file and a path the knowledge graph holds no such node at; held_at names the
    path of each node of that kind the graph holds written in the file, so the caller can name the node again, as a
    class of a module's model markdown that code declares is held at the path its code gives it. A file that waits holds
    other names than the graph does, so one that names a node by those is told so. A node the graph holds at path but
    written in other files, written_in, is named with them: the graph keeps one file of each format a node is written in,
    so a class carded in two model documents is held in one of them, and a tool that names it by the other is told which
    files to name it by (card 001bfc807fd2), where the classes of file alone made the class look unread. because, when
    the kind knows why file holds no such node, says it in place of those files, as a module's section in a model
    document, which is prose and no Module (card 171c6d1d8bae)."""

    def __init__(self, file: str, path: str, kind: type, held_at: list[str] | None = None, waits: bool = False, written_in: list[str] | None = None, because: str = "") -> None:
        elsewhere = f": {because}" if because else f"; the graph holds the {kind.__name__} at {path!r} written in {' and '.join(written_in)}, one file of each format, so name it by one of those" if written_in else ""
        held = f"; the {kind.__name__} nodes written in {file} are at: {', '.join(held_at)}" if held_at else ""
        waiting = f". {file} still waits to be written with an edit, so name a node as that edit left it, not as the file has it" if waits else ""
        super().__init__(f"no {kind.__name__} at {path!r} in {file}, as the knowledge graph reads it{elsewhere}{held}{waiting}")
        self.file = file
        self.path = path
        self.kind = kind
        self.held_at = list(held_at or [])
        self.written_in = list(written_in or [])


class NodeFileOutsideProject(LookupError):
    """A tool named a node in a file outside the folder the call's session graph reads the node's practice from, its
    project: the graph holds no node of the file, so the call has to come from a chat in the file's own project."""

    def __init__(self, file: Path, project: Path) -> None:
        super().__init__(
            f"{file} is outside {project}, the project the calling chat's session reads, so its knowledge graph holds "
            "no node of it: call the node tool from a chat in that file's project (repos.open opens one)"
        )
        self.file = file
        self.project = project


# The edge a node of one practice holds the node of another it is by, such as a DDD building block its class.
_IS_A = "isA"


class OwnLinesNotWritten(Exception):
    """A node was edited whose format cannot yet write the edit on its own lines, such as a class read from code, or
    whose own lines do not write what the edit changes; the edit is refused, and nothing is written. It names the node,
    the edit, the file its tools named it by, and, when the refusal is for the line the node is held at, that line, such
    as 0 for a node held at no line of the file (card 5ae2dc4aa73f), or what else is in the way."""

    def __init__(self, node: "PersistentNode", edit: str, line: int | None = None, in_the_way: str = "") -> None:
        held_at = "" if line is None else f": it is held at line {line}, no line of the file"
        told = f": {in_the_way}" if in_the_way else held_at
        super().__init__(f"{node.lines_format} cannot write the {edit} of {type(node).__name__} {node.name} on its own lines in {node.change_file}{told}")
        self.node = node
        self.edit = edit
        self.file = node.change_file
        self.line = line


class NodeGoneFromFile(Exception):
    """A file of a format wrote a node's own lines when a change was made on it and no file of that format does now, as
    once a person renamed its card by hand: the format cannot write the change, and says so."""

    def __init__(self, file: str, name: str) -> None:
        super().__init__(f"{file} no longer holds {name}")
        self.file = file


class NodeNotHeldAtPath(Exception):
    """A node an edit added to a model the knowledge graph holds no node of, such as an And chained onto a step of a
    story map shown, which the graph holds at no path of the node's file, or at that path more than once: the edit was
    made and kept, but its answer cannot name the node by the id the graph holds it by, so it is told with the path, the
    file and how many nodes the graph holds there, never sent with an empty id. A path is empty when the node hangs under
    a node the graph gives no path, so none can be given it."""

    def __init__(self, node: "PersistentNode", path: str, held: int) -> None:
        where = f"no node at {path}" if held == 0 else f"{held} nodes at {path}"
        if not path:
            where = f"no path for it under the {type(node._place_in_tree()[0]).__name__} it hangs under"
        super().__init__(f"The edit was made and kept, but the knowledge graph holds {where} in {node.file}, so the answer cannot name the {type(node).__name__} {node.name} it added; read the file's nodes with graph.return_nodes")
        self.path = path
        self.file = node.file
        self.held = held

    def answered_at(self, position: int | None) -> dict[str, object]:
        """The answer a call whose edit was kept at position of the change log is sent in place of the node it could not
        name: the file and the path the node was given, and why, told as an edit tells what it left for the caller
        (``told``), so the edit reads as made, never as a failed call the agent makes again (card b0935af8c9d9). An edit
        whose position is not known is told kept without one, never with another edit's."""
        kept = f"Change {position} is kept." if position is not None else "The edit is kept."
        return {"position": position, "file": self.file, "read_path": self.path, "told": {"not_held": [f"{kept} {self}"]}}


def _read_off_graph_node(field: property, unread: Callable[[PersistentNode], Any] | None = None) -> property:
    """field, a data property every node sends (``Node._node_id_data``), read off the knowledge graph node a persistent
    node stands on rather than off the persistent node itself, which holds none of its own (card 0a377c571e0e); for a
    node that stands on none and holds none of its own, as a node an edit added to a model shown, what unread answers,
    when given."""
    name = field.fget.__name__

    def read(instance: PersistentNode) -> Any:
        node = instance._graph_node
        value = getattr(node, name)
        if value or unread is None or node.practice is not None:
            return value
        return unread(instance)

    read.__name__ = name
    read.__annotations__ = dict(field.fget.__annotations__)
    return property(DataField(read))


@hosted_only
@identity("file", "read_path")
class PersistentNode(ModelNode):
    """*PersistentNode* is the base node every practice's node class extends, whose edits persist themselves
    (``persisted``): each edit is a *NodeChange* appended to the graph's *ChangeLog* before the node changes, then made,
    which changes the node in the graph and writes its own lines in the format its file is in (``lines_format``), and
    then written in each other format active for the node (``write_in``). The log records each format that passed it. A
    format is written a change only after every change before it, so a format that failed one waits, as do the changes
    after it, until ``graph.synch`` writes them. A file changed by hand is read into the graph again, taking the hand
    edit, and the edit made on top of it (``_after_hand_edit``); a hand edit that conflicts with the edit, the node
    renamed or removed by hand, is told to the chat as a *HandEdit*, any other failed write as a *FailedWrite*, through
    the graph's *WriteFailuresTold*; a format that cannot yet write one node's lines fails that way too, never in
    silence."""

    # Each class of persistent node, by the name a change records it with, so a change in the log replays on the class
    # it was made on.
    kinds: dict[str, type[PersistentNode]] = {}
    # Its id and place, sent as its knowledge graph node's, as an edit's answer names the node it edited.
    _node_id_data = _read_off_graph_node(ModelNode._node_id_data, lambda node: node.id_held_at_path)
    _source_data = _read_off_graph_node(ModelNode._source_data)
    # Whether the last level of its path is its name, as a story's is, so a rename gives it the path its new name gives
    # (``Graph.node_changed_by``); a kind whose path its place gives, as a step's ``step-2``, keeps its path through one.
    path_names_it = True
    # The moves of its kind that give the node they edit no other path, such as a move before a sibling, so
    # ``path_moved_to`` has no path to check; a kind adds its own, as an increment its ``move_story``, which only
    # orders its stories.
    moves_keeping_paths: frozenset[str] = frozenset({"move_before"})
    # The fields its kind's edit_field tool writes, each with the type it holds, such as ``{"state": dict}``
    # (``field_edited``, *FieldText*); none for a kind with no such tool.
    editable_fields: Mapping[str, type] = {}
    # What its ``load`` raises for a node its tools name by another file than the graph reads it from, such as a Stories
    # increment read from the thin slice, which its tools name by the story map: a removal leaves such a link to the
    # removal itself and refuses it only if it is still held (*LinksToRemoved*); every other failure stops the removal.
    named_elsewhere: tuple[type[Exception], ...] = ()
    # The types of node its kind's ``new_<type>`` tools add under it, each as its practice's schema names it, with the
    # fields an add of one takes beside its name and the type each holds, such as ``{"Region": {"area": str}}``, a field
    # the add cannot go without held as *Needed*, such as ``{"Background": {"givens": Needed(list)}}`` (``added``,
    # *NodeAdd*); none for a kind with no such tools.
    child_kinds: Mapping[str, Mapping[str, type | Needed]] = {}
    # What a person calls each of its ``child_kinds`` where the kind's own name does not say it, such as
    # ``{"Epic": "Sub-epic"}`` for an epic's epics, which the Knowledge Graph's + offers the child by (*NodeKind*).
    child_labels: Mapping[str, str] = {}
    # The child types its kind adds through a tool written by hand rather than ``new_<type>``, each with that tool, the
    # argument the name a person types is given as and what the tool is given besides (*AddedBy*), such as a scenario's
    # ``{"Then": AddedBy("new_step", "text", step_type="then")}``, which the Knowledge Graph's + offers the child by
    # (*NodeKind*); none for a kind whose children its declared tools add.
    child_added_by: Mapping[str, AddedBy] = {}
    # The types of node its kind's move_under tool moves it under (``moved_under``); none for a kind with no such tool.
    movable_under: tuple[str, ...] = ()
    # The types of node that hold its kind in an order, such as ``("Screen",)`` for a region, which its kind's
    # move_before tool moves it among and its remove tool takes it out of (``moved_before``, ``removed``); none for a
    # kind with no such tools.
    ordered_under: tuple[str, ...] = ()
    # What the description of each tool made from the declarations above (*DeclaredTools*) says besides what they tell,
    # by the tool's name, such as how a screen's state is written; none for a tool they tell whole.
    tool_details: Mapping[str, str] = {}
    # The tool that edits each schema fact the naming convention gives no tool, and why no tool edits each other one
    # (*NodeToolCoverage*), which a field edit of the fact is refused with.
    fact_tools: Mapping[str, str] = {}
    facts_not_edited: Mapping[str, str] = {}

    def __init_subclass__(cls, **named: Any) -> None:
        super().__init_subclass__(**named)
        PersistentNode.kinds[f"{cls.__module__}.{cls.__qualname__}"] = cls
        for tool in DeclaredTools(cls, PersistentNode).made():
            if tool.__name__ not in vars(cls):
                setattr(cls, tool.__name__, mcp(agent_tool(persisted(tool))))
        if "move_before" in vars(cls) and "move_after" not in vars(cls):
            answers = inspect.signature(cls.move_before).return_annotation
            cls.move_after = mcp(agent_tool(DeclaredTools(cls, answers).move_after()))
        # Each add of its child_kinds its class writes by hand, as a body that hands its child back (*ChildMade*), is
        # published by the base with the place it goes (``DeclaredTools.placed_add``), as every declared one is.
        answers = inspect.signature(cls.child_saved).return_annotation
        for child in vars(cls).get("child_kinds", {}):
            body = vars(cls).get(f"new_{Name(child).snake}")
            if inspect.isfunction(body) and inspect.signature(body).return_annotation in (ChildMade, ChildMade.__name__):
                setattr(cls, body.__name__, mcp(agent_tool(persisted(DeclaredTools(cls, answers).placed_add(child, body)))))

    @property
    @data_field(key="practice")
    def practice_key(self) -> str:
        """The key of the practice that holds its knowledge graph node; empty while it stands on none a practice holds."""
        practice = self._graph_node.practice
        return practice.key if practice is not None else ""

    @property
    def persisted_on(self) -> Graph:
        """The graph whose change log keeps this node's edits: the graph of the practice its node is held in."""
        return self._graph_node.practice.reading.graph

    @property
    def change_file(self) -> str:
        """The file its tools named it by, as a change records it: one of the files the knowledge graph holds it
        written in (``Node.places``), by default the one it was read from."""
        kept = self.__dict__.get("_loaded_from")
        if kept is not None:
            return kept
        source = self._graph_node.source
        return source.file if source is not None else ""

    @property
    def change_path(self) -> str:
        """The path the node's tools name it by, as a change records it."""
        return self.read_path

    @property
    @data_field
    def file(self) -> Annotated[str, SourceFile]:
        """The file the knowledge graph read this node from, as a path from the project, which its tools name it by."""
        return self.change_file

    @property
    def id_held_at_path(self) -> str:
        """The id of the node the knowledge graph holds at the path it is held at (``path_held``) in its file, sent as
        the id of a node an edit added to a model the graph holds no node of, which no read gave an id of its own, such
        as an And a batch chained onto a step of a story map shown (changes 1545-1549 answered it with none). Empty for the
        model's own scaffolding, which stands on no node of the graph, as its empty practice says: the story map itself,
        the top of the model, and a node hanging right under it that the graph holds nowhere, such as the Stories epic a
        scenarios file's model is made under, since a scenarios file writes none of the epics above its stories. A node
        its edit wrote in another file than the one its tools named, such as a scenario added through the story map's
        file, is the one of its kind the graph holds at its path, in whichever file. Any
        other node the graph holds at no path of its file, or at one more than once, is told (*NodeNotHeldAtPath*): a
        story of a scenarios file among them, which hangs under that epic (card b0935af8c9d9)."""
        practice_class = getattr(type(self), "practice_class", None)
        above = self._place_in_tree()[0]
        if practice_class is None or above is None:
            return ""
        in_graph = self.persisted_on.practices.of(practice_class).reading.in_graph
        path = self.path_held
        at_path = in_graph.nodes_at_path(path)
        # A node its edit wrote in another file than the one its tools named, as a scenario added through the story
        # map's file is written in its story's scenarios file, is the one of its kind the graph holds at its path.
        held = [node for node in at_path if _written_in(node, self.file)] or [node for node in at_path if node.type == self._graph_node.type]
        if len(held) == 1:
            return held[0].node_id
        if not held and above._place_in_tree()[0] is None and not _held_in(in_graph, above):
            return ""
        raise NodeNotHeldAtPath(self, path, len(held))

    @property
    @data_field(key="read_path")
    def read_path_held(self) -> str:
        """The path its tools name it by, sent as its read_path (``read_path``); for a node an edit added to a model the
        graph holds no node of, which its model kept at no path, as an And a batch chained onto a step of a story map
        shown (changes 1545-1549 answered it at none), the path the graph gives it under its parent's
        (``_path_under_held``)."""
        kept = self.read_path
        if kept or self._graph_node.practice is not None:
            return kept
        return self._path_under_held()

    @property
    @data_field(key="path")
    def path_held(self) -> str:
        """The path the knowledge graph holds its node at, sent as its path, which a view and the next tool name it by:
        the path of the graph's node it stands on; for a node of a model the graph holds no node of itself, such as a
        story map's or a model card's, the path the graph held its node at when it was read (``read_path``), since its
        model's own parents gave it a path no tool finds, ``stories/open-boards/...`` for a scenario or ``ledger`` for
        ``shop/ledger`` (card 223081c30dc0); for a node its edit added to such a model, which no read gave a path, the
        path the graph gives it under its parent's (``_path_under_held``)."""
        node = self._graph_node
        if node.practice is not None:
            return node.path
        return self.__dict__.get("_read_path") or self._path_under_held()

    def _path_under_held(self) -> str:
        """The path the graph gives this node of a model it holds no node of, under the path its parent is held at, by
        its practice's schema, as a step's ``step-4`` by its place; its own path for the top of the model, the story map
        itself, under nothing (``story-map``). A node under one the graph gives no path is told (*NodeNotHeldAtPath*),
        never answered at a path of its own that no tool finds."""
        above = self._place_in_tree()[0]
        practice_class = getattr(type(self), "practice_class", None)
        if above is None or practice_class is None:
            return self.path
        if not isinstance(above, PersistentNode):
            raise NodeNotHeldAtPath(self, "", 0)
        schema = self.persisted_on.practices.of(practice_class).reading.in_graph.rule_run.schema
        return self.path_by(schema, {id(above): above.path_held})

    @property
    def read_path(self) -> str:
        """The path the knowledge graph held its node at when it was read, which its tools name it by with its file:
        its node's path now, unless its model kept the path it was shown at (a story map shown in the Story UI)."""
        kept = self.__dict__.get("_read_path")
        return kept if kept is not None else self._graph_node.path

    @read_path.setter
    def read_path(self, path: str) -> None:
        self._read_path = path

    @property
    def lines_format(self) -> str:
        """The format the node writes its own lines in, its file's, whose write also changes the node in the graph."""
        return Format.from_extension(Path(self.change_file).suffix).name

    @property
    def formats_active(self) -> list[str]:
        """The formats active for the node: those chosen in the session for the fidelities its file is written at."""
        return list(dict.fromkeys(format for fidelity in self.fidelities_writing for format in fidelity.session_output.chosen_formats))

    @property
    def fidelities_writing(self) -> list[FidelityGuidance]:
        """The fidelities whose formats write the node: its practice's."""
        return list(self._graph_node.practice.fidelities)

    @property
    def _practice(self) -> PracticeGuidance | None:
        """The practice whose fidelities write the node: the one its graph node was read by, else, for a node a model
        shown was made of, such as a story of a map shown, the practice of the fidelities that write it; none for a
        node no practice holds."""
        practice = self._graph_node.practice
        if practice is not None:
            return practice
        return next((fidelity.practice_guidance for fidelity in self.fidelities_writing), None)

    @property
    def _practice_key(self) -> str:
        """The folder name of the practice whose fidelities write the node, which its changes name; empty for a node no
        practice holds."""
        practice = self._practice
        return practice.key if practice is not None else ""

    def fidelity_formats_of(self, format: str) -> list[FidelityFormat]:
        """format as each fidelity that writes the node writes it, whose positions in the change log say how far each
        has written the node's practice's changes."""
        return [FidelityFormat.of(fidelity, format) for fidelity in self.fidelities_writing]

    def fidelity_formats_on(self, format: str) -> list[FidelityFormat]:
        """format as each fidelity that writes the node and has format switched on in the session writes it."""
        return [FidelityFormat.of(fidelity, format) for fidelity in self.fidelities_writing if format in fidelity.session_output.chosen_formats]

    def fidelities_writing_in(self, format: str) -> list[FidelityGuidance]:
        """The fidelities that write the node in format: the one its practice places the file at that the graph places
        the node in, in format, such as the development fidelity for a block of a spec with bodies; every fidelity of
        the node when the graph places it in no file of format, or in a file the practice places at no fidelity, as a
        drawing beside its file is. A fidelity with format switched on that writes other files, such as the behavior
        fidelity of a spec the development fidelity writes, does not write the node there. The fidelity a file is at
        goes by what it holds, so a code file whose classes have no bodies yet is at the model fidelity: when the session
        has format switched off for that fidelity, every fidelity of the node is answered, so one with format switched on,
        such as DDD's tactics for its python, writes the node's code, which the file's fidelity alone would leave
        unwritten (card 10757da7e607)."""
        node = self._graph_node
        place = node.places.get(format)
        if place is None:
            return self.fidelities_writing
        at = node.practice.reading.fidelity_written_at(place.file)
        placed = [fidelity for fidelity in self.fidelities_writing if fidelity.name == at and format in fidelity.session_output.chosen_formats]
        return placed or self.fidelities_writing

    @property
    def written_file(self) -> Path:
        """Its file, the file its own lines are written in, as a path on disk."""
        return Path(self._graph_node.practice.reading.in_graph.source_root) / self.change_file

    def part_at(self, path: str) -> PersistentNode:
        """The node at path written in this node's file, which a change names a node handed to an edit by: the graph's
        own object when its practice read it as one, else this kind of node standing on it."""
        node = self._graph_node
        found = next((each for each in node.practice.reading.in_graph.nodes_at_path(path) if _written_in(each, self.change_file)), None)
        if found is None:
            raise NodeNotReplayable(self.change("part_at", {"path": path}))
        return found if isinstance(found, PersistentNode) else type(self).from_graph_node(found, node.practice, self.change_file)

    def again(self) -> PersistentNode:
        """This node as its graph holds it now: the node the graph holds by its node's id when that is no longer the node
        it stands on, as once a read of its file again replaced the graph's nodes of the file, so an edit is made on the
        node the graph holds, with its parts; this node while the graph holds it, or holds none of that id."""
        node = self._graph_node
        held = self.persisted_on.node(node.node_id)
        return self if held is None or held is node else type(self)._standing_on_held(held, self.change_file)

    def unwritten(self) -> Any:
        """What an edit answers when its format did not write it: the node as the graph holds it."""
        return self

    @classmethod
    @tool_subject
    def load(cls, file: str, read_path: str, *, call: ToolCall) -> PersistentNode:
        """The node at read_path read from file, as the knowledge graph of the session the call works in holds it now:
        the graph's own object when the graph holds the one its practice read, else this kind of node standing on the
        plain node a graph loaded from its saved JSON holds (``from_graph_node``). A file outside
        the folder the graph reads the practice from is refused (*NodeFileOutsideProject*): the graph never reads it. The
        node is looked for as the graph holds it, so a file changed by hand since is not read over before the edit, which
        takes the hand edit as it writes and tells the chat when they conflict; only a path the graph holds no node at has
        the file read again first when it changed on disk, as after a merge renamed the node (card 556ebd3823f5)."""
        return cls._loaded(file, read_path, call)

    @classmethod
    def load_to_relink(cls, file: str, read_path: str, *, call: ToolCall) -> PersistentNode:
        """The node at read_path read from file, loaded to lead on a link a rename or a move leaves behind on it
        (*LinksToMoved*): as its tools load it (``load``), unless its kind reads fewer files for an edit that writes only
        that link, to the node moved, which the move itself reads, as a UX node does (``UxNode.load_to_relink``)."""
        return cls.load(file, read_path, call=call)

    @classmethod
    def _loaded(cls, file: str, read_path: str, call: ToolCall, linked: bool = True) -> PersistentNode:
        """The node at read_path read from file, as ``load`` answers it, the files toward it read first, with those its
        links reach when linked."""
        session = call.session
        held = session.paths.path_named(file)
        graph = session.session_graph
        key = graph.graph.practices.of(cls.practice_class).key
        cls._refused_before_waiting(held, file, read_path, graph.graph, key)
        graph.current_of(key, [held], call)
        reads = graph.graph.reads
        try:
            return cls._held_now(held, file, read_path, graph.graph, key, linked=linked)
        except PersistentNodeNotFound:
            if not reads.read_changed_by_hand(_files_named(held)):
                raise
        return cls._held_now(held, file, read_path, graph.graph, key, opening=False)

    @classmethod
    def _held_now(cls, held: Path, file: str, read_path: str, graph: Graph, key: str, *, opening: bool = True, linked: bool = True) -> PersistentNode:
        """The node at read_path read from file, its files opened first (``GraphReads.open_path``), with those its links
        reach when linked, unless opening is false, as when a path not found is looked for again after a read of its
        changed file, the first look having opened them."""
        if opening:
            graph.reads.open_path(key, read_path, linked)
        with graph.reads.unchanging([key]):
            return cls._held_at(held, file, read_path, graph)

    @classmethod
    def held_on(cls, graph: Graph, file: str, read_path: str) -> PersistentNode:
        """The node at read_path read from file, named from the folder its practice is read from, as graph, a graph no
        session holds, holds it now: for an edit made there on the nodes of one graph, as a removal takes out the links
        to its node (*LinksToRemoved*). A node tool loads its node through the session's graph (``load``)."""
        practice = graph.practices.of(cls.practice_class)
        held = whole_path(Path(practice.reading.in_graph.source_root) / file)
        with graph.reads.unchanging([practice.key]):
            return cls._held_at(held, file, read_path, graph)

    @classmethod
    def _refused_before_waiting(cls, held: Path, file: str, read_path: str, graph: Graph, key: str) -> None:
        """Refuse read_path at once (*PersistentNodeNotFound*) when the graph as it holds it now, taken without its
        reads, holds no node of this kind there in held but holds others in it, or holds the node there written in
        other files, and holds what a read would find
        (``GraphReads.holds_path_as_read``): a refusal writes nothing, and the reads another call holds kept one waiting
        over a minute (issue 241). The node is looked for first, and the files are compared only when it is not there,
        so an edit that finds its node pays for no comparison. Whatever this look cannot be sure of, the load decides
        holding the reads: a node found here, a file holding none of this kind, as while a refresh has dropped the
        file's nodes and not read them again, and any node held, dropped or moved while it looked
        (``HeldPaths.revision``)."""
        revision = graph.paths.revision
        if not graph.reads.holds_practice_linked(key):
            return
        try:
            cls._held_at(held, file, read_path, graph)
        except PersistentNodeNotFound as refused:
            if (refused.held_at or refused.written_in) and graph.reads.holds_path_as_read(key, held, read_path) and graph.paths.revision == revision:
                raise

    @classmethod
    def _held_at(cls, held: Path, file: str, read_path: str, graph: Graph) -> PersistentNode:
        """The node at read_path that graph holds as read from held, the file a tool named file."""
        # The practice as the graph holds it once loaded, which a graph loaded from its saved JSON made anew.
        practice = graph.practices.of(cls.practice_class)
        in_graph = practice.reading.in_graph
        project = whole_path(in_graph.source_root)
        if not held.is_relative_to(project):
            raise NodeFileOutsideProject(held, project)
        read_from = Path(os.path.relpath(held, project)).as_posix()
        at_path = [node for node in in_graph.nodes_at_path(read_path) if cls.loads_type(node.type)]
        found = next((node for node in at_path if _written_in(node, read_from)), None)
        if found is None:
            held_at = sorted({node.path for node in in_graph.nodes() if cls.loads_type(node.type) and _written_in(node, read_from)})
            written_in = list(dict.fromkeys(place.file for node in at_path for _, place in node.all_places if place.file))
            because = cls.not_found_because(read_from, read_path, in_graph)
            raise PersistentNodeNotFound(file, read_path, cls, held_at, waits=graph.files_waiting.is_waiting(held), written_in=written_in, because=because)
        return cls._standing_on_held(found, read_from)

    @classmethod
    def not_found_because(cls, file: str, read_path: str, in_graph: Any) -> str:
        """Why file, by its path from the project, holds no node of this kind at read_path, when the kind knows it, such
        as a module named by its section in a model document; empty when it does not."""
        return ""

    @classmethod
    def _standing_on_held(cls, found: Node, read_from: str) -> PersistentNode:
        """found, a node the graph holds written in read_from, as this kind of node: the graph's own object when it is
        the one its practice read from read_from, else this kind standing on it (``from_graph_node``)."""
        if isinstance(found, cls) and found.source.file == read_from:
            return found
        return cls.from_graph_node(found, found.practice, read_from)

    @classmethod
    def loaded_types(cls) -> tuple[str, ...]:
        """The types of node of the knowledge graph a tool of this kind names: its own type, unless the kind stands for
        several, such as a DDD class for every building block, or a control for a Story Demo control too."""
        return (cls._semantic_type_name,)

    @classmethod
    def loads_type(cls, node_type: str) -> bool:
        """Whether a tool of this kind names a node of the knowledge graph of node_type (``loaded_types``)."""
        return node_type in cls.loaded_types()

    @classmethod
    def from_graph_node(cls, node: Node, practice: PracticeGuidance, file: str = "") -> PersistentNode:
        """The node of the kind the format of file writes (``kind_written_by``) standing on node, a node of the
        knowledge graph written in file, by default the file it was read from; its edits are made on node, and its own
        lines are its lines in file."""
        named = file or node.source.file
        adapter = practice.formats.writing(named).adapter_class(Format.from_extension(Path(named).suffix).name)
        loaded = cls.kind_written_by(adapter).named(node.name).standing_on(node)
        loaded._loaded_from = named
        return loaded

    @classmethod
    def named(cls, name: str) -> PersistentNode:
        """A node of this kind called name, made to stand on the knowledge graph's node of it."""
        return cls(name, 1)

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type[PersistentNode]:
        """The class of this kind of node that adapter's format writes, such as a markdown card's class; this class for
        a practice whose nodes write every format themselves."""
        return cls

    def standing_on(self, node: Node) -> PersistentNode:
        """This object made to stand on node, the knowledge graph's node of it, whose lines and name its edits change."""
        self._stands_on = node
        return self

    @classmethod
    def replayed_at(cls, change: NodeChange, call: ToolCall) -> PersistentNode:
        """The node at the change's path in its file, as the session's knowledge graph holds it now, to replay change
        on: loaded as a relink loads it for a relink (``load_to_relink``), which a rename's or a move's links led on are
        written in the other formats by."""
        if change.operation == _RELINK:
            return cls.load_to_relink(change.file, change.node_path, call=call)
        return cls.load(change.file, change.node_path, call=call)

    @idempotent
    @mcp
    @agent_tool
    def show(self) -> Self:
        """Answer this node as the knowledge graph holds it now, with every value its kind sends, such as a story's actor
        and description; showing it writes nothing. A view handed the node by its file and path alone reads it here
        before drawing it, and again after an edit that answers another node, such as the story map."""
        return self

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> PersistentNode:
        """Rename this node: its own lines in its file name it name, and so does each line of code another node names it
        on in its file's format (``references_renamed``), every other line as it was, and the knowledge graph calls it
        name; answer the node."""
        node = self._graph_node
        self.renamed_on_own_lines(self._lines_in_change_file("rename"), name)
        self.references_renamed(self.lines_format, self.name, name)
        NodeNames(node.practice.reading.in_graph).call(node, name)
        if node is not self:
            self.name = name
        return self

    def moved_before(self, other: PersistentNode) -> PersistentNode:
        """Move this node to just before other, a node under the same parent in its file: its heading, the lines under
        it and every node headed under it go before other's heading (*HeadingNodeLines*), and the knowledge graph puts it
        before other among its parent's children (*MovedInGraph*); answer the node. A practice's node class gets the tool,
        ``move_before``, by declaring the kinds that hold it in order (``ordered_under``), and a call loads other as a
        node of that class. A node its tools named by a code file writes no line,
        since code keeps no order of a model's nodes. Other in another file or under another parent is refused
        (*OwnLinesNotWritten*)."""
        node, before = self._graph_node, other._graph_node
        edges = node.practice.reading.in_graph.edge_index
        lines = self._own_heading_lines("move_before") if self._writes_own_lines("move_before") else None
        if not _written_in(before, self.change_file) or edges.direct_parent(node) is not edges.direct_parent(before) or (lines is not None and not lines.moved_before(before)):
            raise OwnLinesNotWritten(self, "move_before")
        MovedInGraph(node.practice.reading.in_graph, node.source.file).made(node.path, before.path)
        return self

    def moved_after(self, other: PersistentNode) -> Any:
        """Move this node to just after other, its kind's ``move_after`` tool: before other, then other before it, each
        through its kind's own ``move_before``, kept in the change log as the move it is, so every format writes it as it
        writes a move before; answer what the second move answered, the call naming this node as the one it edited. A
        drop after the last of a node's siblings was sent by each page as the two moves, and a refusal of the second left
        the node before other (card f997629e01a8). A kind that moves no node before another refuses it
        (*NodeNotMovable*)."""
        move_before = getattr(self, "move_before", None)
        if move_before is None:
            raise NodeNotMovable(self, f"after {other.change_path}", f"a {self.type} is not moved before another, so it is not moved after one either")
        move_before(other)
        call = CALLS_BEING_ANSWERED.current
        moved = call.edited if call is not None else None
        answer = other.held_where_it_is(call).move_before(self.held_where_it_is(call))
        if call is not None:
            call.edited = moved
        return answer

    def held_where_it_is(self, call: ToolCall | None) -> PersistentNode:
        """This node loaded again as its tools load it, at the path the graph holds it at now, for a second edit made in
        the call of an edit that moved it: a model shown, such as a story map, keeps each node at the path it was read
        at, and a sub-epic moved after the last top epic was named for the second move at the path under its epic it
        had left, so the move was refused (card c03d9fe96bb4, issue 296). The node as the graph holds it (``again``)
        when no call loads it, or the call works on another graph."""
        now = self.again()
        if call is None or call.session.session_graph.graph is not self.persisted_on:
            return now
        return type(self).load(now.change_file, now._graph_node.path, call=call)

    def moved_under(self, parent: PersistentNode, before: str = "") -> PersistentNode:
        """Move this node, with every node under it, under parent, a node of its file its practice's schema puts one of
        its kind under, which may be the parent it has and need hold no node yet: just before the child of parent at the
        path before, or last when before is empty. Its own lines are moved there (``lines_moved_under``) and the
        knowledge graph takes the move as a read of them gives it (*MovedInGraph* ``made_under``), each node the one it
        was, so every link to it is kept and its path follows its place; answer the node. A move the graph cannot hold
        is refused before any line is written (*NodeNotMovable*, *NodeMove*), and so is one its format cannot write
        (*OwnLinesNotWritten*). A practice's node class declares the tool, ``move_under``, naming the kinds parent is."""
        move = NodeMove(self, parent, before).checked()
        if move.changes_nothing:
            return self
        node = self._graph_node
        if not self.lines_moved_under(move):
            raise OwnLinesNotWritten(self, _MOVE_UNDER)
        MovedInGraph(node.practice.reading.in_graph, node.source.file).made_under(node, move.parent, move.sibling)
        return self

    def path_moved_to(self, edit: str, arguments: Mapping[str, Any]) -> str | None:
        """The path edit, called with arguments, gives this node when it is a move, an edit named ``move_...``: under
        the parent ``move_under`` names, by its node or its path, its own last level kept. None for an edit that is no
        move, for a move its kind declares keeps the node's path (``moves_keeping_paths``), and for a move under a parent
        of a kind whose path its place gives (``path_names_it``), which numbers it after the parent's children. A kind
        whose move goes elsewhere, such as a class moved to another file, says its own. Any other move, and a move under
        no parent, is refused (*NodeNotMovable*): the path it would take cannot be told, so it could not be checked.
        ``persisted`` refuses the move when another node stands at the path (*NodeMovedOnto*)."""
        if not edit.startswith(_MOVE) or edit in type(self).moves_keeping_paths:
            return None
        if edit != _MOVE_UNDER:
            raise NodeNotMovable(self, _place_said(edit, arguments), f"{edit} says no path it gives a {self.type}, so the path it would take cannot be told and the move cannot be checked")
        if not type(self).path_names_it:
            return None
        parent = arguments.get("parent")
        under = parent.change_path if isinstance(parent, PersistentNode) else parent if isinstance(parent, str) else ""
        if not under:
            raise NodeNotMovable(self, _place_said(edit, arguments), "it names no parent, so the path it would take cannot be told")
        return f"{under}/{self.change_path.rpartition('/')[2]}"

    @property
    def checks_before_logging(self) -> bool:
        """Whether this node's kind tells any edit it refuses before it is logged (``refused_before_logging``)."""
        return type(self).refused_before_logging is not PersistentNode.refused_before_logging

    def waits_behind_earlier(self, change: NodeChange) -> bool:
        """Whether change, not yet kept in the log, would wait behind an earlier change of its file that the format of
        the node's own file has not written (``_behind_in``)."""
        log = self.persisted_on.changes
        return self._behind_in(self.fidelity_formats_on(self.lines_format), replace(change, position=log.last_position + 1))

    def hand_edit_read_in(self, refused: FileChangedOutside) -> bool:
        """Read the file refused names, changed by hand, into the graph again, taking the hand edit, as ``graph.synch``
        would; whether it was read. Not while no call is being answered, or while the graph replays its log as it loads
        (``Graph.replaying_log``), whose call asked for no edit and would wait on the read."""
        graph = self.persisted_on
        if CALLS_BEING_ANSWERED.current is None or graph.replaying_log:
            return False
        graph.reads.refresh([str(refused.path)], checks=False)
        return True

    def files_read_before(self, edit: str, arguments: Mapping[str, Any]) -> list[Path]:
        """The files the graph has not read yet that edit, a rename or a move called with arguments, needs read before
        it is made, read in the one read that finds the links reaching what it moves (*LinksToMoved*): none for most
        kinds. A kind whose rename takes a folder of files with it names them, since each read of files reads the
        practices again, which took seconds for each (card d0a4d2f67de2)."""
        return []

    def refused_before_logging(self, edit: str, arguments: Mapping[str, Any]) -> None:
        """Refuse edit, called with arguments, before ``persisted`` keeps it in the change log, when this node's kind
        can tell from the lines its file holds now that the edit would refuse it, such as a class's concept renamed to
        a name another of its concepts has; nothing for any other edit, which the edit itself refuses. A refusal made
        only once the change is kept is withdrawn from the log, but a change kept behind an earlier one waits there and
        is refused only when it is replayed, and the log's last position moves for an edit nobody made."""

    def parent_at(self, path: str) -> PersistentNode:
        """The node at path in its file its ``move_under`` tool moves it under; a path no node of its file is at is
        refused, naming those its kind can go under (*PersistentNodeNotFound*)."""
        try:
            return self.part_at(path)
        except NodeNotReplayable:
            nodes = self._graph_node.practice.reading.in_graph.nodes()
            held_at = sorted({node.path for node in nodes if node.type in self.movable_under and _written_in(node, self.change_file)})
            raise PersistentNodeNotFound(self.change_file, path, PersistentNode, held_at) from None

    def lines_moved_under(self, move: NodeMove) -> bool:
        """Move its own lines, and those of every node under it, where move puts them in its file; whether its format
        could. A markdown file moves its heading with every node headed under it (*HeadingNodeLines* ``moved_under``);
        a format that writes a node otherwise, such as a record of a JSON document, says how."""
        return self._own_heading_lines(_MOVE_UNDER).moved_under(move.parent, move.sibling)

    def removed(self) -> PersistentNode:
        """Take this node and every node headed under it out of its file (*HeadingNodeLines*) and off the knowledge
        graph (*MovedInGraph*); answer the node taken out. What each drawing draws it and the nodes under it by, and the
        code that declares it, is kept with the change before (``with_places_kept``), while they are still on the graph. A node its tools named by a code file writes
        no line there: the code is written as a format of its own, which fails while code cannot take a class out
        (``_made_in_own_format``). A practice's node class gets the tool, ``remove``, by declaring ``ordered_under``."""
        node = self._graph_node
        if self._writes_own_lines("remove"):
            self._own_heading_lines("remove").taken_out_with_under()
        MovedInGraph(node.practice.reading.in_graph, node.source.file).removed(node.path)
        return self

    def with_places_kept(self, change: NodeChange) -> NodeChange:
        """change, kept with what each drawing beside a file this node is written in draws (*DrawnBefore*) and where
        each code format declared the node when it removes it (``NodeChange.written_at``), read while the graph still
        holds the node, so each format writes the removal then or, for a format switched off or failed now, later
        (*RemovalWritten*), with the name each node its arguments name by path had before the edit
        (``names_before_edit``), and for a rename with the path the graph gives the node under its new name
        (``NodeChange.new_path``), which the log's paths follow. Every change keeps the file of each other format that
        writes the node's own lines (``NodeChange.held_in``)."""
        change = replace(change, held_in={format: at.file for format, at in self._graph_node.places.items() if at.file and format not in DRAWN_FORMATS and (at.line or not Format(format).is_code) and at.file != self.change_file})
        named = self.names_before_edit(change.operation, change.arguments)
        if named:
            change = replace(change, named_before=named)
        if change.operation == "rename":
            change = replace(change, new_path=self._path_named(change.arguments["name"]))
        self._drawings_from_before_marks_taken()
        if not self.keeps_drawn_before(change.operation):
            return change
        root = self._source_root
        # Each drawing's render before the edit makes the practice's model from the graph, which takes no edit until
        # they are done, so the model is made once for all of them, or not at all when the node stands on it (*HeldStill*).
        with HeldStill.held():
            self.keep_models_held_still()
            drawings = {format: before for format in DRAWN_FORMATS if (before := self._drawn_before(format, root, change.operation)) is not None}
            others = {name: drawn for name, drawn in self.other_drawings_before(change.operation).items() if drawn}
        if change.operation != "remove":
            drawings = {format: self.drawn_before_kept(before) for format, before in drawings.items()}
            others = {name: {format: self.drawn_before_kept(before) for format, before in drawn.items()} for name, drawn in others.items()}
            return replace(change, written_at=RemovalPlaces.of(root, drawings=drawings, code={}, cards={}, other_drawings=others)) if drawings or others else change
        # A node drawn with cells of its own keeps only those, which its removal takes off; one drawn only inside another
        # node's cell keeps the whole render, which its removal draws again (*DrawnBefore* ``draws_its_node``).
        drawings = {format: before.of_its_node() if before.draws_its_node else before for format, before in drawings.items()}
        others = {name: {format: before.of_its_node() if before.draws_its_node else before for format, before in drawn.items()} for name, drawn in others.items()}
        code = {format: self.code_files_in(format) for format in Format.CODE}
        # Each other file that writes the node's own lines, such as the card a model document gives a class code
        # declares, by its format.
        cards = {format: root / at.file for format, at in self._graph_node.places.items() if at.file and format not in DRAWN_FORMATS and not Format(format).is_code and at.file != self.change_file}
        return replace(change, written_at=RemovalPlaces.of(root, drawings=drawings, code=code, cards=cards, other_drawings=others))

    def _path_named(self, name: str) -> str:
        """The path the graph gives this node once named name (``Node.path_named``), read on the node the graph holds
        by its node's id, since a node of a model opened apart from the graph, as a story map's, stands under no parent
        there; on the node it stands on while the graph holds none of that id."""
        node = self._graph_node
        held = self.persisted_on.node(node.node_id)
        return (node if held is None else held).path_named(name)

    def keeps_drawn_before(self, operation: str) -> bool:
        """Whether a change of operation keeps what each drawing drew before the graph takes it (*DrawnBefore*), since
        it changes the ids of cells a person placed: a rename, and a move under another parent, whose cells are paired
        with the ones a render after it draws for the same nodes, a move to another file, whose cells are taken out of
        the drawing that showed them (``_drawn_moved``), and a removal, whose cells are taken off."""
        return operation in (_REMOVE, *_MOVES)

    def drawn_before_kept(self, before: DrawnBefore) -> DrawnBefore:
        """What a change of this node other than a removal keeps of what a drawing drew before it (before): every cell,
        since a drawing may give a cell an id made from the name of a node its key does not name, as a UX drawing does
        an arrow, and a rename pairs each such cell anew. A kind whose drawings give each cell an id made only from the
        nodes its key names keeps fewer (*DrawnBefore* ``of_its_edit``)."""
        return before

    def keep_models_held_still(self) -> None:
        """Keep, while the graph is held still before an edit it has yet to take, or while the edit's other formats are
        written once it took it, each model of it this node already stands on, made from the graph as it is held, under
        the key the practice's formats make it by (*HeldStill* ``keep``), so the renders of each drawing draw that model
        rather than make it again; nothing for a kind of node that stands on none."""

    def other_drawings_before(self, operation: str) -> dict[str, dict[str, DrawnBefore]]:
        """What each other drawing its practice keeps beside the node's file draws before operation, an edit the graph
        has yet to take, by the drawing's name and its format (*DrawnBefore*), such as the thin slice beside a story
        map, which the practice writes the edit in itself, finding it on the change (``RemovalPlaces.other_drawing``);
        none for a kind whose practice keeps no other drawing."""
        return {}

    def names_before_edit(self, operation: str, arguments: dict[str, str]) -> dict[str, str]:
        """The name of each node operation's arguments name by its path, by the argument, as the graph holds it before
        the edit, which a format written once the graph has taken the edit finds the node by (``NodeChange.named_before``);
        none for a kind whose edits name no other node."""
        return {}

    def _writes_own_lines(self, edit: str) -> bool:
        """Whether the file its tools named it by writes edit on its own lines as the edit is made: every file but
        code does; a code file does when its kind writes the edit on its own lines there (``writes_edit_in``), as a
        spec's code holds its describe tree, and otherwise is written as any other format is, once the graph has taken
        the edit."""
        return not Format(self.lines_format).is_code or self.writes_edit_in(self.lines_format, edit) in _WRITTEN_AS_MADE

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of this kind of node (*EditWrite*), the one decision every write of an edit reads. The
        file its tools named it by takes the edit on its own lines as it is made, but for code, which writes nothing of
        a move or a description and takes a removal out as a format of its own; a removal is taken out of code and
        drawings; code and drawings write nothing of a move or a description, nor code of an addition, which a drawing
        draws again; a move under another parent or to another file is taken out of the drawing that showed the node and
        put in the one beside the file it stands in now (*EditWrite* ``MOVED``); a markdown file besides its own writes
        a move, a description or a removal on its card's heading lines; a rename is written where each format writes the
        name; a field its kind declares (``editable_fields``) and a link of a relation its schema's ``written:`` blocks
        declare (``link_fields``) are rendered through each format's adapter (``_renders_in``). Every other edit is
        written over the node's own lines through each format's node class (``_renders_in``): a format that holds no
        place of the node has nothing to write and passes it, and one that holds it writes it or refuses it naming why,
        so no edit waits in the log with no format's word on it. A kind that renders an edit, or whose code holds its own
        lines, says so in its own ``writes_edit_in``."""
        drawn, code = format in DRAWN_FORMATS, Format(format).is_code
        if (edit == _FIELD_EDIT and self.editable_fields) or (edit in LINK_EDITS and self.link_fields):
            return self._renders_in(format, edit)
        if format == self.lines_format and not (code and edit in _HEADING_EDITS):
            return EditWrite.OWN_LINES
        if edit == "remove" and (code or drawn):
            return EditWrite.REMOVAL
        if (code or drawn) and edit in _NEITHER_DRAWN_NOR_CODED:
            return EditWrite.NOTHING
        if edit in _MOVES and edit != _RENAME and drawn:
            return EditWrite.MOVED
        if edit.startswith("new_") and (code or drawn):
            return EditWrite.DRAWN_AGAIN if drawn else EditWrite.NOTHING
        if format == "markdown" and edit in (*_HEADING_EDITS, _MOVE_UNDER):
            return EditWrite.CARD
        return EditWrite.RENAMED if edit == _RENAME else self._renders_in(format, edit)

    def _renders_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit, one this kind renders through each format's adapter over its own span
        (``rendered``): a drawing draws it again, drawing nothing of a move or a description; code renders it once the
        graph has taken it from the file its tools named the node by; any other format renders it."""
        if format in DRAWN_FORMATS:
            return EditWrite.NOTHING if edit in _NEITHER_DRAWN_NOR_CODED else EditWrite.DRAWN_AGAIN
        return EditWrite.RENDERED_ONCE_TAKEN if Format(format).is_code else EditWrite.RENDERED

    def value_to_edit(self, fact: str) -> Any:
        """What this node holds of fact, one its tools write (*EditableFacts*), as its tool takes it; none when it
        holds nothing of it. A fact of a node above it, which ``get_fact`` answers too, is not this node's to edit."""
        node = self._graph_node
        if fact == "name":
            return node.name
        return node.get_fact(fact) if node.has_fact(fact) else None

    def choices_of(self, fact: str) -> tuple[str, ...]:
        """The values fact can have on this node, where its practice's schema writes them as a choice; none where any may
        be given."""
        return next((each.choices for kind in self.schema_kinds.values() for each in kind.relationships if each.name == fact and each.choices), ())

    def is_editable(self, fact: str) -> bool:
        """Whether a tool of its kind that writes fact can write this node's: a node its schema names by its place, as a
        step is, has no name of its own to change."""
        return fact != "name" or not any(kind.field("named_by") == "place" for kind in self.schema_kinds.values())

    @property
    def schema_kinds(self) -> dict[str, SchemaType]:
        """What its practice's schema declares of its kind, by its key there, then each kind it is, the more general after:
        those of the practice this one extends too, as a DDD aggregate is a Clean Engineering module."""
        found: dict[str, SchemaType] = {}
        practice = self._graph_node.practice
        types = ChainMap(practice.schema.types, practice.working_set.extended.schema.types if practice.extends else {})
        waiting = [key for key in practice.node_tools.edited_types(type(self)) if key in types]
        while waiting:
            key = waiting.pop(0)
            if key not in found:
                found[key] = types[key]
                waiting.extend(each for each in (types[key].supertype,) if each in types)
        return found

    @property
    def file_named_by_tools(self) -> str:
        """The file this node is read from, as its tools name it by: a path from the project
        (``PracticeNodes.file_read_from``). A kind whose tools open another file, such as a Stories increment's story
        map, overrides it, and the graph's node sends what that kind names (``Node.file_named_by_tools``). Empty for a
        node no practice holds yet, which no tool takes."""
        node = self._graph_node
        return node.practice.reading.in_graph.file_read_from(node) if node.practice is not None else ""

    def field_edited(self, field: str, text: str) -> PersistentNode:
        """Write text as field, one of the fields its kind edits (``editable_fields``), by rendering this node through
        its format's adapter (``rendered``), and have the knowledge graph take the value the text writes; answer the
        node. A field its kind does not edit is refused before any line is written (*FieldNotEditable*), and so is text
        that writes no value of the type the field holds (*FieldTextUnreadable*). A practice's node class declares the
        tool, ``edit_field``, and names the fields its formats write."""
        FieldText(self, field, text).checked()
        return self.rendered(_FIELD_EDIT, field=field, text=text)

    def _field_written_on(self, read: Any, arguments: dict[str, Any]) -> None:
        """Give read, this node as a format read it, the value the text of a field edit writes as the field it names."""
        field = arguments["field"]
        setattr(read, field, FieldText(self, field, arguments["text"]).value)

    @property
    def link_fields(self) -> Mapping[str, WrittenLinks]:
        """Every relation its formats write as links, each with how they write it, as the ``written:`` block of its
        type's schema, or of a type its ``is:`` chain reaches, says, whichever tool puts them in, such as an
        interaction's When→Then pair, which its screen or control sets whole. A link edit of any of them is written on
        its own lines, as the graph's edges to a removed node are taken out (*LinksToRemoved*)."""
        return self.links_written_by(self._graph_node.type)

    @property
    def linked_relations(self) -> Mapping[str, WrittenLinks]:
        """The relations of ``link_fields`` its own ``link`` and ``relink`` tools put links of in: all but those whose
        links another tool puts in (``WrittenLinks.put_in_by``), such as an interaction's When→Then pair."""
        return {relation: links for relation, links in self.link_fields.items() if not links.put_in_by}

    def links_written_by(self, node_type: str) -> dict[str, WrittenLinks]:
        """Each relation a node of node_type, of this node's practice, writes as links, as the ``written:`` block of its
        type, or of a type its ``is:`` chain reaches, says (``PracticeReading.links_written_by``), with that writer, such
        as the screens a transition the map adds joins; none for a node no practice of the graph holds."""
        node = self._graph_node
        return node.practice.reading.links_written_by(node, node_type) if node.practice is not None else {}

    def linked(self, relation: str, target: str) -> PersistentNode:
        """Link this node by relation, one its kind's formats write as links (``link_fields``), to the node target
        names, by its path or a markdown link to it, after those the relation links, on its own lines and on the
        knowledge graph (``_link_edited``); answer the node. A node linked already is linked once. A practice's node
        class declares the tool, ``link``, and names the relations its formats write."""
        return self._link_edited("link", relation=relation, target=target)

    def unlinked(self, relation: str, target: str) -> PersistentNode:
        """Take the link of relation to the node target names off this node, as ``linked`` writes one; answer the node.
        The link is found by the path it names, whether a node is there or not."""
        return self._link_edited("unlink", relation=relation, target=target)

    def relinked(self, relation: str, old: str, new: str) -> PersistentNode:
        """Put the link of relation to the node new names in the place of the one old names, as ``linked`` and
        ``unlinked`` name them; answer the node."""
        return self._link_edited("relink", relation=relation, old=old, new=new)

    def _link_edited(self, edit: str, **arguments: str) -> PersistentNode:
        """Make edit, one of ``LINK_EDITS``, by rendering this node through its format's adapter (``rendered``), once it
        is checked (*LinkEdit*): a relation its kind does not write, a link it does not hold, the last link of a relation
        the schema requires, and a target the schema does not let the relation lead to are refused before any line is
        written."""
        LinkEdit.from_arguments(self, edit, arguments).checked()
        return self.rendered(edit, **arguments)

    def rendered(self, operation: str, **arguments: Any) -> PersistentNode:
        """Make operation's edit, with arguments, by rendering this node through the adapter of its own file's format
        over its own span there, the one node a whole render of the file would write (``_span_rendered``), and have the
        knowledge graph take it (``span_taken``); answer the node. A node its tools named by a code file is written
        there as any other format is, once the graph has taken the edit. A practice's node class declares a tool for
        each such edit, such as ``ooad-class.set_stereotypes``, and says what it changes (``span_edited``)."""
        node = self._graph_node
        if self._writes_own_lines(operation) and not self._span_rendered(self.lines_format, self._own_place, operation, arguments):
            raise OwnLinesNotWritten(self, operation)
        self.span_taken(MovedInGraph(node.practice.reading.in_graph, node.source.file), operation, arguments)
        return self

    def _span_rendered(self, format: str, place: Location | None, operation: str, arguments: dict[str, Any], logged: bool = False) -> bool:
        """Write operation's edit in format: this node's own span in format's file, its place there or the lines it is
        read from (``span_lines``), read by format's adapter into the one node it writes there (``span_read``), rendered
        by the adapter (``span_render``) before and after the edit is made on that node (``span_edited``), and only the
        lines the edit changed written over the span (*NodeLines* ``rendered_over``), every other line of the file as it
        was; whether format's kind of node has a span there that writes each line the edit changed. A node at no line
        has no span, and refuses the edit (``span_lines_edited``). An edit the change log keeps (logged), taken already
        in another file, counts as written where the span holds its outcome (``span_holds_edit``); one being made is
        refused there by its kind, as a wrong name is."""
        return self._spans_rendered(format, place, [(operation, arguments)], logged)

    def _spans_rendered(self, format: str, place: Location | None, edits: list[tuple[str, dict[str, Any]]], logged: bool = False) -> bool:
        """Write edits, each an operation and its arguments, in format, as ``_span_rendered`` writes one: its span read
        once, each edit made on it in order, and the lines they changed written once, as the relinks a rename leads one
        record on are written (*RelinksGathered*)."""
        written = self._written_by(format)
        lines = written.span_lines_edited(self.persisted_on.file_texts, place, edits[0][0])
        read = written.span_read(lines.text, self._formats_writing(format).adapter_class(format)) if lines is not None else None
        if read is None:
            return False
        if logged and len(edits) == 1 and self.span_holds_edit(read, *edits[0]):
            return True
        before = written.span_render(read)
        for operation, arguments in edits:
            self.span_edited(read, operation, arguments)
        return written.span_written(lines, read, before)

    def span_written(self, lines: NodeLines, read: PersistentNode, before: list[str]) -> bool:
        """Write read, the node its span was read into, once edited, over lines, its span as rendered before the edit;
        whether each line the edit changed was written. A kind that checks what an edit leaves before it is written,
        as a story test's node does, says so here."""
        return lines.rendered_over(before, self.span_render(read))

    def span_lines_edited(self, texts: FileTexts, place: Location | None, edit: str) -> NodeLines | None:
        """Its own span, as its kind spans it (``span_lines``), at place, else at the lines it is read from: the one way
        every edit of a node's own span takes it. A node at no line has no span, and refuses edit
        (*OwnLinesNotWritten*, at line 0) before any line is read or written (``_has_lines``)."""
        if not self._has_lines(place):
            raise OwnLinesNotWritten(self, edit, 0)
        return self.span_lines(texts, place)

    def plain_lines_edited(self, node: Node, place: Location | None, edit: str) -> NodeLines:
        """node's lines in its file, at place, else the lines it is read from, taken whole for edit, an edit of this node
        that writes them itself rather than through its kind's span, such as a step moved with the steps chained onto
        it or a name written on a card's place: the one way such an edit takes them. A node at no line has no lines of
        its own, and refuses edit (*OwnLinesNotWritten*, at line 0) before any line is read or written, as
        ``span_lines_edited`` refuses (``_has_lines``)."""
        if not self._has_lines(place):
            raise OwnLinesNotWritten(self, edit, 0)
        return NodeLines(node, self.persisted_on.file_texts, place)

    def span_lines_read(self, texts: FileTexts, place: Location | None) -> NodeLines | None:
        """Its own span, as ``span_lines_edited`` takes it, for a read that changes no line, such as a graph refresh, a
        validation or an explorer view: none for a node at no line, since no line of the file is its own, and a read
        of one node held at no line must not fail the read of every other."""
        if not self._has_lines(place):
            return None
        return self.span_lines(texts, place)

    def read_in(self, format: str) -> PersistentNode | None:
        """This node as format's adapter reads it from its own lines now, for a value the graph keeps none of; none when
        it is written nowhere in format, or no format renders one node of its kind."""
        place = self._graph_node.places.get(format)
        if place is None:
            return None
        written = self._written_by(format)
        lines = written.span_lines_read(self.persisted_on.file_texts, place)
        return written.span_read(lines.text, self._formats_writing(format).adapter_class(format)) if lines is not None else None

    def writes_link_to(self, relation: str, path: str) -> bool:
        """Whether its own lines write a link of relation to the node at path now, as its format's adapter reads them
        (``read_in``): a link the knowledge graph joins from the words its file writes (*JoinedLinks*) leads, on the
        graph, to the new path of a node renamed or moved, while the file still names the old one until its holder
        writes it again (*LinksToMoved*)."""
        read = self.read_in(self.lines_format)
        if read is None:
            return False
        links = self.link_fields[relation]
        return any(links.path_of(self, link) == path for link in links.written_in(read))

    def span_lines(self, texts: FileTexts, place: Location | None) -> NodeLines | None:
        """This node's own span in its format's file, at place, else the lines it is read from, as this format's kind
        of node spans it; none for a kind no format renders one node of."""
        return None

    def span_read(self, lines: list[str], adapter: Any) -> PersistentNode | None:
        """The one node of this kind adapter, the class of its format's adapter, reads from lines, this node's span;
        none when the lines write none."""
        return None

    def span_render(self, read: PersistentNode) -> list[str]:
        """read, the node span_read read, rendered by its format's adapter as a whole render of the file writes it."""
        raise OwnLinesNotWritten(self, "render")

    def span_edited(self, read: PersistentNode, operation: str, arguments: dict[str, Any]) -> None:
        """Make operation's edit, with arguments, on read, this node as a format's adapter read it from its span: a
        field edit gives read the field, a link edit its links; a practice's node class says what each other edit it
        renders changes (``writes_edit_in``)."""
        if operation in LINK_EDITS:
            LinkEdit.from_arguments(self, operation, arguments).write_in(read)
            return
        if operation != _FIELD_EDIT:
            raise OwnLinesNotWritten(self, operation)
        self._field_written_on(read, arguments)

    def span_holds_edit(self, read: PersistentNode, operation: str, arguments: dict[str, Any]) -> bool:
        """Whether read, this node as a format's adapter read it from its span, is already as operation's edit leaves
        it, though the edit finds nothing there to change, such as a class whose code no longer declares the member the
        edit takes off: an edit the change log keeps counts as written there, rather than failing and holding every later
        change back (issue #230). A link edit is, where the links are as it leaves them; a kind whose other edits
        name a part of the node says so; none of any other edit, which is
        made again."""
        return operation in LINK_EDITS and LinkEdit.from_arguments(self, operation, arguments).is_written_in(read)

    def span_taken(self, moved: MovedInGraph, operation: str, arguments: dict[str, Any]) -> None:
        """Have the knowledge graph take operation's edit, just rendered: the field a field edit names, the links a link
        edit changes with the edges a read of them gives, else each
        argument, given to its node as the fact a read of the span gives it (``fact_given``). A kind whose edit changes
        more than a fact, such as a member taken off a class, or what kind of node a read makes of its span, says how."""
        if operation == _FIELD_EDIT:
            field = arguments["field"]
            moved.fact_given(self._graph_node, field, FieldText(self, field, arguments["text"]).value)
            return
        if operation in LINK_EDITS:
            LinkEdit.from_arguments(self, operation, arguments).taken(moved)
            return
        for fact, value in arguments.items():
            moved.fact_given(self._graph_node, fact, value)

    @property
    def _own_place(self) -> Location | None:
        """Its place in the file its tools named it by, when that is not the file it was read from."""
        node = self._graph_node
        return None if self.change_file == node.source.file else node.place_in(self.change_file)

    def described(self, description: str) -> PersistentNode:
        """Write description as the paragraphs just under this node's heading, every other line as it was
        (*HeadingNodeLines*), and give the knowledge graph's node the description a read of them gives it, in the fact
        its kind keeps it in (``description_fact``, *MovedInGraph* ``fact_given``); answer the node. A node its tools
        named by a code file writes no line, since no code writes a model's description. A practice's node class
        declares the tool."""
        node = self._graph_node
        if self._writes_own_lines("edit_description"):
            self._own_heading_lines("edit_description").described(description)
        if self.description_fact:
            MovedInGraph(node.practice.reading.in_graph, node.source.file).fact_given(node, self.description_fact, " ".join(description.split()))
        return self

    def added(self, kind: str, name: str, before: str = "", fields: Mapping[str, Any] | None = None) -> PersistentNode:
        """Add a new node of kind, a type its practice's schema puts under this one and its kind declares
        (``child_kinds``), called name and with fields, under this node, which need hold no node yet: just before the
        child at the path before, or last when before is empty. Its lines are written in this node's file and the
        knowledge graph takes it as a read of them gives it (``child_written``); answer this node. An add the graph
        cannot hold is refused before any line is written (*NodeAddRefused*, *NodeAdd*). A kind that declares the type
        gets the tool, ``new_<type>`` (*DeclaredTools*)."""
        self._added = self.child_written(NodeAdd(self, kind, name, before, fields).checked())
        return self

    def child_saved(self, child: ModelNode) -> Any:
        """Save child, a node this node's own add made and the base put in place (``DeclaredTools.placed_add``), in one
        write, and answer what the add answers. A kind whose add hands its child back (*ChildMade*) says how; any other
        writes no such child (*OwnLinesNotWritten*)."""
        raise OwnLinesNotWritten(self, "add")

    def child_written(self, add: NodeAdd) -> Node:
        """Write the new node add puts under this one in this node's file and have the knowledge graph take it; answer
        the graph's new node. A markdown file writes its own lines (``child_lines``) after every node headed under this
        one, or just before the heading of the node it goes before (*HeadingNodeLines*); a format that writes a node
        otherwise, such as a record of a JSON document, says how."""
        heading = self._own_heading_lines("add")
        lines = self.child_lines(add, heading.level + 1)
        if add.sibling is None:
            return self._taken_in(heading, lambda: heading.put_after_with_under(lines), self._graph_node)
        beside = heading.of(add.sibling)
        return self._taken_in(beside, lambda: beside.put_before(lines), self._graph_node)

    def child_lines(self, add: NodeAdd, level: int) -> list[str]:
        """The own lines of the new node add puts under this one, its heading at level, as the markdown format renders
        them: its heading and its description. A kind whose children are written otherwise, or with other fields, says
        how; any other field, or a heading below the last level of marks, is refused (*OwnLinesNotWritten*)."""
        if level > MARKED_LEVELS or set(add.fields) - {"description"}:
            raise OwnLinesNotWritten(self, "add")
        description = str(add.fields.get("description", "")).strip()
        return [f"{'#' * level} {add.name}", *(["", *description.splitlines()] if description else [])]

    def put_after(self, lines: list[str]) -> Node:
        """Put lines, the own lines of a new node as its format renders them, after this node's lines and every node
        headed under it, beside it (*HeadingNodeLines* ``put_after``), and have the knowledge graph take the node the
        file now begins there under this node's parent (``_taken_in``); answer the graph's new node. A parent that is
        the practice's root is the root; a parent read from another file, such as a folder, is refused
        (*OwnLinesNotWritten*), before any line is written."""
        node = self._graph_node
        heading = self._own_heading_lines("add")
        in_graph = node.practice.reading.in_graph
        parent = in_graph.edge_index.direct_parent(node)
        if parent is not in_graph.root and (parent is None or parent.source is None or parent.source.file != self.change_file):
            raise OwnLinesNotWritten(self, "add")
        return self._taken_in(heading, lambda: heading.put_after(lines), parent)

    def _taken_in(self, lines: NodeLines, put: Callable[[], int], parent: Node) -> Node:
        """Put the new node's lines in beside lines (put, which answers the line the node begins on), and have the
        knowledge graph take the part the file now begins there under parent (*MovedInGraph* ``added_at``); the graph's
        new node. A file whose read begins no part there refuses it (*OwnLinesNotWritten*), the lines put in taken out
        again (``NodeLines.taken_back``), so the file is as it was: a refused add left a card in the file that no node
        of the graph held (card b79f8c85c203)."""
        taken = MovedInGraph(self._graph_node.practice.reading.in_graph, self.change_file).added_at(put(), parent)
        if taken is None:
            lines.taken_back()
            raise OwnLinesNotWritten(self, "add")
        self._added = taken
        return taken

    # The fact a read of its file keeps the paragraphs under its heading in; none when the read keeps none.
    description_fact = ""
    # The lines a markdown file heads one node of its kind on; a kind whose description a read takes otherwise than as
    # the paragraphs under its heading, such as a class card's, says how.
    heading_lines_class: type[HeadingNodeLines] = HeadingNodeLines

    def _own_heading_lines(self, edit: str) -> HeadingNodeLines:
        """Its heading and the lines under it in the markdown file its tools named it by: the file it was read from, or
        its place in that file when it is read from another, such as the card of a class code declares, since a node is
        one node by its path whichever formats write it. A node its tools named by a file of another format, or written
        otherwise, such as a class written in a block inside its root's card, or at no line of the file, refuses edit
        (*OwnLinesNotWritten*): a node at no line would edit the file's last line."""
        node = self._graph_node
        place = None if self.change_file == node.source.file else node.place_in(self.change_file)
        if self.lines_format != "markdown" or (place is None and self.change_file != node.source.file):
            raise OwnLinesNotWritten(self, edit)
        if not self._has_lines(place):
            raise OwnLinesNotWritten(self, edit, 0)
        lines = self.heading_lines_class(node, self.persisted_on.file_texts, place)
        if lines.level > MARKED_LEVELS:
            raise OwnLinesNotWritten(self, edit)
        return lines

    def renamed_on_own_lines(self, lines: NodeLines, name: str) -> None:
        """Write name on lines, this node's own lines in its file, as its format writes its name; a format's node class
        says how, and a node no format's class writes refuses the rename (*OwnLinesNotWritten*)."""
        raise OwnLinesNotWritten(self, "rename")

    # The shapes a code file writes this kind of node's name in, such as a class's `class {name}`; none for a node no
    # code declares.
    code_shapes: tuple[str, ...] = ()

    def incorporate(self, format: str, change: NodeChange) -> bool:
        """Incorporate change, one edit the change log keeps, in this node's own lines in format, a format other than
        its own file's, or its own code file once the graph has taken the edit, as its kind writes it there
        (``writes_edit_in``); whether it could. The one way every practice's edit reaches every other format, whether
        made now or replayed by graph.synch. A drawing draws the model again from the graph, a rename and a move keeping
        the person's place for each cell of the node, a move to another file taken out of the drawing that showed it and
        put in the one beside its new file (``_drawn_renamed``, ``_drawn_moved``); a code file writes its name in the
        shapes its kind declares (*NamedLines*), or at its place there as that format's node class renders it."""
        way = self.writes_edit_in(format, change.operation)
        if way in (EditWrite.RENDERED, EditWrite.RENDERED_ONCE_TAKEN):
            return self._rendered_in(format, change)
        if way is EditWrite.REMOVAL:
            return self._removal_written_in(format, change)
        if way is EditWrite.MOVED or (way is EditWrite.DRAWN_AGAIN and change.operation in _MOVES and change.operation != _RENAME):
            return self._drawn_moved(format, change)
        if way is EditWrite.DRAWN_AGAIN:
            return self._drawn_again(format)
        if way is EditWrite.CARD:
            return self._card_written(change)
        if way is EditWrite.RENAMED:
            return self._renamed_in(format, change)
        return way is EditWrite.NOTHING

    def _renamed_in(self, format: str, change: NodeChange) -> bool:
        """Write the rename in format: drawn again keeping each cell's place, in code at its shapes or place, else at its
        place in format."""
        if format in DRAWN_FORMATS:
            return self._drawn_renamed(format, change)
        if Format(format).is_code:
            return self._code_renamed(format, change)
        return self._place_renamed(format, change)

    def _code_renamed(self, format: str, change: NodeChange) -> bool:
        """Write the rename in format, a code format: the node's own lines in the code files that write it, and every
        line other code names it on (``references_renamed``). A kind whose name other nodes' code writes in shapes it
        declares, such as an aggregate in its classes' module lines, is renamed in those shapes; a kind code declares
        itself, such as a class or a spec's top describe, is written at its place in format by that format's own node
        class, which renders it (``_place_renamed``). A node no code writes yet has nothing to write, and passes."""
        old, new = self.code_name_of(change.node_name), self.code_name_of(self.name)
        written = True
        if self.code_shapes:
            NamedLines(self.persisted_on.file_texts).renamed(self.code_files_in(format), self.code_shapes, old, new)
        elif format in self._graph_node.places:
            written = self._place_renamed(format, change)
        self.references_renamed(format, old, new)
        return written

    def _place_renamed(self, format: str, change: NodeChange, at: Location | None = None) -> bool:
        """Write the rename at the node's place in format, a format it is written in besides its own file's, such as the
        card a model document gives a class its code declares, as that format's node class writes its own lines, with
        the name the change gives;
        whether that class could write it there. A node with no place in format has nothing to write there
        (``_nothing_to_write_in``), such as a screen of the information architecture no html mockup shows. A node placed at no line of format's file, or a kind that cannot write the rename on its lines
        there, refuses the rename (*OwnLinesNotWritten*), which ``write_in`` tells as the format's failure, so each
        cause is told by its own refusal."""
        node = self._graph_node
        place = at or node.places.get(format)
        if place is None:
            return self._nothing_to_write_in(format)
        kind = type(self).kind_written_by(self._formats_writing(format).adapter_class(format))
        # The name the change gives, not the node's: a replay writes this format before the node's own file, while the
        # node still holds its name before the rename, which wrote it there unchanged (GitHub #303).
        name = str(change.arguments.get("name") or self.name)
        kind.named(change.node_name).standing_on(node).renamed_on_own_lines(self.plain_lines_edited(node, place, "rename"), name)
        return True

    @classmethod
    def names_left_written(cls, graph: Any, renames: list[NodeChange], format: str) -> Iterator[list[str]]:
        """Write the name each node of this kind has now in each file of format, a code format that has passed renames,
        the renames of its nodes graph's change log keeps, that still names the node as it was called before one of them
        (issue #231), answering after each write, and before the first, the files the graph reads again before the next,
        each by its whole path, so a synch reads them with the turn edits take let go of (*GraphSynch*); nothing for a
        kind whose renames each format writes or tells as failed."""
        return iter(())

    @classmethod
    def removal_replayed_in(cls, graph: Any, change: NodeChange, format: str, call: ToolCall) -> bool:
        """Write change, the removal of a node of this kind the graph no longer holds, in format, as graph holds the
        project when it replays its log: in the file that wrote the node's own lines in format besides the file its
        tools named (``removed_from_card``), else from the code the change keeps that declared the node
        (``removed_from_code``); whether it was written. A drawing is drawn again whole (*DrawingsCaughtUp*). A format
        that is no code and kept no card of the node, as markdown keeps none for a screen of a UX map's JSON document,
        keeps no file of the node's own: the file the removal was made in already holds it, so it counts as written
        there, rather than waiting in the log for a file that is not there (GitHub #199). A kind whose node another node writes, such as a block of a spec its holder
        renders, says how instead."""
        card = change.written_at.cards.get(format)
        if card:
            return cls.removed_from_card(graph, change, card, call)
        return cls.removed_from_code(graph, change, format) if Format(format).is_code else True

    @classmethod
    def part_left_by(cls, change: NodeChange) -> str:
        """The path that change, an edit of a node of this kind, leaves of a part of it, as a class's rename of a member
        leaves the member's old one; empty for an edit that leaves the paths of its parts as they are."""
        return ""

    @classmethod
    def moved_to_file(cls, change: NodeChange, graph: Any, file: str) -> tuple[str, str] | None:
        """The file, and the path in graph, that change gives its node of this kind, which its tools named by file, when
        it moved it to another file, as a class moved out of its module; none for any other change. A kind whose tools move
        a node to a file says where, so a change of the node waiting from before the move is found where the move put it,
        not told as a file changed by hand (card d8a4494eed73, change 3541)."""
        return None

    @classmethod
    def written_where_left_in(cls, graph: Any, change: NodeChange, format: str, call: ToolCall) -> list[str]:
        """Write change in format, behind on it, where a file of format holds the node as it was before the changes
        waiting, as graph replays its log, and answer the files written, read again; none when no file does, or when
        change is still to be written on the node as any other is. Read from its files as a server starts, a node renamed
        in its own file alone stands twice on graph: under its new name there, and under its old one, apart, in the file
        of format, which a change written on the first never reached: the rename was passed as written with every line of
        code naming the old name (card d8a4494eed73). So change is written on the one left, as the changes before it left
        it, and the two are one node again once the last rename waiting is written. A removal finds the node by its path
        already (``removal_replayed_in``); a kind whose path its place gives, as a step's ``step-2`` (``path_names_it``),
        says how itself."""
        left = graph.left_in(change, format) if change.operation != "remove" and not cls.code_shapes else None
        if left is None:
            return []
        file = next(place.file for place in (left.source, *left.places.values()) if Format.from_extension(Path(place.file).suffix).name == format)
        node, old = cls.from_graph_node(left, left.practice, file), left.name
        if change.operation == "rename":
            node.renamed_on_own_lines(node._lines_in_change_file("rename"), change.arguments["name"])
            node.references_renamed(format, old, change.arguments["name"])
        elif not node.incorporate(format, change):
            raise OwnLinesNotWritten(node, change.operation)
        root = Path(left.practice.reading.in_graph.source_root)
        graph.reads.refresh([str(root / each) for each in dict.fromkeys((file, change.file, *node.renamed_files_taken()))], checks=False)
        return [file]

    @classmethod
    def removed_from_code(cls, graph: Any, change: NodeChange, format: str) -> bool:
        """Take the declaration of the node change removed out of each file of format that declared it, as the change
        keeps them (``RemovalPlaces.code``), found there by its path once graph reads the file again: the lines its
        declaration spans, as format's kind of the node spans them (``span_lines``), taken out, every other line as it
        was, and the graph's node of it read from the file taken off, so the graph holds what a fresh read of the file
        does; whether every such file still declared it. A node no code declared passes."""
        return all([cls._declaration_taken_out(graph, change, file) for file in change.written_at.code.get(format, [])])

    @classmethod
    def _declaration_taken_out(cls, graph: Any, change: NodeChange, file: str) -> bool:
        """Take the declaration of the node change removed out of file, a code file, as ``removed_from_code`` does, or out
        of the file that holds it now when file is gone, moved with its folder by a later edit of a node above it
        (``Graph.left_in``); whether that file still declared it."""
        root, path = Path(graph.practices.named(change.practice).reading.in_graph.source_root), change.node_path
        if not (root / file).is_file() and (left := graph.left_in(change, Format.from_extension(Path(file).suffix).name)) is not None:
            file, path = left.source_file, left.path
        graph.reads.refresh([str(root / file)], checks=False)
        practice = graph.practices.named(change.practice)
        in_graph = practice.reading.in_graph
        found = next((node for node in in_graph.nodes_at_path(path) if cls.loads_type(node.type) and node.source_file == file), None)
        lines = cls.from_graph_node(found, practice, file).span_lines_edited(graph.file_texts, None, "remove") if found is not None else None
        if lines is None:
            return False
        # Off the graph first, while the lines of its parts still lie within its own, which places the parts no direct
        # edge does, such as an operation's parameters.
        MovedInGraph(in_graph, file).removed(found.path)
        lines.taken_out_apart()
        return True

    @classmethod
    def removed_from_card(cls, graph: Any, change: NodeChange, card: str, call: ToolCall) -> bool:
        """Take the node change removed out of card, a file that wrote its own lines besides the file its tools named,
        found there by its path once graph reads card again, its lines and the graph's node of it taken out as its own
        format removes a node (``removed``); whether it was written. A card that no longer holds the node holds the
        removal already, so it counts as written there."""
        root = Path(graph.practices.named(change.practice).reading.in_graph.source_root)
        graph.reads.refresh([str(root / card)], checks=False)
        try:
            node = cls.load(card, change.node_path, call=call)
        except PersistentNodeNotFound:
            return True
        node.removed()
        return True

    def holds_addition(self, change: NodeChange) -> bool:
        """Whether this node's own file, as the graph read it, already holds the node change adds, an addition replayed
        from the log: a node at the path the addition gives it, its name's kebab case under this node, or under this
        node's parent for an addition made after it (``new_class_after``), written in this node's file, as a node
        written there by hand while the addition's tool hung (issue #202). A node of that name under another parent is
        at another path, so it does not hold it; an addition that names no node, as a step's words do, holds none."""
        name = change.arguments.get("name")
        if not change.operation.startswith("new_") or not isinstance(name, str) or not name:
            return False
        added = Name(name).kebab
        return any(child.local_name == added and _written_in(child, self.change_file) for holder in self._holders_of(change) for child in holder.graph.edges.direct_children(holder))

    def _holders_of(self, change: NodeChange) -> list[Node]:
        """The nodes of this node's practice, as the graph read it, the node change adds would hang under: this node as
        the graph read it from its file, or that node's parent for an addition made after it."""
        in_graph = self.persisted_on.practices.of(self.practice_kind).reading.in_graph
        held = [node for node in in_graph.nodes_at_path(self.read_path) if _written_in(node, self.change_file)]
        if not change.operation.endswith("_after"):
            return held
        return [edge.parent for edge in (node.graph.edges.direct_edge(node) for node in held) if edge is not None]

    def _removal_written_in(self, format: str, change: NodeChange) -> bool:
        """Write change, a removal, in format, from where the change keeps that format declared or drew the node, since
        the node has left the graph by then: code takes its declaration out (``removed_from_code``), a drawing its
        cells (*RemovalWritten*), or, when it drew no cell of the node's own, draws the cells that drew it again from the
        graph (*DrawnAgain* ``removed``)."""
        if Format(format).is_code:
            return type(self).removed_from_code(self.persisted_on, change, format)
        kept = change.written_at.drawings.get(format)
        if kept is not None and not DrawnBefore.from_said(kept).draws_its_node:
            return self._removal_drawn_again(format, DrawnBefore.from_said(kept))
        return RemovalWritten(self.persisted_on.render_stamps, self._source_root, change).written_in(format)

    def _removal_drawn_again(self, format: str, before: DrawnBefore) -> bool:
        """Draw a removal of this node, which the drawing in format drew only inside another node's cell (before), by
        drawing the drawing again from the graph (*DrawnAgain* ``removed``); a file with no drawing beside it passes."""
        drawn = self._drawn_in(format)
        if drawn is None:
            return True
        drawing, file = drawn
        return self._drawing_again(drawing, format).removed(self._drawings.formats_of(drawing), self.persisted_on, [file], before)

    def _drawn_before(self, format: str, root: Path, operation: str) -> DrawnBefore | None:
        """What the drawing in format beside a file this node is written in draws before operation, an edit the graph has
        yet to take (*DrawnBefore*), each path from root; none when no such drawing is there."""
        drawn = self._drawn_in(format)
        if drawn is None:
            return None
        drawing, file = drawn
        again = self._drawing_again(drawing, format)
        kept = again.before_removal if operation == "remove" else again.before
        return kept(self._drawings.formats_of(drawing), self.persisted_on, file, root, self.graph_path)

    def _drawn_renamed(self, format: str, change: NodeChange) -> bool:
        """Draw change, a rename, in the drawing in format beside a file this node is written in, from the model the
        graph now holds of that file, each cell of the node and of every node under it given the id the practice's
        adapter now gives the cell drawn for the same node first, paired by its path with the ids the change kept of
        the render before it (*DrawnBefore*), so each stays where the person placed it (*DrawnAgain* ``renamed``);
        whether it could. A file with no drawing beside it has nothing to draw, and passes; a change that kept nothing
        of the drawing cannot tell its cells apart, and is not written."""
        drawn = self._drawn_in(format)
        if drawn is None:
            return True
        kept = change.written_at.drawings.get(format)
        if kept is None:
            return False
        drawing, file = drawn
        return self._drawing_again(drawing, format).renamed(self._drawings.formats_of(drawing), self.persisted_on, [file], DrawnBefore.from_said(kept), self.graph_path)

    def _drawn_moved_under(self, format: str, change: NodeChange) -> bool:
        """Draw change, a move of this node under another parent, in the drawing in format as a rename is drawn
        (``_drawn_renamed``), since a cell's id can spell the path of the node it draws: drawn again without the pairing,
        the cells under their old ids would stay beside the new ones. A change that kept nothing of the drawing, as one
        logged before it was there, is drawn again from the graph. Whether it could."""
        kept = change.written_at.drawings.get(format)
        if kept is None:
            return self._drawn_again(format)
        # The name it shows is the one it had, so the parts drawn are never told apart by it: the whole model is drawn.
        unnamed = replace(DrawnBefore.from_said(kept), name="").said()
        return self._drawn_renamed(format, replace(change, written_at=replace(change.written_at, drawings={**change.written_at.drawings, format: unnamed})))

    def _drawn_moved(self, format: str, change: NodeChange) -> bool:
        """Draw change, a move of this node, in format: one that leaves it in the drawing that showed it, as a move under
        another parent of the same file does, is drawn as a rename is (``_drawn_moved_under``); one that takes it to a
        file another drawing is beside, or none is yet, is taken out of the drawing that showed it, drawn again from the
        file it was drawn from as a removal is, and put in the drawing beside the file of the same format it stands in now
        (``_drawn_put_in``). A class moved to another module left its cell in the old module's drawing and was drawn in
        no other (card 100e3cb8b7f8). Whether it could."""
        kept = change.written_at.drawings.get(format)
        if kept is None:
            return self._drawn_moved_under(format, change)
        before, root = DrawnBefore.from_said(kept), self._source_root
        shown_in = root / before.drawing
        drawn = self._drawn_in(format)
        if drawn is not None and whole_path(drawn[0]) == whole_path(shown_in):
            return self._drawn_moved_under(format, change)
        # Taken off as a removal is (*DrawnAgain* ``removed``): drawn again from the graph, its cell would be kept as one
        # only the drawing held.
        taken = before.of_its_node() if before.draws_its_node else before
        taken_out = not shown_in.is_file() or self._drawing_again(shown_in, format).removed(self._drawings.formats_of(shown_in), self.persisted_on, [root / before.file], taken)
        return taken_out and self._drawn_put_in(format, Path(before.file).suffix)

    def _drawn_put_in(self, format: str, suffix: str) -> bool:
        """Draw this node in the drawing in format beside the file it stands in now whose suffix is suffix, the kind of
        file the drawing that showed it was drawn from: drawn again where that drawing is there, else drawn there for the
        first time, where a render of the fidelities that draw format again would save it, so a node moved to a file no
        drawing is beside yet is shown in some drawing still. Whether it could; a node in no such file has nothing to
        draw."""
        if self._drawn_in(format) is not None:
            return self._drawn_again(format)
        file = next((each for each in [self.written_file, *self._other_files_written()] if each.suffix == suffix), None)
        if file is None:
            return True
        drawing = self._drawings.first_place(file, format, [each for each in self.fidelities_writing if self._drawings.draws_again(each, format)])
        long_path(drawing.parent).mkdir(parents=True, exist_ok=True)
        long_path(drawing).write_text("", encoding="utf-8")
        return self._drawing_again(drawing, format).drawn_from_graph(self._drawings.formats_of(drawing), self.persisted_on, [file])

    def _drawn_again(self, format: str) -> bool:
        """Draw the drawing in format beside a file this node is written in again from the model the graph now holds of
        that file, once an edit added a node there or wrote a fact a drawing shows on a node's cell, such as a class's
        stereotypes (*DrawnAgain*), every cell a person placed where it was; whether it could. A file with no drawing
        beside it has nothing to draw, and passes."""
        drawn = self._drawn_in(format)
        if drawn is None:
            return True
        drawing, file = drawn
        return self._drawing_again(drawing, format).drawn_from_graph(self._drawings.formats_of(drawing), self.persisted_on, [file])

    def _rendered_in(self, format: str, change: NodeChange) -> bool:
        """Write change, an edit this kind renders, in format, a format the node is written in besides its own file's,
        by rendering the node through format's adapter over its span at its place there (``_span_rendered``); a node
        with no place in format has nothing to write there (``_nothing_to_write_in``), a node no code declares nothing
        in code. The file its tools named it by is written at its own place there, a code file that is written once the
        graph has taken the edit (``_writes_own_lines``). The edit is made with the names the change kept of the nodes
        its arguments name by path (``named_before``), since the graph has taken the edit by then."""
        arguments = {**self._arguments_of(change), "named_before": change.named_before}
        if format == self.lines_format:
            return self._span_rendered(format, self._own_place, change.operation, arguments, logged=True)
        place = self._other_place_in(format)
        if place is None:
            return Format(format).is_code or self._nothing_to_write_in(format)
        if not self._span_rendered(format, place, change.operation, arguments, logged=True):
            return False
        self.rendered_at(place, change.operation, arguments)
        return True

    def rendered_at(self, place: Location, operation: str, arguments: dict[str, Any]) -> None:
        """Have the knowledge graph take what operation's edit, just rendered at place, a place of the node besides the
        file its tools named it by, gives there once the graph took the edit from that file, such as a class's code once
        its card took a member off, or the card line of a member its code took; nothing for a kind whose edit the graph
        took whole from that file."""

    def file_in(self, format: str) -> str:
        """The file a write in format writes and fails on: the one the graph places it in, in format (``Node.places``),
        as a scenario's story test in python is; else, for a drawing, the drawing beside a file it is written in
        (``_drawn_in``), which the graph places nothing in; else the file its tools named it by. A failed write named the
        scenarios file python never writes (issue #218), and a class's code file for a repository its model document
        writes in markdown (card 65dea786592b)."""
        place = self._graph_node.places.get(format)
        if place is not None:
            return place.file
        drawn = self._drawn_in(format)
        return drawn[0].relative_to(self._source_root).as_posix() if drawn is not None else self.change_file

    def _other_place_in(self, format: str) -> Location | None:
        """Its place in format, as the graph places it by the format each file is written in (``Node.places``), when
        that is a file other than the one its tools named it by; none when the graph places it in no other file in
        format."""
        place = self._graph_node.places.get(format)
        return place if place is not None and place.file != self.change_file else None

    def _card_written(self, change: NodeChange, at: Location | None = None) -> bool:
        """Write change, a move, a description or a removal, at the node's heading in the markdown file it is written in besides
        the file its tools named, such as the card of a class code declares, found by its path there, as its own
        format writes it (*HeadingNodeLines*); whether it was written, or there is nothing to write
        (``_nothing_to_write_in``)."""
        node = self._graph_node
        place = at or self._other_place_in("markdown")
        if place is None:
            return self._nothing_to_write_in("markdown")
        lines = HeadingNodeLines(node, self.persisted_on.file_texts, place)
        if change.operation == "edit_description":
            lines.described(change.arguments["description"])
            return True
        if change.operation == "remove":
            lines.taken_out_with_under()
            return True
        if change.operation == _MOVE_UNDER:
            parent, before = (self._carded_at(change.arguments.get(name, ""), place.file) for name in ("parent", "before"))
            return parent is not None and (before is not None or not change.arguments.get("before")) and lines.moved_under(parent, before)
        before = self._carded_at(change.arguments["other"], place.file)
        return before is not None and lines.moved_before(before)

    def _carded_at(self, path: str, file: str) -> Node | None:
        """The node of its practice at path written in file; none when file writes none there."""
        return next((each for each in self._graph_node.practice.reading.in_graph.nodes_at_path(path) if _written_in(each, file)), None)

    def _nothing_to_write_in(self, format: str) -> bool:
        """Whether a node with no place in format has nothing to write there: every node, such as a class no model
        document has a card of (card 5ae6eb761302), but one of a kind whose format writes each node of a file it writes
        any of."""
        return True

    def _on_for_its_own_fidelity(self, format: str) -> bool:
        """Whether format is on for a fidelity whose outputs name the node's own file, rather than only for others."""
        return any(fidelity.declared.includes(self.change_file) for fidelity in self.fidelities_writing if format in fidelity.session_output.chosen_formats)

    def references_renamed(self, format: str, old: str, new: str) -> None:
        """Write new in place of old on each line of format's files that other nodes' code names this node on, when
        format is a code format; the graph's edges to the node say which lines (``code_references_in``)."""
        if Format(format).is_code:
            NamedLines(self.persisted_on.file_texts).renamed_on(self.code_references_in(format), old, new)

    def code_name_of(self, name: str) -> str:
        """How code spells name, the node's name, in its shapes: as it is, unless its kind spells it otherwise, such as a
        screen's view in Pascal case."""
        return name

    def code_files_in(self, format: str) -> list[Path]:
        """The files of format that write this node: its own place in format, and the places in format of the nodes the
        graph holds under it, such as the files an aggregate's classes are declared in."""
        extension = Format(format).extension
        under, pending, seen = [], [self._graph_node], set()
        while pending:
            each = pending.pop()
            if id(each) not in seen:
                seen.add(id(each))
                under.append(each)
                pending.extend(self.persisted_on.edges.direct_children(each))
        files = {place.file for node in under for place in node.places.values() if Path(place.file).suffix == extension}
        return sorted(self._source_root / file for file in files)

    def code_references_in(self, format: str) -> dict[Path, set[int]]:
        """The lines of format's files where other nodes' code names this node, as each edge to it, or to a node of
        another practice it is (``isA``), such as the class a DDD building block is, from another node keeps them
        (``named_on``): an import of its class, a call to it, a type that names it; by file."""
        extension = Format(format).extension
        node = self._graph_node
        named = {id(node), *(id(edge.child) for edge in self.persisted_on.edges.from_parent(_IS_A, node))}
        found: dict[Path, set[int]] = {}
        for practice in self.persisted_on.practices.opened.values():
            for edge in practice.reading.in_graph.edge_index.of():
                parent = edge.parent
                if id(edge.child) in named and edge.named_on and parent.source is not None and Path(parent.source.file).suffix == extension:
                    found.setdefault(self._source_root / parent.source.file, set()).update(edge.named_on)
        return found

    def _lines_in_change_file(self, edit: str) -> NodeLines:
        """Its lines in the file its tools named it by: its place there, when that is not the file it was read from. A
        node at no line there refuses edit (*OwnLinesNotWritten*), since no line of the file is its own."""
        node = self._graph_node
        place = None if self.change_file == node.source.file else node.place_in(self.change_file)
        return self.plain_lines_edited(node, place, edit)

    def _has_lines(self, place: Location | None) -> bool:
        """Whether it is written at a line of its file: of place, its place in a file other than the one it was read
        from, else of the lines it was read from. A node at no line, such as one a saved graph keeps at line 0 because
        its read placed it at none, has no lines of its own, and an edit of it would write over the file's first or last
        lines."""
        return bool(place.line if place is not None else self._graph_node.source.start_line)

    @property
    def _source_root(self) -> Path:
        """The project's folder: the one its file is written in, less the path from the project its changes name the
        file by, so a node no practice of the graph holds yet, such as a story of a map shown, finds it too."""
        written = self.written_file
        return Path(*written.parts[: len(written.parts) - len(Path(self.change_file).parts)])

    @property
    def graph_path(self) -> str:
        """Its path on the knowledge graph as it is now."""
        return self._graph_node.path

    def _drawn_in(self, format: str) -> tuple[Path, Path] | None:
        """The drawing in format the session keeps beside a file this node is written in, with the file a render of
        which drew it (*PracticeDrawings* ``drawn_from``): a model document's drawing before code's, and its own file's first among each;
        none when format is no drawing or no such drawing is there. A drawing drawn from a file this node is not written
        in draws nothing of it, as a module's model drawing beside a class's code draws the module's model document,
        which may hold no card of the class: it is not drawn again for the node's edit, which would rewrite a drawing the
        edit never touched, and take a minute on a large module (GitHub #193)."""
        if format not in DRAWN_FORMATS:
            return None
        files = [self.written_file, *self._other_files_written()]
        written = {whole_path(file) for file in files}
        for file in sorted(files, key=lambda each: Format.from_extension(each.suffix).is_code):
            drawing = self._drawing_beside(file, format)
            if drawing is None:
                continue
            drawn_from = PracticeDrawings.drawn_from(drawing, file)
            if whole_path(drawn_from) in written:
                return drawing, drawn_from
        return None

    def _other_files_written(self) -> list[Path]:
        """Each other file the graph places this node in (``Node.places``), as a path on disk."""
        node = self._graph_node
        return [self._source_root / place.file for place in node.other_places if place.file != self.change_file]

    def _formats_writing(self, format: str) -> Any:
        """The practice's formats as the fidelity writing this node in format draws them (``fidelities_writing_in``),
        so a format each fidelity draws with an adapter of its own, such as UX's Claude artifact, is drawn by that
        fidelity's: the first such fidelity that writes format, else the practice's own formats."""
        formats = (self._practice or self._graph_node.practice).formats
        if not formats.chosen_by_fidelity(format):
            return formats
        return next((fidelity.formats for fidelity in self.fidelities_writing_in(format) if format in fidelity.formats), formats)

    @property
    def _drawings(self) -> PracticeDrawings:
        """Where the node's practice keeps the drawings of its files, and who draws each."""
        return PracticeDrawings(self._practice, self._source_root)

    def _drawing_again(self, drawing: Path, format: str) -> DrawnAgain:
        """drawing, in format, as it is drawn again, stamped as the render of the fidelity that draws it."""
        return DrawnAgain(self.persisted_on.render_stamps, drawing, Format(format), self._drawings.rendered_by(drawing))

    def _drawing_beside(self, file: Path, format: str) -> Path | None:
        """The drawing in format beside file, where a render of it saves it: the file a fidelity format is chosen for
        places for it (``saved_beside``), else, for a file no fidelity declares, beside it under its own name in format;
        none when no such drawing is there, or when every fidelity format is chosen for renders it whole rather than
        drawing it again after an edit (*PracticeDrawings* ``draws_again``), as UX's mockup renders its Claude artifact, the design
        canvas, while the information architecture draws its whiteboard again (card 0aa0e956f4df)."""
        chosen = [fidelity for fidelity in self.fidelities_writing if format in fidelity.session_output.chosen_formats]
        drawing = [fidelity for fidelity in chosen if self._drawings.draws_again(fidelity, format)]
        return self._drawings.beside(file, format, drawing) if drawing or not chosen else None

    def _written_by(self, format: str) -> PersistentNode:
        """This node, called as it is now, as format's own node class writes it, standing on the same graph node: itself
        when its own class writes format."""
        node = self._graph_node
        kind = type(self).kind_written_by(self._formats_writing(format).adapter_class(format))
        return self if isinstance(self, kind) else kind.named(self.name).standing_on(node)

    @property
    def added_with(self) -> dict[str, str]:
        """What its parent's add tool takes to make this node as it stands, by the name of each argument, such as its
        name; a kind whose add takes more, such as a step's keyword or a member's declaration, says so. A hand edit that
        adds the node makes it with these (*HandEdits*)."""
        return {"name": self.name}

    def change(self, operation: str, arguments: dict[str, str]) -> NodeChange:
        """The change operation makes on this node with arguments, made by whoever the call answering it serves."""
        call = CALLS_BEING_ANSWERED.current
        source = ChangeSource.UI if call is not None and (call.request.from_a_view or not call.request.answers_a_chat) else ChangeSource.CHAT
        if HAND_EDITS_MAKING.is_on:
            source = ChangeSource.HAND_EDIT
        kind = type(self)
        return NodeChange(f"{kind.__module__}.{kind.__qualname__}", self.change_path, self.change_file, operation, arguments, source, node_name=self.name, practice=self._practice_key)

    def persist(self, change: NodeChange, made: Callable[[], Answer], replaying: bool = False) -> Answer:
        """Keep change in the log, unless it is replayed from there, make it (made) in the node's own format, then
        write it in each other active format; answer what made answers, or the node as the graph holds it when its own
        format is behind or refused the write. A change the edit refuses for its own reasons is withdrawn from the log.
        One that fails partway puts back every file it wrote, whichever kind's edit it is (*FilesOfEdit*); one
        that waits, for a hand edit or an earlier change, puts nothing back.
        Every file but the drawings is written before the edit is answered, so once it is, it holds whole, also for a
        server killed right after (``edit_whole``); a write that fails is told (*WriteFailuresTold*), its change waiting
        in the log. The drawings of an edit a call asked for, a view's or a chat's, are drawn after its answer
        (*WritesAfterAnswer*), apart and in the order the edits were, so no edit waits while a drawing far behind its
        model catches up (card 31d9b81ec20e). An edit no call asked for, such as a replay, draws them before it
        answers.
        An edit its own code file cannot take, such as a class's bases on a declaration its language's adapter cannot
        write, is refused once it is over, undone in every file (``refused_if_own_code_left``), so it never answers as
        made while it waits in the log and holds back every later edit of that file (card 16bdb756ecda)."""
        log = self.persisted_on.changes
        with self.persisted_on.reads.unchanging([self.practice_key]), log.making(), edit_whole(self.persisted_on):
            logged = change if replaying else log.append(self.with_places_kept(change))
            if not replaying:
                self._logged = logged
            taken: list[bool] = []
            answer = self._made_in_own_format(logged, lambda: _noted(made, taken), replaying)
            if not taken and self._behind_in_own_format(logged):
                # The graph does not hold a change its own format refused, so no other format can write it: each waits
                # before it in the log with no failed write, and graph.synch writes it everywhere.
                return answer
            call = CALLS_BEING_ANSWERED.current
            if call is not None and not replaying:
                call.edited = edited = self._edited
                # A node of a model shown keeps the path it was shown at through its rename or move, which the change gives.
                path = edited.change_path
                edited._path_answered = logged.path_after(path) or path if path == logged.node_path else path
                edited._change_answered = logged.position
                WRITES_PUT_OFF.made(lambda: self._written_before_the_answer(logged, call))
                WRITES_AFTER_ANSWER.of(log).add(lambda: self._drawn_unchanging(logged, call))
            elif replaying:
                self._written_in_other_formats(logged)
            else:
                WRITES_PUT_OFF.made(lambda: self._written_in_other_formats_unchanging(logged))
            return answer

    # The change its last edit kept in the log (``persist``); none until it makes one.
    _logged: NodeChange | None = None

    def refused_if_own_code_left(self) -> None:
        """Refuse its last edit (``_logged``), once the edit is over, when the code file its tools named the node by failed to write it
        (*OwnLinesNotWritten*), once the edit is undone in every file and the graph (``Graph.discard``): the file its
        tools named is the one the caller asked to change, so an answer of the node as made while the change waits in the
        log told the caller a change nobody made. Nothing for an edit inside a batch, which ends after it, nor for a
        node named by a file no code format writes, whose own lines are written as the edit is made."""
        log, format, change = self.persisted_on.changes, self.lines_format, self._logged
        if change is None or log.edit_made_here is not None or not Format(format).is_code:
            return
        failed = log.failure_at(format, change.position)
        if not failed:
            return
        self.persisted_on.discard(change.position)
        raise OwnLinesNotWritten(self, change.operation, in_the_way=f"{failed}; the edit was undone in every file")

    def _written_in_other_formats_unchanging(self, change: NodeChange) -> None:
        """Write change in each other format (``_written_in_other_formats``) while no other edit is made and no read of
        files changes the graph, as ``persist`` writes it: a write put off until a rename's relinks are made
        (*WritesPutOff*) is made after persist has let go of both."""
        with self.persisted_on.reads.unchanging([self.practice_key]), self.persisted_on.changes.making():
            self._written_in_other_formats(change)

    # The node of the graph its add took in (``_taken_in``); none until it adds one.
    _added: Node | None = None
    # The node the graph held for it once a read of its file, changed by hand, replaced it, which its edit was then made
    # on (``_made_in_own_format``); none while its edit is made on it.
    _made_on: PersistentNode | None = None

    @property
    def _edited(self) -> object:
        """The node its edit changed, which a chat is sent (``for_chat``): the node an add took in, such as the class
        ``new_class_after`` put beside this one, else this node; the node its edit was made on, after a read of its file
        changed by hand, in its place. An add that answered the node it was called on told the chat nothing of the node
        it made (card b79f8c85c203), and this node, once that read replaced it, told the chat its old name, its old line
        and a path of its own name alone (card 99d89c16ccf8)."""
        if self._made_on is not None:
            return self._made_on._edited
        return self._added if self._added is not None else self

    @property
    def told_with_answer(self) -> dict[str, list[str]]:
        """What the edit just made of it left for its caller to look at, by the name of its field that says it, such as
        the lines a rename left with the old name; nothing for most kinds. A batch of edits tells it with each edit
        (``EditAnswered.told``), since it answers the last edit's node alone."""
        return {}

    def for_chat(self, call: ToolCall) -> object:
        """What a chat's call that answered this node is sent in its place (``McpHost.answer_for_chat``): the node the
        call edited (``ToolCall.edited``), as an edit tool answers its whole model, such as a story's
        ``edit_description`` its story map, which reached nearly a million characters for one changed line; this node
        when the call edited none. Each file of the edit that is not written yet is said with it, by `files_waiting`
        (``ToolCall.files_not_written``). A node the graph holds at no path is told in its place, the edit kept
        (``NodeNotHeldAtPath.answered_at``). A view's call is sent the whole model, which it reads back."""
        edited = call.edited if call.edited is not None else self
        answered = edited.as_answered() if isinstance(edited, PersistentNode) else edited
        if call.edited is None or isinstance(answered, str):
            return {**data_of(answered), "files_waiting": call.files_not_written} if call.files_not_written else answered
        try:
            # The ids of the node an edit answered, and of those under it, which a node the graph holds at no path cannot
            # give, are asked before the answer is sent, so the node is read into what is sent once, here.
            sent = data_of(answered)
        except NodeNotHeldAtPath as not_held:
            sent = not_held.answered_at(edited._change_answered if isinstance(edited, PersistentNode) else None)
        return {**sent, "files_waiting": call.files_not_written} if call.files_not_written else sent

    # The path the graph held the node at once its edit was made (``persist``); none until an edit answers a call.
    _path_answered: str | None = None
    # The change-log position of the edit that answers a call with this node (``persist``); none until one does.
    _change_answered: int | None = None

    def as_answered(self) -> object:
        """This node as its edit answers it: standing on the node the graph holds at its path now, when a read of its
        file replaced the one it stood on. Another call may ask for that read once the edit is made and before its answer
        is sent, and the node let go of has none above it, so it told the chat a path no tool finds (``ledger`` for
        ``shop/ledger``). A node that keeps the path a model shown gave it is answered at the path its edit gave it. The
        node there is taken by its own type or any a tool of its kind names (``loads_type``), since a move that changes
        a node's level holds it again as another type, an epic as a sub-epic (card c03d9fe96bb4)."""
        node, path = self._graph_node, self._path_answered
        if path is None:
            return self
        if node.practice is not None and self.persisted_on.node(node.node_id) is not node:
            held = next((each for each in node.practice.reading.in_graph.nodes_at_path(path) if (each.type == node.type or self.loads_type(each.type)) and _written_in(each, self.change_file)), None)
            return self if held is None else self.standing_on(held)
        if self.read_path == path:
            return self
        return {**data_of(self), "read_path": path, **self._named_now_at(path)}

    def _named_now_at(self, path: str) -> dict[str, str]:
        """The id and the file its tools name it by of the node of this kind the graph holds at path now, for a node of a
        model shown that stands on none, such as a Stories increment, which its edit leaves at its old id while the graph
        calls its node by the new name: answered so a view names it by its new id and file (card 2b405f75ff60, GitHub
        #272); none when the graph holds none there, or more than one."""
        practice_class = getattr(type(self), "practice_class", None)
        if self._graph_node.practice is not None or practice_class is None:
            return {}
        nodes = self.persisted_on.practices.of(practice_class).reading.in_graph.nodes_at_path(path)
        held = [each for each in nodes if isinstance(each, PersistentNode) and (each.type == self.type or self.loads_type(each.type))]
        return {"node_id": held[0].node_id, "file_named_by_tools": held[0].file_named_by_tools} if len(held) == 1 else {}

    def _written_before_the_answer(self, change: NodeChange, call: ToolCall) -> None:
        """Write change in each other format but the drawings (``_written_where_held``) before the call that made it is
        answered: a code file is opened by its tests and editors directly, which never see the change log, and every
        other file the answer names, such as the story test story.make_story_test makes or a model card a member's edit
        leaves a mention on, holds the edit once the caller reads the answer (card c03d9fe96bb4). A write that raises an
        error no write names leaves the edit as made in its own format, as every failed write does: it is told and
        logged, its change waiting in the log for ``graph.synch`` (card 875265a2c6b8)."""
        try:
            self._written_where_held(change, call, drawings=False)
            self._told_where_left(change, drawings=False)
        except Exception as error:  # noqa: BLE001 - told as a failed write, the edit made in its own format
            self._told_unwritten(change, False, error)
            _LOG.exception("A write of change %s in its other formats failed; the change waits in the change log", change.position)

    def _drawn_unchanging(self, change: NodeChange, call: ToolCall) -> None:
        """Draw change after its answer (``_written_where_held``) in its drawings' formats, found and drawn while no read
        of files changes the graph. A render that raises an error no write names is told as a failed write in each of
        those formats still behind the change, its change waiting in the log for ``graph.synch``, then raised again for
        the thread to log (*WritesAfterAnswer*): no caller is left to hear it, so the chat hears it through
        *WriteFailuresTold* (card 875265a2c6b8). A graph its holder let go of meanwhile (*GraphLetGo*) is no failed
        write: the change waits in the log for the graph the holder makes next, and the thread logs that the drawing
        stopped (card 6c9326c23bcb). A change withdrawn since, whose refused edit said so, is drawn in none."""
        reads = self.persisted_on.reads
        if self.persisted_on.changes.is_withdrawn(change):
            return
        # The thread drawing after answers waits for the reads with the Change Log's turn let go, so edits go on.
        unchanging = reads.unchanging_after_answer if WritesAfterAnswer.draws_after_answers() else reads.unchanging
        try:
            with unchanging([self.practice_key]):
                self._written_where_held(change, call, drawings=True)
            self._told_where_left(change, drawings=True)
        except GraphLetGo:
            raise
        except Exception as error:
            self._told_unwritten(change, True, error)
            raise

    def _told_where_left(self, change: NodeChange, drawings: bool) -> None:
        """Tell a failed write in each format (drawings or not) that did not write change for a reason nothing told, so
        none stops writing in silence: one waiting behind an earlier change of its file was told for that one (card
        e8ba6f4fecb3)."""
        log = self.persisted_on.changes
        for format in self._other_formats(drawings):
            if any(log.is_left_untold(written, change) and not self._behind_in([written], change) for written in self.fidelity_formats_on(format)):
                self._told_failed(FailedWrite(change, format, self.file_in(format), f"{format} was not written, and nothing said why; the change waits in the log, and graph.synch writes it"), log)

    def _told_unwritten(self, change: NodeChange, drawings: bool, error: Exception) -> None:
        """Tell error as a failed write of change in each format of the pass that raised it (drawings or not) that a
        fidelity switched on for it has not yet written. A format whose failure was already told for change is passed
        over (`ChangeLog.failure_covers`). `write_in` tells a format whose file cannot be opened or was changed by
        hand, and a batch tells one for each of its changes. Told again, the chat heard it twice and the format's own
        failure was replaced by error (card 538f6faa5e6e)."""
        log = self.persisted_on.changes
        for format in self._other_formats(drawings):
            if log.failure_covers(format, change.position):
                continue
            if any(not log.holds(written, change.position) for written in self.fidelity_formats_on(format)):
                self._told_failed(FailedWrite(change, format, self.file_in(format), f"{type(error).__name__}: {error}"), log)

    def _written_where_held(self, change: NodeChange, call: ToolCall, drawings: bool) -> None:
        """Write change in each active format but the node's own, once the edit was made, on the node the graph
        holds for it then (``Graph.node_changed_by``): the node in hand may stand on no node of the graph by then, as a
        story of the map an edit was shown from does once its answer showed the map again. A removal is written on the
        node in hand, which still knows where each format wrote it: the graph holds it no longer, and the node it holds
        at its path, such as the step after a step removed, is another. A node the graph no longer holds is told as a
        failed write in each of those formats, its change waiting in the log for ``graph.synch``. With drawings, only
        the drawings' formats are written, else only the others (``_written_in_other_formats``)."""
        if change.operation == "remove":
            self._written_in_other_formats(change, drawings)
            return
        if drawings and not self._drawings_passed_where_none(change):
            return
        try:
            node = self.persisted_on.node_changed_by(change, call)
        except LookupError as gone:
            for format in self._other_formats(drawings):
                self._told_failed(FailedWrite(change, format, self.file_in(format), str(gone)), self.persisted_on.changes)
            return
        if node is not self:
            node.took_over_from(self)
        node._written_in_other_formats(change, drawings)

    def _drawings_passed_where_none(self, change: NodeChange) -> bool:
        """Pass change in each drawing's format that has no drawing beside a file this node is written in
        (``_drawn_in``), since it has nothing of the node to draw, as a story map's drawings hold no step; whether a
        drawing is left to draw it. Passed before the node is looked for again, a step renamed in a batch that then
        removed a step before it was looked for at the number the removal took from it, and every drawing was told as
        failing on the scenarios file and kept the change waiting (issue 288). Only where the node's kind draws nothing of
        the edit there too (*EditWrite* ``NOTHING``), as a story map's drawings draw no step: a drawing beside no file of
        the node in hand may still draw it, as one beside a module's model document draws the class the module adds,
        though the module is written in its module-context.md; it is drawn once the node is looked for."""
        log, left = self.persisted_on.changes, False
        for format in self._other_formats(drawings=True):
            if self._drawn_in(format) is not None or self.writes_edit_in(format, change.operation) is not EditWrite.NOTHING:
                left = True
                continue
            self._passed_in([each for each in self.fidelity_formats_on(format) if not log.holds(each, change.position)], change.position)
        return left

    def took_over_from(self, edited: PersistentNode) -> None:
        """Take what edited, the node in hand when the edit was made, found before the edit and the other formats
        write it with, as this node, the one the graph holds once the edit is made, writes it there instead
        (``_written_where_held``): nothing for a kind that writes its other formats from the graph alone."""

    def _written_in_other_formats(self, change: NodeChange, drawings: bool | None = None) -> None:
        """Write change in each active format but the node's own, then finish it once they all wrote it
        (``_finished_once_written``): with drawings, only in the drawings' formats, which finish nothing; with drawings
        false, only in the others (*WritesAfterAnswer*).
        Each drawing is drawn from the practice's model of the graph, made once for all of them while the graph counts no
        change between them (*HeldStill*): a story's rename made the story map from the graph again for each of the four
        drawings of the story map and the thin slice (card 2f5349326f11)."""
        graph = self.persisted_on
        with graph.changes.making(), HeldStill.held(lambda: (graph.build.revision, graph.changes.last_position)):
            # The model the edit's answer showed, made from the graph once it took the edit, is drawn rather than made
            # again, while the graph has changed in nothing since.
            self.keep_models_held_still()
            for format in self._other_formats(drawings):
                self.write_in(format, change)
            if not drawings:
                self._written_on_other_cards(change)
                self._finished_once_written(change)

    def _written_on_other_cards(self, change: NodeChange) -> None:
        """Write change at each place of the node that no format's write writes: a second file of a format it is
        written in (``Node.all_places``), such as a class carded in two model documents of its module, and its place in
        the format of the file its tools named it by when that file is its second one, so every card of a class takes
        each edit of it, whichever card or file the edit named it by. Drawings and code are left to their own writes. A
        card that cannot take the edit is told as a failed write of that file, as any format's is. A format's write
        (``write_in``) writes its place in ``Node.places``, so that file is passed over, found by its name: a *Location*
        is equal only to itself, and a card written twice refused the second rename, as the old name was gone (card
        c68ec89b405d)."""
        node = self._graph_node
        if node.source is None:
            return
        held = node.places
        for format, place in node.all_places:
            if format in DRAWN_FORMATS or format not in self.persisted_on.active_formats or Format(format).is_code or place.file == self.change_file:
                continue
            if format != self.lines_format and format in held and held[format].file == place.file:
                continue
            try:
                written = self._written_at_card(format, place, change)
            except (OwnLinesNotWritten, NodeLeftAsItWas, OSError) as refused:
                self._told_failed(FailedWrite(change, format, place.file, str(refused)), self.persisted_on.changes)
                continue
            if not written:
                self._told_failed(FailedWrite(change, format, place.file, f"the card of {self.name} in {place.file} did not take the {change.operation}; make it there by hand"), self.persisted_on.changes)

    def _written_at_card(self, format: str, place: Location, change: NodeChange) -> bool:
        """Write change at place, a place of the node in format that no format's write writes (``_written_on_other_cards``),
        the way format writes it (``writes_edit_in``); whether it was written."""
        way = self.writes_edit_in(format, change.operation)
        if way in (EditWrite.RENDERED, EditWrite.RENDERED_ONCE_TAKEN):
            return self._span_rendered(format, place, change.operation, {**self._arguments_of(change), "named_before": change.named_before}, logged=True)
        if way is EditWrite.CARD:
            return self._card_written(change, place)
        if way is EditWrite.RENAMED:
            return self._place_renamed(format, change, place)
        return True

    def written_behind_in(self, format: str, change: NodeChange) -> None:
        """Write change in format, a format other than the node's own that ``graph.synch`` found behind on it
        (``write_in``), then finish it once that leaves no format but the drawings behind on it
        (``_finished_once_written``): the edit whose write failed there left its finish to the synch that writes it. A
        drawing is drawn once for every change it is behind on instead (*DrawingsCaughtUp*)."""
        self.write_in(format, change)
        self._finished_once_written(change)

    def _finished_once_written(self, change: NodeChange) -> None:
        """Finish change (``written_everywhere``) once each active format but the node's own and the drawings has
        written it. A format whose write failed or was refused, or that waits behind an earlier change, holds the
        finish back until ``graph.synch`` writes the change there (``written_behind_in``): a finish such as a story's
        move of its story files, made with one format still behind, left that format to write them where they were. The
        drawings are drawn apart, after the answer, and write no file a finish moves, so they hold nothing back."""
        log = self.persisted_on.changes
        formats = self._other_formats(drawings=False)
        if all(log.holds(each, change.position) for format in formats for each in self.fidelity_formats_on(format)):
            self.written_everywhere(change)

    def _other_formats(self, drawings: bool | None) -> list[str]:
        """Each active format but the node's own: only the drawings' with drawings, only the others with drawings
        false, all of them with none."""
        others = [format for format in self.persisted_on.active_formats if format != self.lines_format]
        return others if drawings is None else [format for format in others if (format in DRAWN_FORMATS) == drawings]

    def renamed_files_taken(self) -> list[str]:
        """The other files a rename of this node wrote that the graph has not read again yet, such as code that calls a
        class, each once: whoever takes them reads them. Most kinds write none."""
        return []

    def written_everywhere(self, change: NodeChange) -> None:
        """Finish change once every active format has had it written, such as moving the files a kind of node names
        for it to the names its new path gives them, which no format could do before the others wrote the files where
        they were. Most kinds have nothing to finish."""

    def write_in(self, format: str, change: NodeChange) -> None:
        """Write change in this node's lines in format for each fidelity that writes the node in format
        (``fidelities_writing_in``), has format switched on and has not written it, once each has written every change
        before it in its file (``held_back``); told as a *FailedWrite* when the format cannot write it. A fidelity with
        format switched off passes nothing, so it falls behind, writes nothing, and catches up when switched on (``Graph.synch``); one switched on
        after another fidelity wrote the change in the node's files passes it without writing it twice; one with format
        on that writes the node in no file of format passes it, having nothing of it to write. A fidelity that holds the
        change only because it was chosen after it, starting where the log stood (``ChangeLog.follow_from_now``), wrote
        nothing of it, so the fidelity still owed it writes it (``_wrote_in_files``)."""
        log = self.persisted_on.changes
        writing = {fidelity.name for fidelity in self.fidelities_writing_in(format)}
        switched_on = [each for each in self.fidelity_formats_on(format) if each.fidelity in writing]
        self._passed_by_others(format, writing, change)
        needing = [written for written in switched_on if not log.holds(written, change.position)]
        if not needing or self._behind_in(needing, change):
            return
        if not self._is_gone_from(format, change) and (self._wrote_in_files(switched_on, change) or self.edit_left_out_by(format, change)):
            self._passed_in(needing, change.position)
            return
        try:
            written = self._lines_written_taking_hand_edit(format, change)
            self.persisted_on.refuse_left_in(change, format)
        except NodeGoneFromFile as gone:
            lost = HandEditConflict(change, format, gone.file, str(gone))
            # The file on disk, which the next synch reads again once the person has put the node back in it.
            log.failed(format, lost.said, self._source_root / gone.file, change.position)
            self.persisted_on.failures_told.failed(lost)
            return
        except FileChangedOutside as refused:
            self._told_hand_edit(HandEdit.of(change, refused, format), log)
            return
        except OSError as error:
            self._told_failed(FailedWrite(change, format, getattr(error, "filename", "") or self.file_in(format), str(error)), log)
            return
        except OwnLinesNotWritten as refused:
            self._told_failed(FailedWrite(change, format, self.file_in(format), str(refused)), log)
            return
        except NodeLeftAsItWas as left:
            self._told_failed(FailedWrite(change, format, left.file, str(left)), log)
            return
        except CodeFilesInConflict as conflict:
            self._told_failed(FailedWrite(change, format, conflict.file, str(conflict)), log)
            return
        if not written:
            self._told_failed(FailedWrite(change, format, self.file_in(format), f"{format} cannot write one {type(self).__name__}'s own lines yet; the change waits in the log, and graph.synch writes it once {format} can"), log)
            return
        self._passed_in(needing, change.position)

    def _wrote_in_files(self, switched_on: list[FidelityFormat], change: NodeChange) -> bool:
        """Whether a fidelity's format of switched_on wrote change in the node's files: it holds the change, and was owed
        it, the change made after the place the log follows it from (``ChangeLog.follows_after``). One chosen after the
        change with its files there already passed it with nothing written; the python of a story's scenarios chosen
        so, beside the python of its story tests owed every change made while python was off, left the story test
        without the scenario added meanwhile, and graph.synch answered it written (card d90f2705d2e3)."""
        log = self.persisted_on.changes
        return any(log.holds(each, change.position) and change.position > (log.follows_after(each) or 0) for each in switched_on)

    def edit_left_out_by(self, format: str, change: NodeChange) -> bool:
        """Whether change edits only a fact of this node that format leaves out (``fact_edited``), as format's adapter
        names the facts it leaves out (``facts_left_out``), such as the interactions a drawing never draws: format holds
        nothing the edit changes, so it passes it, every format deciding so alike."""
        fact = self.fact_edited(change)
        return bool(fact) and self._practice is not None and fact in getattr(self._formats_writing(format).adapter_class(format), "facts_left_out", ())

    def fact_edited(self, change: NodeChange) -> str:
        """The one fact of this node change edits, named as format adapters name the facts they leave out: the field an
        edit_field names, the relation a link edit names, the description, or the order a move changes; empty for an edit of more than one fact, such as
        a rename or a removal. A kind whose own edits change one fact names it."""
        if change.operation == _FIELD_EDIT:
            return str(change.arguments.get("field", ""))
        if change.operation in LINK_EDITS:
            return str(change.arguments.get("relation", ""))
        return _FACT_EDITED.get(change.operation, "")

    def _passed_by_others(self, format: str, writing: set[str], change: NodeChange) -> None:
        """Pass change for each fidelity with format switched on that is none of writing, the fidelities that write the
        node in format: it holds nothing of the node to write."""
        log = self.persisted_on.changes
        others = [each for each in self.fidelity_formats_on(format) if each.fidelity not in writing]
        self._passed_in([each for each in others if not log.holds(each, change.position)], change.position)

    def _lines_written_taking_hand_edit(self, format: str, change: NodeChange) -> bool:
        """Write change in format (``incorporate``); when its file was changed by hand, read it into the graph
        again, taking the hand edit, and write change on the node the graph then holds, refused again only when the
        hand edit conflicts with it (``_after_hand_edit``). That node is the one the edit's answer names, as when its own
        file is read again (``_made_in_own_format``): a class code declares, whose code is written after the graph took
        its edit, answered the node the read replaced, its path its name alone (card 88e7d1e8f98d)."""
        try:
            return self._lines_written_where_held(format, change)
        except FileChangedOutside as refused:
            taken = self._after_hand_edit(refused, change)
            if taken is None:
                raise
            self._made_on = taken if taken is not self else None
            return taken._lines_written_where_held(format, change)

    def _lines_written_where_held(self, format: str, change: NodeChange) -> bool:
        """Write change in format (``incorporate``), refused when the node is gone from format's file
        (``_is_gone_from``, *NodeGoneFromFile*): the format would find nothing to write and pass the change over without a
        word. A write that fails partway puts back the files of format it wrote, so the change waits whole, and the
        graph, which took the edit, is left as it is (*FilesOfEdit*)."""
        if self._is_gone_from(format, change):
            raise NodeGoneFromFile(change.held_in[format], change.node_name)
        with FilesOfEdit(self.persisted_on).or_taken_back(but_for=(FileChangedOutside,), is_read_again=False):
            return self.incorporate(format, change)

    def _is_gone_from(self, format: str, change: NodeChange) -> bool:
        """Whether a file of format wrote this node's own lines as change was made (``NodeChange.held_in``) and none does
        now, as once a person renamed its card by hand; never for a removal, which takes the node's lines out itself."""
        return change.operation != "remove" and format in change.held_in and format not in self._graph_node.places

    def _passed_in(self, written: list[FidelityFormat], position: int) -> None:
        for each in written:
            self.persisted_on.changes.wrote(each, position)

    def replay(self, change: NodeChange) -> Any:
        """Make change again on this node from the log, without appending it again. A relink the log keeps was checked as
        it was made, and every one that leads a link another tool of the node puts in, as an interaction's screen sets
        its When→Then pair, was made leading the links to a node renamed or moved (*LinksToMoved*), so it is replayed as
        that edit made it (``LEADING_LINKS_TO_MOVED``), not refused as a relink of a link the node does not edit."""
        if change.operation == _RELINK:
            with LEADING_LINKS_TO_MOVED.editing():
                return self.persist(change, self._made_again_by(change), replaying=True)
        return self.persist(change, self._made_again_by(change), replaying=True)

    def _made_again_by(self, change: NodeChange) -> Callable[[], Any]:
        """Making change's edit again on this node as the log replays it: nothing to make when its own file holds it
        already (``_own_span_holds``), so the replay goes on to each other format."""
        made = self._made_by(change)
        return lambda: self if self._own_span_holds(change) else made()

    def _own_span_holds(self, change: NodeChange) -> bool:
        """Whether this node's own span in its own file is already as change leaves it (``span_holds_edit``), for an
        edit that names a part of the node by its path, whose name before the edit the change keeps
        (``NodeChange.named_before``), and for a link edit, which names each link by its path."""
        if not change.named_before and change.operation not in LINK_EDITS:
            return False
        format = self.lines_format
        written = self._written_by(format)
        lines = written.span_lines_read(self.persisted_on.file_texts, self._own_place)
        read = written.span_read(lines.text, self._formats_writing(format).adapter_class(format)) if lines is not None else None
        return read is not None and self.span_holds_edit(read, change.operation, {**self._arguments_of(change), "named_before": change.named_before})

    def _made_by(self, change: NodeChange) -> Callable[[], Any]:
        """Making change's edit on this node, as the log keeps it, without persisting it."""
        edit = inspect.unwrap(getattr(type(self), change.operation))
        arguments = self._arguments_of(change)
        return lambda: edit(self, **arguments)

    def _arguments_of(self, change: NodeChange) -> dict[str, Any]:
        """The arguments change's edit was made with, as the log keeps them, each made again as the edit takes it."""
        hints = typing.get_type_hints(inspect.unwrap(getattr(type(self), change.operation)))
        return {name: self._argument(hints.get(name, str), value) for name, value in change.arguments.items()}

    def _made_in_own_format(self, logged: NodeChange, made: Callable[[], Answer], replaying: bool, hand_edit_read: bool = False) -> Answer:
        log, format = self.persisted_on.changes, self.lines_format
        # Its own file holds every change made, so each fidelity of the node passes it, whether format is on for it.
        own = self.fidelity_formats_of(format)
        # Only a format chosen for a fidelity keeps its place in the log; one chosen for none passes nothing it is not
        # written, so it holds no edit back.
        chosen = self.fidelity_formats_on(format)
        if self._behind_in(chosen, logged):
            return self._waiting(logged, f"{format} has not written an earlier change of {self.change_file}, which waits in the change log, so change {logged.position} ({logged.operation} on {logged.node_path}) waits behind it", replaying)
        try:
            with FilesOfEdit(self.persisted_on).or_taken_back(but_for=(FileChangedOutside,)):
                answer = made()
        except FileChangedOutside as refused:
            taken = None if hand_edit_read else self._after_hand_edit(refused, logged)
            if taken is not None:
                self._made_on = taken if taken is not self else None
                return taken._made_in_own_format(logged, taken._made_again_by(logged) if replaying else taken._made_by(logged), replaying, hand_edit_read=True)
            edit = HandEdit.of(logged, refused, format)
            self._told_hand_edit(edit, log)
            return self._waiting(logged, edit.said, replaying)
        except OSError as error:
            failure = FailedWrite(logged, format, getattr(error, "filename", "") or self.change_file, str(error))
            if not replaying:
                # The edit never reached the graph or the file: it is refused for whoever asked, the Story UI showing
                # the failed save, and leaves the log, so no later edit waits behind it.
                log.withdraw(logged)
                raise EditNotSaved(failure) from error
            self._told_failed(failure, log)
            return self.unwritten()
        except OwnLinesNotWritten as refused:
            if not replaying:
                log.withdraw(logged)
                raise
            # A change replayed from the log that its own file's lines cannot take, as one whose model holds steps the
            # file does not, fails for its own format alone, told to the chat; the replay goes on with every other format.
            self._told_failed(FailedWrite(logged, format, self.change_file, str(refused)), log)
            return self.unwritten()
        except Exception:
            if not replaying:
                log.withdraw(logged)
            raise
        if self._writes_own_lines(logged.operation):
            self._passed_in(chosen, logged.position)
        for each in own:
            if each not in chosen:
                log.passed_over(each, logged.position)
        if not self._writes_own_lines(logged.operation):
            # The graph took the edit, which its own code file writes as any other format, failing for itself alone.
            self.write_in(format, logged)
        return answer

    def _after_hand_edit(self, refused: FileChangedOutside, change: NodeChange) -> PersistentNode | None:
        """The node change is made on once the file a write refused, changed by hand, is read into the graph again,
        taking the hand edit, as ``graph.synch`` would: the edit is then made on top of it. None when the hand edit
        conflicts with the edit, the graph holding no node at its path or one no longer named as the change found it,
        or when no call is being answered to find the node for, or the graph is replaying its log as it loads
        (``Graph.replaying_log``), whose call asked for no edit and would wait on the read, so the hand edit is told and
        the edit waits."""
        if not self.hand_edit_read_in(refused):
            return None
        try:
            node = self.persisted_on.node_changed_by(change, CALLS_BEING_ANSWERED.current)
        except LookupError:
            return None
        return node if change.node_name in ("", node.name) else None

    def _waiting(self, change: NodeChange, said: str, replaying: bool) -> Any:
        """The answer to an edit its own format could not take, which waits in the log: the node as the graph holds it
        for the Story UI, whose badges show the wait; refused for a chat, whose agent reads only the answer of its call
        and would otherwise go on to edit a node the graph never got (*EditWaitsInChangeLog*)."""
        if change.source is ChangeSource.CHAT and not replaying:
            raise EditWaitsInChangeLog(said)
        return self.unwritten()

    @property
    def _graph_node(self) -> Node:
        """The node of the knowledge graph this object stands on: itself when the graph holds it as its practice read
        it, else the plain node it was made for (``standing_on``)."""
        return self.__dict__.get("_stands_on", self)

    def _behind_in_own_format(self, change: NodeChange) -> bool:
        """Whether the format of the node's own file has not written change, which it refused or waits behind."""
        log = self.persisted_on.changes
        return any(not log.holds(own, change.position) for own in self.fidelity_formats_of(self.lines_format))

    def _behind_in(self, written: list[FidelityFormat], change: NodeChange) -> bool:
        """Whether a fidelity's format of written has not yet written a change made before change in a file change
        writes too (``held_back``)."""
        log = self.persisted_on.changes
        return any(held_back(log, each, change, lambda: self.persisted_on.practices.of(self.practice_kind).reading.in_graph) for each in written)

    def _argument(self, hint: Any, value: str) -> Any:
        if isinstance(hint, type) and issubclass(hint, PersistentNode):
            return self.part_at(value)
        return value if hint is str else json.loads(value)

    def _told_hand_edit(self, edit: HandEdit, log: ChangeLog) -> None:
        log.failed(edit.format, edit.said, edit.file, edit.change.position)
        self.persisted_on.failures_told.hand_edit(edit)

    def _told_failed(self, failure: FailedWrite, log: ChangeLog) -> None:
        # By its whole path, by which a synch finds that somebody changed the file since and reads it again.
        log.failed(failure.format, failure.said, self._source_root / failure.file, failure.change.position)
        self.persisted_on.failures_told.failed(failure)

    def _drawings_from_before_marks_taken(self) -> None:
        """Take each drawing beside a file this node is written in for a tool's draw, before an edit the graph has yet to
        take, when it carries no mark and the model the graph holds now draws it as it is (*DrawnAgain* ``claimed``): a
        drawing drawn before tools marked their draws is otherwise read as a person's edit, and the edit's draw keeps
        its old cards over the model's (card e2a3eca59432). Only in a drawn format the session switched on for a fidelity
        that writes the node: nothing draws in one switched off, which draws the drawing again from the graph once
        switched on, and drawing the story map's drawings to take them held a story's rename for 8 s under the lock,
        drawio being on for Clean Engineering alone (card c03d9fe96bb4)."""
        for format in DRAWN_FORMATS:
            if not any(format in fidelity.session_output.chosen_formats for fidelity in self.fidelities_writing):
                continue
            drawn = self._drawn_in(format)
            if drawn is None:
                continue
            drawing, file = drawn
            self._drawing_again(drawing, format).claimed(self._drawings.formats_of(drawing), self.persisted_on, [file])

