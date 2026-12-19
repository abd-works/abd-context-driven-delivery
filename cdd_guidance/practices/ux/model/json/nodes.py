"""JSON channel - the whole UxMap as one JSON document; every other format can round-trip through it.

The document is a straight port of the model. Each JSON node writes its own record (`as_record`) and reads one back
(`from_record`): the node's ``type`` as the model names it and its ``name``, then its fields under the
model's own names, such as ``shows`` and ``shows_scenarios`` for what a screen or a control shows, and its
``interactions``, each carrying out one When→Then ``pair``. The map's context is one record (``context``). A link to a screen (a transition's ``from_screen`` and
``to_screen``, a tab's ``chrome_of``, an interaction's ``destination``, a navigation component's ``destinations``) names
the screen by its path alone, ``{"path": "cart"}``, the kebab case of its name; a screen renamed is at another path, so a
link to its old path, or one that names no path, reaches no screen and is refused. Every screen is on the map before any link to a screen is read,
so a link names a screen that is already there.

A node edit writes one record (*JsonRecordNode*): the object the node's `"name"` line is in (*RecordSpan*), read by this
adapter alone (``JsonUxMap.record_read``), each screen it refers to stood in for by its path, and rendered by it before
and after the edit, only the lines the edit changed written over the record (``PersistentNode._span_rendered``)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable, Optional

from harness.markdown.format import Format
from harness.graph.location import Location
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_add import NodeAdd
from harness.graph.node_move import NodeMove
from harness.graph.node_names import NodeNames
from harness.graph.writes_put_off import WRITES_PUT_OFF
from harness.graph.node_lines import NodeLines
from harness.graph.node_links import LINK_EDITS
from harness.graph.persistent_node import OwnLinesNotWritten

from cdd_guidance.practices.ux.model.nodes import (
    EMPTIED_EDIT,
    SCREEN_REFERENCE_KINDS,
    ContentType,
    Control,
    Interaction,
    NavComponent,
    Region,
    Screen,
    ServesStories,
    StoryDemoControl,
    Transition,
    UxContext,
    screen_reference,
    when_path_of,
)
from cdd_guidance.practices.ux.model.graph_slice import PRACTICES, UxGraphSlice, is_graph_slice
from cdd_guidance.practices.ux.model.served import Served
from cdd_guidance.practices.ux.model.ux_map import ScreenNotOnMap, UxMap
from harness.graph.graph import Node
from harness.guidance.practice_formats import Written

# The names a UX map's JSON file goes by.
_MAP_FILE_NAMES = ("ux-map.json", "ux.json")
# A JSON string on one line, which may hold a brace that opens or closes nothing.
_STRING = re.compile(r'"(?:\\.|[^"\\])*"')
# How deep the JSON document indents each level, as ``JsonUxMap.save`` writes it.
_INDENT = 2
# The list of its holder's record a new record of each kind is put in.
_HELD_IN = {"Screen": "screens", "Region": "regions", "Control": "controls", "StoryDemoControl": "controls",
            "Interaction": "interactions", "Transition": "transitions", "ContentType": "content_types",
            "NavComponent": "nav_components"}
# The operation of a record that puts a whole record of each kind a part moves as last among its kind (``moved_under``).
_APPENDED_BY = {"Region": "append_region", "Control": "append_control", "StoryDemoControl": "append_control", "Interaction": "append_interaction"}


class RecordSpan:
    """*RecordSpan* is where one record of a JSON document is written in its lines: the object around a line that writes
    one of its fields, such as a screen's `"name"` line, from the line that opens it to the line that closes it. A brace
    inside a string opens nothing."""

    def __init__(self, lines: list[str]) -> None:
        self._lines = lines

    def _bare(self, at: int) -> str:
        """The line at at, counted from 0, with what its strings hold left out; worked out only for the lines of the
        record and those just above it, however many the document has."""
        return _STRING.sub('""', self._lines[at])

    def around(self, line: int) -> tuple[int, int] | None:
        """The first and last line, counted from 1, of the object that holds line; none when line is in no object, or
        in a list."""
        opened = self._opening(line)
        if opened is None:
            return None
        closed = self._closing(*opened)
        return None if closed is None else (opened[0] + 1, closed + 1)

    def _opening(self, line: int) -> tuple[int, int] | None:
        """The line and column of the brace that opens the object line is in, read back from the end of line."""
        depth = 0
        for row in range(min(line, len(self._lines)) - 1, -1, -1):
            text = self._bare(row)
            for column in range(len(text) - 1, -1, -1):
                char = text[column]
                if char in "}]":
                    depth += 1
                elif char in "{[" and depth:
                    depth -= 1
                elif char in "{[":
                    return (row, column) if char == "{" else None
        return None

    def _closing(self, row: int, column: int) -> int | None:
        """The line that closes the object opened at row and column."""
        depth = 0
        for at in range(row, len(self._lines)):
            text = self._bare(at)
            for char in text[column if at == row else 0:]:
                depth += char in "{["
                depth -= char in "}]"
                if char in "}]" and not depth:
                    return at
        return None


class RelinksGathered:
    """The relinks a rename or a move leads one record on, each checked and taken by the graph as it is made, and
    written in the record together once the last is made (``WritesPutOff.gathered``): the record read once, every
    relink made on it in order, and the lines they changed rendered over it once. An epic rename relinked the Guidance
    page's screen once for each of its 79 links to the epic's stories, reading and rendering its record of 260 links
    each time: 8 s of the rename under cProfile (card c03d9fe96bb4). A record whose lines cannot be found then refuses
    the whole edit (*OwnLinesNotWritten*), as the parts a page draws do."""

    def __init__(self, node: JsonRecordNode, format: str) -> None:
        self._node = node
        self._format = format
        self._relinks: list[dict[str, Any]] = []

    def add(self, arguments: dict[str, Any]) -> None:
        """Gather one relink, by its arguments, to be written with the others."""
        self._relinks.append(dict(arguments))

    def written(self) -> None:
        """Write every relink gathered in the record, once, at the place the record is at now: a record written before
        it in the same file may have moved it."""
        self._node.again().relinks_written(self._format, self._relinks)


class JsonRecordNode:
    """*JsonRecordNode* is a node of the map the JSON document writes as one record: a screen, a region, a control, a
    transition, a content type, a navigation component, or the map itself, its whole document. An edit renders the
    record through the JSON adapter before and after the edit (``PersistentNode._span_rendered``), so only the lines the
    edit changed are written: a rename, a description, a field, a screen it refers to renamed, or a record it holds
    taken out, put before another or put in. A format that carries the document in a page, as a mockup's HTML does,
    then draws again each part of the page the edit changed, such as a screen's markup (``parts_drawn``). A map kept as
    the knowledge graph's slice is no nested document: there an edit is made on the graph alone, and the slice written
    again from it (``_placed_again``, *UxGraphSlice*)."""

    def span_lines(self, texts: Any, place: Location | None) -> NodeLines | None:
        """Its record in its file, at place, else where it is read from: the object its line is in (*RecordSpan*),
        none when that line is in no object. The map itself, read from the whole of a page, is the document the page
        carries, from the line it opens on (``document_line``)."""
        node = self._graph_node
        file = place.file if place is not None else node.source.file
        line = place.line if place is not None else node.source.start_line
        lines = [each.rstrip("\r\n") for each in texts.of(Path(node.practice.reading.in_graph.source_root) / file)]
        span = RecordSpan(lines).around(max(line or 1, self._adapter_of(file)().document_line(lines)))
        return None if span is None else NodeLines(node, texts, Location(file, *span))

    def _span_rendered(self, format: str, place: Location | None, operation: str, arguments: dict[str, Any], logged: bool = False) -> bool:
        """Write operation's edit in its record (``_record_written``), then each part of the file the record's new lines
        change, as a page draws it (``_parts_drawn_again``)."""
        return self._record_written(format, place, operation, arguments, logged) and self._parts_drawn_again(format, place)

    def _record_written(self, format: str, place: Location | None, operation: str, arguments: dict[str, Any], logged: bool = False) -> bool:
        """Write operation's edit in its record alone, rendered through the adapter (``PersistentNode._span_rendered``);
        nothing in a slice, which is written again from the graph once the graph took the edit (``_placed_again``). The
        relinks a rename or a move leads the record on are gathered and written together once the last is made
        (*RelinksGathered*)."""
        file = place.file if place is not None else self._graph_node.source.file
        if self._in_slice(file):
            return True
        if operation != "relink" or logged or not WRITES_PUT_OFF.is_holding():
            return super()._span_rendered(format, place, operation, arguments, logged)
        WRITES_PUT_OFF.gathered(("relinks", format, file, self._graph_node.node_id), lambda: RelinksGathered(self, format)).add(arguments)
        return True

    def relinks_written(self, format: str, relinks: list[dict[str, Any]]) -> None:
        """Write relinks, each a relink's arguments, in its record in format, together (*RelinksGathered*); refused when
        its record's lines cannot be found (*OwnLinesNotWritten*)."""
        if not self._spans_rendered(format, self._own_place, [("relink", each) for each in relinks]):
            raise OwnLinesNotWritten(self, "relink")

    def _in_slice(self, file: str) -> bool:
        """Whether file, named from the UX practice's root, is a UX map kept as the knowledge graph's slice, as the
        text the graph keeps of it reads, whether or not an edit waits to be drawn in it."""
        path = Path(self._graph_node.practice.reading.in_graph.source_root) / file
        return _is_slice_text("".join(self.persisted_on.file_texts.kept(path)))

    def writes_link_to(self, relation: str, path: str) -> bool:
        """Whether its record writes a link of relation to the node at path now (``PersistentNode.writes_link_to``):
        never in a map kept as the knowledge graph's slice, which is written again from the graph, whose links lead to a
        node's new path with it."""
        return not self._in_slice(self.change_file) and super().writes_link_to(relation, path)

    @property
    def holds_shown_steps(self) -> bool:
        """Whether its map is kept as the knowledge graph's slice, which alone holds the steps a screen or a control shows
        on its own (*ShownSteps*)."""
        return self._in_slice(self.change_file)

    def _parts_drawn_again(self, format: str, place: Location | None) -> bool:
        """Write over each part of the file format writes the map in, at place or where it is read from, that the map's
        document no longer draws as it is, only the lines that changed (``parts_drawn``): none in a JSON document, which
        is only its records. While a rename's or a move's relinks are made, its map names a path no screen is at, so the
        parts are drawn once the last is made (*WritesPutOff*)."""
        node = self._graph_node
        file = place.file if place is not None else node.source.file
        if self._in_slice(file):
            return True
        if not WRITES_PUT_OFF.is_holding():
            return self._parts_written(format, file)
        WRITES_PUT_OFF.made(lambda: self._parts_written_or_refused(format, file), drawing=("parts drawn", file, format))
        return True

    def _parts_written_or_refused(self, format: str, file: str) -> None:
        """Write over each part of file the map's document no longer draws as it is (``_parts_written``), once the
        relinks of a rename or a move put off drawing them (*WritesPutOff*); refused when a part's lines cannot be found
        (*OwnLinesNotWritten*), which takes the whole edit back."""
        if not self._parts_written(format, file):
            raise OwnLinesNotWritten(self, "draw")

    def _parts_written(self, format: str, file: str) -> bool:
        """Write over each part of file, which format writes the map in, that the map's document no longer draws as it
        is, only the lines that changed (``parts_drawn``); whether each was written."""
        node = self._graph_node
        texts = self.persisted_on.file_texts
        holder = self._map_holding(node)
        lines = [each.rstrip("\r\n") for each in texts.of(Path(node.practice.reading.in_graph.source_root) / file)]
        for first, last, drawn in reversed(self._formats_writing(format).adapter_class(format)().parts_drawn(lines)):
            if lines[first - 1:last] != drawn and not NodeLines(holder, texts, Location(file, first, last)).rendered_over(lines[first - 1:last], drawn):
                return False
        return True

    def _adapter_of(self, file: str) -> type:
        """The class of the adapter of the format file is written in."""
        return self._graph_node.practice.formats.writing(file).adapter_class(Format.from_extension(Path(file).suffix).name)

    def span_read(self, lines: list[str], adapter: type) -> Any:
        """What lines write, read by adapter, the class of its format's adapter (``record_read``): this node's record
        alone, or the whole map of a page."""
        read = adapter().record_read(lines)
        if read is not None:
            read.records_read.map_path = self._graph_node.path.split("/", 1)[0]
        return read

    def span_render(self, read: Any) -> list[str]:
        """read rendered by the map that read it, as a render of the whole document writes it (``record_rendered``)."""
        return read.records_read.record_rendered(read)

    def span_edited(self, read: Any, operation: str, arguments: dict[str, Any]) -> None:
        """Make operation's edit on read, this node's record as the adapter read it: its name, its description, one of
        its fields, or a record it holds taken out."""
        record = self._record_in(read)
        edits: dict[str, Callable[[], None]] = {
            "rename": lambda: setattr(record, "name", arguments["name"]),
            "edit_description": lambda: setattr(record, "description", arguments["description"].strip()),
            "edit_field": lambda: self._field_written_on(record, arguments),
            "take_out": lambda: self._held_taken_out(record, arguments["path"]),
            "put_before": lambda: self._held_put_before(record, arguments["path"], arguments["before"]),
            "put_in": lambda: self._part_put_in_record(record, read.records_read, arguments["add"]),
            "set_interaction_pair": lambda: self._interaction_pair_written(record, arguments),
            "set_interaction_example_states": lambda: setattr(self._interaction_in(record, arguments["interaction"], operation), "example_states",
                                                              dict(arguments["example_states"])),
            "put_record_in": lambda: self._whole_record_put_in(record, arguments["record"], arguments["path"], arguments["before"]),
            "set_shown": lambda: self._shown_written(record, arguments),
            **{edit: lambda: super(JsonRecordNode, self).span_edited(record, operation, arguments) for edit in (*LINK_EDITS, EMPTIED_EDIT)},
            "set_steps_served_alone": lambda: setattr(record, "steps_served_alone", dict(arguments["steps_served_alone"])),
            "take_interaction_out": lambda: record.interactions.remove(self._interaction_in(record, arguments["interaction"], "take_interaction_out")),
        }
        if operation not in edits or record is None:
            raise OwnLinesNotWritten(self, operation)
        edits[operation]()

    def _record_in(self, read: Any) -> Any:
        """This node's record as read holds it, read alone: read itself; none when read is a record of another kind."""
        return read if read.type == self._graph_node.type else None

    def _held_taken_out(self, read: Any, path: str) -> None:
        """Take the record at path out of read, the record holding it, found among the lists read holds by the last
        part of its path, as the graph names it under this node."""
        name = path.rsplit("/", 1)[-1]
        for children in read._child_lists:
            found = next((child for child in children if child.local_name == name), None)
            if found is not None:
                children.remove(found)
                return
        raise OwnLinesNotWritten(self, "take_out")

    def _part_put_in_record(self, read: Any, written_by: Any, add: NodeAdd) -> None:
        """Put the new record add names, as written_by, the map that read it, writes its kind, called by its name and
        with its other fields, among the records of that kind read holds: just before the one it goes before, else
        last."""
        held = getattr(read, _HELD_IN[add.kind])
        part = written_by.record_kind(add.kind).named(add.name)
        for field, value in add.fields.items():
            setattr(part, field, value)
        held.append(part)
        if add.sibling is not None:
            self._held_put_before(read, add.path, add.sibling.path)

    def _interaction_pair_written(self, read: Any, arguments: dict[str, Any]) -> None:
        """Write the pair and the state arguments name on the interaction of read, the screen or control's record,
        found by the path of the When that sets it off (``_interaction_in``)."""
        found = self._interaction_in(read, arguments["interaction"], "set_interaction_pair")
        found.pair = arguments["pair"]
        found.state = arguments["state"]

    def _shown_written(self, read: Any, arguments: dict[str, Any]) -> None:
        """Write the links arguments name, by relation, as what read, the screen or control's record, shows, in place of
        the links it showed, a link that names no path kept as written."""
        for relation, links in arguments.items():
            self.link_fields[relation].write_in(read, links)

    def _interaction_in(self, read: Any, key: str, operation: str) -> Any:
        """The interaction of read, the screen or control's record, that key names (``ServesStories._interaction_key``):
        the one set off by the When at the path key, else, for one that names no When, the one whose path ends in key;
        a record holding none is not written (*OwnLinesNotWritten*)."""
        found = next((each for each in read.interactions if when_path_of(each.pair) == key), None)
        found = found or next((each for each in read.interactions if not when_path_of(each.pair) and each.local_name == key), None)
        if found is None:
            raise OwnLinesNotWritten(self, operation)
        return found

    def _held_put_before(self, read: Any, path: str, before: str) -> None:
        """Put the record at path just before the record at before, both held in one list of read, the record holding
        them, each found by the last part of its path; last in its list when before is empty."""
        moved, other = path.rsplit("/", 1)[-1], before.rsplit("/", 1)[-1]
        for children in read._child_lists:
            found = next((child for child in children if child.local_name == moved), None)
            target = next((child for child in children if child.local_name == other), None) if before else None
            if found is not None and (target is not None or not before):
                children.remove(found)
                children.insert(list(children).index(target) if target is not None else len(children), found)
                return
        raise OwnLinesNotWritten(self, "put_before")

    def _whole_record_put_in(self, read: Any, part: Any, path: str, before: str) -> None:
        """Put part, the whole record of the node at path, in read, the record it moves to, where ``_held_put_before``
        puts it among the records of its kind."""
        getattr(read, _APPENDED_BY[part.type])(part)
        self._held_put_before(read, path, before)

    def span_taken(self, moved: MovedInGraph, operation: str, arguments: dict[str, Any]) -> None:
        """Have the knowledge graph take operation's edit (``_edit_taken``), link the node again to what a field of it
        names in the domain model (``UxReading.model_links_followed``), then place what its record holds again at the
        lines that name it once an interaction was taken out of it or it refers to another screen, or write the slice
        again from the graph when the map is kept as one (``_placed_again``)."""
        self._edit_taken(moved, operation, arguments)
        if operation == "edit_field":
            self._graph_node.practice.reading.model_links_followed(self._graph_node, arguments["field"])
        refers = operation in LINK_EDITS and arguments["relation"] in SCREEN_REFERENCE_KINDS
        if refers or operation == "take_interaction_out" or self._in_slice(self._graph_node.source.file):
            self._placed_again(self._graph_node)

    def _edit_taken(self, moved: MovedInGraph, operation: str, arguments: dict[str, Any]) -> None:
        """Have the knowledge graph take an edit of an interaction or of what a screen or control shows as the facts and
        links a read of the record gives it; any other edit as every node takes it."""
        if operation == "set_interaction_pair":
            interaction = self.interaction_named(arguments["interaction"])
            moved.fact_given(interaction, "pair", arguments["pair"])
            moved.fact_given(interaction, "state", arguments["state"])
            interaction.practice.reading.pair_linked(interaction)
            if self._in_slice(interaction.source.file):
                UxGraphSlice(interaction.practice.reading.graph).steps_forgotten(interaction.source.file, interaction)
            return
        if operation == "set_interaction_example_states":
            moved.fact_given(self.interaction_named(arguments["interaction"]), "example_states", dict(arguments["example_states"]))
            return
        if operation == "set_steps_served_alone":
            moved.fact_given(self._graph_node, "steps_served_alone", dict(arguments["steps_served_alone"]))
            self._graph_node.forget_rules()
            return
        if operation == "set_shown":
            for relation, links in arguments.items():
                self.link_fields[relation].taken(moved, self, links)
            return
        if operation == "take_interaction_out":
            interaction = self.interaction_named(arguments["interaction"])
            interaction.practice.reading.pair_unlinked(interaction)
            moved.removed(interaction.path)
            return
        super().span_taken(moved, operation, arguments)

    def renamed_on_own_lines(self, lines: NodeLines, name: str) -> None:
        """Write name in its record, rendered through the adapter; a record the adapter cannot read, or whose changed
        line it cannot find, is not renamed (*OwnLinesNotWritten*). Each record that refers to it, such as a
        transition's from or an interaction's destination, is led to its new path by its own relink, in the same edit
        (*LinksToMoved*). The parts of a page drawn from it are drawn again."""
        if self._in_slice(self.change_file):
            NodeNames(self._graph_node.practice.reading.in_graph).call(self._graph_node, name)
            self._placed_again(self._graph_node)
            return
        if not self._record_written(self.lines_format, self._own_place, "rename", {"name": name}):
            raise OwnLinesNotWritten(self, "rename")
        if not self._parts_drawn_again(self.lines_format, self._own_place):
            raise OwnLinesNotWritten(self, "rename")

    def _records_referring(self) -> list[JsonRecordNode]:
        """Each record of its file the graph links to it by a reference (``SCREEN_REFERENCE_KINDS``), once: a
        transition, a navigation component, a screen it is the chrome of, or the control whose interaction goes to it."""
        node = self._graph_node
        edges = node.practice.reading.in_graph.edge_index
        found: dict[int, Node] = {}
        for kind in SCREEN_REFERENCE_KINDS:
            for edge in edges.of(kind):
                referring = edges.direct_parent(edge.parent) if edge.parent.type == "Interaction" else edge.parent
                if edge.child is node and referring is not None and referring.source is not None and referring.source.file == self.change_file:
                    found[id(referring)] = referring
        return [self._record_of(each) for each in found.values()]

    def removed(self) -> Any:
        """Take its record out of the record holding it, rendered through the adapter without it, and it and every node
        under it off the knowledge graph (*MovedInGraph*); answer it. A screen another record refers to, which would
        then refer to no screen, is refused (*OwnLinesNotWritten*), as is a record the holder cannot take out."""
        node = self._graph_node
        in_graph = node.practice.reading.in_graph
        holder = in_graph.edge_index.direct_parent(node)
        if holder is None or holder.source is None or holder.source.file != self.change_file or self._records_referring():
            raise OwnLinesNotWritten(self, "remove")
        if not self._record_of(holder)._span_rendered(self.lines_format, None, "take_out", {"path": node.path}):
            raise OwnLinesNotWritten(self, "remove")
        MovedInGraph(in_graph, node.source.file).removed(node.path)
        self._placed_again(holder)
        return self

    def moved_under(self, parent: Any, before: str = "") -> Any:
        """Move its record, whole, under parent as every node moves (``PersistentNode.moved_under``), then place what
        parent now holds again at the lines that name it (``_placed_again``), which for a map kept as the knowledge
        graph's slice writes the slice again from the graph; answer it."""
        super().moved_under(parent, before)
        self._placed_again(parent._graph_node)
        return self

    def lines_moved_under(self, move: NodeMove) -> bool:
        """Put its record, whole, in the parent's record where move puts it, then take it out of the record holding it,
        each rendered through the adapter; in the record holding it already, put it in its new place there. Whether each
        was written. It is put in before it is taken out, so a write that fails leaves it in both records, never in
        neither. A map kept as the knowledge graph's slice writes no record of its own."""
        node = self._graph_node
        if self._in_slice(self.change_file):
            return True
        holder = node.practice.reading.in_graph.edge_index.direct_parent(node)
        place = {"path": node.path, "before": move.sibling.path if move.sibling is not None else ""}
        if holder is move.parent:
            return self._record_of(holder)._span_rendered(self.lines_format, None, "put_before", place)
        put_in = {"record": self._own_record("move_under"), **place}
        return (self._record_of(move.parent)._span_rendered(self.lines_format, None, "put_record_in", put_in)
                and self._record_of(holder)._span_rendered(self.lines_format, None, "take_out", {"path": node.path}))

    def _own_record(self, operation: str) -> Any:
        """Its record as its format's adapter reads it from its own lines, with every record it holds."""
        written = self._written_by(self.lines_format)
        lines = written.span_lines_edited(self.persisted_on.file_texts, self._own_place, operation)
        read = written.span_read(lines.text, self._formats_writing(self.lines_format).adapter_class(self.lines_format)) if lines is not None else None
        if read is None:
            raise OwnLinesNotWritten(self, operation)
        return read

    def _map_holding(self, node: Node) -> Node:
        """The map node is under, or node itself when it is the map."""
        edges = node.practice.reading.in_graph.edge_index
        while node.type != "UxMap" and edges.direct_parent(node) is not None:
            node = edges.direct_parent(node)
        return node

    def moved_before(self, other: Any) -> Any:
        """Put its record just before other's in the record holding both, rendered through the adapter with them in
        that order; the knowledge graph puts it before other (*MovedInGraph*) and places every node of the holder again
        at the line that names it (``_placed_again``); answer it. Other under another holder, or in another
        file, is refused (*OwnLinesNotWritten*)."""
        node, before = self._graph_node, other._graph_node
        in_graph = node.practice.reading.in_graph
        holder = in_graph.edge_index.direct_parent(node)
        if holder is None or holder.source is None or in_graph.edge_index.direct_parent(before) is not holder or {holder.source.file, before.source.file} != {self.change_file}:
            raise OwnLinesNotWritten(self, "move_before")
        if not self._record_of(holder)._span_rendered(self.lines_format, None, "put_before", {"path": node.path, "before": before.path}):
            raise OwnLinesNotWritten(self, "move_before")
        MovedInGraph(in_graph, node.source.file).made(node.path, before.path)
        self._placed_again(holder)
        return self

    def child_written(self, add: NodeAdd) -> Node:
        """Write the new node add puts under this one as a record in its record, among those of its kind: just before
        the one it goes before, else last, rendered through the adapter with it; have the knowledge graph take it as a
        read of the file takes it, at the line that names it (*MovedInGraph* ``added_from``, from *UxRecordAsRead*), every
        other node of the file moved by the lines it put in; answer the graph's new node. A record of another kind
        to go before, or a record the adapter cannot write it in, is refused (*OwnLinesNotWritten*)."""
        node, sibling = self._graph_node, add.sibling
        if sibling is not None and _HELD_IN.get(sibling.type) != _HELD_IN[add.kind]:
            raise OwnLinesNotWritten(self, f"new {add.kind} before a {sibling.type}")
        if self._in_slice(self.change_file):
            return self._put_in_slice(add)
        file = Path(node.practice.reading.in_graph.source_root) / node.source.file
        before = list(self.persisted_on.file_texts.of(file))
        if not self._span_rendered(self.lines_format, None, "put_in", {"add": add}):
            raise OwnLinesNotWritten(self, f"new {add.kind}")
        try:
            return self._taken_in(node, add.path, add.kind)
        except Exception:
            # The graph did not take the new part, so its lines come out again: a part written but never taken is
            # written twice by the next try, under one name.
            self.persisted_on.file_texts.write(file, before)
            raise

    def _put_in_slice(self, add: NodeAdd) -> Node:
        """Put the new node add puts under this one on the graph, among its kind where add puts it, a transition joined
        to its screens and an interaction linked to its When→Then pair as a read of the slice links them, and write the
        slice again from the graph (*UxGraphSlice*); answer the graph's new node."""
        node = self._graph_node
        in_graph = node.practice.reading.in_graph
        kind = _HELD_IN[add.kind]
        part = self._adapter_of(self.change_file)().record_kind(add.kind).named(add.name)
        for field, value in add.fields.items():
            setattr(part, field, value)
        sibling = add.sibling
        UxGraphSlice(node.practice.reading.graph).part_recorded(part, node, kind)
        if sibling is not None:
            MovedInGraph(in_graph, node.source.file).made(part.path, sibling.path)
        if add.kind == "Transition":
            for links in self.links_written_by(add.kind).values():
                links.recorded(MovedInGraph(in_graph, node.source.file), part)
        if add.kind == "Interaction":
            node.practice.reading.pair_linked(part)
        self._placed_again(node)
        return part

    def _taken_in(self, node: Node, path: str, node_type: str) -> Node:
        """Have the graph take the part just written at path under node, at the line that names it, node's record read as
        it now reads, which records and places only the new part (*UxRecordAsRead*), every other node of the file moved
        by the lines it put in; answer the graph's new node. Refused when the record names no part there
        (*OwnLinesNotWritten*)."""
        record = self._record_as_read(node)
        line = record.line_of(path) if record is not None else 0
        taken = MovedInGraph(node.practice.reading.in_graph, node.source.file).added_from(record, line, node) if line else None
        if taken is None:
            raise OwnLinesNotWritten(self, f"new {node_type}")
        self._named_on_one_line(node)
        return taken

    def _placed_again(self, holder: Node) -> None:
        """Place each node under holder, and each reference it makes, at the line of its file that now names it
        (*UxRecordAsRead* ``placed_again``), once an edit wrote what holder's record holds again; a map kept as the
        knowledge graph's slice is written again whole from the graph."""
        if self._in_slice(holder.source.file):
            UxGraphSlice(holder.practice.reading.graph).written(holder.source.file, self.persisted_on.file_texts)
            return
        record = self._record_as_read(holder)
        if record is not None:
            record.placed_again()
        self._named_on_one_line(holder)

    def _record_as_read(self, holder: Node) -> Any:
        """The record of holder as its file now writes it and its format now reads it (*UxRecordAsRead*); none when its
        lines write no record."""
        lines = self._record_of(holder).span_lines(self.persisted_on.file_texts, None)
        if lines is None:
            return None
        written, adapter = lines.text, self._adapter_of(holder.source.file)()
        read = adapter.record_read(written)
        return None if read is None else holder.practice.reading.record_as_read(holder, read, written, lines.place.line, adapter)

    def _named_on_one_line(self, holder: Node) -> None:
        """Place holder, and each node holding it below the map, on the line that names it alone, as a read of the file
        places every node of a map, though taking a part in had each end on the part's lines."""
        edges = holder.practice.reading.in_graph.edge_index
        while holder is not None and holder.type != "UxMap":
            holder.place(Location(holder.source.file, holder.source.start_line, holder.source.start_line))
            holder = edges.direct_parent(holder)

    def _record_of(self, node: Node) -> JsonRecordNode:
        """node as a record of this node's format: the graph's own object when the adapter read it, else the kind the
        format writes standing on it."""
        if isinstance(node, JsonRecordNode):
            return node
        return self._adapter_of(self.change_file)().record_kind(node.type).named(node.name).standing_on(node)


