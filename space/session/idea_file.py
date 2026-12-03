"""An idea file: one markdown file holding an idea, its `# ` heading and the text under it."""

from __future__ import annotations

import re
from pathlib import Path

from harness.markdown.identity_mark import IdentityMark

_HEADING = "# "
_STORY = re.compile(r"^#+\s*Story:\s*(.+?)\s*$")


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
    def story_identities(self) -> list[str]:
        """The identities of the stories its `Story:` headings link, in order: the stories of the story map its work is
        about. Each heading links its story by the identity mark at its end (``<!-- id:st-4k2p9x -->``), the one the
        story carries in every format the map is written in, so a story renamed since is still the one it links; a
        heading that carries none links no story yet."""
        return [IdentityMark(line).identity for line in self._lines if self._names_a_story(line) and IdentityMark(line).identity]

    def link_stories(self, identities: dict[str, str]) -> None:
        """Link each `Story:` heading that carries no identity to the story identities holds for the name it gives, by
        writing that identity at its end; a heading identities names no story for stays as it is, and the file is not
        written when no heading is linked."""
        lines = self._path.read_text(encoding="utf-8").splitlines(keepends=True) if self.exists() else []
        linked = [self._linked(line, identities) for line in lines]
        if linked != lines:
            self._path.write_text("".join(linked), encoding="utf-8")

    def _linked(self, line: str, identities: dict[str, str]) -> str:
        """line carrying the identity of the story it names, when it is a `Story:` heading with none that identities
        holds one for; else line as it is."""
        mark = IdentityMark(line)
        story = _STORY.match(mark.words)
        if story is None or mark.identity:
            return line
        return mark.on(identities.get(story.group(1), ""))

    def _names_a_story(self, line: str) -> bool:
        return _STORY.match(IdentityMark(line).words) is not None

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
