"""NodeBatch: many node edits made in one call, each file they write written once, at the end."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypedDict

from harness.installation.data_class import data_field, data_of
from harness.markdown.format import Format
from harness.process.whole_path import whole_path, whole_paths_kept

from harness.graph.change_log import FidelityFormat, HeldPasses
from harness.graph.explorer import MadeInTree
from harness.graph.file_lines import SearchedTexts
from harness.graph.file_texts import FileChangedOutside
from harness.graph.files_of_edit import edit_whole
from harness.graph.graph_reads import GraphHeldElsewhere
from harness.graph.refused_for_the_person import RefusedForThePerson
from harness.graph.write_failures import FailedWrite, HandEdit
from harness.mcp.tool_calls import failed_line

if TYPE_CHECKING:
    from harness.agent_tools.tool_call import ToolCall
    from harness.graph.change_log import NodeChange
    from harness.graph.file_texts import FilesNoted
    from harness.graph.graph import Graph, Node, PracticeNodes


class NoServerToAnswer(LookupError):
    """A batch was called outside the cdd server, which alone answers each edit's tool by its published name."""

    def __init__(self) -> None:
        super().__init__("graph.batch answers its edits through the cdd server, and this call names no server to answer them")


# How many seconds a batch waits for the graph at most, for the Change Log's turn and the graph's reads together, before
# it answers that the graph was held and makes no edit: under the 10 s a page waits for an edit's answer (*PageSending*),
# so the page hears why, and a call of 10 s or more is a failure (card d0a4d2f67de2).
BATCH_WAITS_FOR_GRAPH = 6.0


logger = logging.getLogger(__name__)


def _meant_for_the_person(failure: Exception) -> str:
    """The words failure sets for the person when it is a refusal written for them (*RefusedForThePerson*, such as
    ``NodeAddRefused`` and ``NodeNameRefused``); empty for any other failure, a refusal that names its tool included,
    which goes to the failure pane by its kind."""
    return failure.for_the_person if isinstance(failure, RefusedForThePerson) else ""


class EditAnswered:
    """What one edit of a batch did: the tool it called, and the change-log position its change was kept at, or the
    failure that stopped the batch at it; the nodes it made, or the node it changed, where the explorer tree shows each.
    Its answer is the node it changed, never its tool's answer, which for a node tool is its whole model: a story's
    rename answered a view the whole story map, several MB on a real map (card 5fa4d5351c19). The batch answers only the
    last edit's; what the node it changed tells with its answer (``PersistentNode.told_with_answer``) is answered for
    every edit."""

    def __init__(self, tool: str, position: int, answer: Any = None, failure: str = "", edited: Any = None, told: dict[str, list[str]] | None = None, refusal: str = "", made: list[MadeInTree] | None = None, changed: list[MadeInTree] | None = None) -> None:
        self._tool = tool
        self._made = list(made or [])
        self._changed = list(changed or [])
        self._position = position
        self._failure = failure
        self._refusal = refusal
        self._told = told or {}
        self._answer = answer
        self._edited = edited

    @property
    def answered(self) -> Any:
        """The node the edit changed, as its tool noted it on the call being answered (``ToolCall.edited``), as it
        stands when the answer is sent (``PersistentNode.as_answered``), since a read of its file may replace the graph's
        node of it before then; what its tool answered when it noted none; none for an edit that failed."""
        from harness.graph.persistent_node import PersistentNode

        if isinstance(self._edited, PersistentNode):
            return self._edited.as_answered()
        return self._answer if self._edited is None else self._edited

    @property
    @data_field
    def tool(self) -> str:
        return self._tool

    @property
    @data_field
    def position(self) -> int:
        """The position of the last change the change log held once the edit was made, or once it failed; 0 for a log
        that held none."""
        return self._position

    @property
    @data_field
    def failure(self) -> str:
        """The failure that stopped the batch at this edit, named by its kind and what it said; blank for one that
        succeeded."""
        return self._failure

    @property
    @data_field
    def refusal(self) -> str:
        """What the refusal that stopped the batch at this edit said, in its own words without its kind, as a page shows
        the person why the edit was not made; blank for one that succeeded, and for a failure that is no refusal meant
        for the person (``_meant_for_the_person``), which ``failure`` names by its kind."""
        return self._refusal

    @property
    @data_field
    def told(self) -> dict[str, list[str]]:
        """What the node the edit changed tells that the edit left for the caller to look at, by the name of its field,
        such as a member rename's `calls_left_alone`; empty for most edits."""
        return dict(self._told)

    @property
    @data_field
    def made(self) -> list[MadeInTree]:
        """Each node the edit made, where the explorer tree shows it, as the graph holds it when the batch answers
        (``MadeInTree.held_now``), which a view draws at once; none for an edit that made no node, such as a rename, a
        move or a removal, or that failed."""
        return [each.held_now() for each in self._made]

    @property
    @data_field
    def changed(self) -> list[MadeInTree]:
        """The node an edit changed, such as a rename or a move, where the explorer tree shows it now: its own entry, the
        entries below it left out, with the path and id its tools name it by now, which a rename changes, so a view
        names it by them in its next edit (GitHub #271). Answered beside the nodes the edit made when the edit held it
        again under another id, as a rename or a move does; none when the edit made nodes and the node kept its id, as
        the parent of a node made keeps it, so a view keeps the entries it draws under it; none for an edit that noted
        no node, or that failed, and none for a node the graph holds no more, as after a removal."""
        return list(self._changed)

    def for_chat(self) -> dict[str, object]:
        """This edit as a chat's agent is sent it: what it did, and each node it made or changed as a chat is sent a
        node's place (``MadeInTree.for_chat``), never its tree entry whole."""
        return {**data_of(self), "made": [each.for_chat() for each in self.made], "changed": [each.for_chat() for each in self._changed]}


