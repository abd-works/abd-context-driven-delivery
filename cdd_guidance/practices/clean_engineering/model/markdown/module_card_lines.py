"""ModuleCardLines. The lines of one module card, with each fact the card says written in the place the card keeps it,
so every line an edit does not write stays as a person wrote it."""

from __future__ import annotations

import re

from cdd_guidance.practices.clean_engineering.model.module_context_files import ModuleMeta

# The heading the reader of a card opens its next section at (``MarkdownModule.read_body``).
_SECTION = re.compile(r"^##\s")
_CONSTRAINT_HEADING = re.compile(r"^##\s+Constraint\s*$", re.IGNORECASE)
# A stereotype the heading gives the module after its name: `<<Bounded Context>>`.
_MARK = re.compile(r"[ \t]*<<[^>]*>>")


class ModuleFactNotWritable(ValueError):
    """A module's card cannot say the text an edit gives one of its facts: read again, it would say something else, such
    as a constraint whose text opens a section of its own, which the card would read as a class. It names the fact
    edited and says what to do; misread is the fact that would read otherwise, which may be another."""

    def __init__(self, module: str, fact: str, misread: str, given: object, read: object, has_purpose: bool) -> None:
        written = "" if misread == fact else f" {misread}"
        super().__init__(
            f"the {fact} of module {module!r} was not written: its card would then read{written} {read!r}, not {given!r}. {self._advice(fact, has_purpose)}"
        )
        self.fact = fact

    @staticmethod
    def _advice(fact: str, has_purpose: bool) -> str:
        """What to do, so the edit of fact can be made."""
        if fact == "language" and not has_purpose:
            return "The lines that open a card are its description until it has a **Purpose:** bullet. Write the description first with module.edit_description, which adds that bullet, then make this edit again"
        return {
            "language": "Give it text with no line that opens a section (`## `) or is a bullet of the card, such as `- **Purpose:**`",
            "constraint": "Give it text with no line that opens a section (`## `)",
            "seam_terms": "Give each term with no comma in it, since a comma parts one term from the next, and on one line",
            "name": "Give it a name on one line",
        }.get(fact, f"Give its {fact} on one line")


class ModuleCardLines:
    """*ModuleCardLines* holds the lines of one module card, from its `#` heading, and writes one fact of the card at a
    time over them. A fact given no text is taken off the card, with the bullet or the heading that held it."""

    def __init__(self, lines: list[str]) -> None:
        self.lines = list(lines)

    @property
    def language(self) -> str:
        """The lines that open the card, between its heading and its first bullet or section, which define the terms a
        caller uses."""
        return "\n".join(self.lines[1:self._opening_end]).strip()

    @property
    def _opening_end(self) -> int:
        """The line the card's first bullet or section is on, else the end of the card."""
        return next((at for at, line in enumerate(self.lines) if at and (_SECTION.match(line) or ModuleMeta.writes_fact(line))), len(self.lines))

    @property
    def has_purpose(self) -> bool:
        """Whether the card writes a `**Purpose:**` bullet of its own."""
        return self._bullet_at(ModuleMeta.PURPOSE) is not None

    def rename(self, name: str, to: str) -> None:
        """Write to for name, the module's name, in the card's heading."""
        heading = self.lines[0]
        at = heading.rfind(name)
        self.lines[0] = heading[:at] + to + heading[at + len(name):] if at >= 0 else f"# {to}"

    def write_stereotypes(self, stereotypes: list[str]) -> None:
        """Write stereotypes as the `<<Mark>>`s after the name the card's heading names, in place of those it names."""
        named = _MARK.sub("", self.lines[0]).rstrip()
        self.lines[0] = named + "".join(f" <<{each}>>" for each in stereotypes)

    def write_language(self, text: str) -> None:
        """Write text as the card's opening lines."""
        self._written_between(1, self._opening_end, text)

    def write_purpose(self, text: str) -> None:
        """Write text as the card's `**Purpose:**` bullet."""
        self._write_bullet(ModuleMeta.PURPOSE, f"- **Purpose:** {text}" if text else "")

    def write_seam(self, text: str) -> None:
        """Write text as the card's `**Seam (terms):**` bullet."""
        self._write_bullet(ModuleMeta.SEAM, f"- **Seam (terms):** {text}" if text else "")

    def write_dependencies(self, dependencies: list[str]) -> None:
        """Write dependencies as the card's `**Dependencies (one-way):**` bullet."""
        self._write_bullet(ModuleMeta.DEPENDENCIES, f"- **Dependencies (one-way):** {', '.join(dependencies)}" if dependencies else "")

    def write_constraint(self, text: str) -> None:
        """Write text under the card's `## Constraint` heading, or on its `**Constraint:**` bullet when it writes one,
        else under a heading of its own before the card's first other section."""
        heading = next((at for at, line in enumerate(self.lines) if _CONSTRAINT_HEADING.match(line)), None)
        if heading is None and self._bullet_at(ModuleMeta.CONSTRAINT) is not None:
            self._write_bullet(ModuleMeta.CONSTRAINT, f"- **Constraint:** {text}" if text else "")
            return
        if heading is None:
            at = self._own_end
            self._written_between(at, at, f"## Constraint\n\n{text}" if text else "")
            return
        end = next((at for at, line in enumerate(self.lines) if at > heading and _SECTION.match(line)), len(self.lines))
        self._written_between(heading, end, f"{self.lines[heading]}\n\n{text}" if text else "")

    def _written_between(self, start: int, end: int, text: str) -> None:
        """Write text over the lines from start to end, one blank line between it and what stands before and after."""
        before, after = self.lines[:start], self.lines[end:]
        while before and not before[-1].strip():
            before.pop()
        parts = [part for part in (before, text.split("\n") if text else [], after) if part]
        self.lines = parts[0] + [line for part in parts[1:] for line in ["", *part]]

    def _bullet_at(self, bullet: "re.Pattern[str]") -> int | None:
        """The line bullet matches among those the module itself writes, above the card's first section: the bullets below
        it are those of a part of the module."""
        return next((at for at, line in enumerate(self.lines[: self._own_end]) if bullet.match(line.strip())), None)

    @property
    def _own_end(self) -> int:
        """The line the card's first section is on, else the end of the card."""
        return next((at for at, line in enumerate(self.lines) if _SECTION.match(line)), len(self.lines))

    def _write_bullet(self, bullet: "re.Pattern[str]", written: str) -> None:
        """Write written over the line bullet matches, or take that line out when written is empty; a bullet the card
        lacks goes after its last bullet, else after the paragraph under the heading."""
        found = self._bullet_at(bullet)
        if found is not None:
            self.lines[found:found + 1] = [written] if written else []
            return
        if not written:
            return
        bullets = [at for at, line in enumerate(self.lines[: self._own_end]) if line.strip().startswith("- **")]
        if bullets:
            self.lines.insert(bullets[-1] + 1, written)
            return
        at = 1
        while at < len(self.lines) and not self.lines[at].strip():
            at += 1
        while at < len(self.lines) and self.lines[at].strip() and not self.lines[at].startswith("#"):
            at += 1
        # The bullet stands apart from the paragraph above it and from a heading below it, each by one blank line.
        self.lines[at:at] = ["", written, ""] if at < len(self.lines) and self.lines[at].startswith("#") else ["", written]
