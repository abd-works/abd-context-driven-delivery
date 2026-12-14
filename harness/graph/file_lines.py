"""FileLines. The lines of each source file a graph build reads, read from disk once per build; this process's reach of
a path of any length by its plain form (``LONG_PATH_REACH``), switched on as the module is imported; and the
extended-length form of a path for a Windows that has no such reach (``long_path``)."""

from __future__ import annotations

import ntpath
import os
import time
from collections import OrderedDict
from contextvars import ContextVar, Token
from enum import Enum
from pathlib import Path
from types import TracebackType
from typing import Iterator

from harness.markdown.markdown import MarkdownText

# The length from which Windows refuses a plain path when long paths are switched off (LongPathsEnabled 0): a folder
# can be no longer than 247 characters (MAX_PATH, 260, less the 12 a file name inside it needs), and a file no longer
# than 259. Python then answers False to ``exists`` and raises FileNotFoundError on a read, though git wrote the file.
WINDOWS_PATH_LIMIT = 248
# The prefix of an extended-length path, which Windows opens at any length, and the one of a UNC path in that form.
EXTENDED_LENGTH_PREFIX = "\\\\?\\"
_EXTENDED_UNC_PREFIX = EXTENDED_LENGTH_PREFIX + "UNC\\"
_UNC_PREFIX = "\\\\"


class LongPathsNotReached(OSError):
    """Raised when Windows was asked to let this process open paths of any length and still refuses them: every read
    of a file deep in the working copy would then answer that nothing is there, and a refresh would drop its nodes."""

    def __init__(self) -> None:
        super().__init__("this process was marked long-path aware (IsLongPathAwareProcess) and Windows still answers that long paths are off (RtlAreLongPathsEnabled 0)")


class LongPathReach:
    """Whether this process opens a path of any length by its plain form, ``C:\\...``, whoever opens it: CDD's own reads,
    pathlib, ``os.walk``, and every library the process loads. Windows opens a plain path of 260 characters or more only
    in a process marked long-path aware, and marks a process only when its program asks for it and the machine's
    ``LongPathsEnabled`` is 1; with that 0, a story test git wrote at 262 characters was read as gone by validate, a
    refresh and the graph (card b32499681082). ``reach()`` marks this process, and only it, in the block Windows keeps
    for it (the PEB's ``IsLongPathAwareProcess``, read at every path a call names through ``RtlAreLongPathsEnabled``), so
    the machine's setting stays as the person chose it, and no read anywhere has to remember to prefix its path.
    Elsewhere, and on a Windows older than 10 1607, which has no such mark, it does nothing: there ``long_path`` and
    ``walk`` are what reach a long path."""

    # Where the byte of flags holding the mark sits in the process's environment block, and the mark's bit in it.
    _FLAGS_OFFSET = 3
    _LONG_PATH_AWARE = 0x80
    _PROCESS_BASIC_INFORMATION = 0

    def reach(self) -> bool:
        """Mark this process long-path aware, and answer whether it now opens a plain path of any length."""
        if os.name != "nt":
            return False
        import ctypes

        ntdll = ctypes.WinDLL("ntdll")
        enabled = getattr(ntdll, "RtlAreLongPathsEnabled", None)
        if enabled is None:
            return False
        enabled.restype = ctypes.c_ubyte
        if enabled():
            return True
        flags = ctypes.c_ubyte.from_address(self._environment_block(ntdll) + self._FLAGS_OFFSET)
        flags.value |= self._LONG_PATH_AWARE
        if not enabled():
            raise LongPathsNotReached()
        return True

    def _environment_block(self, ntdll) -> int:
        """The address of this process's environment block, as Windows answers it for the process itself."""
        import ctypes

        class BasicInformation(ctypes.Structure):
            _fields_ = [("exit_status", ctypes.c_void_p), ("environment_block", ctypes.c_void_p), ("affinity", ctypes.c_void_p), ("priority", ctypes.c_void_p), ("process", ctypes.c_void_p), ("parent", ctypes.c_void_p)]

        information = BasicInformation()
        query = ntdll.NtQueryInformationProcess
        query.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
        query.restype = ctypes.c_long
        status = query(ctypes.c_void_p(-1), self._PROCESS_BASIC_INFORMATION, ctypes.byref(information), ctypes.sizeof(information), None)
        if status != 0 or not information.environment_block:
            raise LongPathsNotReached()
        return information.environment_block


# Every process that reads the working copy imports this module, so it reaches long paths from its first read.
LONG_PATH_REACH = LongPathReach()
LONG_PATH_REACH.reach()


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


class PathKind(Enum):
    FILE = "file"
    FOLDER = "folder"
    MISSING = "missing"


_READ: ContextVar[dict[str, tuple[PathKind, list[str]]] | None] = ContextVar("harness_graph_file_lines", default=None)
_DOCUMENTS: ContextVar[dict[str, MarkdownText] | None] = ContextVar("harness_graph_file_documents", default=None)


class BuildReads:
    """While a graph build runs (``with BuildReads():``) each path is looked at and read from disk once, and every
    node's *Source* there answers from those lines; when the build ends they are dropped, so the next build, such as a
    refresh after the file changed, reads it as it is then. A build nested inside another shares its lines. A markdown
    file's lines are parsed into one document once too (``FileLines.document``)."""

    def __init__(self) -> None:
        self._token: Token | None = None
        self._documents_token: Token | None = None

    def __enter__(self) -> BuildReads:
        if _READ.get() is None:
            self._token = _READ.set({})
            self._documents_token = _DOCUMENTS.set({})
        return self

    def __exit__(self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None) -> None:
        if self._token is not None:
            _READ.reset(self._token)
            _DOCUMENTS.reset(self._documents_token)
            self._token = self._documents_token = None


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
        path = long_path(self.path)
        if path.is_file():
            return PathKind.FILE, path.read_text(encoding="utf-8").splitlines()
        if not path.is_dir():
            return PathKind.MISSING, []
        lines: list[str] = []
        folder = Path(os.path.abspath(self.path))
        for inside in sorted(Path(found, name) for found, _folders, names in walk(folder) for name in names):
            read = FileLines(inside)
            if inside.suffix.lower() in self.FOLDER_SUFFIXES and read.kind is PathKind.FILE:
                lines.append(f"// {inside.relative_to(folder).as_posix()}")
                lines.extend(read.lines)
        return PathKind.FOLDER, lines