class BatchAnswered:
    """What a batch did: each edit it made, in order, up to and with the one that failed, if one did; the formats of
    the files it wrote, each written once; and the change-log positions its edits kept their changes at."""

    def __init__(self, edits: list[EditAnswered], files: list[str], waiting: list[str], first_position: int, last_position: int) -> None:
        self._edits = edits
        self._files = files
        self._waiting = waiting
        self._first_position = first_position
        self._last_position = last_position

    @property
    @data_field
    def edits(self) -> list[EditAnswered]:
        return list(self._edits)

    @property
    @data_field
    def answer(self) -> Any:
        """What the last edit made answered (``EditAnswered.answered``): the node it changed, or its tool's answer when it
        noted none; none when no edit was made. A chat and a view are sent the same. A node the graph holds at no path
        is told in its place (``NodeNotHeldAtPath.answered_at``), so every edit the batch made is still answered."""
        from harness.graph.persistent_node import NodeNotHeldAtPath

        made = [edit for edit in self._edits if not edit.failure]
        if not made:
            return None
        try:
            answered = made[-1].answered
            return answered if isinstance(answered, str) else data_of(answered)
        except NodeNotHeldAtPath as not_held:
            return not_held.answered_at(made[-1].position)

    @property
    @data_field
    def failed(self) -> bool:
        """Whether an edit failed, which stopped the batch there, the edits before it kept."""
        return any(edit.failure for edit in self._edits)

    @property
    @data_field
    def files_written(self) -> list[str]:
        """Each file the batch wrote an edit it kept in, once, from the project's root; not one only a failed edit wrote
        and put back as it was."""
        return list(self._files)

    @property
    @data_field
    def files_waiting(self) -> list[str]:
        """Each file the batch did not write, because another program holds it open (*FilesWaiting*), or because it was
        changed by hand while the batch held its writes: the hand edit is kept, and the chat told. The batch's edits of
        it wait in the change log until they can be written."""
        return list(self._waiting)

    @property
    @data_field
    def formats_written(self) -> list[str]:
        """The format of each file the batch wrote, each named once, in the order first written."""
        return list(dict.fromkeys(Format.from_extension(Path(file).suffix).name for file in self._files))

    @property
    @data_field
    def first_position(self) -> int:
        """The change-log position of the first change the batch kept; 0 when it kept none."""
        return self._first_position

    @property
    @data_field
    def last_position(self) -> int:
        """The change-log position of the last change the batch kept; 0 when it kept none."""
        return self._last_position

    def for_chat(self, call: ToolCall) -> dict[str, object]:
        """What a chat's agent is sent in this answer's place (``McpHost._sent_to``): the batch with each edit as a chat
        is sent it (``EditAnswered.for_chat``), each node it made or changed named by its identity and where it sits,
        and only the rules that found something on it. A view, which draws each node's entry with every rule it runs,
        is sent the answer whole."""
        return {**data_of(self), "edits": [edit.for_chat() for edit in self._edits]}