def _is_slice_text(text: str) -> bool:
    """Whether text is a UX map kept as the knowledge graph's slice."""
    # A nested map is told by its text alone: decoding it whole, several times for each edit, took a tenth of the edit.
    if f'"{PRACTICES}"' not in text:
        return False
    try:
        return is_graph_slice(json.loads(text))
    except json.JSONDecodeError:
        return False


def _named(record: dict[str, Any], node: Node) -> dict[str, Any]:
    """record after what every node of the map is written with: its type and its name."""
    return {"type": node.semantic_type(), "name": node.name, **record}



class JsonServesStories(ServesStories):
    """What a screen or a control serves as the JSON document writes it, under the model's names: the stories and
    scenarios (``shows``, ``shows_scenarios``), each a markdown link, and each When→Then pair carried out on it
    (``interactions``, each with its ``pair``, and the ``state`` and row ``examples`` the screen keeps while it runs).
    A record that still links a step on its own (``step_keys``, ``step_states``, ``story_steps``,
    ``item_story_steps``) is read, not refused, so the rest of the map reads: each such field is kept as it was written
    (``steps_served_alone``), which ``steps-reach-a-screen-through-pairs`` reports, and written back unchanged."""

    def read_served(self, record: dict[str, Any]) -> None:
        self.steps_served_alone = {field: record[field] for field in Served.STEP_FIELDS_ALONE if record.get(field)}
        for story in record.get("shows", []):
            self.serve_as_read("Story", story)
        for scenario in record.get("shows_scenarios", []):
            self.serve_as_read("Scenario", scenario)

    def served_record(self) -> dict[str, Any]:
        return {"shows": self.shows, "shows_scenarios": self.shows_scenarios, **self.steps_served_alone}

    def read_interactions(self, record: dict[str, Any], ux_map: "JsonUxMap") -> None:
        """Each interaction the record writes, read by its own record."""
        for index, written in enumerate(record.get("interactions", [])):
            self.append_interaction(ux_map.interaction_type.from_record(written, index, ux_map))

    def interactions_record(self) -> list[dict[str, Any]]:
        return [interaction.as_record() for interaction in self.interactions]


