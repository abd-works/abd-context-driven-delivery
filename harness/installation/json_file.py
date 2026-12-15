"""One file holding a JSON object, read and written whole by the object that owns it."""
from __future__ import annotations

import io
import json
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Mapping

from harness.process.answer_reads import ANSWER_READS, AnswersGiven
from harness.process.file_settling import is_settled
from harness.process.file_swap import STAGED_SUFFIX, SWAP_RETRY_SECONDS, SWAP_SECONDS, FileSwap
from harness.process.lock_file import LockFile, LockFileHeld

# How long a change waits for another holder of the file to let go.
_HOLD_SECONDS = 30.0
# What follows the file's name in the name of the lock file beside it.
_LOCK_SUFFIX = ".lock"
# The files a write or a change leaves beside any JSON file, as .gitignore patterns: the staged text and the lock file.
# A folder that is committed leaves both out, since git would add staged text that is renamed away as it reads it.
LEFT_BESIDE = (f"*{STAGED_SUFFIX}", f"*{_LOCK_SUFFIX}")


class JsonFileUnreadable(ValueError):
    """A JSON file holds something other than a JSON object. Nothing is written over it, so what it holds stays for a
    person to repair. An owner whose file says more about what to do raises its own kind of this error."""

    def __init__(self, path: Path, cause: Exception) -> None:
        super().__init__(self.message(path, cause))
        self.path = path
        self.cause = cause

    def message(self, path: Path, cause: Exception) -> str:
        return f"{path} is not a readable JSON object ({cause})"


class JsonFileBusy(LockFileHeld):
    """Another holder kept a JSON file for longer than a change waits for it, so the change was not made."""

    def __init__(self, file: Path, holder: int, waited_seconds: float) -> None:
        self.file = file
        super().__init__(file.with_name(f"{file.name}{_LOCK_SUFFIX}"), holder, waited_seconds)

    def message(self) -> str:
        return f"{self.file} is held for a change by another caller, and was not let go in {self.waited_seconds:g} seconds"


class _ChangeLock(LockFile):
    """The lock file beside a JSON file, held from one change's read to its write."""

    def __init__(self, file: Path) -> None:
        super().__init__(file.with_name(f"{file.name}{_LOCK_SUFFIX}"), _HOLD_SECONDS)
        self.file = file

    def _refused(self) -> Exception:
        return JsonFileBusy(self.file, self.holder, self.wait_seconds)


