"""An aggregate's own lines, as every DDD text format writes them: what it keeps true, its root line with what the root
is and the members under it, its arcs under `Integrations:`, and the events under `emits events:` and `consumes
events:`. A markdown map writes them under the aggregate's `###` heading, and a sketch inside the aggregate's fence, so
both read and write them through *AggregateLines*."""

from __future__ import annotations

from cdd_guidance.practices.ddd.model.building_blocks import plain_name
from cdd_guidance.practices.ddd.model.event_list import CONSUMES, EMITS, INTEGRATIONS, EventList, part_opened
from cdd_guidance.practices.ddd.model.nodes import Aggregate, Integration

_INTEGRATIONS = "Integrations:"


class AggregateLines:
    """The lines of one aggregate that are its own, read into it and written from it."""

    def __init__(self, aggregate: Aggregate) -> None:
        self._aggregate = aggregate

    def read(self, lines: list[str]) -> None:
        """Read the aggregate's own lines: the rule it keeps true, its root line with what the root is, the members
        under it, its integrations, and its events; then make its root card, when it holds cards, its root. An
        aggregate drawn as class cards has no root line, so each of its own lines says what it keeps true."""
        aggregate = self._aggregate
        root_line = ""
        described: list[str] = []
        members: list[str] = []
        index = 0
        while index < len(lines):
            part = part_opened(lines[index])
            if part == INTEGRATIONS:
                index = self._read_integrations(lines, index)
            elif part:
                index = aggregate.event_lists.setdefault(part, EventList(lines[index].rstrip())).read(lines, index)
            else:
                root_line = self._read_own_line(lines[index], members, described) or root_line
                index += 1
        aggregate.names_root = bool(root_line or members) or any(plain_name(line) == aggregate.name for line in lines if line.strip())
        root_name, _, root_says = root_line.partition(" - ")
        aggregate.description = "\n".join(described)
        listed = {part: each.names for part, each in aggregate.event_lists.items()}
        aggregate.consumed_events = listed.get(CONSUMES, [])
        aggregate.open_root(plain_name(root_name) or aggregate.name, members, listed.get(EMITS, []))
        aggregate.root.intent = root_says.strip()
        aggregate.take_root_card()
        aggregate.load_root()

    def _read_own_line(self, raw: str, members: list[str], described: list[str]) -> str:
        """Read one line that is neither an integration nor an event: a member under the root, or a line that says
        what the aggregate keeps true. Answers the line when it is the root's own, `Root - what it is`."""
        line = raw.strip()
        if " - " in line and not raw.startswith(" ") and not self._aggregate.classes:
            return raw
        if raw.startswith("  ") and line and not line.startswith("-"):
            members.append(raw.split("//", 1)[0].strip())
        elif self._says_what_it_keeps_true(raw):
            described.append(line)
        return ""

    def _says_what_it_keeps_true(self, raw: str) -> bool:
        """A line of the aggregate's own, at the margin, with words on it: neither a rule that parts sections nor the
        root named alone."""
        line = raw.strip()
        return bool(line) and not raw.startswith((" ", "\t")) and bool(line.strip("-")) and plain_name(line) != self._aggregate.name

    def _read_integrations(self, lines: list[str], index: int) -> int:
        # The arcs are the lines indented under `Integrations:`; the first line back at its indent ends them.
        heading_indent = _indent(lines[index])
        end = index + 1
        while end < len(lines) and (not lines[end].strip() or _indent(lines[end]) > heading_indent):
            end += 1
        self._aggregate.integrations.extend(Integration.read_arcs(lines[index + 1:end]))
        return end

    def integration_lines(self) -> list[str]:
        """The aggregate's arcs, the events its root emits, and the events it reacts to, under `Integrations:`,
        `emits events:`, and `consumes events:`."""
        events = [*self.emitted_lines(), *self.consumed_lines()]
        return [*self.arc_lines(), *events, *([""] if events else [])]

    def arc_lines(self) -> list[str]:
        """The aggregate's arcs under `Integrations:`; none for an aggregate with no arc."""
        arcs = self._aggregate.integrations
        return [_INTEGRATIONS, *(f"  {line}" for item in arcs for line in item.lines()), ""] if arcs else []

    def emitted_lines(self) -> list[str]:
        """The events its root emits under `emits events:`; none when it emits none. Of a document read for an edit, one
        the event map alone names is left there, so the edit writes no list the person did not."""
        aggregate = self._aggregate
        return self._listed(EMITS, [event.name for event in aggregate.events if event.is_listed or not aggregate.keeps_order])

    def consumed_lines(self) -> list[str]:
        """The events it reacts to under `consumes events:`; none when it reacts to none."""
        return self._listed(CONSUMES, self._aggregate.consumed_events)

    def _listed(self, part: str, names: list[str]) -> list[str]:
        """The list of names the aggregate writes for part, over the one its text wrote (*EventList*); set where that one
        was for an edit of the text, and from the margin for a whole render."""
        aggregate = self._aggregate
        lines = (aggregate.event_lists.get(part) or EventList.begun(part)).lines(names)
        inset = 0 if aggregate.keeps_order or not lines else _indent(lines[0])
        return [line[min(inset, _indent(line)):] for line in lines]


def _indent(raw: str) -> int:
    return len(raw) - len(raw.lstrip())
