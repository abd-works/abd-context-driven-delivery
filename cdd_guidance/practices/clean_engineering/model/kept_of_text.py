"""KeptOfText. What a search of the code worked out from each file's text, kept as long as the file holds that text: a
rename asks every file that names a class what it imports, once for each class that inherits the member and again for the
next rename, and reading the same imports again took up to a third of one (card e8ba6f4fecb3)."""

from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
from typing import Callable, Generic, TypeVar

_Found = TypeVar("_Found")
# The files kept at most, the one asked longest ago given up first: more than twice the code files of this repository.
_FILES_KEPT = 8000


class KeptOfText(Generic[_Found]):
    """What find works out of one file's text, by the file. A file is told by its path and, for what is worked out beside
    the folder it is read from, by that folder; a text by its length and its hash, so no text is kept."""

    def __init__(self, most: int = _FILES_KEPT) -> None:
        self._most = most
        self._kept: OrderedDict[tuple[Path, Path], tuple[int, int, _Found]] = OrderedDict()

    def of(self, file: Path, root: Path, text: str, find: Callable[[], _Found]) -> _Found:
        """What find answers for text, the text of file now, or what it answered when file last held that text."""
        kept, told = self._kept.get((file, root)), (len(text), hash(text))
        if kept is None or kept[:2] != told:
            kept = self._kept[file, root] = (*told, find())
            if len(self._kept) > self._most:
                self._kept.popitem(last=False)
        self._kept.move_to_end((file, root))
        return kept[2]
