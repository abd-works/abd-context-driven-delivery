"""The event map of a domain document, `## Event map`: each domain event, the aggregate that emits it and those that
react to it, as list entries or as the table `templates/tactics.md` writes. An entry joins its aggregates by the links
it writes to their headings. An edit of the document writes the section back as a person wrote it, but for what the edit
changed (card 593fe059c14b)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cdd_guidance.practices.ddd.model.building_blocks import plain_name
from cdd_guidance.practices.ddd.model.event_list import event_named

if TYPE_CHECKING:
    from cdd_guidance.practices.ddd.model.building_blocks import DomainEvent
    from cdd_guidance.practices.ddd.model.nodes import Aggregate

EVENT_MAP = "event map"
_HEADING = f"## {EVENT_MAP}"
_EVENT, _EMITTED, _CONSUMED = "event", "emitted by", "consumed by"
# A bar between two cells, but for one a cell writes as text.
_BAR = re.compile(r"(?<!\\)\|")
# An entry of a map written as a list, in any of markdown's bullets.
_LISTED = re.compile(r"\s*[-*+]\s+(?P<said>.+)")
# What a cell that names nobody writes.
_NOBODY = "—"
_NAMES_NOBODY = re.compile(r"[-–—]*|none|n/a", re.IGNORECASE)


class EventMapInWords(ValueError):
    """An edit changes what a line of the event map says, and that line names its event or an aggregate in words the map
    cannot follow; the refusal says what to write there."""


@dataclass
class _Entry:
    """One line of the section that names an event: where the section holds it, what it says, and, once the map has
    read it, the event it lists and how the map listed that event then."""

    at: int
    name: str
    emitted: str
    consumed: str
    event: "DomainEvent | None" = None
    as_read: str = ""

    @property
    def said(self) -> str:
        """The entry as a list writes it, which ``BoundedContextMap.wire_events`` reads."""
        return f"{self.name}: emitted by {self.emitted}; consumed by {self.consumed}"


class EventMapSection:
    """*EventMapSection* is the event map of the document lines hold, at file."""

    def __init__(self, lines: list[str], file: str = "") -> None:
        self._file = file
        headings = [at for at, line in enumerate(lines) if line.strip().startswith("## ")]
        starts = [at for at in headings if lines[at].strip()[3:].split("|", 1)[0].strip().lower() == EVENT_MAP]
        self._starts_at = starts[0] if starts else len(lines)
        self._lines = lines[self._starts_at:next((at for at in headings if at > self._starts_at), len(lines))]
        # Each column of its table the map reads, by the column's place; none for a map written as a list.
        self._columns: dict[str, int] = {}
        self._entries = self._read()
        # The name of each event and the aggregate that emits it, by the event's model object, and the name of each
        # aggregate with the anchor that opens its heading, as the document says them before an edit.
        self._events_read: dict[int, tuple[str, Aggregate | None]] = {}
        self._aggregates_read: list[tuple[Aggregate, str, str]] = []

    ## reading

    def _read(self) -> list[_Entry]:
        entries = []
        for at, line in enumerate(self._lines):
            if line.strip().startswith("|"):
                entries.extend(self._table_line(at, line))
            elif (listed := _LISTED.match(line)) is not None and ":" in line:
                name, _, rest = listed["said"].partition(":")
                emitted, _, consumed = rest.partition("consumed by")
                entries.append(_Entry(at, event_named(name), emitted.replace("emitted by", "").strip(" ;"), consumed.strip()))
        return entries

    def _table_line(self, at: int, line: str) -> list[_Entry]:
        """The entry line, one of the section's table, writes; none for its header, the rule under it, or a table that
        has no column for the event or the aggregate that emits it."""
        cells = [each.strip() for each in _BAR.split(line.strip())[1:]]
        if not self._columns:
            named = {plain_name(cell).lower(): place for place, cell in enumerate(cells)}
            self._columns = {column: named[column] for column in (_EVENT, _EMITTED, _CONSUMED) if column in named} if {_EVENT, _EMITTED} <= set(named) else {}
            return []
        if not any(re.sub(r"[-:]", "", cell) for cell in cells):
            return []
        said = {column: cells[place] if place < len(cells) else "" for column, place in self._columns.items()}
        name = event_named(said[_EVENT])
        consumed = said.get(_CONSUMED, "")
        return [_Entry(at, name, said[_EMITTED], "" if _NAMES_NOBODY.fullmatch(consumed) else consumed)] if name else []

    @property
    def entries(self) -> list[str]:
        """Each entry as a list writes it, for the map to join its aggregates by (``wire_events``)."""
        return [each.said for each in self._entries]

    def line_of(self, name: str) -> int | None:
        """The line of the document that lists the event called name; none when the section lists none."""
        return next((self._number(each) for each in self._entries if each.name == name), None)

    def _number(self, entry: _Entry) -> int:
        return self._starts_at + entry.at + 1

    def joined(self, events: "list[DomainEvent | None]", aggregates: "list[Aggregate]") -> None:
        """Have each entry hold the event it lists, of events, one for each of them in their order, none for an entry
        that opens no heading; a second entry of one event holds none. Hold how the map says each event of
        aggregates now, before an edit."""
        held: set[int] = set()
        for entry, event in zip(self._entries, events):
            if event is not None and id(event) not in held:
                held.add(id(event))
                entry.event, entry.as_read = event, event.map_entry()
        self._events_read = {id(event): (event.name, event.producer) for aggregate in aggregates for event in aggregate.events}
        self._aggregates_read = [(aggregate, aggregate.name, aggregate.anchor) for aggregate in aggregates]

    ## what an edit changed

    def reacting_by_name(self, events: "list[DomainEvent]", aggregates: "list[Aggregate]") -> None:
        """In a document with no event map, where only `consumes events:` says who reacts, have each event whose name no
        other has hold the aggregates that list it, so the map an edit begins says no less than the document does."""
        if self._lines:
            return
        names = [event.name for event in events]
        for event in events:
            if names.count(event.name) == 1 and not event.consumers:
                event.consumers = [each for each in aggregates if event.name in each.consumed_events]

    def lines(self, events: "list[DomainEvent]", aggregates: "list[Aggregate]") -> list[str]:
        """The section as the document is to write it once its aggregates emit events: each entry the edit did not
        change as the person wrote it, each it changed written again, and an entry for each event it added or first
        gave a consumer. A document with no event map gets one with its first event, or with the first consumer an edit
        gives an event. Refused when the edit changes what a line that the map cannot follow says
        (*EventMapInWords*)."""
        emitted = {id(event) for event in events}
        self._refuse_words(events, aggregates)
        listed = {id(entry.event) for entry in self._entries}
        added = [event for event in events if id(event) not in listed and (id(event) not in self._events_read or event.consumers)]
        if not self._lines:
            begun = added if any(event.consumers for event in added) or not self._events_read else []
            return [_HEADING, "", *(f"- {event.map_entry()}" for event in (events if begun else [])), ""] if begun else []
        written = {entry.at: self._written(entry) if id(entry.event) in emitted else None for entry in self._entries if entry.event is not None}
        lines = [written.get(at, line) for at, line in enumerate(self._lines)]
        last = max((entry.at for entry in self._entries), default=self._last_of_table)
        below = lines[last + 1:]
        kept = [line for line in lines[:last + 1] if line is not None]
        while kept and not below and not kept[-1].strip():
            kept.pop()
        new = [self._new_line(event) for event in added]
        if not new and not self._columns and not any(line.strip() for line in [*kept[1:], *below]):
            return []
        return [*kept, *new, *below, *([""] if not (below and not below[-1].strip()) else [])]

    def refuse_reaction(self, name: str, reacting: "Aggregate") -> None:
        """Refuse to take reacting out of those that react to the event called name (*EventMapInWords*) when the document
        says in words alone that it does: an entry of the event names it without a link, or it lists the event under
        `consumes events:` and no entry names it."""
        entries = [entry for entry in self._entries if entry.name == name]
        for entry in entries:
            if any("](#" not in each and plain_name(each) in self._names_of(reacting, reacting.name) for each in entry.consumed.split(",")):
                raise EventMapInWords(self._told(entry, reacting.name))
        if name in reacting.consumed_events:
            where = f"{self._file} line {self._number(entries[0])} does not name {reacting.name} under consumed by" if entries else f"{self._file} has no event map entry for {name}"
            raise EventMapInWords(f"{where}, and `consumes events:` of {reacting.name} names the event in words alone, so no link leads from {name} to {reacting.name}. Link it with domain-event.link first, which writes the entry, or take the event out of that list in the document")

    @staticmethod
    def _names_of(aggregate: "Aggregate", name: str) -> tuple[str, str]:
        """What words may call aggregate, whose name the document says: that name, or its root's."""
        return name, aggregate.root.name if aggregate.root is not None else name

    @property
    def _last_of_table(self) -> int:
        return max((at for at, line in enumerate(self._lines) if line.strip().startswith("|")), default=len(self._lines) - 1)

    def _refuse_words(self, events: "list[DomainEvent]", aggregates: "list[Aggregate]") -> None:
        """Refuse an edit (*EventMapInWords*) that changes an event, or the name of an aggregate, that a line of the
        section says in words: what that line then says would be out of date, with nothing to tell."""
        now = {id(event): event for event in events}
        changed = {name for key, (name, producer) in self._events_read.items() if key not in now or (now[key].name, now[key].producer) != (name, producer) or now[key].consumers}
        named = {id(each): each.name for each in aggregates}
        renamed = {name for each, name, _anchor in self._aggregates_read if named.get(id(each)) != name}
        for entry in self._entries:
            words = [each for each in (entry.emitted, *entry.consumed.split(",")) if plain_name(each) in renamed and "](#" not in each]
            if words or (entry.event is None and entry.name in changed):
                raise EventMapInWords(self._told(entry, words[0].strip() if words else ""))

    def _told(self, entry: _Entry, words: str = "") -> str:
        """Why an edit of what entry says is refused, and the line to write in its place."""
        unjoined = words or plain_name(entry.emitted) or entry.name
        place = f"{self._file} line {self._number(entry)}"
        return f"{place} names {unjoined} in words, which lead to no heading, so this edit cannot keep the event map true. Write that line as `{self.linked(entry)}`, then make the edit again"

    def linked(self, entry: _Entry) -> str:
        """entry's line with each aggregate it names in words named by a link to its heading."""

        def link(written: str) -> str:
            named = [] if "](#" in written else [(name, anchor) for each, name, anchor in self._aggregates_read if plain_name(written) in self._names_of(each, name)]
            return f"[{named[0][0]}](#{named[0][1]})" if len(named) == 1 else written.strip()

        emitted = link(entry.emitted)
        consumed = ", ".join(link(each) for each in entry.consumed.split(",")) if entry.consumed else ""
        if not self._columns:
            return f"- {entry.name}: emitted by {emitted}{f'; consumed by {consumed}' if consumed else ''}"
        return self._with_cells(self._lines[entry.at], {_EMITTED: emitted, _CONSUMED: consumed or _NOBODY}).strip()

    ## writing

    def _written(self, entry: _Entry) -> str:
        """entry's line as it now says its event: the line itself while the edit did not change what it says, else with
        its name, its aggregate or the consumers the edit changed written again, every other word as it was."""
        line, event = self._lines[entry.at], entry.event
        now = event.map_entry()
        if now == entry.as_read:
            return line
        was, said = _parts(entry.as_read), _parts(now)
        consumed = self._consumers_written(entry, was[_CONSUMED], said[_CONSUMED])
        if not self._columns:
            named = line.replace(was[_EVENT], said[_EVENT], 1).replace(was[_EMITTED], said[_EMITTED], 1) if was[_EMITTED] else line.replace(was[_EVENT], said[_EVENT], 1)
            if said[_CONSUMED] == was[_CONSUMED]:
                return named
            above, _, _ = named.partition("consumed by")
            return f"{above.rstrip(' ;')}; consumed by {consumed}" if consumed else above.rstrip(" ;")
        cells = {column: self._cell(line, column).replace(was[column], said[column]) for column in (_EVENT, _EMITTED) if said[column] != was[column]}
        if said[_CONSUMED] != was[_CONSUMED] and _CONSUMED in self._columns:
            cells[_CONSUMED] = consumed or _NOBODY
        return self._with_cells(line, cells)

    @staticmethod
    def _consumers_written(entry: _Entry, was: str, now: str) -> str:
        """Who reacts to entry's event now, each the edit kept as the person wrote it there, with the words beside it."""
        before, after = was.split(", ") if was else [], now.split(", ") if now else []
        written = [each.strip() for each in entry.consumed.split(",") if each.strip()]
        if len(written) != len(before):
            return now
        if len(before) == len(after):
            return ", ".join(held.replace(old, new) if old in held else held if old == new else new for held, old, new in zip(written, before, after))
        return ", ".join(written[before.index(each)] if each in before else each for each in after)

    def _new_line(self, event: "DomainEvent") -> str:
        """The line that lists event, in the shape of the section."""
        if not self._columns:
            return f"- {event.map_entry()}"
        header = next(line for line in self._lines if line.strip().startswith("|"))
        said = _parts(event.map_entry())
        cells = [""] * (len(_BAR.split(header.strip())) - 2)
        for column, place in self._columns.items():
            cells[place] = said[column] or _NOBODY
        return f"| {' | '.join(cells)} |"

    def _cell(self, line: str, column: str) -> str:
        parts = _BAR.split(line)
        place = self._columns[column] + 1
        return parts[place].strip() if place < len(parts) else ""

    def _with_cells(self, line: str, cells: dict[str, str]) -> str:
        """line, one of the table's, with each of cells in its column and every other cell as it is."""
        parts = _BAR.split(line)
        for column, said in cells.items():
            place = self._columns[column] + 1
            if place < len(parts):
                parts[place] = f" {said} "
        return "|".join(parts)


def _parts(entry: str) -> dict[str, str]:
    """What entry, an event as a list writes it, says under each column of the table."""
    name, _, rest = entry.partition(": emitted by ")
    emitted, _, consumed = rest.partition("; consumed by ")
    return {_EVENT: name, _EMITTED: emitted, _CONSUMED: consumed}