class JsonFile:
    """One file holding a JSON object, such as ``.context/config.json`` or an install's ``diagnostics.json``. A missing
    file reads as empty, and the file is written indented with a closing newline, so a person can read and compare it.
    A file holding anything but a JSON object raises the owner's kind of *JsonFileUnreadable*, so an owner never saves a
    partial object over what a person wrote. A file only programs read, such as a saved knowledge graph of several
    megabytes, is written ``compact``: on one line, without the spaces indenting would add to every value. A file several
    processes change, such as a chat's prompt queue, is ``held`` from each change's read to its write. A read or a write
    refused while another process holds the file is tried again for ``held_seconds``, then raised: a file read under a
    lock others wait on, such as a chat's state, waits less than the seconds a swap usually takes."""

    def __init__(self, path: Path, unreadable: type[JsonFileUnreadable] = JsonFileUnreadable, compact: bool = False, held_seconds: float = SWAP_SECONDS) -> None:
        self.path = Path(path)
        self._unreadable = unreadable
        self._compact = compact
        self._held_seconds = held_seconds

    def exists(self) -> bool:
        return self.path.is_file()

    @property
    def version(self) -> tuple[int, ...] | None:
        """What changes whenever the file is written: its identity, last-written time and size (*FileSwap.version*);
        none while there is no file."""
        return FileSwap(self.path).version

    def read(self) -> dict[str, Any]:
        """The object the file holds; empty when there is no file."""
        if not self.path.is_file():
            return {}
        try:
            text = self._text()
        except OSError as error:
            raise self._unreadable(self.path, error) from error
        return self._parsed(text)

    def _parsed(self, text: str) -> dict[str, Any]:
        """The object text holds, refused as the owner's kind of *JsonFileUnreadable* when it holds no object."""
        try:
            data = json.loads(text)
        except ValueError as error:
            raise self._unreadable(self.path, error) from error
        if not isinstance(data, dict):
            raise self._unreadable(self.path, TypeError(f"expected an object, found {type(data).__name__}"))
        return data

    def write(self, json_object: Mapping[str, Any]) -> Path:
        """Write json_object as the whole file, making its folder when there is none. The text is written beside the file and
        renamed over it, so a reader, or another chat's call writing the same file at once, never meets half of it. A
        file that already holds the same text is left as it is, so nothing watching it is woken to read it again."""
        text = (json.dumps(dict(json_object), separators=(",", ":")) if self._compact else json.dumps(dict(json_object), indent=2)) + "\n"
        if self._holds(text):
            return self.path
        FileSwap(self.path, self._held_seconds).write_text(text)
        return self.path

    @contextmanager
    def held(self) -> Iterator[None]:
        """Hold the file for one change, from its read to its write, so a change another thread or process makes to the
        same file waits its turn and none is lost. The hold is the operating system's lock on the lock file beside the
        file, which ends when the holder lets go or its process ends, however it ends: a killed holder blocks nobody,
        and the lock file it leaves holds nothing. Each hold is its own *LockFile*, so two threads exclude each other as
        two processes do. A wait longer than _HOLD_SECONDS raises *JsonFileBusy*."""
        with _ChangeLock(self.path).held():
            yield

    def _text(self) -> str:
        """The file's text, without the byte-order mark an editor may have saved at its start, read so that a swap of
        the file may happen meanwhile (*FileSwap.opened_to_read*). Windows refuses a read for the moment another
        process swaps the file in, so a refusal is tried again until ``held_seconds`` pass."""
        deadline = time.monotonic() + self._held_seconds
        while True:
            try:
                return self._read_letting_swaps("utf-8-sig")
            except PermissionError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(SWAP_RETRY_SECONDS)

    def _holds(self, text: str) -> bool:
        try:
            return self._read_letting_swaps("utf-8") == text
        except OSError:
            return False

    def _read_letting_swaps(self, encoding: str) -> str:
        """The file's text, its line endings read as ``\\n``, as ``Path.read_text`` reads them, from a file opened so
        that a swap may take its place meanwhile."""
        with io.TextIOWrapper(FileSwap(self.path).opened_to_read(), encoding=encoding) as text:
            return text.read()



class _KeptParse:
    """What one version of a file held: its text and the object parsed from it."""

    def __init__(self, version: tuple[int, ...], text: str, data: dict[str, Any]) -> None:
        self.version = version
        self.text = text
        self.data = data


class KeptJsonFile(JsonFile):
    """A *JsonFile* many calls of the process read at once, such as a chat's prompt queue, which every robot polls: its
    text is read and parsed once for each version of the file (*JsonFile.version*), and every reader in the process,
    through any *KeptJsonFile* of the same path, is given a copy of that parse. A read costs one ``stat`` while the
    file is unchanged, where reading and parsing it held the interpreter, and kept the file open, for every reader in
    turn: one queue.show_segment read a queue of 145 cards 97 times, and every other call of the server waited
    (card d81405192281). A write of the object the file already holds compares it with the kept text, reading
    nothing."""

    # The latest parse of each file, by its path, for the whole process.
    _KEPT: dict[Path, _KeptParse] = {}
    _KEEPING = threading.Lock()

    def read(self) -> dict[str, Any]:
        """A copy of the object the file holds, so a reader changing it changes nothing kept; empty when there is no
        file. The version is asked before the text is read, so what is kept for it is never older than it."""
        version = self.version
        if version is None:
            return {}
        kept = self._KEPT.get(self.path)
        if kept is None or kept.version != version:
            try:
                text = self._text()
            except OSError as error:
                raise self._unreadable(self.path, error) from error
            kept = _KeptParse(version, text, self._parsed(text))
            with self._KEEPING:
                self._KEPT[self.path] = kept
        return _copied(kept.data)

    def _holds(self, text: str) -> bool:
        kept = self._KEPT.get(self.path)
        if kept is not None and kept.version == self.version:
            return kept.text == text
        return super()._holds(text)