class JsonInteraction(JsonRecordNode, Interaction):
    """An interaction as the JSON document writes it, inside the record of the screen or control it is carried out on:
    its trigger and effect, its destination a reference to a screen, its When→Then pair the steps it links (``pair``),
    and the state the screen keeps while the pair runs, with each outline example's own (``examples``)."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> "JsonInteraction":
        interaction = cls(record.get("name", f"Interaction {index}"), index)
        interaction.trigger, interaction.effect = record.get("trigger", ""), record.get("effect", "")
        interaction.destination = ux_map.screen_referenced(record.get("destination"))
        interaction.pair = record.get("pair") or {}
        interaction.state = dict(record["state"]) if record.get("state") is not None else None
        interaction.example_states = {example: dict(kept) for example, kept in (record.get("examples") or {}).items()}
        return interaction

    def as_record(self) -> dict[str, Any]:
        return _named({
            "trigger": self.trigger,
            "effect": self.effect,
            "destination": screen_reference(self.destination),
            **({"pair": self.pair} if self.step_pair is not None else {}),
            **({"state": dict(self.state)} if self.state is not None else {}),
            **({"examples": {example: dict(kept) for example, kept in self.example_states.items()}} if self.example_states else {}),
        }, self)


class JsonControl(JsonRecordNode, Control, JsonServesStories):
    """A control as the JSON document writes it: its fields, its states, and each interaction, its destination a
    reference to a screen."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> Control:
        """The control a record writes: a Story Demo control when the record's type names one."""
        demo = record.get("type") == StoryDemoControl._semantic_type_name
        control = (ux_map.story_demo_control_type if demo else cls)(record.get("name", f"Control {index}"), index)
        control.control_type, control.label = record.get("control_type", ""), record.get("label", "")
        control.bound_field, control.bound_property = record.get("bound_field", ""), record.get("bound_property", "")
        control.read_served(record)
        if demo:
            control.read_story_fields(record)
        control.read_states_and_interactions(record, ux_map)
        return control

    def read_states_and_interactions(self, record: dict[str, Any], ux_map: "JsonUxMap") -> None:
        """The states the record lists, and each interaction it writes, its destination the screen it names and its
        When→Then pair the steps it links (``pair``)."""
        self.states = list(record.get("states", []))
        self.read_interactions(record, ux_map)

    def as_record(self) -> dict[str, Any]:
        return _named({
            "control_type": self.control_type,
            "label": self.label,
            "bound_field": self.bound_field,
            "bound_property": self.bound_property,
            "states": list(self.states),
            **self.served_record(),
            "interactions": self.interactions_record(),
        }, self)


