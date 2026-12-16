"""Markdown channel: `## Context | owner` sections, `### Aggregate` sections under them, then the event map.

The map reads into and writes from the base nodes every format shares. *ContextSection* reads and writes a context's
section, and *AggregateSection* an aggregate's, so a map read from any format writes as markdown."""

from __future__ import annotations

import re

from cdd_guidance.practices.sketch_document.discovery_document import DiscoveryDocument
from cdd_guidance.practices.ddd.model.aggregate_lines import AggregateLines
from cdd_guidance.practices.ddd.model.building_blocks import DomainClass, owner_from, plain_name
from cdd_guidance.practices.ddd.model.card_node_lines import leaves_card
from cdd_guidance.practices.ddd.model.event_list import CONSUMES, EMITS, INTEGRATIONS, part_opened
from cdd_guidance.practices.ddd.model.markdown.class_cards import CARD, CardSection, card_in_root, cards_of
from cdd_guidance.practices.ddd.model.markdown.event_map import EVENT_MAP, EventMapSection
from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext, BoundedContextMap
from cdd_guidance.practices.ddd.model.markdown.replaced_document import ReplacedDocument
from harness.guidance.practice_formats import Written
from harness.markdown.markdown import HeadingSection, MarkdownText, heading_anchor

# The `##` sections a map holds that are no context: the event map, and the template's explanation of the map's format.
_NOT_CONTEXTS = (EVENT_MAP, "map format")
# The map's own heading, which names it.
_TITLE = "# "
_CONTEXT = "## "
_AGGREGATE = "### "
_NOTE = "> "
# The rule a document may write between its contexts.
_RULE = "---"
_MODULE = "**Module:**"
# The line a nested context writes under its heading: the context it is part of, as a link to that context's heading.
_PART_OF = "**Part of:**"
# `*Group*`: the heading a sketch grouped the following aggregates under.
_GROUP = re.compile(r"^\*([^*].*?)\*$")


# The part of an aggregate's section that holds its cards, beside its arcs and its events.
_CARDS = "cards"
_EVENT_LISTS = (EMITS, CONSUMES)


def _parts_in_order(lines: list[str]) -> list[str]:
    """The parts of an aggregate's section in the order lines write them, as a person may write its arcs above its
    cards."""
    found = (_CARDS if line.strip().startswith(CARD.strip()) else part_opened(line) for line in lines)
    return [part for part in dict.fromkeys(found) if part]


class AggregateSection:
    """An aggregate's `###` section: what it keeps true, then its `####` cards at model fidelity or its root line and
    members at bounded-context fidelity, then its arcs and events."""

    def __init__(self, aggregate: Aggregate) -> None:
        self._aggregate = aggregate

    def read(self, lines: list[str]) -> None:
        """Read the lines under the aggregate's heading: each `####` card section, then its own lines."""
        self._aggregate.parts_order = _parts_in_order(lines)
        sections, own_lines = self._split_cards(lines)
        self._aggregate.classes.extend(card for section in sections for card in cards_of(section))
        AggregateLines(self._aggregate).read(own_lines)

    def _split_cards(self, lines: list[str]) -> tuple[list[list[str]], list[str]]:
        """Separate this aggregate's `####` card sections from its own lines: its root line, integrations, events."""
        cards: list[list[str]] = []
        rest: list[str] = []
        current: list[str] | None = None
        for raw in lines:
            line = raw.strip()
            if line.startswith(CARD):
                current = [raw]
                cards.append(current)
                continue
            if current is not None and (leaves_card(raw) or raw.startswith(_AGGREGATE)):
                current = None
            if current is None:
                rest.append(raw)
            else:
                current.append(raw)
        return cards, rest

    def lines(self) -> list[str]:
        aggregate = self._aggregate
        written = [f"{_AGGREGATE}{aggregate.name}", ""]
        if aggregate.description:
            written.extend([*aggregate.description.split("\n"), ""])
        own = AggregateLines(aggregate)
        parts = {_CARDS: self._root_lines(), INTEGRATIONS: own.arc_lines(), EMITS: own.emitted_lines(), CONSUMES: own.consumed_lines()}
        # An edit writes each list apart from what follows it, as a person does, so an event added to a list stays in it.
        in_order = aggregate.parts_written(list(parts))
        for part, following in zip(in_order, [*in_order[1:], ""]):
            written.extend(parts[part])
            if parts[part] and written[-1] and (aggregate.keeps_order or following not in _EVENT_LISTS):
                written.append("")
        if (parts[EMITS] or parts[CONSUMES]) and written[-1]:
            written.append("")
        return written

    def _root_lines(self) -> list[str]:
        """The aggregate's `####` cards; its root line and the members under it when it holds no card."""
        aggregate = self._aggregate
        if aggregate.classes:
            return [line for card in aggregate.cards_written for line in CardSection(card).lines()]
        root = aggregate.root
        if root is None or (aggregate.keeps_order and not aggregate.names_root):
            return []
        held = [f"  {item.name}" for item in [*root.operations, *root.invariant_objects]]
        return [f"{root.name} - {root.intent}" if root.intent else root.name, *held, ""]


