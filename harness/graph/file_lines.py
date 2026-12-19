"""FileLines. The lines of each source file a graph build reads, read from disk once per build, by the file's plain
path, which Windows opens at any length with its long paths switched on, and a named failure on a machine with them off
(``LONG_PATHS``); and the extended-length form of a path, which Windows opens either way (``long_path``)."""

from __future__ import annotations

import io
import ntpath
import os
import time
from collections import OrderedDict
from contextvars import ContextVar, Token
from enum import Enum
from pathlib import Path
from types import TracebackType
from typing import BinaryIO, Callable, Iterator

from harness.markdown.markdown import MarkdownText
from harness.process.file_calls import bytes_read
from harness.process.file_swap import FileSwap
from harness.process.texts_waiting import read_as_text, tell_read, text_waiting

# The length from which Windows refuses a plain path when long paths are switched off (LongPathsEnabled 0): a folder
# can be no longer than 247 characters (MAX_PATH, 260, less the 12 a file name inside it needs), and a file no longer
# than 259. Python then answers False to ``exists`` and raises FileNotFoundError on a read, though git wrote the file.
WINDOWS_PATH_LIMIT = 248
# The prefix of an extended-length path, which Windows opens at any length, and the one of a UNC path in that form.
EXTENDED_LENGTH_PREFIX = "\\\\?\\"
_EXTENDED_UNC_PREFIX = EXTENDED_LENGTH_PREFIX + "UNC\\"
_UNC_PREFIX = "\\\\"


class LongPathsSwitchedOff(Exception):
    """Raised when a file whose path is too long for Windows to open plainly is not there by that path, on a machine
    whose long paths are switched off: Windows answers that nothing is there though the file may be, so the read would
    take a file it cannot see for one that is gone and drop its nodes. Names the file, and the command that switches long
    paths on."""

    SWITCH_ON = 'Set-ItemProperty -Path "HKLM:\\SYSTEM\\CurrentControlSet\\Control\\FileSystem" -Name LongPathsEnabled -Value 1'

    def __init__(self, path: Path | str) -> None:
        super().__init__(
            f"{path} is {len(str(path))} characters long, and Windows opens a path that long only with its long paths "
            f"switched on (LongPathsEnabled is 0), so it answers that the file is not there. Switch them on in PowerShell "
            f"run as administrator: {self.SWITCH_ON}, then restart Windows."
        )
        self.path = path


class FileNotUtf8(ValueError):
    """Raised when a file a graph build reads is not UTF-8, such as a file saved in Windows-1252: its text cannot be
    read as it is written, and read as empty its nodes would show lines it does not hold. Names the file, and the byte
    that is not UTF-8 and where it sits, so a reading records it on the file and reads past it."""

    def __init__(self, path: Path | str, error: UnicodeDecodeError) -> None:
        byte = error.object[error.start : error.start + 1].hex()
        super().__init__(f"{path} is not UTF-8: byte 0x{byte} at position {error.start} starts no UTF-8 character. Save it as UTF-8.")
        self.path = path


def _long_paths_enabled() -> bool:
    """Whether Windows' long paths are switched on for this machine (``LongPathsEnabled`` 1); always so elsewhere, where
    no such limit exists. Windows reads the setting as it starts, so it is read once."""
    if os.name != "nt":
        return True
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
            return winreg.QueryValueEx(key, "LongPathsEnabled")[0] == 1
    except FileNotFoundError:
        return False


class LongPathsSetting:
    """Windows' long paths as this machine sets them. CDD reads a file of any length by its plain path, which Windows
    opens only with them switched on (card 1007893c108e); with them off, a file too long to open plainly is answered as
    not there, which ``refuse_unseen`` turns into *LongPathsSwitchedOff*."""

    def __init__(self, enabled: Callable[[], bool] = _long_paths_enabled) -> None:
        self._enabled = enabled
        self._on: bool | None = None

    def refuse_unseen(self, path: Path | str) -> None:
        """Raise *LongPathsSwitchedOff* for path, a file Windows answered is not there, when its path is too long to
        open plainly and long paths are switched off; a shorter path, or one on a machine with them on, is missing."""
        if len(os.path.abspath(path)) < WINDOWS_PATH_LIMIT:
            return
        if self._on is None:
            self._on = self._enabled()
        if not self._on:
            raise LongPathsSwitchedOff(path)


# This machine's long paths, read the first time a long path is not there.
LONG_PATHS = LongPathsSetting()


