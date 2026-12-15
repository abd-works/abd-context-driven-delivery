"""RenderStampsFile. The stamps of the drawings the graph wrote, kept on disk as each is taken, so the next cdd server
refuses to draw over a drawing a person changed since, whether before it started or after (card 335eeb2ad3ed): the stamps
were kept only with a saved graph, and a graph opened by names saves none."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.file_lines import long_path
from harness.process.file_swap import FileSwap
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.render_stamps import RenderStamp

RENDER_STAMPS_FILE_NAME = "render-stamps.jsonl"
# How many bytes the file grows to before it is written again with each drawing's last stamp alone.
_WRITTEN_AGAIN_OVER = 1_000_000


class RenderStampsFile:
    """The file in folder, the one the graph's Change Log is kept in, that holds a line for each stamp taken of a drawing
    and each let go, the last line of a drawing standing, as *ChangeLog* keeps its lines: a server that ends and the one
    started in its place both write it, and neither loses a stamp of the other's. Each drawing is named from folder, so
    the stamps stay true of a checkout that is moved with it."""

    def __init__(self, folder: Path) -> None:
        self._folder = whole_path(folder)
        self._file = self._folder / RENDER_STAMPS_FILE_NAME
        # How far into the file this process has read, and which file that was, since one written again takes its place.
        self._read_to = 0
        self._read_of = 0

    def since_read(self) -> dict[Path, RenderStamp | None]:
        """The last stamp of each drawing written in the file since it was last read, by the drawing's whole path, none
        for one let go; read from its start once it was written again. *RenderStampsUnreadable* names the file
        and the line that is no stamp."""
        try:
            found = os.stat(long_path(self._file))
        except FileNotFoundError:
            self._read_to = 0
            return {}
        if found.st_ino != self._read_of or found.st_size < self._read_to:
            self._read_of, self._read_to = found.st_ino, 0
        if found.st_size == self._read_to:
            return {}
        start = self._read_to
        with open(long_path(self._file), "rb") as kept:
            kept.seek(start)
            # A line another server is still writing has no end yet: it is read whole the next time.
            lines = kept.read().rpartition(b"\n")[0]
        stamps = dict(self._stamp_in(line) for line in lines.split(b"\n") if line.strip())
        self._read_to = start + len(lines) + 1 if lines else start
        if start == 0 and found.st_size > _WRITTEN_AGAIN_OVER:
            self._written_again(stamps)
        return stamps

    def keep(self, drawing: Path, stamp: RenderStamp | None) -> None:
        """Write that stamp is now the drawing's, none for one whose stamp was let go."""
        long_path(self._folder).mkdir(parents=True, exist_ok=True)
        self._end_at_whole_line()
        with open(long_path(self._file), "ab") as kept:
            kept.write(self._line(drawing, stamp))

    def _end_at_whole_line(self) -> None:
        """Take off the end of the file a line its server was stopped before it finished: the next line would join it,
        and every read then refuse both."""
        if not long_path(self._file).is_file():
            return
        with open(long_path(self._file), "r+b") as kept:
            size = kept.seek(0, os.SEEK_END)
            kept.seek(max(size - 1, 0))
            if kept.read() not in (b"", b"\n"):
                kept.seek(0)
                kept.truncate(kept.read().rfind(b"\n") + 1)

    def _written_again(self, stamps: dict[Path, RenderStamp | None]) -> None:
        written = b"".join(self._line(drawing, stamp) for drawing, stamp in stamps.items() if stamp is not None)
        FileSwap(long_path(self._file)).write_bytes(written)
        self._read_of, self._read_to = os.stat(long_path(self._file)).st_ino, len(written)

    def _line(self, drawing: Path, stamp: RenderStamp | None) -> bytes:
        return json.dumps({"drawing": self._name_of(drawing), "stamp": stamp.record if stamp is not None else None}).encode("utf-8") + b"\n"

    def _name_of(self, drawing: Path) -> str:
        try:
            return Path(os.path.relpath(drawing, self._folder)).as_posix()
        except ValueError:
            # On another drive, which no path from the folder reaches.
            return Path(drawing).as_posix()

    def _stamp_in(self, line: bytes) -> tuple[Path, RenderStamp | None]:
        # The stamps' module imports this one.
        from harness.graph.render_stamps import RenderStamp, RenderStampsUnreadable

        try:
            said = json.loads(line)
            stamp = RenderStamp.from_record(said["stamp"]) if said["stamp"] is not None else None
            return whole_path(self._folder / said["drawing"]), stamp
        except (ValueError, KeyError, TypeError) as reason:
            raise RenderStampsUnreadable(f"{self._file} holds a line that is no stamp of a drawing, {line[:200]!r}: {reason}. Delete the line, and the drawing it names is drawn over as it is") from reason