class JsonStoryDemoControl(StoryDemoControl, JsonControl):
    """A Story Demo control as the JSON document writes it: a control's record, with the input it fills and how it
    shows its items; the steps it runs are its interactions' pairs."""

    def read_story_fields(self, record: dict[str, Any]) -> None:
        """The input the record says this control fills, and how it shows its items."""
        self.set_input = record.get("set_input", "") or ""
        self.item_value = record.get("item_value", "") or ""
        self.item_label = record.get("item_label", "") or ""

    def as_record(self) -> dict[str, Any]:
        return {
            **super().as_record(),
            "set_input": self.set_input,
            "item_value": self.item_value,
            "item_label": self.item_label,
        }


class JsonRegion(JsonRecordNode, Region):
    """A region as the JSON document writes it: its name, its area, the view it draws when it names one, and each
    control's record."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> "JsonRegion":
        region = cls(record.get("name", f"Region {index}"), index)
        region.area = record.get("area", "")
        region.view = record.get("view", "")
        for control_index, control in enumerate(record.get("controls", [])):
            region.append_control(ux_map.control_type.from_record(control, control_index, ux_map))
        return region

    def as_record(self) -> dict[str, Any]:
        drawn = {"view": self.view} if self.view else {}
        return _named({"area": self.area, **drawn, "controls": [control.as_record() for control in self.controls]}, self)


class JsonScreen(JsonRecordNode, Screen, JsonServesStories):
    """A screen as the JSON document writes it: its fields, what it shows, and each region's record."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> "JsonScreen":
        """The screen a record writes, before any link to another screen is read."""
        screen = cls(record.get("name", f"Screen {index}"), index)
        screen.slug, screen.layout = record.get("slug", ""), record.get("layout", "")
        screen.description = record.get("description", "")
        return screen

    def read_record(self, record: dict[str, Any], ux_map: "JsonUxMap") -> None:
        """The rest of the screen's record, once every screen is on the map: the screen it is the chrome of, what it
        shows, and its regions."""
        self.chrome_of = ux_map.screen_referenced(record.get("chrome_of"))
        self.inactive_tabs = list(record.get("inactive_tabs", []))
        self.read_served(record)
        self.domain_terms = list(record.get("domain_terms", []))
        self.domain_concepts = list(record.get("domain_concepts", []))
        self.image = record.get("image", "")
        self.prototype = record.get("prototype", "")
        self.view = record.get("view", "")
        self.state = dict(record.get("state") or {})
        for index, region in enumerate(record.get("regions", [])):
            self.append_region(ux_map.region_type.from_record(region, index, ux_map))
        self.read_interactions(record, ux_map)

    def as_record(self) -> dict[str, Any]:
        return _named({
            "slug": self.slug,
            "layout": self.layout,
            "description": self.description,
            "chrome_of": screen_reference(self.chrome_of),
            "inactive_tabs": list(self.inactive_tabs),
            **self.served_record(),
            "domain_terms": list(self.domain_terms),
            "domain_concepts": list(self.domain_concepts),
            "image": self.image,
            "prototype": self.prototype,
            "view": self.view,
            "state": dict(self.state),
            "regions": [region.as_record() for region in self.regions],
            **({"interactions": self.interactions_record()} if len(self.interactions) else {}),
        }, self)