def extended_length_form(path: str, limit: int = WINDOWS_PATH_LIMIT) -> str:
    """path, an absolute Windows path, in its extended-length form (``\\\\?\\C:\\...``, ``\\\\?\\UNC\\server\\...`` for a
    UNC path) once it is limit characters or longer, so Windows opens it whatever its length; normalised first, since
    Windows reads an extended-length path as written, with no ``/``, ``.`` or ``..``. A shorter path, a relative one,
    and one already in that form are answered as they are. A walk gives limit 0, so every folder below its top is
    reached, however long."""
    if len(path) < limit or path.startswith(EXTENDED_LENGTH_PREFIX) or not ntpath.isabs(path):
        return path
    normal = ntpath.normpath(path)
    if normal.startswith(_UNC_PREFIX):
        return _EXTENDED_UNC_PREFIX + normal[len(_UNC_PREFIX):]
    return EXTENDED_LENGTH_PREFIX + normal if ntpath.splitdrive(normal)[0] else path


def plain_form(path: str) -> str:
    """path with its extended-length prefix taken off, ``\\\\server\\...`` again for a UNC path: the form every node, answer
    and comparison names a file by. A path in no extended-length form is answered as it is."""
    if path.startswith(_EXTENDED_UNC_PREFIX):
        return _UNC_PREFIX + path[len(_EXTENDED_UNC_PREFIX):]
    return path[len(EXTENDED_LENGTH_PREFIX):] if path.startswith(EXTENDED_LENGTH_PREFIX) else path


def long_path(path: Path | str) -> Path:
    """path as a read, a write, a listing or a look at a working-copy file opens it: on Windows, in its extended-length
    form once its absolute path is too long for a plain one (``extended_length_form``); elsewhere, and when it is short
    enough, path itself. Use it only to reach the disk: a node, an answer, or a path compared with another keeps the
    plain path, which names the file the way every other part of CDD names it."""
    if os.name != "nt":
        return Path(path)
    absolute = os.path.abspath(path)
    return Path(path) if len(absolute) < WINDOWS_PATH_LIMIT else Path(extended_length_form(absolute))


def walk(top: Path | str) -> Iterator[tuple[str, list[str], list[str]]]:
    """``os.walk`` under top, the working copy's file walk, reaching every folder below it however long its path, each
    folder given as its absolute path in its plain form; a walker narrows the folders it enters by changing the list of
    folders it is given, as with ``os.walk``. On Windows the walk goes through top's extended-length form, since a plain
    walk passes over, without a word, every folder whose path is too long to open. Each folder is listed again only when
    its modification time changed since it was last listed (*KeptListings*), which a file or folder added, removed or
    renamed in it changes."""
    plain = os.name != "nt"
    waiting = [str(top) if plain else extended_length_form(os.path.abspath(top), limit=0)]
    while waiting:
        folder = waiting.pop()
        listed = _LISTINGS.listing(folder)
        if listed is None:
            continue
        folders, names, linked = listed
        entered = list(folders)
        yield (folder if plain else plain_form(folder)), entered, list(names)
        waiting.extend(os.path.join(folder, name) for name in reversed(entered) if name not in linked)


# How old a folder's modification time is before its listing is kept: past the coarsest clock a file system keeps a
# folder's time by (two seconds on FAT), so a change made in the same tick as the listing cannot hide behind it.
_SETTLED_NS = 2_000_000_000


class KeptListings:
    """Each folder's sub-folders and files as the walk last listed them, with the folder's modification time then, kept
    in the process (``_LISTINGS``): a refresh of one file walks the working copy once for each practice and overlay that
    lists its files, and listing each of this repository's folders again took a few tenths of a second each time (card
    2f5349326f11). A folder is listed again once its modification time changed, as adding, removing or renaming a file
    or folder in it changes it, and while that time is under two seconds old; past its size the folder listed longest
    ago goes."""

    def __init__(self, size: int = 1 << 16) -> None:
        self._size = size
        # Each folder's time, its sub-folders, its files and the sub-folders that are links, by its path.
        self._kept: OrderedDict[str, tuple[int, tuple[str, ...], tuple[str, ...], frozenset[str]]] = OrderedDict()

    def listing(self, folder: str) -> tuple[tuple[str, ...], tuple[str, ...], frozenset[str]] | None:
        """The sub-folders, the files and the sub-folders that are links of folder, as ``os.walk`` lists them; none for a
        folder that is gone or cannot be opened, which ``os.walk`` passes over too."""
        try:
            stamp = os.stat(folder).st_mtime_ns
        except OSError:
            self._kept.pop(folder, None)
            return None
        kept = self._kept.get(folder)
        if kept is not None and kept[0] == stamp:
            return kept[1:]
        listed = self._listed(folder)
        if listed is None or time.time_ns() - stamp < _SETTLED_NS:
            # A folder changed in the last moments may change again within the same tick of the clock its time is kept
            # by, leaving the time as it was, so it is listed again until its time has settled.
            self._kept.pop(folder, None)
            return listed
        self._kept[folder] = (stamp, *listed)
        self._kept.move_to_end(folder)
        if len(self._kept) > self._size:
            self._kept.popitem(last=False)
        return listed

    def _listed(self, folder: str) -> tuple[tuple[str, ...], tuple[str, ...], frozenset[str]] | None:
        folders: list[str] = []
        names: list[str] = []
        linked: set[str] = set()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    try:
                        is_folder = entry.is_dir()
                    except OSError:
                        is_folder = False
                    (folders if is_folder else names).append(entry.name)
                    if is_folder and entry.is_symlink():
                        linked.add(entry.name)
        except OSError:
            return None
        return tuple(folders), tuple(names), frozenset(linked)


