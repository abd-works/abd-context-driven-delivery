"""An idea file: one markdown file holding an idea, its `# ` heading and the text under it."""

from __future__ import annotations

import re
import threading
import time
from pathlib import Path
from typing import Callable

from space.session.bot_tag import with_bot
from space.session.settled_stamps import RACY_NANOSECONDS

_HEADING = "# "
_TAGS = "Tags:"
_STORY_LINK = re.compile(r"^#+\s*Story:\s*\[[^\]]*\]\(#([^)\s]+)\)\s*$")
_STORY_LINK_TARGET = re.compile(r"\]\(#([^)\s]+)\)")


class IdeaFile:
    """One markdown file holding an idea: a backlog item's file in `.sessions/_backlog/`, or the `<name>.md` a ticket's
    session folder keeps, the item's file moved there when it was started. Its heading names the idea; the text under it
    says what the idea is. A missing file reads as no heading and no text."""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)

    @property
    def path(self) -> Path:
        return self._path

    def exists(self) -> bool:
        return self._path.is_file()

    @property
    def heading(self) -> str:
        """Its first `# ` heading; empty when it has none or is not there. Kept while the file is unchanged
        (*KeptHeadings*), since the board shows every Backlog item by its heading on each read."""
        return KEPT_HEADINGS.of(self._path, self._read_heading)

    def _read_heading(self) -> str:
        return next((line[len(_HEADING):].strip() for line in self._lines if line.startswith(_HEADING)), "")

    @property
    def text(self) -> str:
        """Its content after its heading, or all of it when it has none."""
        lines = self._lines
        heading_at = next((index for index, line in enumerate(lines) if line.startswith(_HEADING)), None)
        body = lines if heading_at is None else lines[heading_at + 1 :]
        return "\n".join(body).strip()

    @property
    def tags(self) -> list[str]:
        """The words its first `Tags:` line lists, parted by commas, such as `Tags: bot:Patterns, urgent`; none when it
        has no such line."""
        line = next((line for line in self.text.splitlines() if line.startswith(_TAGS)), _TAGS)
        return [word for listed in line[len(_TAGS):].split(",") if (word := listed.strip())]

    def add_tag(self, word: str) -> None:
        """Add word to its `Tags:` line, once however often it is added; a file with no such line gets one at the top of
        its text."""
        if word not in self.tags:
            self._write_tags([*self.tags, word])

    def set_bot(self, bot: str) -> None:
        """Make bot the one bot its tags name, or none when bot is empty, its other tags kept."""
        tags = with_bot(self.tags, bot)
        if tags != self.tags:
            self._write_tags(tags)

    def _write_tags(self, tags: list[str]) -> None:
        """Write tags on its `Tags:` line, at the top of its text when it has none; with no tag left, the line goes."""
        line = [f"{_TAGS} {', '.join(tags)}"] if tags else []
        lines = self.text.splitlines()
        at = next((index for index, kept in enumerate(lines) if kept.startswith(_TAGS)), None)
        self.rewrite_text("\n".join([*line, "", *lines] if at is None else [*lines[:at], *line, *lines[at + 1:]]).strip())

    @property
    def story_paths(self) -> list[str]:
        """The paths of the stories its `Story:` headings link, in order: the stories of the story map its work is
        about. Each heading links its story by a link to the story's full path
        (``#### Story: [Add Child Ticket](#maintain-tickets/organize-ticket-hierarchy/add-child-ticket)``), the only way
        a file outside the map names a node; a heading that names a story in words alone links none."""
        return [found.group(1) for found in (_STORY_LINK.match(line) for line in self._lines) if found is not None]

    def follow_story_links(self, moved_to: Callable[[str], str]) -> None:
        """Rewrite the path each `Story:` heading links to as moved_to answers it for that path, as a rename or a move
        of a story on the map does in the same change; the file is not written when no link moved."""
        lines = self._path.read_text(encoding="utf-8").splitlines(keepends=True) if self.exists() else []
        followed = [self._followed(line, moved_to) for line in lines]
        if followed != lines:
            self._path.write_text("".join(followed), encoding="utf-8")

    def _followed(self, line: str, moved_to: Callable[[str], str]) -> str:
        """line with the path its link names moved, when it is a `Story:` heading that links a story; else as it is."""
        if _STORY_LINK.match(line.rstrip()) is None:
            return line
        return _STORY_LINK_TARGET.sub(lambda link: f"](#{moved_to(link.group(1))})", line)

    def write(self, heading: str, text: str) -> None:
        """Write the whole file: heading, when there is one, then text under it."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        headed = f"{_HEADING}{heading}\n\n{text}" if heading else text
        self._path.write_text(headed.rstrip() + "\n", encoding="utf-8")

    def rewrite_text(self, text: str) -> None:
        """Replace the text under its heading, keeping the heading."""
        self.write(self.heading, text)

    @property
    def _lines(self) -> list[str]:
        return self._path.read_text(encoding="utf-8").splitlines() if self.exists() else []


class KeptHeadings:
    """*KeptHeadings* keeps each idea file's heading with the file's stamp, its modification time and size, so a board
    read asks the disk once for each Backlog item instead of opening and reading its file: every system call a read makes
    lets another thread take the cdd server's one interpreter, and on Windows the read waits a clock tick to take it
    back (#222). A file changed within ``RACY_NANOSECONDS`` of the read is read again on the next ask, since a change in
    the same tick of the file system's clock leaves the stamp as it was. The process keeps one (``KEPT_HEADINGS``)."""

    # How many files are kept before all are let go of: a Backlog of more ideas than this reads the rest each time.
    _KEPT_FILES = 4096

    def __init__(self, clock: Callable[[], int] = time.time_ns) -> None:
        self._clock = clock
        self._kept: dict[Path, tuple[tuple[int, int], str]] = {}
        self._lock = threading.Lock()

    def of(self, path: Path, read: Callable[[], str]) -> str:
        """The heading read answers for the file at path, read again only once the file changed; empty when the file is
        not there."""
        try:
            status = path.stat()
        except OSError:
            return ""
        stamp = (status.st_mtime_ns, status.st_size)
        with self._lock:
            kept = self._kept.get(path)
        if kept is not None and kept[0] == stamp:
            return kept[1]
        heading = read()
        if self._clock() - status.st_mtime_ns > RACY_NANOSECONDS:
            with self._lock:
                if len(self._kept) >= self._KEPT_FILES:
                    self._kept = {}
                self._kept[path] = (stamp, heading)
        return heading


# The idea files' headings read in this process.
KEPT_HEADINGS = KeptHeadings()
