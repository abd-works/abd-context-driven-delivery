"""The write every render saves a file with: a file already there keeps the line ending it was written with.

A person may keep a file in LF or in CRLF, and a render written over it in the machine's own ending would turn every
line of it, so a diff shows the whole file changed where the render changed a few lines. A file already there is
written back with its own ending, CRLF when it holds one, else LF; a new file takes the machine's own.
"""

from __future__ import annotations

from pathlib import Path


def write_keeping_line_ending(file: Path, text: str) -> None:
    """Write text into file, in UTF-8, with the line ending file already has; the machine's own for a new file."""
    file.write_text(text, encoding="utf-8", newline=line_ending_of(file))


def line_ending_of(file: Path) -> str | None:
    """The line ending a file already there is written with, CRLF or LF; none for a file not there yet."""
    if not file.is_file():
        return None
    return "\r\n" if b"\r\n" in file.read_bytes() else "\n"