class NodeBatch:
    """The node edits of one call to graph, made in order, each through the tool any practice's node toolset publishes
    for it, called by its published name as a chat calls it, so each is kept in the change log and written in every
    active format as it would be alone. The edits take turns with every other edit of the graph as one; each file they
    write is written once, when the last is made (``FileTexts.held``), and where each format stands in the log is kept
    then too (``ChangeLog.passes_held``). Only the last edit builds its tool's answer (``Graph.answers_put_off``). A
    failed edit stops the batch there and keeps the edits made before it; a file changed by hand while the batch held
    its writes is told to the chat as one edit's hand edit is, and its edits wait in the log for graph.synch."""

    def __init__(self, graph: Graph, call: ToolCall) -> None:
        self._graph = graph
        self._call = call

    def answered(self, edits: list[BatchEdit]) -> BatchAnswered:
        """Make edits, each a tool's published name and its arguments, in order, and answer what each did. The
        drawings an earlier edit left to be drawn after its answer (*WritesAfterAnswer*) are not waited for: they are
        drawn apart, each while holding the turn the batch holds until its writes are in their files, so none is written
        inside the batch, which names only the files its own edits wrote (GitHub #193). The batch is one edit in the
        change log (``edit_whole``), so a server killed in the middle of it leaves none of its edits made."""
        try:
            return self._answered_holding_the_graph(edits)
        except GraphHeldElsewhere as held:
            # No edit was made: the first is answered failed, a failure and no refusal, so the page shows it on its
            # error icon and says Not saved beside the edit (card d0a4d2f67de2).
            first = edits[0]["tool"] if edits else ""
            return BatchAnswered([EditAnswered(first, self._graph.changes.last_position, failure=f"{type(held).__name__}: {held}")], [], [], 0, 0)

    def _answered_holding_the_graph(self, edits: list[BatchEdit]) -> BatchAnswered:
        """``answered``, holding the graph unchanging from the first edit to the last write, the graph waited for no
        longer than ``BATCH_WAITS_FOR_GRAPH``."""
        log, taken = self._graph.changes, _WritesTaken()
        # Nothing else changes the graph until the batch's writes are in their files: a read of a file whose write the
        # batch still holds would take the batch's edits off the graph.
        with self._graph.reads.unchanging(self._practices_edited(edits), within=BATCH_WAITS_FOR_GRAPH), edit_whole(self._graph), SearchedTexts():
            before = log.last_position
            with log.passes_held(taken.passed) as passes:
                with self._graph.file_texts.held(taken.wrote) as writes:
                    answered = self._made_in_order(edits)
                after = log.last_position
                for refused in writes.refused:
                    self._told_hand_edit(refused, taken.positions_writing(refused.path), passes, after)
                for path, failure in writes.failed.items():
                    self._told_failed_write(path, failure, taken.positions_writing(path), passes, after)
        kept = (before + 1, after) if after > before else (0, 0)
        waiting = [path for path in writes.written if self._graph.files_waiting.is_waiting(path)]
        # A file only a failed edit wrote, and put back as it was, holds no edit of the batch, so it is not named.
        written = [path for path in writes.written if path not in waiting and taken.positions_writing(path)]
        return BatchAnswered(answered, self._named(written), self._named([*(refused.path for refused in writes.refused), *writes.failed, *waiting]), *kept)

    def _practices_edited(self, edits: list[dict[str, Any]]) -> list[str] | None:
        """The key of the practice whose nodes each edit changes, read from the node class its tool is published on
        (``ModelNode.practice_class``), so a batch of Stories and UX edits is made beside the views while the rest of a
        whole read is read, and one naming another practice waits for the rest (``GraphReads.unchanging``). Each key is
        found without opening its practice (``GraphPractices.key_of``), since the graph's reads are not held yet. None
        when an edit's tool is published on no node class of a practice the graph holds, or no server answers the edits:
        the batch then waits for the whole graph, and such an edit fails by name when it is made (``_made``)."""
        host = self._call.request.mcp_host
        if host is None:
            return None
        kinds = [getattr(tool.toolset, "practice_class", None) if (tool := host.checkout_toolsets.enrolled(str(edit.get("tool", "")))) is not None else None for edit in edits]
        keys = [self._graph.practices.key_of(kind) if kind is not None else None for kind in kinds]
        if None in keys:
            return None
        return list(dict.fromkeys(keys))

    def _made_in_order(self, edits: list[dict[str, Any]]) -> list[EditAnswered]:
        """Each edit made in turn, all but the last without building its answer, up to the first that fails."""
        answered: list[EditAnswered] = []
        try:
            for index, edit in enumerate(edits):
                self._graph.answers_put_off = index < len(edits) - 1
                answered.append(self._made(str(edit.get("tool", "")), dict(edit.get("arguments") or {})))
                if answered[-1].failure:
                    break
        finally:
            self._graph.answers_put_off = False
        return answered

    def _told_hand_edit(self, refused: FileChangedOutside, missed: list[int], passes: HeldPasses, last: int) -> None:
        """Tell the chat the file refused was changed by hand, as one edit's refusal is told, and leave its formats
        waiting from the first change the file did not take (``_left_waiting``)."""
        log, format = self._graph.changes, Format.from_extension(refused.path.suffix).name
        if not missed:
            return
        edit = HandEdit.of(log.after(missed[0] - 1)[0], refused, format)
        self._left_waiting(refused.path, format, missed, passes, last)
        log.failed(format, edit.said, Path(edit.file), edit.change.position, through=last)
        self._graph.failures_told.hand_edit(edit)

    def _told_failed_write(self, path: Path, failure: OSError, missed: list[int], passes: HeldPasses, last: int) -> None:
        """Tell the chat the file at path could not be written, as a format's failed write is told, and leave its
        formats waiting from the first change the file did not take (``_left_waiting``), so graph.synch writes each
        once."""
        log, format = self._graph.changes, Format.from_extension(path.suffix).name
        if not missed:
            return
        failed = FailedWrite(log.after(missed[0] - 1)[0], format, str(path), f"{type(failure).__name__}: {failure}")
        self._left_waiting(path, format, missed, passes, last)
        log.failed(format, failed.said, path, failed.change.position, through=last)
        self._graph.failures_told.failed(failed)

    def _left_waiting(self, path: Path, format: str, missed: list[int], passes: HeldPasses, last: int) -> None:
        """Leave each fidelity's format whose outputs name the file at path waiting from the first change the file did
        not take, so graph.synch writes them on it; each later change of the batch that did not write the file is one
        that format took, so graph.synch passes it rather than writing it twice in the files that did take it."""
        log = self._graph.changes
        for written in self._graph.fidelity_formats_declaring(self._named([path])[0], format):
            log.left_waiting(written, missed)
            for position in range(missed[0] + 1, last + 1):
                if position not in missed:
                    log.took(written, position)

    def _named(self, paths: list[Path]) -> list[str]:
        """Each path from the project's root, as a chat names it."""
        root = self._call.project
        return [(str(path.relative_to(root)) if root is not None and path.is_relative_to(root) else str(path)).replace("\\", "/") for path in paths]

    def _logged(self, tool: str, failure: Exception) -> None:
        """Log the failure that stopped the batch at the edit tool names in the server's log: a refusal written for the
        person on one line, as the server logs a refused call, any other failure with where it was raised, since the
        batch answers it by name and a fault such as an AttributeError (issue 302) is otherwise found in no log."""
        line = failed_line("graph.batch", failure, f" at {tool}")
        if _meant_for_the_person(failure):
            logger.warning("%s", line)
            return
        logger.error("%s", line, exc_info=failure)

    def _made(self, tool: str, arguments: dict[str, Any]) -> EditAnswered:
        """The edit tool names made with arguments, answered as the tool answers it, or the failure it raised named."""
        # The call a tool answers imports nothing of the graph, but the graph's module is read before it at start.
        from harness.agent_tools.tool_call import ToolCall, ToolRequest
        from harness.graph.persistent_node import PersistentNode

        host = self._call.request.mcp_host
        # Each edit notes the node it changed on the call being answered, the batch's, so it is read after each edit.
        self._call.edited = None
        try:
            if host is None:
                raise NoServerToAnswer()
            request = ToolRequest(self._call.request.chat, tool, host, self._call.request.answers_a_chat, self._call.request.from_a_view)
            with self._graph.file_texts.noted(is_edit=False) as written:
                held = _HeldBefore(self._graph, written)
                with self._graph.changes.appends_told(held.marked):
                    answer = host.checkout_toolsets.answer(tool, ToolCall(arguments, self._call.project, request))
        except Exception as failure:  # noqa: BLE001 - every failure of an edit stops the batch and is answered by name
            self._logged(tool, failure)
            return EditAnswered(tool, self._graph.changes.last_position, failure=f"{type(failure).__name__}: {failure}", refusal=_meant_for_the_person(failure))
        edited = self._call.edited
        # Taken as the edit is made, since a later edit of the same node leaves it telling its own.
        told = edited.told_with_answer if isinstance(edited, PersistentNode) else None
        made = self._graph.made_in_tree(held.made())
        edited_id = _node_id_of(edited.as_answered()) if isinstance(edited, PersistentNode) else ""
        changed = self._graph.changed_in_tree(edited_id) if edited_id and (not made or held.held_again(edited_id) or held.gave_a_new_path) else []
        return EditAnswered(tool, self._graph.changes.last_position, answer, edited=edited, told=told, made=made, changed=changed)


