"""ReplayLists: the scenarios a tier's spec file names when it replays a shared story file, read from the calls of
``replay`` it makes and written again in place, so the file still loads once a scenario is renamed or taken out.

Each list names a scenario by its path under its sub-epic, its story's and its own name as the knowledge graph writes
them in a path (``open-any-board/open-a-board``), never by its title: a list joined by title text named two scenarios of
one name under two stories as one, and a join by text breaks with no sign when either side is reworded."""

from __future__ import annotations

import ast
import io
import tokenize
from dataclasses import dataclass

_LOAD, _REPLAY = "load_shared", "replay"
# The name a table of reasons is written under when the replay is given none.
_LEFT_OUT = "LEFT_OUT"
_OPENS, _CLOSES = ("(", "[", "{"), (")", "]", "}")
# Tokens that write no part of an element: the line ends and comments between elements.
_BETWEEN = (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT)


@dataclass(frozen=True)
class _Named:
    """One element of a list that names a scenario: its path, the place of the string that writes it, and the place of
    the whole element, a reason written after the name among it, each from one offset of the text to another. ``comma``
    is where the comma after it ends, none after the last."""

    name: str
    quoted: tuple[int, int]
    element: tuple[int, int]
    comma: int | None


class ReplayLists:
    """*ReplayLists* are the lists text, a tier's spec file, gives ``replay`` with the shared story file called slug
    (``replay(load_shared(__file__, "open-boards"), ServerTier(), LEFT_OUT, only=WIRING)``): the scenarios it replays
    alone, and those it leaves out with why, each named by its path (``listed_as``) and written in the call or under
    the module's name the call gives. ``replay`` refuses a path the shared story file holds no scenario at, so no list
    may keep one. A file that replays no such shared story file, or that Python cannot parse, names none."""

    def __init__(self, text: str, slug: str) -> None:
        self.text = text
        self._slug = slug
        # Where each load of the shared story file writes its name.
        self._loads: list[tuple[int, int]] = []
        # Where the first replay of it is called, the statement that calls it begins, and the table of reasons it is
        # given to leave scenarios out (none when it is given none) start and end.
        self._replay: tuple[int, int] | None = None
        self._statement = 0
        self._left_out: tuple[int, int] | None = None
        self._starts = [0]
        for line in text.splitlines(keepends=True):
            self._starts.append(self._starts[-1] + len(line))
        self._named = [each for start, end in self._collections(slug) for each in self._elements(start, end)]

    @property
    def paths(self) -> set[str]:
        """The path of each scenario its lists name."""
        return {each.name for each in self._named}

    def renamed(self, old: str, new: str) -> str:
        """The text with the path new in place of the path old wherever a list names it, quoted as old was where new
        can be."""
        text = self.text
        for each in sorted(self._of(old), key=lambda each: each.quoted, reverse=True):
            start, end = each.quoted
            text = text[:start] + _quoted_as(text[start:end], new) + text[end:]
        return text

    def story_renamed(self, old: str, new: str) -> str:
        """The text with each path under the story whose path's last part is old under new, the story renamed."""
        kept = self
        for path in sorted(path for path in self.paths if path.partition("/")[0] == old):
            kept = ReplayLists(kept.renamed(path, f"{new}/{path.partition('/')[2]}"), self._slug)
        return kept.text

    def left_out_as(self, path: str, reason: str) -> str:
        """The text with the scenario at path left out of the tier for reason: put last in the table of reasons the
        replay is given, or in a ``LEFT_OUT`` table written above the line that calls it when it is given none, and
        taken out of the scenarios it runs alone (``only``), so it is named once."""
        kept = ReplayLists(self.without(path), self._slug) if path in self.paths else self
        return kept._left_out_put(path, reason)

    def without(self, name: str) -> str:
        """The text with each element naming the path name taken out of its list, its whole lines where it stands
        alone on them."""
        text = self.text
        for each in sorted(self._of(name), key=lambda each: each.element, reverse=True):
            start, end = self._taken_out(each)
            text = text[:start] + text[end:]
        return text

    def naming_only(self, names: set[str]) -> str:
        """The text with each element naming a scenario at none of the paths names taken out of its list."""
        kept = self
        for name in sorted(self.paths - names):
            kept = ReplayLists(kept.without(name), self._slug)
        return kept.text

    def replaying(self, slug: str) -> str:
        """The text with each load of the shared story file loading the one called slug instead."""
        text = self.text
        for start, end in sorted(self._loads, reverse=True):
            text = text[:start] + _quoted_as(text[start:end], slug) + text[end:]
        return text

    @property
    def replays(self) -> bool:
        """Whether the file loads the shared story file."""
        return bool(self._loads)

    def _of(self, name: str) -> list[_Named]:
        # One list may be given to the replay twice, or to two replays, and is written once.
        return list(dict.fromkeys(each for each in self._named if each.name == name))

    def _taken_out(self, each: _Named) -> tuple[int, int]:
        """From where to where the text goes with the element: its lines, its comment at their end among them, when no
        other element stands on them; else the element with the comma that parts it from the next, or from the one
        before when it is the last."""
        start, end = each.element[0], each.comma or each.element[1]
        line_start = self.text.rfind("\n", 0, start) + 1
        line_end = self.text.find("\n", end) + 1 or len(self.text)
        after = self.text[end:line_end].strip()
        if not self.text[line_start:start].strip() and (not after or after.startswith("#")):
            return line_start, line_end
        if each.comma is not None:
            return start, end + len(self.text[end:line_end]) - len(self.text[end:line_end].lstrip(" "))
        before = self.text[:start].rstrip()
        return (len(before) - 1 if before.endswith(",") else start), end

    def _collections(self, slug: str) -> list[tuple[int, int]]:
        """Where each list, set or table of names the replays of slug are given starts and ends."""
        try:
            module = ast.parse(self.text)
        except SyntaxError:
            return []
        self._loads = [self._place(node.args[1]) for node in ast.walk(module) if _loads(node, slug)]
        assigned = {target.id: node.value for node in module.body if isinstance(node, ast.Assign) for target in node.targets if isinstance(target, ast.Name)}
        found = []
        for statement in module.body:
            for call in ast.walk(statement):
                if _replays(call, slug, assigned):
                    found.extend(self._given(call, statement, assigned))
        return list(dict.fromkeys(found))

    def _given(self, call: ast.Call, statement: ast.stmt, assigned: dict[str, ast.expr]) -> list[tuple[int, int]]:
        """Where each list, set or table of names call, a replay of the shared story file in statement, is given
        starts and ends; the first such call kept as the one a scenario left out is written for."""
        left_out = [keyword.value for keyword in call.keywords if keyword.arg == "left_out"] or call.args[2:3]
        if self._replay is None:
            self._replay, self._statement = self._place(call), self._starts[statement.lineno - 1]
            held = assigned.get(left_out[0].id) if left_out and isinstance(left_out[0], ast.Name) else (left_out or [None])[0]
            self._left_out = self._place(held) if isinstance(held, ast.Dict) else None
        found = []
        for given in (*call.args[1:], *(keyword.value for keyword in call.keywords)):
            held = assigned.get(given.id) if isinstance(given, ast.Name) else given
            if isinstance(held, (ast.List, ast.Tuple, ast.Set, ast.Dict)):
                found.append(self._place(held))
        return found

    def _left_out_put(self, path: str, reason: str) -> str:
        """The text with path: reason put last in the table of reasons the replay is given, or in a new ``LEFT_OUT``
        table above its statement, which it is then given; the text as it is when it replays nothing."""
        entry = f"{_quoted_as(chr(34) * 2, path)}: {_quoted_as(chr(34) * 2, reason)}"
        if self._replay is None:
            return self.text
        if self._left_out is None:
            close = self._replay[1] - 1
            table = f"{_LEFT_OUT} = {{\n    {entry},\n}}\n\n"
            text = self.text[:close] + f", left_out={_LEFT_OUT}" + self.text[close:]
            return text[:self._statement] + table + text[self._statement:]
        start, end = self._left_out
        close = end - 1
        held = self.text[start + 1:close]
        if "\n" not in self.text[start:end]:
            return self.text[:close] + (f"\n    {entry},\n" if not held.strip() else f", {entry}") + self.text[close:]
        before = held.rstrip()
        comma = "" if before.endswith((",", "{")) or not before.strip() else ","
        line_start = self.text.rfind("\n", 0, close) + 1
        inner = start + 1 + len(before)
        return self.text[:inner] + comma + self.text[inner:line_start] + f"    {entry},\n" + self.text[line_start:]

    def _place(self, node: ast.expr) -> tuple[int, int]:
        """Where node starts and ends in the text."""
        return self._offset(node.lineno, node.col_offset), self._offset(node.end_lineno, node.end_col_offset)

    def _offset(self, line: int, column: int) -> int:
        """Where column of line, which Python counts in bytes, is in the text."""
        start = self._starts[line - 1]
        return start + len(self.text[start:self._starts[line]].encode("utf-8")[:column].decode("utf-8"))

    def _elements(self, start: int, end: int) -> list[_Named]:
        """Each element, between the brackets at start and end, whose first string is its name."""
        before = self.text[:start]
        line, column = before.count("\n"), start - (before.rfind("\n") + 1)
        found: list[_Named] = []
        held: list[tuple[tokenize.TokenInfo, int, int]] = []
        depth = 0
        for token in tokenize.generate_tokens(io.StringIO(self.text[start:end]).readline):
            first, last = (self._starts[line + at - 1] + (column if at == 1 else 0) + place for at, place in (token.start, token.end))
            closes_all = token.string in _CLOSES and depth == 1
            if token.type == tokenize.OP and (closes_all or (token.string == "," and depth == 1)):
                found.extend(_named(held, None if closes_all else last))
                held = []
                if closes_all:
                    break
                continue
            if depth and token.type not in _BETWEEN:
                held.append((token, first, last))
            if token.type == tokenize.OP:
                depth += (token.string in _OPENS) - (token.string in _CLOSES)
        return found


