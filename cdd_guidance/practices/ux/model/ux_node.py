"""UxNode - abstract base for every node in every format."""

from __future__ import annotations

import json
from typing import Any, List, Optional

from harness.graph.edit_write import EditWrite
from harness.markdown.format import Format
from harness.graph.persistent_node import DRAWN_FORMATS, OwnLinesNotWritten, PersistentNode
from harness.graph.graph import Graph


# The edits a drawing that lists a node's order or what it serves draws again: a move, a screen's stories and scenarios
# moved, taken off or relinked, and the old fields of steps it serves alone, or one link of them, taken out or relinked.
_DRAWN_AGAIN_EDITS = ("move_before", "move_shown_to", "remove_shown", "relink_shown", "add_shown", "remove_steps_served_alone",
                      "remove_step_served_alone", "relink_step_served_alone", "move_under")


class FieldNotEditable(ValueError):
    """A field edit names a field this kind of node has no tool to write, such as a screen's regions, which their own
    tools change."""

    def __init__(self, node: "UxNode", field: str) -> None:
        super().__init__(f"{type(node).__name__} {node.name!r} has no field {field!r} to edit; its fields are {', '.join(node.editable_fields)}")
        self.field = field


class FieldNotAMapping(ValueError):
    """An edit of one of a node's mapping fields, such as a map's production_views or a screen's state, whose text is
    no JSON object."""

    def __init__(self, node: "UxNode", field: str, text: str) -> None:
        super().__init__(f"{type(node).__name__} {node.name!r} keeps {field} as a mapping; write it as a JSON object, such as "
                         f'{{"page": "cart"}} or {{"BoardView": "space/kanban/app/src/board/BoardView.tsx"}}, not {text!r}')
        self.field = field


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
    }
    # The fields of this kind its edit_field tool writes, each a single value its record keeps; none for a kind with no
    # such tool.
    editable_fields: tuple[str, ...] = ()
    # The fields of editable_fields its kind keeps as a mapping, whose edit's text is that mapping written as a JSON
    # object.
    MAPPING_FIELDS: tuple[str, ...] = ()

    @property
    def node_path(self) -> str:
        """Its path on the knowledge graph: each node's own part of its path, from its map down, as a copy a render draws
        holds it too, which a drawing says each element it draws for it draws (*DrawnPaths*)."""
        own = self.read_path.rsplit("/", 1)[-1]
        parent = getattr(self, "parent", None)
        return f"{parent.node_path}/{own}" if isinstance(parent, UxNode) else own

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a UX node: a field is written by rendering the node's record through each format's
        adapter (``PersistentNode.rendered``); a move is drawn again in a drawing that holds the order, as a region's
        strip of controls in draw.io lists them in the order the map keeps them, a drawing that keeps each element
        where it was placed passing it (``edit_left_out_by``); a screen's stories and scenarios moved to another screen
        or taken off, and a field or one link of steps it served alone taken out or relinked, are drawn again too, as draw.io's callout under
        each screen lists them; code writes nothing of a region or a control moved under another holder, as it writes
        nothing of a move before a sibling; any other edit as every node's."""
        if edit in _DRAWN_AGAIN_EDITS and format in DRAWN_FORMATS and format != self.lines_format:
            return EditWrite.DRAWN_AGAIN
        if edit == "move_under" and Format(format).is_code:
            return EditWrite.NOTHING
        return self._renders_in(format, edit) if edit == "edit_field" else super().writes_edit_in(format, edit)

    def field_edited(self, field: str, text: str) -> UxNode:
        """Write text as field, one of the fields its kind edits (``editable_fields``), by rendering its record through
        its format's adapter, and have the knowledge graph take it; answer the node. A field its kind does not edit is
        refused before any line is written (*FieldNotEditable*), and so is text for a mapping field that is no JSON object
        (*FieldNotAMapping*)."""
        if field not in self.editable_fields:
            raise FieldNotEditable(self, field)
        return self.rendered("edit_field", field=field, text=self._mapping_of(field, text) if field in self.MAPPING_FIELDS else text)

    def _mapping_of(self, field: str, text: str) -> dict:
        """text, the edit of a mapping field, read as the JSON object it writes."""
        try:
            mapping = json.loads(text)
        except json.JSONDecodeError as unread:
            raise FieldNotAMapping(self, field, text) from unread
        if not isinstance(mapping, dict):
            raise FieldNotAMapping(self, field, text)
        return mapping

    def part_put_in(self, node_type: str, name: str, **fields: str) -> "UxNode":
        """Put a new node of node_type, called name and with fields, under this node in its file: a format that writes
        each node's record on lines of its own, as the JSON document does, says how; any other refuses it."""
        raise OwnLinesNotWritten(self, f"new {node_type}")

    def moved_under(self, holder: "UxNode") -> "UxNode":
        """Move this node, with every node under it, to be the last of its kind under holder: a format that writes each
        node's record on lines of its own, as the JSON document does, says how; any other refuses it."""
        raise OwnLinesNotWritten(self, "move_under")

    def holds_screens_in(self, format: str) -> bool:
        """Whether format's file holds the map's screens and their parts, as every format but the UX context does."""
        return getattr(self._formats_writing(format).adapter_class(format), "holds_screens", True)

    def lines_written_in(self, format: str, change: Any) -> bool:
        """Write change in format, as every node writes it, unless format's file holds none of the map's screens and
        their parts, as the UX context holds only the map's scope and notes: there it has nothing to write; nor in a
        format of another fidelity that places the node nowhere (``_placed_nowhere_in``). A field
        written in a drawing is drawn as a rename is (``_drawn_renamed``), each element of the drawing paired with the id
        the render now gives it, since a field can be part of that id, as a board keys a region by its area: drawn again
        without the pairing, the element under its old id would stay beside the new one."""
        if not self.holds_screens_in(format):
            return True
        if format in DRAWN_FORMATS and change.operation == "edit_field":
            return self._drawn_renamed(format, change)
        if self._placed_nowhere_in(format):
            return self._nothing_to_write_in(format)
        return super().lines_written_in(format, change)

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