class JsonTransition(JsonRecordNode, Transition):
    """A transition as the JSON document writes it, each screen it joins a reference to that screen."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> "JsonTransition":
        transition = cls(record.get("name", f"Transition {index}"), index)
        transition.trigger, transition.nav_type = record.get("trigger", ""), record.get("nav_type", "action")
        return transition.joining(ux_map.screen_referenced(record.get("from_screen")), ux_map.screen_referenced(record.get("to_screen")))

    def as_record(self) -> dict[str, Any]:
        return _named({
            "from_screen": screen_reference(self.from_screen),
            "to_screen": screen_reference(self.to_screen),
            "trigger": self.trigger,
            "nav_type": self.nav_type,
        }, self)


class JsonContentType(JsonRecordNode, ContentType):
    """A content type as the JSON document writes it: its name, its hierarchy, and its key actions."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int) -> "JsonContentType":
        content_type = cls(record.get("name", f"ContentType {index}"), index)
        content_type.hierarchy = record.get("hierarchy", "")
        content_type.key_actions = list(record.get("key_actions", []))
        return content_type

    def as_record(self) -> dict[str, Any]:
        return _named({"hierarchy": self.hierarchy, "key_actions": list(self.key_actions)}, self)


class JsonNavComponent(JsonRecordNode, NavComponent):
    """A navigation component as the JSON document writes it, each destination a reference to that screen."""

    @classmethod
    def from_record(cls, record: dict[str, Any], index: int, ux_map: "JsonUxMap") -> "JsonNavComponent":
        nav = cls(record.get("name", f"Nav {index}"), index)
        nav.ux_type = record.get("ux_type", "")
        nav.destinations = [ux_map.screen_referenced(reference) for reference in record.get("destinations", [])]
        return nav

    def as_record(self) -> dict[str, Any]:
        return _named({"ux_type": self.ux_type, "destinations": [screen_reference(screen) for screen in self.destinations]}, self)


