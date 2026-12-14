"""PartsDrawn. What the knowledge graph keeps, beside each drawing's *RenderStamp*, of the model it last drew there: a
hash of the text it wrote and a hash of the parts of the model that text draws (``PracticeFormats.drawn_parts``), about
fifty bytes for each drawing, never the text, the render or the parts themselves (CDR 0006).

They tell the next edit's drawing, read once from disk, that it holds every cell of the model as the graph last drew it,
so an edit that changes one part draws only that part: a rename writes the new ids and words over the renamed node's
cells, and a drawing whose model shows the same parts is left as it is. Read again and drawn whole, this repository's
story map and thin slice took a story's rename from 0.17 s to 1 s (card 1c8992500983)."""

from __future__ import annotations

import hashlib
import threading
import weakref
from collections.abc import Sequence
from pathlib import Path
from typing import Any

# Bytes of each hash: enough that two different texts, or two different sets of parts, never share one by chance.
_HASH_BYTES = 16


class PartsDrawn:
    """*PartsDrawn* keep, for each drawing the graph wrote from a model whose practice says the parts its drawings show,
    the hash of the text written and of the parts drawn; a drawing written any other way keeps none, so the next edit
    draws it whole."""

    def __init__(self) -> None:
        self._drawn: dict[Path, tuple[bytes, bytes]] = {}
        self._guard = threading.Lock()

    def keep(self, drawing: Path, text: str, parts: Sequence[Any] | None) -> None:
        """Keep that drawing holds text, just written or found standing as written, drawing parts; with no parts, let
        go of what was kept of it, since the text no longer says which parts it draws."""
        resolved = Path(drawing).resolve()
        with self._guard:
            if parts is None:
                self._drawn.pop(resolved, None)
            else:
                self._drawn[resolved] = (_hash_of(text), _hash_of(repr(tuple(parts))))

    def draws(self, drawing: Path, text: str, parts: Sequence[Any]) -> bool:
        """Whether text, the drawing as it is on disk, is the text the graph last wrote there, and that text drew parts:
        every cell of the drawing then stands as a render of a model showing parts writes it."""
        with self._guard:
            kept = self._drawn.get(Path(drawing).resolve())
        return kept is not None and kept == (_hash_of(text), _hash_of(repr(tuple(parts))))


# What each graph's render stamps keep of the parts their drawings draw, as long as the stamps are held.
_KEPT: weakref.WeakKeyDictionary[Any, PartsDrawn] = weakref.WeakKeyDictionary()
_KEPT_GUARD = threading.Lock()


def parts_drawn(stamps: Any) -> PartsDrawn:
    """The parts drawn kept beside stamps, a graph's *RenderStamps*."""
    with _KEPT_GUARD:
        kept = _KEPT.get(stamps)
        if kept is None:
            kept = _KEPT[stamps] = PartsDrawn()
        return kept


def _hash_of(text: str) -> bytes:
    return hashlib.blake2b(text.encode("utf-8"), digest_size=_HASH_BYTES).digest()