class ContextSection:
    """A context's `## Context | owner` section: the context it is part of, what it is, its `> ` notes, its module, the
    `*Group*` headings that group its aggregates with their notes, and each aggregate's section, then the section of
    each context nested in it. Every context is headed `##`, so a nested one says which context holds it by a link to
    that context's heading, `**Part of:** [Sales](#sales--custom)`."""

    def __init__(self, context: BoundedContext) -> None:
        self._context = context

    def read(self, lines: list[str]) -> None:
        """Read this context's own lines: its notes, its module, the headings that group its aggregates, and each
        aggregate, which reads its own section."""
        index = 0
        group: str | None = None
        while index < len(lines):
            line = lines[index].strip()
            if line.startswith(_AGGREGATE):
                index = self._read_aggregate(lines, index, group)
                continue
            group = self._read_context_line(line, group)
            index += 1

    def _read_context_line(self, line: str, group: str | None) -> str | None:
        """Read a line above the context's aggregates: a note, the module, a group heading, or a line that says what
        the context is. Returns the group in force."""
        context = self._context
        grouped = _GROUP.match(line)
        if grouped:
            return grouped.group(1)
        if line.startswith(_MODULE):
            context.module_name = line[len(_MODULE):].strip().strip("`")
        elif line.startswith(_PART_OF):
            context.part_of = line[len(_PART_OF):].strip()
        elif line.startswith(_NOTE):
            context.keep_note(line[len(_NOTE):].strip(), group)
        elif line.strip("-"):
            context.description = f"{context.description}\n{line}".strip()
        return group

    def _read_aggregate(self, lines: list[str], start: int, group: str | None) -> int:
        """The aggregate whose heading is at start, reading its own section; returns the line after the section."""
        context = self._context
        aggregate = context.aggregate_type(plain_name(lines[start].strip()[len(_AGGREGATE):]), len(context.aggregates) + 1)
        aggregate.group = group
        aggregate.heading_line = context.heading_line + 1 + start if context.heading_line else 0
        after = self._aggregate_end(lines, start)
        context.append_aggregate(aggregate)
        AggregateSection(aggregate).read(lines[start + 1:after])
        return after

    def _aggregate_end(self, lines: list[str], start: int) -> int:
        """An aggregate's section ends at the next aggregate heading or group heading."""
        after = start + 1
        while after < len(lines) and not (lines[after].strip().startswith(_AGGREGATE) or self._heads_group(lines, after)):
            after += 1
        return after

    @staticmethod
    def _heads_group(lines: list[str], at: int) -> bool:
        """Whether the line at at is a `*Group*` heading: a line in italics that the next aggregate heading follows, with
        only the group's `> ` notes between. Any other line in italics, such as the rule a class's summary states, stays
        in the section it is written in."""
        if not _GROUP.match(lines[at].strip()):
            return False
        following = next((line.strip() for line in lines[at + 1:] if line.strip() and not line.strip().startswith(_NOTE.strip())), "")
        return following.startswith(_AGGREGATE)

    def lines(self) -> list[str]:
        context = self._context
        written = [f"{_CONTEXT}{context.label}", ""]
        part_of = context.parent.heading_link if isinstance(context.parent, BoundedContext) else context.part_of
        if part_of:
            written.extend([f"{_PART_OF} {part_of}", ""])
        if context.description:
            written.extend([*context.description.split("\n"), ""])
        written.extend(_quoted(context.notes))
        if context.module_name:
            written.append(f"{_MODULE} `{context.module_name}`")
            written.extend(_quoted(context.module_notes))
            written.append("")
        last_group: str | None = None
        for aggregate in context.aggregates:
            if aggregate.group and aggregate.group != last_group:
                last_group = aggregate.group
                written.extend(self._group_lines(aggregate.group))
            written.extend(AggregateSection(aggregate).lines())
        for nested in context.contexts:
            written.extend(ContextSection(nested).lines())
        return written

    def _group_lines(self, group: str) -> list[str]:
        notes = self._context.group_notes.get(group, [])
        if not notes:
            return []
        return [f"*{group}*"] + _quoted(notes) + [""]


