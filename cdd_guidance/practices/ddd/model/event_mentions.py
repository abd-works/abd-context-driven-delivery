"""Where an event's old name is still written once the event is renamed or taken out: in the other documents that
describe the domain, such as the model of a context that reacts to it, in the types and calls a removal leaves, in a
person's sentences, and, when code declares the event, wherever the rename of a class looks (*NamesLeft*)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.moved_folder import lines_told
from cdd_guidance.practices.clean_engineering.model.names_left import NamesLeft
from harness.graph.practice_reading import context_documents

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model import OoadClass
    from harness.graph.graph import Node


class EventMentions:
    """*EventMentions* are the lines that name event, one of the graph's, by the name it has before the edit, which
    makes them before it writes a line; declared is the class code declares the event as, when one does."""

    def __init__(self, event: Node, declared: OoadClass | None) -> None:
        self._reading = event.practice.reading
        # The name as a word, or as the anchor of the event's card that a link opens.
        name = re.escape(event.name)
        self._named = re.compile(rf"(?<![\w$]){name}(?![\w$])|\(#{re.escape(event.name.lower())}(?=[-)])")
        self._left_in_code = NamesLeft(declared.references, declared.name, [declared.name], {}) if declared is not None else None

    def told(self) -> list[str]:
        """Once the edit is written, each file that still names it, with its lines and the first of them:
        `billing/.context/domain-model.md lines 10, 15: - OrderPlaced`."""
        found, answered = [], []
        for file in self._documents():
            lines = self._reading.lines_of(file)
            at = [number for number, line in enumerate(lines, 1) if self._named.search(line)]
            if at:
                found.append(f"{lines_told(file, at)}: {lines[at[0] - 1].strip()}")
                answered += [f"{file} line {number}: " for number in at]
        return [*found, *(self._left_in_code.told(answered) if self._left_in_code is not None else [])]

    def _documents(self) -> list[str]:
        """The documents that describe the domain, by their paths from the root."""
        root = self._reading.root
        held = (path for path in context_documents(root) if self._reading.describes_the_domain(path))
        return [path.relative_to(root.resolve()).as_posix() for path in held]
