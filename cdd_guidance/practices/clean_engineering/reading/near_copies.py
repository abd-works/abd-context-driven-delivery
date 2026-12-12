"""Operations whose bodies are nearly the same: the copy-and-adjust duplication an exact match misses.

Each body is read as overlapping runs of three tokens (its shingles); two bodies are near copies when most of their runs
are shared (their Jaccard similarity). Comparing every pair is quadratic on a repository, so each body is first placed
in the buckets of its few smallest run hashes, and only bodies that share a bucket are compared.
"""

from __future__ import annotations

import re
import zlib
from array import array
from typing import TYPE_CHECKING, Iterator

from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptReads, pair_key, text_key

if TYPE_CHECKING:
    from harness.graph.graph import Node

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
_TOKEN = re.compile(r"[A-Za-z_]\w*|\d+|\S")
_COMMENT_LINE = re.compile(r"^\s*(#|//).*$", re.M)
_DOCSTRING = re.compile(r'"""[\s\S]*?"""|' + r"'''[\s\S]*?'''")


class NearCopies:
    """The operations of one check, each read once into its runs, and the near-copy pairs among them."""

    def __init__(self, operations: list["Node"]) -> None:
        self._runs: list[tuple["Node", int, array]] = []
        _KEPT_RUNS.keep_at_least(2 * len(operations))
        for operation in operations:
            body = str(operation.get_fact("body_text") or "")
            key = text_key(body)
            runs = _KEPT_RUNS.keyed(key, body)
            if runs:
                self._runs.append((operation, key, runs))

    def pairs(self) -> Iterator[tuple["Node", "Node", float]]:
        """Each near copy with the operation it copies (the one read first) and the share of their code they have in
        common; each operation is reported once."""
        reported: set[int] = set()
        candidates = self._candidates()
        _KEPT_SHARES.keep_at_least(2 * len(candidates))
        # Each body's runs as a set, made once for this check rather than once for each pair it is in, and only for a
        # pair whose share no check before kept: a body is in a dozen pairs on average, the first check after a start
        # compares every pair, and a refresh after it compares again only the pairs of a body that changed (card
        # 2f5349326f11).
        as_sets: dict[int, frozenset[int]] = {}
        for later, earlier in candidates:
            if later in reported:
                continue
            copy, copy_key, _copy_runs = self._runs[later]
            original, original_key, _original_runs = self._runs[earlier]
            key = pair_key(copy_key, original_key)
            shared = _KEPT_SHARES.kept(key)
            if shared is None:
                shared = _KEPT_SHARES.keyed(key, self._set_of(as_sets, later), self._set_of(as_sets, earlier))
            if shared >= MIN_SHARED:
                reported.add(later)
                yield copy, original, shared

    def _set_of(self, as_sets: dict[int, frozenset[int]], index: int) -> frozenset[int]:
        found = as_sets.get(index)
        if found is None:
            found = as_sets[index] = frozenset(self._runs[index][2])
        return found

    def _candidates(self) -> list[tuple[int, int]]:
        buckets: dict[int, list[int]] = {}
        for index, (_operation, _key, runs) in enumerate(self._runs):
            for run in runs[:_SKETCH]:
                buckets.setdefault(run, []).append(index)
        pairs: set[tuple[int, int]] = set()
        for members in buckets.values():
            if len(members) > _MAX_BUCKET:
                continue
            pairs.update((later, earlier) for position, later in enumerate(members) for earlier in members[:position])
        return sorted(pairs)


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
# a refresh compares every body, and every pair that shares a bucket, again (#187). Each keeps twice what this check
# asks for, so the next check finds every result it can use.
_KEPT_RUNS: KeptReads[array] = KeptReads(_sorted_runs)
_KEPT_SHARES: KeptReads[float] = KeptReads(_shared)