def _quoted(notes: list[str]) -> list[str]:
    written = [f"{_NOTE}{text.strip()}" for text in notes if text.strip()]
    return written + [""] if written else []


class MarkdownBoundedContextMap(BoundedContextMap):
    """The `markdown` format: `## Context | owner` headings, `### Aggregate` sections under them, then the event map."""

    writes_cards_on_own_lines = True

    def __init__(self) -> None:
        super().__init__()
        # The lines of the text being parsed, and the line the next context is looked for from.
        self._lines: list[str] = []
        self._index = 0
        # The event map the text writes.
        self.event_map = EventMapSection([])
        # Whether the map writes its event map as the text does, for an edit, or as a whole render does.
        self._keeps_event_map = False

    def _read_context_at(self, start: int) -> BoundedContext:
        """The context whose `## Context | owner` heading is at start, holding the lines up to the next heading."""
        heading = self._lines[start].strip()[len(_CONTEXT):]
        context = self.bounded_context_type(plain_name(heading), len(self.contexts) + 1)
        context.owner = owner_from(heading)
        context.heading_line = start + 1
        end = self._next_heading_after(start)
        ContextSection(context).read(self._lines[start + 1:end])
        self._index = end
        return context

    def parse(self, text: str, file: str = "") -> "MarkdownBoundedContextMap":
        """Read the text's contexts into this map, each nested one under the context it says it is part of, and return
        it."""
        self._read_text(text)
        self._nest_contexts()
        return self

    def parse_as_written(self, text: str, file: str = "") -> "MarkdownBoundedContextMap":
        """Read the text's contexts into this map as an edit of the text, the one at file, needs them, and return it:
        every context in the order the text heads them, each nested one by its own line, the parts of each aggregate in
        the order they are written, and the event map as it is written (*EventMapSection*), so the map renders each line
        where the text holds it."""
        self._read_text(text, file)
        self._keeps_event_map = True
        for aggregate in self.every_aggregate:
            aggregate.keeps_order = True
            for card in aggregate.classes:
                card.keeps_constructors = True
        return self

    def _read_text(self, text: str, file: str = "") -> None:
        self.contexts = []
        self._lines = text.splitlines()
        self._index = 0
        self._read_title()
        self._read_contexts()
        self._hold_links(text)
        self.event_map = EventMapSection(self._lines, file)
        self.event_map.joined(self.wire_events(self.event_map.entries), self.every_aggregate)

    def _hold_links(self, text: str) -> None:
        """Know each context and aggregate by the anchor of its heading in text, numbered when another heading before it
        has its words, and have each link hold the one whose heading it opens."""
        at_line = {section.start_line: section.anchor for section in MarkdownText(text).sections()}
        for each in [*self.every_context, *self.every_aggregate]:
            anchor = at_line.get(each.heading_line, "")
            each.numbered_anchor = _numbered(anchor, self._lines[each.heading_line - 1].strip().lstrip("#"))
        self.links_held()

    def _read_title(self) -> None:
        """The map's own name from its `# ` heading, the lines above it, and the lines between it and the first `## `
        heading, which say what the map is of; none of them for a text with no title."""
        title_at = next((index for index, line in enumerate(self._lines) if line.strip().startswith(_TITLE)), None)
        self.title, self.opening, self.description = "", [], []
        if title_at is None:
            return
        self.title = self._lines[title_at].strip()[len(_TITLE):].strip()
        below = self._lines[title_at + 1:]
        first_heading = next((index for index, line in enumerate(below) if line.strip().startswith(_CONTEXT)), len(below))
        self.opening = self._without_blank_ends(self._lines[:title_at])
        self.description = self._without_blank_ends(below[:first_heading])

    def _without_blank_ends(self, lines: list[str]) -> list[str]:
        return "\n".join(lines).strip("\n").splitlines() if any(line.strip() for line in lines) else []

    @property
    def holds_classes_only(self) -> bool:
        """A markdown text that names no aggregate is a plain class model, which Clean Engineering's markdown reads."""
        return not self.every_aggregate

    def section_read(self, lines: list[str]) -> BoundedContext | Aggregate | None:
        """The one node lines, its section, write, read as a read of the whole document reads it: an aggregate under its
        `###` heading (*AggregateSection*), a context under its `## Context | owner` heading with every aggregate under
        it (*ContextSection*); none when the first line heads neither."""
        first = lines[0].strip() if lines else ""
        if first.startswith(_AGGREGATE):
            aggregate = BoundedContext.aggregate_type(plain_name(first[len(_AGGREGATE):]), 1)
            AggregateSection(aggregate).read(lines[1:])
            return aggregate
        if not first.startswith(_CONTEXT):
            return None
        self.contexts, self._lines = [], lines
        return self._read_context_at(0)

    def card_read(self, lines: list[str]) -> DomainClass | None:
        """The building block its card, lines, writes, a `####` card or a repository inside its root's, read as a read of
        the whole document reads each card under an aggregate (``cards_of``, ``card_in_root``); none when the first line
        heads no card. An edit renders it again over those lines, so it keeps a constructor's line a person wrote and the
        order of the rules and calls under each member."""
        if not lines:
            return None
        card = cards_of(lines)[0] if lines[0].startswith(CARD) else card_in_root(lines)
        if card is not None:
            card.keeps_constructors = True
        return card

    def card_rendered(self, card: DomainClass) -> list[str]:
        """card's `####` section as a whole render of the document writes it (*CardSection*)."""
        return CardSection(card).lines()

    def section_rendered(self, node: BoundedContext | Aggregate) -> list[str]:
        """node's section as a whole render of the document writes it."""
        return AggregateSection(node).lines() if isinstance(node, Aggregate) else ContextSection(node).lines()

    def render(self, canonical: BoundedContextMap, written: Written = Written()) -> str:
        """canonical as markdown; under the header of the sketch it came from when the previous text is a sketch. A map
        read from a drawing first takes, from the markdown file it is written over, the words a drawing does not
        hold."""
        source = canonical
        previous = written.previous
        from_sketch = bool(previous) and "## domain driven design:" in previous.lower()
        if previous and not from_sketch and not source.holds_document_words:
            ReplacedDocument(MarkdownBoundedContextMap().parse(previous), source).give_its_words()
        body = self._text(source)
        return self._wrap_bounded_context_document(body, previous) if from_sketch else body

    def save(self) -> str:
        return self._text(self)

    def _text(self, source: BoundedContextMap) -> str:
        """source as markdown, each of its links opening the heading of what it names, whose anchor is numbered when a
        heading written before it has its words."""
        text = self._written(source)
        return self._written(source) if source.anchored(_numbered_in(text, source)) else text

    def _written(self, source: BoundedContextMap) -> str:
        """source as its anchors stand: what it writes round its title, each context's own lines, then the event map."""
        heading = source.title or ("Domain Model" if source.has_class_cards else "Bounded Context Map")
        lines = [*source.opening, ""] if source.opening else []
        lines.extend([f"{_TITLE}{heading}", ""])
        if source.description:
            lines.extend([*source.description, ""])
        for index, context in enumerate(source.contexts):
            if index and source.rules_between_contexts:
                lines.extend([_RULE, ""])
            lines.extend(ContextSection(context).lines())
        lines.extend(self._event_map_lines(source))
        return "\n".join(lines)

    def _event_map_lines(self, source: BoundedContextMap) -> list[str]:
        """The event map's section of source, each domain event its aggregates emit; none when they emit none. A map
        read for an edit writes the section its text holds (*EventMapSection*)."""
        events = [event for aggregate in source.every_aggregate for event in aggregate.events]
        if isinstance(source, MarkdownBoundedContextMap) and source._keeps_event_map:
            return source.event_map.lines(events, source.every_aggregate)
        return EventMapSection([]).lines(events, source.every_aggregate)

    def _wrap_bounded_context_document(self, body: str, sketch: str) -> str:
        document = DiscoveryDocument("bounded-context-map", "Bounded Context Map", sketch)
        return "\n".join(document.lines(body.removeprefix("# Bounded Context Map\n\n")))

    def _next_context_at(self) -> int | None:
        index = self._index
        while index < len(self._lines):
            line = self._lines[index].strip()
            if line.startswith(_CONTEXT) and not line.startswith(_AGGREGATE):
                title = line[len(_CONTEXT):].split("|", 1)[0].strip().lower()
                if title not in _NOT_CONTEXTS:
                    return index
            index += 1
        return None

    def _next_heading_after(self, start: int) -> int:
        index = start + 1
        while index < len(self._lines):
            line = self._lines[index].strip()
            if line.startswith(_CONTEXT) and not line.startswith(_AGGREGATE):
                return index
            index += 1
        return len(self._lines)

    def _read_contexts(self) -> None:
        """Read each context heading after the last one read."""
        start = self._next_context_at()
        while start is not None:
            if self.contexts and self._ruled_above(start):
                self.rules_between_contexts = True
            self.contexts.append(self._read_context_at(start))
            start = self._next_context_at()

    def _nest_contexts(self) -> None:
        """Put each context that says it is part of another under the context whose heading its link opens, in the order
        the document heads them; one whose link opens no other context's heading, or a context nested in it, stays where
        it is."""
        for context in [each for each in self.contexts if each.part_of]:
            holder = self.holder_of(context)
            if holder is None or holder in context.every_context:
                continue
            self.contexts.remove(context)
            holder.append_context(context)

    def _ruled_above(self, start: int) -> bool:
        """Whether the last line above the heading at start that is not blank is a ``---`` rule."""
        above = next((line.strip() for line in reversed(self._lines[:start]) if line.strip()), "")
        return above == _RULE


def _numbered(anchor: str, heading: str) -> str:
    """anchor, the one a document gives heading, when it is numbered; else nothing."""
    return anchor if anchor != heading_anchor(heading) else ""


def _numbered_in(text: str, described: BoundedContextMap) -> dict[int, str]:
    """The numbered anchor of each context and aggregate of described whose heading in text, its render, has one, by its
    model object. A render heads them in the map's own order."""
    lines, sections = text.splitlines(), MarkdownText(text).sections()
    found: dict[int, str] = {}
    for mark, headed in ((_CONTEXT, described.every_context), (_AGGREGATE, described.every_aggregate)):
        for each, section in zip(headed, (section for section in sections if _heads(lines, section, mark))):
            if anchor := _numbered(section.anchor, lines[section.start_line - 1].lstrip("#")):
                found[id(each)] = anchor
    return found


def _heads(lines: list[str], section: HeadingSection, mark: str) -> bool:
    """Whether section's heading is one of mark that heads a context or an aggregate."""
    line = lines[section.start_line - 1]
    return line.startswith(mark) and (mark != _CONTEXT or line[len(mark):].split("|", 1)[0].strip().lower() not in _NOT_CONTEXTS)