def _copied(value: Any) -> Any:
    """A copy of a JSON value, each object and list in it its own: about half the time a parse of the same text takes."""
    if type(value) is dict:
        return {key: _copied(item) for key, item in value.items()}
    if type(value) is list:
        return [_copied(item) for item in value]
    return value


class HeldJsonFile:
    """A *JsonFile* that many reads ask in quick succession, such as a session's ``session.json``, which one board read
    asks thousands of times. It holds what it read and reads the file again only once the file's last-written time or
    size changes, so a change another process writes is still seen, at the cost of one ``stat`` per read, or one per
    answer for a holder handed the answers its reader gives. A file written within the last moments (*is_settled*) may be
    written again in the same moment with as many bytes, leaving its time and size as they were, so it is read again on
    every read, or once for each answer."""

    def __init__(self, file: JsonFile, answers: AnswersGiven | None = None) -> None:
        self._file = file
        # What the file held, and the time and size it had when it was read.
        self._held: tuple[tuple[int, int], dict[str, Any]] | None = None
        # The answers the process gives from the file's owner, such as a session's sessions: while one is being given,
        # the file's time and size are asked once for it rather than on every read, since one board answer reads a
        # project's config.json thousands of times. None, or no answer being given, asks them on every read.
        self._answers = answers
        # The answer the file's time and size were last asked in, and what they were.
        self._checked: tuple[int, tuple[int, int] | None] | None = None
        # The answer the file was last read in; none when it was read outside an answer.
        self._read_in: int | None = None

    @property
    def path(self) -> Path:
        return self._file.path

    def read(self) -> dict[str, Any]:
        """A copy of the object the file holds, so a caller changing it changes nothing held; empty when there is no file."""
        held = self.reading
        return dict(held[1]) if held is not None else {}

    @property
    def reading(self) -> tuple[tuple[int, int], dict[str, Any]] | None:
        """The read the file's content is held from: the same object for as long as that content still answers, a new
        one each time the file is read again, and none when there is no file. A reader that works something out from the
        content keeps it for as long as the reading is the same object, as a board read keeps the formats each fidelity
        switches on; it never changes the content it holds."""
        version = self._version()
        held = self._held
        if version is None:
            return None
        if held is None or held[0] != version or not self._is_trusted(version):
            held = (version, self._file.read())
            self._held = held
            self._read_in = self._answer
        return held

    def _is_trusted(self, version: tuple[int, int]) -> bool:
        """Whether what was read at version still answers: the file was written long enough ago, or it was read in the
        answer being given, which reads it once."""
        return is_settled(version[0]) or (self._answer is not None and self._read_in == self._answer)

    @property
    def _answer(self) -> int | None:
        return self._answers.current if self._answers is not None else None

    def write(self, json_object: Mapping[str, Any]) -> Path:
        """Write json_object as the whole file and begin a new answer, so no read in this process, through this holder
        or another of the same file, answers what the file held before."""
        self._held = None
        self._checked = None
        self._read_in = None
        try:
            return self._file.write(json_object)
        finally:
            ANSWER_READS.begin()

    def _version(self) -> tuple[int, int] | None:
        """The file's last-written time and size, asked once for the answer being given, else on every read."""
        answer = self._answer
        checked = self._checked
        if answer is not None and checked is not None and checked[0] == answer:
            return checked[1]
        version = self._stat()
        if answer is not None:
            self._checked = (answer, version)
        return version

    def _stat(self) -> tuple[int, int] | None:
        try:
            status = self._file.path.stat()
        except FileNotFoundError:
            return None
        return status.st_mtime_ns, status.st_size
