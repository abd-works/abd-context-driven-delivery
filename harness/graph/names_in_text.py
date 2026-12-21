"""The names a practice's files give what they hold, each found in the file's text without reading the file into the
graph: a class by the line that declares it. A graph opened by names holds a node for each name of a folder a view
opened, so the folder shows its classes before any of its files is read."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable, NamedTuple

from harness.graph.documents_read import written_at
from harness.graph.file_lines import bytes_on_disk
from harness.process.texts_waiting import text_waiting

if TYPE_CHECKING:
    from harness.graph.practice_reading import PracticeReading


class NameInText(NamedTuple):
    """A name a file's text gives, the number of the line that gives it, and the type of the node it names."""

    name: str
    line: int
    node_type: str


class NamesInText:
    """*NamesInText* keeps the names found in each file, and the names the file uses, beside the time and the size of the
    file they were found in, so only a file changed since is searched again."""

    def __init__(self, find: Callable[[Path, str], "list[NameInText]"], find_used: Callable[[Path, str], "frozenset[str]"]) -> None:
        """find gives the names in the text of a file, and find_used those its text uses of other files."""
        self._find = find
        self._find_used = find_used
        self._kept: dict[Path, tuple[tuple, list[NameInText], frozenset[str]]] = {}
        # The files using each name, made once for what is kept: a tree asks of every folder it shows.
        self._using: dict[str, list[Path]] | None = None

    def of(self, file: Path) -> "list[NameInText]":
        """The names the text of file gives now; none for a file that is gone."""
        stamp = _stamp_of(file)
        if stamp is None:
            if self._kept.pop(file, None) is not None:
                self._using = None
            return []
        kept = self._kept.get(file)
        if kept is None or kept[0] != stamp:
            text = _text_of(file)
            kept = self._kept[file] = (stamp, self._find(file, text), self._find_used(file, text))
            self._using = None
        return kept[1]

    def files_using(self, *names: str) -> list[Path]:
        """Each file whose text used one of names when it was last searched, once."""
        if self._using is None:
            self._using = {}
            for file, (_stamp, _names, used) in self._kept.items():
                for name in used:
                    self._using.setdefault(name, []).append(file)
        using = self._using
        return list(dict.fromkeys(file for name in names for file in using.get(name, ())))

    def keep_each(self, files: "Iterable[Path]") -> None:
        """Search each of files not searched yet, once: the files a graph has read keep their names from then on, and a
        refresh of one searches it again (``search_again``)."""
        for file in files:
            if file not in self._kept:
                self.of(file)

    def search_again(self, files: "Iterable[Path]") -> None:
        """Search again each of files searched before that changed since, as a read of them again finds it changed."""
        for file in files:
            if file in self._kept:
                self.of(file)

    def search_written(self, file: Path, text: str) -> None:
        """Search text, which an edit just wrote in file and may hold back from the disk a while, as the file's now."""
        self._kept[file] = (_stamp_of(file), self._find(file, text), self._find_used(file, text))
        self._using = None

    def search_held(self, file: Path, text: str) -> None:
        """Search text, the text a graph holds of file, which may not be the disk's: kept with no time it was written, so
        the next look at the file itself (``of``, ``search_again``) searches the disk's text again."""
        self._kept[file] = (None, self._find(file, text), self._find_used(file, text))
        self._using = None

    def is_kept(self, file: Path) -> bool:
        """Whether the names of file were searched, on disk or as a graph holds it."""
        return file in self._kept

    def uses(self, file: Path, names: "frozenset[str]") -> bool:
        """Whether the text of file uses one of names now, searched again only when the file changed since it was last
        searched; false for a file that is gone."""
        self.of(file)
        kept = self._kept.get(file)
        return kept is not None and not kept[2].isdisjoint(names)

    def used_by(self, file: Path) -> frozenset[str]:
        """The names the text of file, one ``files_using`` gave, used when it was last searched."""
        return self._kept[file][2]

    def searched_at(self, file: Path) -> "tuple | None":
        """When file was written as it was last searched; none for one not searched, or gone then."""
        kept = self._kept.get(file)
        return kept[0] if kept is not None else None


class NamesListed:
    """*NamesListed* knows which names of a practice's files a graph opened by names holds: those of each folder a view
    opened, or every one once a search asked for a name. Listing them all as the graph opens took as long again as the
    whole opening, 2 s on this repository, and a person opening a story waited for the names of code (card 300fb6bcbc31)."""

    def __init__(self, reading: PracticeReading) -> None:
        self._reading = reading
        self._folders: set[Path] = set()
        self._is_whole = False
        # When each file was written as the graph came to hold the names its text gives. Told by the last search of the
        # file, a file whose names could not be held, or that something else searched meanwhile, passed for listed, and
        # the graph kept its old names (card 300fb6bcbc31).
        self._held_at: dict[Path, tuple] = {}

    @property
    def files(self) -> list[Path]:
        """The files whose names are listed, as the folders hold them now."""
        if self._is_whole:
            return self._reading.files_named_in_text()
        return sorted({file for folder in self._folders for file in self._reading.files_listed_in(folder)})

    @property
    def holds_every_name(self) -> bool:
        return self._is_whole

    def holds(self, folder: Path) -> bool:
        return self._is_whole or folder in self._folders

    def add(self, folders: Iterable[Path]) -> bool:
        """List the names of folders too; whether one of them was not listed."""
        added = [folder for folder in folders if not self.holds(folder)]
        self._folders.update(added)
        return bool(added)

    def add_every(self) -> bool:
        """List every name; whether one may not have been listed."""
        was_whole, self._is_whole = self._is_whole, True
        return not was_whole

    def changed(self) -> list[Path]:
        """The files listed whose names now the graph does not hold, and each whose names it holds that is gone."""
        listed = set(self.files)
        return sorted(file for file in listed | self._held_at.keys() if (file in listed or _stamp_of(file) is None) and self._held_at.get(file) != _stamp_of(file))

    def note_held(self, files: Iterable[Path]) -> None:
        """Note that the graph holds the names files gave when they were last searched."""
        for file in files:
            searched = self._reading.names_in_text.searched_at(file)
            if searched is None:
                self._held_at.pop(file, None)
            else:
                self._held_at[file] = searched

    def forget(self) -> None:
        """List none: the graph is opened by its names again."""
        self._folders, self._is_whole, self._held_at = set(), False, {}


def names_found(found: "Iterable[tuple[str, int, str]]", text: str) -> "list[NameInText]":
    """Each name of found, a name, where it starts in text, and the type of its node, at its line."""
    names, line, before = [], 1, 0
    for name, start, node_type in found:
        line += text.count("\n", before, start)
        before = start
        names.append(NameInText(name, line, node_type))
    return names


def _stamp_of(file: Path) -> "tuple | None":
    """When file was last written; none for one that is gone."""
    try:
        return written_at(file)
    except OSError:
        return None


def _text_of(file: Path) -> str:
    """The text of file to find names in, a byte that is not UTF-8 replaced: the one it waits to be written with, else the
    one on disk. No graph hears of it, as it does of a file read into it (``text_at``)."""
    waiting = text_waiting(file)
    text = bytes_on_disk(file).decode("utf-8-sig", "replace") if waiting is None else waiting
    return text.replace("\r\n", "\n")
