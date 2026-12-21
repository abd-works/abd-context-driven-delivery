"""PatternedFiles: a node type's template, found by convention (templates/<practice>/<nodeType>.<ext> of its overlay's
folder), filled by plain substitution (CDR 0001), and written as a file of its own or added to the end of the file that
holds it.

Substitution: {{field}} a value, {{field|pascal}} a name in Pascal case, {{field*}} one line for each item of a list,
{{field|quoted}} a list as "A", "B", {{field|hashes}} a number as one # more than it, a markdown heading's level. A line
whose value is empty is left out, and so is a block heading (a line ending in a colon, such as `  where:`) with nothing
under it, so a template holds every block a node may have.

A Python template's imports are its own: written after a file that holds code already, each import the file lacks goes
after the file's last import and the rest after its code, so a file of several rules imports what they stand on once."""

from __future__ import annotations

import re
from pathlib import Path

_PLACEHOLDER = re.compile(r"\{\{(\w+)(\*)?(?:\|(\w+))?\}\}")
_IMPORT = re.compile(r"^(from \S+ import |import )")


def pascal(name: str) -> str:
    words = re.split(r"[_\-\s]+", name)
    return "".join(word[:1].upper() + word[1:] for word in words if word)


class PatternedFiles:
    """Writes a node from its template."""

    def __init__(self, templates: Path) -> None:
        self.templates = templates

    def template(self, practice: str, node_type: str) -> Path | None:
        return next(iter(sorted((self.templates / practice).glob(f"{node_type}.*"))), None)

    def filled(self, template: Path, values: dict) -> str:
        lines: list[str] = []
        for line in template.read_text(encoding="utf-8").splitlines():
            lines += [filled.rstrip() for filled in self._filled_line(line, values)]
        kept = self._without_empty_blocks(lines)
        while kept and not kept[-1].strip():
            kept.pop()
        return "\n".join(kept) + "\n" if kept else ""

    def write(self, path: Path, text: str) -> Path:
        """Writes text as the file at path, or after what the file already holds."""
        path.parent.mkdir(parents=True, exist_ok=True)
        held = path.read_text(encoding="utf-8") if path.is_file() else ""
        held = held if held.strip() else ""
        if held and path.suffix == ".py":
            held, text = self._imports_hoisted(held, text)
        if held and path.suffix == ".py":
            # Python sets top-level definitions two blank lines apart.
            joined = held.rstrip("\n") + "\n\n\n" + text.lstrip("\n")
        else:
            joined = held + ("\n" if held and not held.endswith("\n\n") else "") + text if held else text
        path.write_text(joined, encoding="utf-8")
        return path

    def insert(self, path: Path, text: str, at: int) -> Path:
        """Writes text into the file at path before its line at (counted from 0), set apart from what is above it by
        one blank line, and from what follows by one."""
        lines = path.read_text(encoding="utf-8").splitlines()
        above, below = lines[:at], lines[at:]
        while above and not above[-1].strip():
            above.pop()
        written = ([*above, ""] if above else []) + text.rstrip("\n").splitlines() + (["", *below] if below else [])
        path.write_text("\n".join(written) + "\n", encoding="utf-8")
        return path

    def replace(self, path: Path, start: int, end: int, text: str) -> Path:
        """Writes text over the lines start to end (end not included) of the file at path, keeping one blank line before
        what follows."""
        lines = path.read_text(encoding="utf-8").splitlines()
        below = lines[end:]
        written = lines[:start] + text.rstrip("\n").splitlines() + (["", *below] if below else [])
        path.write_text("\n".join(written) + "\n", encoding="utf-8")
        return path

    def _imports_hoisted(self, held: str, text: str) -> tuple[str, str]:
        """held with each import of text it lacks added after its last import, and text without its imports."""
        lines = text.splitlines()
        imports = [line for line in lines if _IMPORT.match(line)]
        rest = "\n".join(line for line in lines if not _IMPORT.match(line)).strip("\n") + "\n"
        held_lines = held.splitlines()
        missing = [line for line in imports if line not in held_lines]
        if missing:
            last = max((index for index, line in enumerate(held_lines) if _IMPORT.match(line)), default=-1)
            held_lines[last + 1:last + 1] = missing
        return "\n".join(held_lines) + "\n", rest

    def _filled_line(self, line: str, values: dict) -> list[str]:
        found = list(_PLACEHOLDER.finditer(line))
        if not found:
            return [line]
        listed = next((match for match in found if match.group(2)), None)
        if listed:
            return [line.replace(listed.group(0), str(item)) for item in values.get(listed.group(1)) or []]
        filled = line
        for match in found:
            value = self._value(values.get(match.group(1)), match.group(3))
            if not value:
                return []
            filled = filled.replace(match.group(0), value)
        return [filled]

    def _value(self, value, how: str | None) -> str:
        if value is None or value == "" or value == []:
            return ""
        if isinstance(value, bool):
            return "true" if value else "false"
        if how == "quoted":
            return ", ".join(f'"{item}"' for item in value)
        if how == "hashes":
            return "#" * (int(value) + 1)
        if how == "pascal":
            return pascal(str(value))
        return str(value)

    def _without_empty_blocks(self, lines: list[str]) -> list[str]:
        kept: list[str] = []
        for index, line in enumerate(lines):
            if self._is_block_heading(line) and not self._has_items(lines, index):
                continue
            kept.append(line)
        return kept

    def _is_block_heading(self, line: str) -> bool:
        return bool(re.match(r"^\s+[A-Za-z]\w*:$", line))

    def _has_items(self, lines: list[str], index: int) -> bool:
        indent = len(lines[index]) - len(lines[index].lstrip())
        following = next((line for line in lines[index + 1:] if line.strip()), "")
        return len(following) - len(following.lstrip()) > indent