_LISTINGS = KeptListings()


def kept_listing(folder: str) -> tuple[tuple[str, ...], tuple[str, ...], frozenset[str]] | None:
    """The sub-folders, the files and the sub-folders that are links of folder, by their names, as the walk keeps them
    (*KeptListings*): listed again only once the folder's modification time changed; none for a folder that is gone."""
    return _LISTINGS.listing(folder)


def bytes_at(path: Path) -> bytes:
    """The bytes of the file at path as the knowledge graph goes by them: those it waits to be written with, else those
    on disk. Every reader of a file a node is written in reads it here or through ``text_at``, or one screen shows
    the edit that waits while another does not."""
    waiting = text_waiting(path)
    return _read_from_disk(path) if waiting is None else waiting.encode("utf-8", "surrogateescape")


def text_at(path: Path, encoding: str = "utf-8", errors: str | None = None) -> str:
    """The text of the file at path as ``bytes_at`` gives its bytes, each line ending read as one new line, as
    ``Path.read_text`` reads it. While a graph build runs, a byte that is not UTF-8 is read as a replacement character
    and the file noted by its name (``BuildReads.not_utf8``), so one file saved in another code page never stops every
    practice from being read. Elsewhere it is as errors says, strict unless it says another; strict said outright holds in a
    build too, for a reader that keeps such a file apart itself."""
    noted = _NOT_UTF8.get()
    if noted is None:
        return _decoded(path, encoding, errors or "strict")
    try:
        return _decoded(path, encoding, "strict")
    except UnicodeDecodeError as error:
        if errors == "strict":
            raise
        noted[str(path)] = FileNotUtf8(path, error)
        return _decoded(path, encoding, "replace")


def searched_text(path: Path) -> str:
    """The text of the file at path to search in, as ``text_at`` gives it, a byte that is not UTF-8 replaced, and read
    from disk once while a block of *SearchedTexts* runs. Use it to find which files an edit is about, never to make
    nodes of: the graph hears only of what ``text_at`` reads."""
    kept = _SEARCHED.get()
    if kept is None or text_waiting(path) is not None:
        return text_at(path, errors="replace")
    if path not in kept:
        kept[path] = text_at(path, errors="replace")
    return kept[path]


class SearchedTexts:
    """While the edits of one batch are made (``with SearchedTexts():``), the texts they search are kept
    (``searched_text``) until the graph writes the file (``wrote``): each edit of a member searches every code file for
    who calls it, and opening these 3,000 files again for each took 21 s of the 44 s a batch of 16 edits took, and
    asking each for its time alone 14 s (card 33c0429ed024). What a person saves while the batch runs is so searched as
    it was when the batch began, as it is for one edit; no write goes over it, since a write compares the file itself
    (*FileTexts*). The texts are dropped as the block ends, since together they take tens of megabytes. A block inside
    another shares its texts."""

    def __init__(self) -> None:
        self._token: Token | None = None

    def __enter__(self) -> SearchedTexts:
        if _SEARCHED.get() is None:
            self._token = _SEARCHED.set({})
        return self

    def __exit__(self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None) -> None:
        if self._token is not None:
            _SEARCHED.reset(self._token)
            self._token = None

    @staticmethod
    def wrote(path: Path) -> None:
        """Have the file at path, which the graph wrote, be read again by the next search; found by its name, since a
        search may name it by another path to the same file."""
        kept = _SEARCHED.get()
        for each in [each for each in kept or () if each.name == path.name]:
            del kept[each]


def _decoded(path: Path, encoding: str, errors: str) -> str:
    waiting = text_waiting(path)
    return io.StringIO(_read_from_disk(path).decode(encoding, errors), newline=None).read() if waiting is None else read_as_text(waiting, encoding, errors)


def _read_from_disk(path: Path) -> bytes:
    data = bytes_on_disk(path)
    tell_read(path, data)
    return data


def bytes_on_disk(path: Path) -> bytes:
    """The bytes of the file at path as the disk holds them, read though a save puts a new file in its place that moment
    (``opened_on_disk``)."""
    data = bytes_read(long_path(path))
    if data is not None:
        return data
    try:
        return long_path(path).read_bytes()
    except PermissionError:
        return FileSwap(long_path(path)).read_bytes()


