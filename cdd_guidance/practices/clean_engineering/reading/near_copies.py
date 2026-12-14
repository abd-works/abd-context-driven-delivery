"""Operations whose bodies are nearly the same: the copy-and-adjust duplication an exact match misses.

Each body is read as overlapping runs of three tokens (its shingles); two bodies are near copies when most of their runs
are shared (their Jaccard similarity). Comparing every pair is quadratic on a repository, so each body is first placed
in the buckets of its few smallest run hashes, and only bodies that share a bucket are compared.
"""

from __future__ import annotations

import re
import zlib
from array import array
from collections.abc import Sequence
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.reading.kept_bodies import source_order
from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptReads, pair_key, text_key

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.clean_engineering.reading.kept_bodies import KeptOperations

# A body of fewer tokens is a guard or a delegation; two such bodies look alike without being a copy worth a function.
# Tokens, not lines, measure it, because an operation's lines count its docstring.
MIN_TOKENS = 24
# An operation of fewer lines, its head included, is one expression; two that read alike are an idiom, not a copy worth a
# function. The exact-copy check counts an operation's lines against the same floor.
MIN_LINES = 3
# A near copy shares most of at least this many statements. Two shorter bodies that differ in one call are each one's
# own job said in the same words, such as two three-step operations that differ in the step that is their job.
MIN_STATEMENTS = 4
# The share of three-token runs two bodies must have in common to be one body written twice.
MIN_SHARED = 0.7
_RUN = 3
# How many of a body's smallest run hashes place it in buckets.
_SKETCH = 8
# A bucket every body falls into is boilerplate; comparing all of it would be the quadratic scan this avoids.
_MAX_BUCKET = 40
# How many pairs are kept for each body compared: a body is in a dozen pairs on average.
_PAIRS_KEPT_EACH = 16
_TOKEN = re.compile(r"[A-Za-z_]\w*|\d+|\S")
_COMMENT_LINE = re.compile(r"^\s*(#|//).*$", re.M)
_DOCSTRING = re.compile(r'"""[\s\S]*?"""|' + r"'''[\s\S]*?'''")


