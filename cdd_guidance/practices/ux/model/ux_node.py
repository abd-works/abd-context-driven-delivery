"""UxNode - abstract base for every node in every format."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, List, Optional

from harness.agent_tools.tool_call import ToolCall
from harness.graph.edit_write import EditWrite
from harness.markdown.format import Format
from harness.graph.node_add import NodeAdd
from harness.graph.persistent_node import DRAWN_FORMATS, OwnLinesNotWritten, PersistentNode
from harness.graph.graph import Graph


# The edits a drawing that lists a node's order or what it serves draws again: a move, a screen's stories and scenarios
# moved, and the old fields of steps it serves alone, or one link of them, taken out or relinked.
_DRAWN_AGAIN_EDITS = ("move_before", "move_shown_to", "remove_steps_served_alone",
                      "remove_step_served_alone", "relink_step_served_alone")


class UxNode(PersistentNode):
    """Subclasses declare `_semantic_type_name`, the node type the graph records, and each child belongs to its owner."""

    _semantic_type_name: str = "UxNode"
    _belongs = {
        ("Screen", "UxMap"),
        ("Transition", "UxMap"),
        ("ContentType", "UxMap"),
        ("NavComponent", "UxMap"),
        ("UxContext", "UxMap"),
        ("Region", "Screen"),
        ("Control", "Region"),
        ("StoryDemoControl", "Region"),
        ("Interaction", "Control"),
        ("Interaction", "StoryDemoControl"),
        ("Interaction", "Screen"),
    }

    @property
    def node_path(self) -> str:
        """Its path on the knowledge graph: each node's own part of its path, from its map down, as a copy a render draws
        holds it too, which a drawing says each element it draws for it draws (*DrawnPaths*)."""
        own = self.read_path.rsplit("/", 1)[-1]
        parent = getattr(self, "parent", None)
        return f"{parent.node_path}/{own}" if isinstance(parent, UxNode) else own

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)

    @classmethod
    def load_to_relink(cls, file: str, read_path: str, *, call: ToolCall) -> PersistentNode:
        """The node at read_path read from file, as ``load`` loads it but with none of the story files its links reach
        read first (``GraphReads.open_path`` not linked): its relink writes the one link a rename or a move leads on, to
        the node moved, which the move reads. Read with them, the Guidance page's screen read the story files of every
        story its 260 links reach, 22 files and 2.6 s of an epic rename of 79 stories (card c03d9fe96bb4)."""
        return cls._loaded(file, read_path, call, linked=False)

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a UX node: a field is written by rendering the node's record through each format's
        adapter (``PersistentNode.rendered``); a move is drawn again in a drawing that holds the order, as a region's
        strip of controls in draw.io lists them in the order the map keeps them, a drawing that keeps each element
        where it was placed passing it (``edit_left_out_by``); a screen's stories and scenarios moved to another screen, and a field or one link of steps it served alone taken out or relinked, are drawn again too, as draw.io's callout under
        each screen lists them; code writes nothing of a region or a control moved under another holder, as it writes
        nothing of a move before a sibling; any other edit as every node's."""
        if edit in _DRAWN_AGAIN_EDITS and format in DRAWN_FORMATS and format != self.lines_format:
            return EditWrite.DRAWN_AGAIN
        if edit == "move_under" and Format(format).is_code:
            return EditWrite.NOTHING
        return super().writes_edit_in(format, edit)

    def child_written(self, add: NodeAdd) -> Any:
        """Write the new node add puts under this one in its file: a format that writes each node's record on lines of
        its own, as the JSON document does, says how; any other refuses it."""
        raise OwnLinesNotWritten(self, f"new {add.kind}")

    def holds_screens_in(self, format: str) -> bool:
        """Whether format's file holds the map's screens and their parts, as every format but the UX context does."""
        return getattr(self._formats_writing(format).adapter_class(format), "holds_screens", True)

    def incorporate(self, format: str, change: Any) -> bool:
        """Write change in format, as every node writes it, unless format's file holds none of the map's screens and
        their parts, as the UX context holds only the map's scope and notes: there only an edit of one of them is
        written (``_context_written_in``); nor in a
        format of another fidelity that places the node nowhere (``_placed_nowhere_in``). A field
        written in a drawing is drawn as a rename is (``_drawn_renamed``), each element of the drawing paired with the id
        the render now gives it, since a field can be part of that id, as a board keys a region by its area: drawn again
        without the pairing, the element under its old id would stay beside the new one."""
        if not self.holds_screens_in(format):
            return self._context_written_in(format, change)
        if format in DRAWN_FORMATS and change.operation == "edit_field":
            return self._drawn_renamed(format, change)
        if self._placed_nowhere_in(format):
            return self._nothing_to_write_in(format)
        return super().incorporate(format, change)

    def _context_written_in(self, format: str, change: Any) -> bool:
        """Write change in format's file, which holds the map's scope, notes and invariants alone: nothing for a node
        that holds none of them."""
        return True

    def _context_file_written(self, format: str, edited: Callable[[Any, str], str]) -> bool:
        """Write the map's context file of format (``_context_file_in``) as edited makes its text with format's adapter;
        nothing when the project keeps none there."""
        adapter, file = self._formats_writing(format).adapter_class(format)(), self._context_file_in(format)
        if not file.is_file():
            return True
        texts = self.persisted_on.file_texts
        before = "".join(f"{line.rstrip()}\n" for line in texts.of(file))
        after = edited(adapter, before)
        if after != before:
            ending = texts.new_line(file)
            texts.write(file, [line + ending for line in after.splitlines()])
        return True

    def _context_file_in(self, format: str) -> Path:
        """The map's context file of format, where its fidelity places it beside the map's own file or else where its
        adapter does (``context_beside``)."""
        own = Path(self._source_root) / self.change_file
        return self._drawing_beside(own, format) or self._formats_writing(format).adapter_class(format)().context_beside(own)

    def _placed_nowhere_in(self, format: str) -> bool:
        """Whether format is a format besides its own file's, neither drawn again from the graph nor code, in which the
        graph places this node in no file, as a mockup's page carries a map of its own beside the information
        architecture's ``ux.json``: any edit there, a new screen as much as a pair set, has nothing to write when that
        format is another fidelity's (``_nothing_to_write_in``)."""
        if format == self.lines_format or format in DRAWN_FORMATS or Format(format).is_code:
            return False
        return self._other_place_in(format) is None

    def keeps_drawn_before(self, operation: str) -> bool:
        """A field edit keeps what each drawing drew before it too, since a field can be part of a cell's id and its
        drawing pairs each cell as a rename does."""
        return operation == "edit_field" or super().keeps_drawn_before(operation)

    def _renumber(self, nodes: List["UxNode"]) -> None:
        for index, node in enumerate(nodes):
            node.sequential_order = index
