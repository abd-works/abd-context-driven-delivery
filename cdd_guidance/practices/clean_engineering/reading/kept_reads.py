"""What the Clean Engineering reading reads from a text, the body of an operation or a source file, kept by a hash of
that text from one read to the next.

A refresh compares every body and every file of the practice again, whatever file changed, and read each one again to
do it, about 1.5 s of each one-file refresh of this repository (#187). A read whose result depends only on the text it is
given keeps that result by a hash of the text, so the next refresh reads only the texts that changed. The hash, not the
text, is the key: a large repository's bodies and files are not held a second time, and a text no node holds any more is
not held either.
"""

from __future__ import annotations

import hashlib
from collections import OrderedDict
from typing import Callable, Generic, Hashable, TypeVar

_Read = TypeVar("_Read")

# How many results each read keeps at first: more than the operations of a large repository. A read that is asked for
# more each check, such as the pairs of bodies compared for a near copy, keeps as many as it is told (``keep_at_least``).
KEPT_TEXTS = 1 << 15
# A digest of 16 bytes tells apart every text a repository holds.
_DIGEST_BYTES = 16
# Python's hash of a text is 64 bits; a key is that hash and the text's length, as one number.
_HASH_BITS = 64
_HASH_MASK = (1 << _HASH_BITS) - 1


def text_digest(text: str) -> bytes:
    """A digest of text, the same in every process, which tells two texts apart wherever they differ: what a file's
    text is compared by against the text a read parsed."""
    return hashlib.blake2b(text.encode("utf-8"), digest_size=_DIGEST_BYTES).digest()


def text_key(text: str) -> int:
    """The key a result read from text is kept by in this process: the text's hash, which Python works out once for
    each text and keeps on it, and its length, as one number."""
    return (len(text) << _HASH_BITS) | (hash(text) & _HASH_MASK)


def pair_key(first: int, second: int) -> int:
    """The key a result read from two texts is kept by, from the key of each, as one number."""
    return (first << (2 * _HASH_BITS)) | second


class KeptReads(Generic[_Read]):
    """What one read gives for what it is given, kept by a hash of it from one check to the next; past its size, the
    result asked for longest ago is dropped. ``read`` is the read itself, made only for what nothing kept answers."""

    def __init__(self, read: Callable[..., _Read], size: int = KEPT_TEXTS) -> None:
        self.read = read
        self._size = size
        self._kept: OrderedDict[Hashable, _Read] = OrderedDict()

    def __len__(self) -> int:
        return len(self._kept)

    def __call__(self, *given: object) -> _Read:
        """What read gives for given, read now only when nothing kept answers; given is texts and the plain values
        written beside them, such as a callee's name or a body's parameters."""
        return self.keyed(tuple(text_key(item) if isinstance(item, str) else item for item in given), *given)

    def keyed(self, key: Hashable, *given: object) -> _Read:
        """What read gives for given, kept under key, which stands for everything read reads from given, such as the
        keys of the two bodies a pair compares (``pair_key``)."""
        if key in self._kept:
            self._kept.move_to_end(key)
            return self._kept[key]
        found = self.read(*given)
        self._kept[key] = found
        if len(self._kept) > self._size:
            self._kept.popitem(last=False)
        return found

    def kept(self, key: Hashable) -> _Read | None:
        """What read gave for what key stands for, when it is kept; none when nothing kept answers, so a caller makes
        what read is given only then, as the sets of runs two bodies compare."""
        if key not in self._kept:
            return None
        self._kept.move_to_end(key)
        return self._kept[key]

    def keep_at_least(self, size: int) -> None:
        """Keep at least size results from now on: past its size, each check would drop the results the next one
        asks for first, and keep none it can use."""
        self._size = max(self._size, size)

    def clear(self) -> None:
        self._kept.clear()


class KeptByNode(Generic[_Read]):
    """What one read gives for each node, kept by the node object itself from one record to the next, with the objects
    the answer was read from, such as the node's body text and the operations it calls: given again while those are the
    same objects, read again when any is another. A refresh makes new nodes only for what it read again, so a part that
    compares every operation of the practice reads again only those, and the operations whose calls now lead to one of
    them (card 2f5349326f11). Each record keeps only the nodes it asked about, so a node a refresh dropped is let go."""

    def __init__(self) -> None:
        self._held: dict[int, tuple[object, tuple, _Read]] = {}
        self._asked: dict[int, tuple[object, tuple, _Read]] = {}

    def answer(self, node: object, read_from: tuple, read: Callable[[], _Read]) -> _Read:
        """What read gives for node, kept while node and every object of read_from are the ones it was read from."""
        key = id(node)
        held = self._held.get(key)
        if held is not None and held[0] is node and len(held[1]) == len(read_from) and all(map(_same_object, held[1], read_from)):
            found = held[2]
        else:
            found = read()
        self._asked[key] = (node, read_from, found)
        return found

    def keep_asked(self) -> None:
        """Keep from now on only what this record asked about, letting go of the nodes it no longer holds."""
        self._held, self._asked = self._asked, {}


def _same_object(held: object, now: object) -> bool:
    return held is now