class JsonUxContext(JsonRecordNode, UxContext):
    """The map's context as the JSON document writes it: one record, the map's ``context``, of its name, notes and
    invariants. The knowledge graph places it on the whole document, as it places the map, so an edit of it reads the
    document and writes only the lines of the context's record the edit changed."""

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> "JsonUxContext":
        context = cls(record.get("name") or cls.DEFAULT_NAME)
        context.notes = list(record.get("notes", []))
        context.invariants = list(record.get("invariants", []))
        return context

    def as_record(self) -> dict[str, Any]:
        return _named({"notes": list(self.notes), "invariants": list(self.invariants)}, self)

    def _record_in(self, read: Any) -> Any:
        """Its record as read, the whole document read as a map, holds it: the map's context."""
        return read.context if isinstance(read, UxMap) else None


class JsonUxMap(JsonRecordNode, UxMap):
    document_suffixes = (".json",)
    not_a_map_failures = (json.JSONDecodeError,)

    context_type = JsonUxContext

    def stale_step_relinked(self, link: str, place: str) -> "JsonUxMap":
        """Relink link, a stale step link of the map kept as the knowledge graph's slice, to the step at place on the
        graph (``UxGraphSlice.stale_step_relinked``), and write the slice again from the graph; a map written nested
        keeps each step link as a path, so it keeps none stale (*OwnLinesNotWritten*)."""
        node = self._graph_node
        if not self._in_slice(self.change_file):
            raise OwnLinesNotWritten(self, "relink_stale_step")
        UxGraphSlice(node.practice.reading.graph).stale_step_relinked(self.change_file, link, place)
        self._placed_again(node)
        return self

    def reads_file(self, file: Path, text: str) -> bool:
        """A JSON file named as a UX map is, ``ux-map.json`` or ``ux.json``, that holds the nested map; a map kept as
        the knowledge graph's slice (``graph_slice.py``) is restored by the UX reading, and any other JSON file is
        something else."""
        return file.name in _MAP_FILE_NAMES and not _is_slice_text(text)
    screen_type = JsonScreen
    region_type = JsonRegion
    control_type = JsonControl
    story_demo_control_type = JsonStoryDemoControl
    transition_type = JsonTransition
    content_type_type = JsonContentType
    nav_component_type = JsonNavComponent
    interaction_type = JsonInteraction

    def parse(self, text: str | dict, file: str = "") -> UxMap:
        """A new map of this format read from a JSON document: its own fields, then each screen, each transition,
        content type, and navigation component reading its own record."""
        return type(self).from_document(self._document_of(text))

    @classmethod
    def from_document(cls, document: dict[str, Any]) -> "JsonUxMap":
        """A new map of this format read from a decoded JSON document: its own fields, then each screen, each
        transition, content type, and navigation component reading its own record."""
        ux_map = cls.create(name=document.get("name", "UxMap"))
        ux_map._read_record(document)
        return ux_map

    def _document_of(self, content: str | dict[str, Any]) -> dict[str, Any]:
        """The JSON document content holds: decoded from text, or the document itself."""
        return json.loads(content) if isinstance(content, str) else content

    def _read_record(self, document: dict[str, Any]) -> None:
        with self.batch_schema_sync():
            self.scope = document.get("scope", "")
            self.position_settings = list(document.get("position_settings", []))
            self.theme = document.get("theme", "")
            self.theme_tokens = document.get("theme_tokens", "")
            self.prototype_screen = dict(document.get("prototype_screen") or {})
            self.production_views = dict(document.get("production_views") or {})
            self.story_references = document.get("story_references", [])
            self.object_references = document.get("object_references", [])
            context = self.context_type.from_record(document.get("context") or {})
            self.context.name, self.context.notes, self.context.invariants = context.name, context.notes, context.invariants
            screens = document.get("screens", [])
            for index, record in enumerate(screens):
                self.append_screen(self.screen_type.from_record(record, index, self))
            for screen, record in zip(self.screens, screens):
                screen.read_record(record, self)
            for index, record in enumerate(document.get("transitions", [])):
                self.transitions.append(self.transition_type.from_record(record, index, self))
            for index, record in enumerate(document.get("content_types", [])):
                self.content_types.append(self.content_type_type.from_record(record, index))
            for index, record in enumerate(document.get("nav_components", [])):
                self.nav_components.append(self.nav_component_type.from_record(record, index, self))

    def screen_referenced(self, reference: Optional[dict[str, str]]) -> Optional[Screen]:
        """The screen a record's reference names by its path; none for a record that names none. A reference to a
        path no screen of the map is at, or one that names a screen by its name alone, is refused (*ScreenNotOnMap*)."""
        if not reference:
            return None
        if not reference.get("path"):
            raise ScreenNotOnMap(f"{reference.get('name', '')} (named without a path)")
        return self.screen_at(reference["path"])

    def render(self, canonical: UxMap, written: Written = Written()) -> str:
        """canonical in this format: copied into a map of this format, which writes itself. Written over a ux.json
        already there, the copy keeps from it what canonical's format leaves out (``UxMap.keep_left_out_by``), such as
        the theme and each screen's state a drawing does not show, so editing the map in a drawing and rendering it
        back loses none of them. What the file holds is the map the knowledge graph holds of it
        (``Written.model_written_over``)."""
        written_map = self.copy_of(canonical)
        if written.previous or written.held is not None:
            written_map.keep_left_out_by(canonical, written.model_written_over(self))
        return written_map.save()

    def save(self) -> str:
        """This map as ux.json's text."""
        return json.dumps(self.document(), indent=_INDENT) + "\n"

    def document(self) -> dict[str, Any]:
        """This map as the JSON document it reads back: each screen, transition, content type, and navigation
        component writes its own record."""
        return {
            "name": self.name,
            "scope": self.scope,
            "story_references": self.story_references.as_list(),
            "object_references": self.object_references.as_list(),
            "context": self.context.as_record(),
            "position_settings": list(self.position_settings),
            "theme": self.theme,
            **({"theme_tokens": self.theme_tokens} if self.theme_tokens else {}),
            "prototype_screen": dict(self.prototype_screen),
            "production_views": dict(self.production_views),
            "screens": [screen.as_record() for screen in self.screens],
            "transitions": [transition.as_record() for transition in self.transitions],
            "content_types": [content_type.as_record() for content_type in self.content_types],
            "nav_components": [nav.as_record() for nav in self.nav_components],
        }

    # Whether this format writes each record of the map on lines of its own, which an edit renders one record of
    # (*JsonRecordNode*); a page that carries the document in a comment writes them otherwise.

    def record_read(self, lines: list[str]) -> Optional[JsonRecordNode]:
        """The one record lines write, read alone as a whole read reads it, by the type it says it is (``record_kind``),
        each screen it refers to stood in for by its path (*RecordsRead*); the map itself for lines that write the whole
        document. None when lines write no record of the map."""
        text = "\n".join(lines).rstrip()
        try:
            record = json.loads(text.rstrip(","))
        except json.JSONDecodeError:
            return None
        if not isinstance(record, dict) or not lines:
            return None
        records = self.records_reading()
        read = records.node_of(record)
        if read is not None:
            read.records_read = records
            records.written_as(lines[0][: len(lines[0]) - len(lines[0].lstrip())], text.endswith(","))
        return read

    def document_line(self, lines: list[str]) -> int:
        """The line the document lines write opens on, where the map's own record starts: the first."""
        return 1

    def records_reading(self) -> RecordsRead:
        """The map a record of the document is read into alone, which writes it again as the document writes it."""
        return RecordsRead.create()

    def parts_drawn(self, lines: list[str]) -> list[tuple[int, int, list[str]]]:
        """Each part of the file lines write that is drawn from the document's records rather than being one, as the
        first and last line it is on and its lines drawn from the document lines now write: none, since a JSON document
        is only its records."""
        return []

    def record_kind(self, node_type: str) -> type[JsonRecordNode]:
        """The class this format writes a record of node_type as: the map's own node types (``screen_type``)."""
        kinds = {"UxMap": type(self), "Screen": self.screen_type, "Region": self.region_type, "Control": self.control_type,
                 "StoryDemoControl": self.story_demo_control_type, "Interaction": self.interaction_type, "Transition": self.transition_type,
                 "ContentType": self.content_type_type, "NavComponent": self.nav_component_type}
        return kinds[node_type]


