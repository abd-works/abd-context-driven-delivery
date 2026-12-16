"""What a practice reads of the practices it reads after, when a refresh reads it again only because one of them was read
again: the declaration a refresh weighs to leave the practice as it is (card 2f5349326f11)."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.rule_reach import ChangeSoFar


class EarlierReads:
    """What a practice reads of one practice it reads after (``PracticeReading.reads_after``), when a refresh reads it
    again only because that practice was read again: the facts of its nodes, the kinds of its edges whose ends it reads,
    the kinds of its edges whose facts it reads, and the kinds of file whose nodes' lines it reads, each by the suffix of
    the file. Every practice reads the files, names, types and identities of the nodes it reads, which a node read again
    under the same identity keeps. Such a practice is left as it is when the refresh changed none of what it reads there:
    a comment or a statement added to a code file moves the lines of every member below it and changes their bodies, and
    reading Stories again for that linked every step as it was, most of a second (card 2f5349326f11).

    ``EarlierReads.every()`` declares that the practice may read anything there; a practice that declares nothing for
    an earlier practice is read again whenever that practice changed at all. ``earlier_reads_heavy_spec`` records what
    each practice reads while a refresh reads it again this way, and fails on anything it reads that its declaration
    leaves out."""

    def __init__(
        self,
        facts: frozenset[str] | None = frozenset(),
        edge_kinds: frozenset[str] | None = frozenset(),
        edge_fact_kinds: frozenset[str] | None = frozenset(),
        lines_in: frozenset[str] | None = frozenset(),
    ) -> None:
        # Each is the set of what it reads, or none for all of it.
        self.facts = facts
        self.edge_kinds = edge_kinds
        self.edge_fact_kinds = edge_fact_kinds
        self.lines_in = lines_in

    @classmethod
    def every(cls) -> EarlierReads:
        """What a practice reads when it may read every fact, edge and line of the practice it reads after."""
        return cls(None, None, None, None)

    def changed_by(self, change: ChangeSoFar, unread_facts: frozenset[str]) -> bool:
        """Whether change, what a refresh changed so far in the earlier practice, reaches what this declares: a node of it
        came or went, its edges are not known, an edge of a kind read came or went between other nodes or changed its
        facts where they are read, a fact read changed, or a node moved lines in a kind of file whose lines are read.
        The facts in unread_facts, such as those the graph's overlays write again once every practice has read, are
        never counted."""
        if change.types or change.joined_kinds is None or change.edge_kinds is None:
            return True
        if _meets(self.edge_kinds, change.joined_kinds) or _meets(self.edge_fact_kinds, change.edge_kinds):
            return True
        if _meets(self.facts, change.facts - unread_facts):
            return True
        return any(self._reads_lines_of(now.source.file) for before, now in change.pairs if _moved(before, now))

    def reads_any(self, facts: frozenset[str]) -> bool:
        """Whether this declares reading one of facts."""
        return _meets(self.facts, set(facts))

    def _reads_lines_of(self, file: str | None) -> bool:
        if self.lines_in is None:
            return True
        return PurePosixPath(str(file or "")).suffix in self.lines_in


def _meets(declared: frozenset[str] | None, changed: set[str]) -> bool:
    """Whether a declared set, none for every name, holds one of changed."""
    if not changed:
        return False
    return declared is None or bool(declared & changed)


def _moved(before, now) -> bool:
    """Whether a node read again sits at other lines, or in another file, than the node it replaces."""
    held, read = before.source, now.source
    return (held.file, held.start_line, held.end_line) != (read.file, read.start_line, read.end_line)