class BatchEdit(TypedDict):
    """One edit graph.batch is sent: a node tool's published name, such as story.rename, and what that tool takes.
    Each object's generated client builds its own ({Object}Edits), so a page names no tool itself."""

    tool: str
    arguments: dict[str, Any]


class _HeldBefore:
    """The id of each node each practice open held as an edit kept its first change in the change log (``marked``),
    which finds the nodes the edit made: those held since under an id none held then
    (``PracticeNodes.held_since_ids``), in a file the edit wrote (written). A node read again keeps its id, and a rename
    or a move holds its node again under another id (``held_again``), so neither makes one; an id let go of takes
    nothing out of the nodes made, as a move of a story's scenarios into another file makes them there. Nodes the edit only read are not made: the file of the node
    its tool loads, read before its first change, when the graph held it by name only or not at all, and a file read
    while it is made, such as that of a class it extends, read to know what the class inherits. Each was answered as
    made, every node of the file with it, 1.4 MB for three members added (card 5fa4d5351c19)."""

    def __init__(self, graph: Graph, written: FilesNoted) -> None:
        self._graph = graph
        self._written = written
        self._marks: list[tuple[PracticeNodes, dict[str, Node]]] | None = None
        self._gave_a_new_path = False

    def marked(self, change: NodeChange) -> None:
        """Mark the ids each practice open holds, at the edit's first change, and whether any change of the edit gave
        its node another path (``NodeChange.path_after``)."""
        if change.path_after(change.node_path) not in (change.node_path, None):
            self._gave_a_new_path = True
        if self._marks is None:
            self._marks = [(practice.reading.in_graph, practice.reading.in_graph.held_ids()) for practice in self._graph.practices.opened.values()]

    @property
    def gave_a_new_path(self) -> bool:
        """Whether the edit moved or renamed a node, so the node it edited is answered as changed beside the nodes it
        made: a story moved under another sub-epic keeps its id but not its path, and its scenarios file, moved with it,
        holds nodes the move made, so without this the page kept the path the story no longer has (card dd2a52877138)."""
        return self._gave_a_new_path

    def held_again(self, node_id: str) -> bool:
        """Whether the node held now as node_id was held at the edit's first change under another id, as a rename or a
        move holds its node again (``NodeNames.call``), which the edit answers as changed beside the nodes it made."""
        for nodes, before in self._marks or []:
            node = nodes.node(node_id)
            if node is not None:
                return node_id not in before and any(held is node for held in before.values())
        return False

    def made(self) -> list[Node]:
        """The nodes the edit made. The disk is asked for each file's whole path once (``whole_paths_kept``), not once for
        each node's: an epic rename of 79 stories asked it 5144 times, 1.5 s, for its 131 files (card c03d9fe96bb4)."""
        with whole_paths_kept():
            written = {whole_path(path) for path in self._written.before}
            return [node for nodes, before in self._marks or [] for node in nodes.held_since_ids(before) if _written_in(node, written)]


def _node_id_of(answered: object) -> str:
    """The id of the node answered names, as ``PersistentNode.as_answered`` answers it: the node, or its data."""
    return str(answered.get("node_id", "")) if isinstance(answered, dict) else str(getattr(answered, "node_id", ""))


def _written_in(node: Node, written: set[Path]) -> bool:
    """Whether node is written in one of the files written, by its own place or another; true for a node of no file,
    and when no file was noted, as for writes made on another thread."""
    if not written or node.source is None or not node.source.root:
        return True
    return any(whole_path(Path(node.source.root, place.file)) in written for place in node.places.values())


class _WritesTaken:
    """The files each change of a batch wrote: those written since the pass before the first pass of its position,
    since a change is written in each format and then passed."""

    def __init__(self) -> None:
        self._since: list[Path] = []
        self._written: dict[int, set[Path]] = {}

    def wrote(self, path: Path) -> None:
        self._since.append(path)

    def passed(self, written: FidelityFormat, position: int) -> None:
        self._written.setdefault(position, set()).update(self._since)
        self._since = []

    def positions_writing(self, path: Path) -> list[int]:
        """The position of each change of the batch that wrote path, in the order made."""
        return sorted(position for position, files in self._written.items() if path in files)