class _ReferencedScreen(JsonScreen):
    """A screen a record read alone refers to, which the record names by its path alone: it stands for the screen at
    that path, so the record is written again naming the same path."""

    def __init__(self, path: str) -> None:
        super().__init__(path, 0)
        self.path_named = path

    @property
    def local_name(self) -> str:
        return self.path_named


class RecordsRead(JsonUxMap):
    """*RecordsRead* is the map one record of a JSON document is read into alone, by its own record's reading
    (``from_record``): each screen the record refers to is stood in for by its path (*_ReferencedScreen*), since the map
    around it is not read, and the record is rendered back at the indent and with the comma its lines wrote it with."""

    def __init__(self, name: str = "UxMap", sequential_order: int = 0, graph: Any = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.referenced: dict[str, _ReferencedScreen] = {}
        # The path on the knowledge graph of the map the record is in, which the paths of its screens start with.
        self.map_path = ""
        self._indent = ""
        self._comma = False

    def node_of(self, record: dict[str, Any]) -> Optional[JsonRecordNode]:
        """The node record writes, read as a whole read reads its kind; the map itself for the whole document, which
        names no type and refers to its own screens; none for a type no record of the map has."""
        if "type" not in record and "screens" in record:
            return JsonUxMap.from_document(record)
        readers: dict[str, Callable[[], Any]] = {
            "Screen": lambda: self._screen_read(record),
            "Region": lambda: self.region_type.from_record(record, 0, self),
            "Control": lambda: self.control_type.from_record(record, 0, self),
            "StoryDemoControl": lambda: self.control_type.from_record(record, 0, self),
            "Interaction": lambda: self.interaction_type.from_record(record, 0, self),
            "Transition": lambda: self.transition_type.from_record(record, 0, self),
            "ContentType": lambda: self.content_type_type.from_record(record, 0),
            "NavComponent": lambda: self.nav_component_type.from_record(record, 0, self),
        }
        reader = readers.get(str(record.get("type", "")))
        return reader() if reader is not None else None

    def _screen_read(self, record: dict[str, Any]) -> JsonScreen:
        screen = self.screen_type.from_record(record, 0, self)
        screen.read_record(record, self)
        return screen

    def written_as(self, indent: str, comma: bool) -> None:
        """Render the record at indent, the one its first line opens at, followed by a comma when its lines were."""
        self._indent, self._comma = indent, comma

    def screen_referenced(self, reference: Optional[dict[str, str]]) -> Optional[Screen]:
        """The screen at the path reference names, stood in for by that path; none for a record that names none. A
        reference that names no path is refused (*ScreenNotOnMap*), as a whole read refuses it."""
        if not reference:
            return None
        path = reference.get("path")
        if not path:
            raise ScreenNotOnMap(f"{reference.get('name', '')} (named without a path)")
        return self.referenced.setdefault(path, _ReferencedScreen(path))

    def path_on_map(self, screen: Screen) -> str:
        """The path on the knowledge graph of screen, one the record refers to by its path on the map."""
        return f"{self.map_path}/{screen.local_name}"

    def record_rendered(self, read: Any) -> list[str]:
        """read, a record this map read, written as a render of the whole document writes it, at the indent and with the
        comma its lines wrote it with."""
        document = read.document() if isinstance(read, JsonUxMap) else read.as_record()
        lines = [f"{self._indent}{line}" for line in json.dumps(document, indent=_INDENT).splitlines()]
        return [*lines[:-1], lines[-1] + ("," if self._comma else "")]