def _named(held: list[tuple[tokenize.TokenInfo, int, int]], comma: int | None) -> list[_Named]:
    """The element the tokens held write, when it opens with the string that names a scenario."""
    if not held or held[0][0].type != tokenize.STRING:
        return []
    token, start, end = held[0]
    return [_Named(ast.literal_eval(token.string), (start, end), (start, held[-1][2]), comma)]


def _replays(node: ast.AST, slug: str, assigned: dict[str, ast.expr]) -> bool:
    """Whether node calls ``replay`` on the shared story file called slug, loaded in the call or under a name."""
    if not (_calls(node, _REPLAY) and node.args):
        return False
    given = node.args[0]
    return _loads(assigned.get(given.id) if isinstance(given, ast.Name) else given, slug)


def listed_as(path: str) -> str:
    """How a list of a tier's spec file names the scenario at path, a path of the knowledge graph: its story's part and
    its own, the path under the sub-epic its shared story file holds."""
    return "/".join(path.split("/")[-2:])


def _calls(node: ast.AST | None, name: str) -> bool:
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == name


def _loads(node: ast.AST | None, slug: str) -> bool:
    """Whether node loads the shared story file called slug."""
    return _calls(node, _LOAD) and len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and node.args[1].value == slug


def _quoted_as(written: str, name: str) -> str:
    """name as a Python string in the quote mark of written, or in the other when name holds that mark."""
    mark = written[-1]
    if mark in name:
        mark = "'" if mark == '"' else '"'
    escaped = name.replace("\\", "\\\\").replace(mark, f"\\{mark}")
    return f"{mark}{escaped}{mark}"
