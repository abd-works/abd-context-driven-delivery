"""The examples the story explorer's class boxes show, read from the markdown tables scenario files write, the way the
class cards are read from the model files: a table whose header row or first row links a class's heading in a model
file (``| [cart](../domain-model.md#cart-entity) | lines |``) holds that class's examples, one to a row, each named by
its ``example`` column, else its first. The tables are read from each scenario file and from the markdown files it
links, such as the examples file a sub-epic's stories share. A step group names the rows whose names its words say;
an outline's own rows are added for the classes its steps link when its steps fill their placeholders."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set

from cdd_guidance.practices.stories.model.markdown.markup import MarkdownStep, TABLE_LINE, plain_words
from cdd_guidance.practices.stories.model.story_map import Examples, Step
from cdd_guidance.practices.ux.model.claude_design.class_cards import MODEL_FILE_SUFFIX, ClassCards

# The column that names an example row, when a table has one; else its first column names it.
NAMING_COLUMN = "example"
_HEADING = re.compile(r"^\s*#{1,6}\s+(.+?)\s*$")
_LINK = re.compile(r"\[[^\]\n]+\]\(([^)\s]+)\)")
_SEPARATOR = re.compile(r"^:?-+:?$")
_MARKDOWN = ".md"


class ExampleTables:
    """The example rows of each class, by the key of its card, each row as the explorer holds it: its table's title
    (``t``), the table's columns (``c``), the row's values in them (``v``) and its name (``n``). Each file is read once."""

    def __init__(self, cards: ClassCards) -> None:
        """Rows tied to the classes cards names: a table's class is the card its link opens."""
        self._cards = cards
        self.rows: Dict[str, List[dict]] = {}
        self._read: Set[Path] = set()
        self._outlines: Dict[tuple, List[int]] = {}

    def read(self, steps: Iterable[Step]) -> "ExampleTables":
        """Take the tables of each file steps were read from, and of the markdown files each of those links."""
        for step in steps:
            if isinstance(step, MarkdownStep) and step.source is not None and step.source.file:
                self._read_file(self._cards.root / step.source.file, follow=True)
        return self

    def named_in(self, text: str) -> Dict[str, List[int]]:
        """The rows whose names text says as whole words, in any case, by the key of their class, at their places."""
        said = text.casefold()
        named: Dict[str, List[int]] = {}
        for key, rows in self.rows.items():
            places = [place for place, row in enumerate(rows) if row["n"] and re.search(r"(?<!\w)" + re.escape(row["n"].casefold()) + r"(?!\w)", said)]
            if places:
                named[key] = places
        return named

    def outline(self, key: str, title: str, rows: Examples) -> List[int]:
        """An outline's own rows, its table titled by its name, among key's rows, added once; their places."""
        if (key, title) not in self._outlines:
            self._outlines[(key, title)] = [self._add(key, _row(title, list(example.row), [plain_words(value) for value in example.row.values()], plain_words(example.name)))
                                            for example in rows.values()]
        return list(self._outlines[(key, title)])

    def shown(self) -> Dict[str, List[dict]]:
        return {key: list(rows) for key, rows in sorted(self.rows.items())}

    def _read_file(self, path: Path, follow: bool) -> None:
        path = path.resolve()
        if path in self._read or not path.is_file():
            return
        self._read.add(path)
        lines = path.read_text(encoding="utf-8").splitlines()
        self._read_tables(path.parent, lines)
        if follow:
            for linked in self._linked_files(path.parent, lines):
                self._read_file(linked, follow=False)

    def _read_tables(self, folder: Path, lines: List[str]) -> None:
        """Each table of lines, titled by the heading above it, kept when its header or first row links a class."""
        title, table = "", []
        for line in [*lines, ""]:
            if TABLE_LINE.match(line):
                table.append(line)
                continue
            if table:
                self._take_table(folder, title, table)
                table = []
            heading = _HEADING.match(line)
            if heading:
                title = plain_words(heading.group(1)).strip()

    def _take_table(self, folder: Path, title: str, lines: List[str]) -> None:
        cells = [[cell.strip() for cell in TABLE_LINE.match(line).group(1).split("|")] for line in lines]
        rows = [row for row in cells[1:] if not all(_SEPARATOR.match(cell) for cell in row if cell)]
        key = self._class_of(folder, cells[0]) or (self._class_of(folder, rows[0]) if rows else "")
        if not key or not rows:
            return
        columns = [_words(cell) for cell in cells[0]]
        naming = columns.index(NAMING_COLUMN) if NAMING_COLUMN in columns else 0
        for row in rows:
            values = [_words(cell) for cell in row]
            self._add(key, _row(title, columns, values, values[naming] if naming < len(values) else ""))

    def _class_of(self, folder: Path, cells: List[str]) -> str:
        """The key of the card the first model link in cells opens; empty when none links a class."""
        for cell in cells:
            for target in _LINK.findall(cell):
                key = self._cards.key_for(folder, target)
                if key:
                    return key
        return ""

    def _linked_files(self, folder: Path, lines: List[str]) -> List[Path]:
        """The markdown files lines link, other than model files, as paths from folder."""
        found: List[Path] = []
        for line in lines:
            for target in _LINK.findall(line):
                path = target.partition("#")[0]
                if path.endswith(_MARKDOWN) and not path.endswith(MODEL_FILE_SUFFIX) and "://" not in path:
                    found.append(folder / path)
        return found

    def _add(self, key: str, row: dict) -> int:
        """Add row to key's rows; its place among them."""
        rows = self.rows.setdefault(key, [])
        rows.append(row)
        return len(rows) - 1


def _row(title: str, columns: List[str], values: List[str], name: str) -> dict:
    """A row as the explorer holds it: its table's title, the table's columns, its values in them, and its name."""
    return {"t": title, "c": columns, "v": values, "n": name}


def _words(cell: str) -> str:
    return plain_words(cell).replace("++", "").strip()
