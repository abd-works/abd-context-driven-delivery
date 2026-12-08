"""An idea file: one markdown file holding an idea, its `# ` heading and the text under it."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

_HEADING = "# "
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
        """Its first `# ` heading; empty when it has none."""
        return next((line[len(_HEADING):].strip() for line in self._lines if line.startswith(_HEADING)), "")

    @property
    def text(self) -> str:
        """Its content after its heading, or all of it when it has none."""
        lines = self._lines
        heading_at = next((index for index, line in enumerate(lines) if line.startswith(_HEADING)), None)
        body = lines if heading_at is None else lines[heading_at + 1 :]
        return "\n".join(body).strip()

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