def opened_on_disk(path: Path) -> BinaryIO:
    """The file at path opened to read its bytes. Windows refuses an open made the moment a save puts a new file in its
    place; it is then opened as ``FileSwap.opened_to_read`` opens it, which a save never stops. Each file is opened the
    plain way first, since that takes a quarter of the time."""
    try:
        return long_path(path).open("rb")
    except PermissionError:
        return FileSwap(long_path(path)).opened_to_read()


class PathKind(Enum):
    FILE = "file"
    FOLDER = "folder"
    MISSING = "missing"


_READ: ContextVar[dict[str, tuple[PathKind, list[str]]] | None] = ContextVar("harness_graph_file_lines", default=None)
_DOCUMENTS: ContextVar[dict[str, MarkdownText] | None] = ContextVar("harness_graph_file_documents", default=None)
_SEARCHED: ContextVar[dict[Path, str] | None] = ContextVar("harness_graph_texts_searched", default=None)
_NOT_UTF8: ContextVar[dict[str, FileNotUtf8] | None] = ContextVar("harness_graph_files_not_utf8", default=None)


class BuildReads:
    """While a graph build runs (``with BuildReads():``) each path is looked at and read from disk once, and every
    node's *Source* there answers from those lines; when the build ends they are dropped, so the next build, such as a
    refresh after the file changed, reads it as it is then. A build nested inside another shares its lines. A markdown
    file's lines are parsed into one document once too (``FileLines.document``). ``not_utf8`` holds, by path, each file
    read in it with bytes that are not UTF-8 (``text_at``)."""

    def __init__(self) -> None:
        self._token: Token | None = None
        self._documents_token: Token | None = None
        self._not_utf8_token: Token | None = None
        self.not_utf8: dict[str, FileNotUtf8] = {}

    def __enter__(self) -> BuildReads:
        if _READ.get() is None:
            self._token = _READ.set({})
            self._documents_token = _DOCUMENTS.set({})
            self._not_utf8_token = _NOT_UTF8.set(self.not_utf8)
        return self

    def __exit__(self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None) -> None:
        if self._token is not None:
            _READ.reset(self._token)
            _DOCUMENTS.reset(self._documents_token)
            _NOT_UTF8.reset(self._not_utf8_token)
            self._token = self._documents_token = self._not_utf8_token = None


class FileLines:
    """The lines at a path as a graph build reads them: a file's lines, or a folder's code files' lines, each file's
    after a ``// path`` line naming it from the folder; none when nothing is there. Inside a build (*BuildReads*) each
    path is read from disk once; outside one every read goes to the disk again. The lines answered are shared: a reader
    slices or copies them and never changes them."""

    FOLDER_SUFFIXES = frozenset({".ts", ".tsx", ".js", ".py"})

    def __init__(self, path: Path) -> None:
        self.path = path

    @property
    def lines(self) -> list[str]:
        """The lines at the path."""
        return self._at()[1]

    @property
    def document(self) -> MarkdownText:
        """The lines at the path as one markdown document. Inside a build it is parsed once, so every node read from a
        markdown file finds its section in the headings one scan found."""
        kept = _DOCUMENTS.get()
        if kept is None:
            return self._parsed()
        key = str(self.path)
        if key not in kept:
            kept[key] = self._parsed()
        return kept[key]

    def _parsed(self) -> MarkdownText:
        return MarkdownText("\n".join(self.lines))

    @property
    def kind(self) -> PathKind:
        """Whether the path is a file, a folder, or not there."""
        return self._at()[0]

    def _at(self) -> tuple[PathKind, list[str]]:
        kept = _READ.get()
        if kept is None:
            return self._read()
        key = str(self.path)
        if key not in kept:
            kept[key] = self._read()
        return kept[key]

    def _read(self) -> tuple[PathKind, list[str]]:
        path = Path(self.path)
        if path.is_file():
            try:
                return PathKind.FILE, text_at(path).splitlines()
            except UnicodeDecodeError as error:
                raise FileNotUtf8(path, error) from error
        if not path.is_dir():
            LONG_PATHS.refuse_unseen(path)
            return PathKind.MISSING, []
        lines: list[str] = []
        folder = Path(os.path.abspath(self.path))
        for inside in sorted(Path(found, name) for found, _folders, names in walk(folder) for name in names):
            read = FileLines(inside)
            if inside.suffix.lower() in self.FOLDER_SUFFIXES and read.kind is PathKind.FILE:
                lines.append(f"// {inside.relative_to(folder).as_posix()}")
                lines.extend(read.lines)
        return PathKind.FOLDER, lines