class NearCopies:
    """The near copies among a practice's operations, kept from one record to the next (*KeptOperations*): each body's
    runs, the buckets it is in, and the operation each near copy copies. Each copy is reported once, with the first
    operation before it in source order whose code it mostly shares. An operation read again is compared with those that
    share a bucket with it, and only a copy whose operation went, or one a new operation before it mostly matches, is
    looked up again."""

    def __init__(self, kept: "KeptOperations") -> None:
        self._runs = kept.of_each
        self._buckets = kept.groups("buckets")
        self._copies = kept.groups("near copies", keyed_by_operation=True)
        # Where each operation sits, and its runs as a set, worked out once for this record.
        self._places: dict[int, tuple] = {}
        self._as_sets: dict[int, frozenset[int]] = {}
        # How many operations each bucket this record changes held before it.
        self._sizes: dict[int, int] = {}

    def changed(self, gone: list["Node"], now: list["Node"], is_whole: bool) -> list["Node"]:
        """Let go of gone and compare now with the others; answer each operation whose near copy is to be looked up
        (``original_of``): now, and each other one whose answer they may change."""
        reached: dict[int, "Node"] = {}
        for node in gone:
            reached.update(self._copies.under(id(node)))
            self._let_go(node)
        _KEPT_RUNS.keep_at_least(2 * len(now))
        for node in now:
            self._take(node)
        if is_whole:
            _KEPT_SHARES.keep_at_least(_PAIRS_KEPT_EACH * len(now))
            return now
        for run, before in self._sizes.items():
            members = self._buckets.under(run)
            if (before > _MAX_BUCKET) != (len(members) > _MAX_BUCKET):
                reached.update(members)
        for node in now:
            reached.update((id(other), other) for other in self._after_sharing_code_of(node))
        read = {id(node) for node in now}
        return [*now, *(node for key, node in reached.items() if key in self._runs and key not in read)]

    def original_of(self, node: "Node") -> tuple["Node", float] | None:
        """The operation node nearly copies, the first before it in source order that shares most of its code, with the
        share they have in common; none for an operation that copies none, or whose body is too short to compare."""
        self._copies.take_out(node)
        place = self._place(node)
        for other in sorted((other for other in self._sharing_a_bucket(node) if self._place(other) < place), key=self._place):
            shared = self._share(node, other)
            if shared >= MIN_SHARED:
                self._copies.put(node, [id(other)])
                return other, shared
        return None

    def _let_go(self, node: "Node") -> None:
        self._copies.take_out(node)
        self._count(self._buckets.keys_of(node))
        self._buckets.take_out(node)
        self._runs.pop(id(node), None)

    def _take(self, node: "Node") -> None:
        """Read the runs of node's body and put it in its buckets; a body too short to compare is in none."""
        body = str(node.get_fact("body_text") or "")
        key = text_key(body)
        runs = _KEPT_RUNS.keyed(key, body)
        if runs:
            self._runs[id(node)] = (key, runs)
            self._count(runs[:_SKETCH])
            self._buckets.put(node, runs[:_SKETCH])

    def _count(self, runs: Sequence[int]) -> None:
        for run in runs:
            if run not in self._sizes:
                self._sizes[run] = len(self._buckets.under(run))

    def _after_sharing_code_of(self, node: "Node") -> list["Node"]:
        """Each operation after node in source order that shares most of its code."""
        place = self._place(node)
        return [other for other in self._sharing_a_bucket(node) if self._place(other) > place and self._share(other, node) >= MIN_SHARED]

    def _sharing_a_bucket(self, node: "Node") -> list["Node"]:
        """The other operations that share a bucket with node, but for a bucket too many bodies fall into."""
        found: dict[int, "Node"] = {}
        for run in self._buckets.keys_of(node):
            members = self._buckets.under(run)
            if len(members) <= _MAX_BUCKET:
                found.update(members)
        found.pop(id(node), None)
        return list(found.values())

    def _place(self, node: "Node") -> tuple:
        found = self._places.get(id(node))
        if found is None:
            found = self._places[id(node)] = source_order(node)
        return found

    def _share(self, copy: "Node", original: "Node") -> float:
        """The share of their code the two have in common, kept by their texts. Each body's runs are made a set once
        for this record, and only for a pair whose share no record before kept: a body is in a dozen pairs on average, and
        the first check after a start compares every pair (card 2f5349326f11)."""
        key = pair_key(self._runs[id(copy)][0], self._runs[id(original)][0])
        shared = _KEPT_SHARES.kept(key)
        return shared if shared is not None else _KEPT_SHARES.keyed(key, self._set_of(copy), self._set_of(original))

    def _set_of(self, node: "Node") -> frozenset[int]:
        found = self._as_sets.get(id(node))
        if found is None:
            found = self._as_sets[id(node)] = frozenset(self._runs[id(node)][1])
        return found


def _shared(copy_runs: frozenset[int], original_runs: frozenset[int]) -> float:
    """The share of the runs of two bodies they have in common (their Jaccard similarity)."""
    common = len(copy_runs & original_runs)
    return common / (len(copy_runs) + len(original_runs) - common)


def _sorted_runs(body: str) -> array:
    """The runs of body in order, as ``runs_of`` reads them: an array of unsigned ints, not a set, so a large
    repository's bodies keep a few hundred bytes each."""
    return array("I", sorted(runs_of(body)))


def runs_of(body: str) -> frozenset[int]:
    """The checksums of the body's three-token runs, comments left out; none for a body under the token or line floor.
    A checksum, never ``hash``, which Python salts per process, places each body in the same buckets in every process
    that checks the graph."""
    code = _COMMENT_LINE.sub("", _DOCSTRING.sub("", body))
    tokens = _TOKEN.findall(code)
    statements = sum(1 for line in code.splitlines() if line.strip())
    if len(tokens) < MIN_TOKENS or statements + 1 < MIN_LINES or statements < MIN_STATEMENTS:
        return frozenset()
    runs = (" ".join(tokens[start : start + _RUN]) for start in range(len(tokens) - _RUN + 1))
    return frozenset(zlib.crc32(run.encode("utf-8")) for run in runs)


# The runs of each body, kept by the key of its text, and the share two bodies have in common, by the keys of both:
# a record that reads every operation again reads only the bodies that changed, and compares only their pairs (#187).
_KEPT_RUNS: KeptReads[array] = KeptReads(_sorted_runs)
_KEPT_SHARES: KeptReads[float] = KeptReads(_shared)
