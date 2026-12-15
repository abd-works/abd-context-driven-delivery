"""CodeScopes. What the code of one file reaches outside every class and function it declares: a module's own lines, and
the setups, observations and cleanups of a spec, whose links to the code under test keep no lines (card e8ba6f4fecb3)."""

from __future__ import annotations

import re
from functools import cached_property
from typing import TYPE_CHECKING, Iterable

from cdd_guidance.practices.clean_engineering.model.base_class_model import MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.model.code_names import CodePlace, placed_in
from cdd_guidance.practices.clean_engineering.reading.code_file import CodeFile, CodeSpan, ReadOn, SpanReach

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The kinds of node whose code the practice reads itself.
_DECLARED = ("OoadClass", "Operation", "Property")
# A spec keeps what its setups make on `self`, outside any class, and reads it there as a local is read.
_STATE = re.compile(r"(?<![\w.])self\.(?=\w)")


class ScopeRead:
    """What code, the code of one scope of the file, held, reads each member it names on."""

    def __init__(self, held: list[str], code: str, reach: SpanReach) -> None:
        self._read_at = {placed_in(held, 1, code, at): read for at, read in reach.read_on.items()}

    def read_at(self, place: CodePlace) -> ReadOn | None:
        return self._read_at.get(place)


class CodeScopes:
    """The lines of file, held, outside the classes and functions it declares, read scope by scope: nodes are every
    practice's nodes written in the file, and a line is in scope of another when each block around it, such as a
    context of a spec, is around the other too, so a context reads what the setups around it make and nothing a context
    beside it does."""

    def __init__(self, held: list[str], file: CodeFile, nodes: Iterable["Node"]) -> None:
        self._held = [_STATE.sub(lambda found: " " * len(found.group(0)), line) for line in held]
        self._file = file
        self._declared: set[int] = set()
        self._blocks: list[range] = []
        for node in nodes:
            span = range(node.source.start_line, (node.source.end_line or node.source.start_line) + 1)
            if node.type not in _DECLARED:
                self._blocks.append(span)
            elif node.name != MODULE_FUNCTION_HOLDER:
                self._declared.update(span)
        self._read: dict[frozenset[int], ScopeRead] = {}

    def holds(self, line: int) -> bool:
        """Whether line is outside every class and function the file declares."""
        return line not in self._declared

    def read_at(self, place: CodePlace) -> ReadOn | None:
        """What the member named at place is read on, as the code in scope there says."""
        return self.around(place.line).read_at(place)

    def read_after(self, expression: str, name: str, line: int) -> ReadOn | None:
        """What name would be read on after expression, as the code in scope at line says."""
        blocks = self._around[line - 1]
        code = f"{self._code(self._lines_around(blocks))}\n{_STATE.sub('', expression)}.{name}"
        return self._file.reach_of(CodeSpan(code, before=self._innermost_first(blocks))).read_on.get(len(code) - len(name))

    def given_in_scope(self, name: str, line: int) -> tuple[list[int], list[int]]:
        """The lines in scope at line that give name, a local or what a spec keeps on `self`, a value in the innermost
        block that does, whose value is the one there, then those of the blocks around it."""
        giving = re.compile(rf"(?<![\w.$]){re.escape(name)}\s*(?::[^=]+)?=(?!=)")
        lines = sorted(each for each in self._lines_around(self._around[line - 1]) if giving.search(self._held[each - 1]))
        innermost = max((self._around[each - 1] for each in lines), key=len, default=frozenset())
        within = [each for each in lines if self._around[each - 1] == innermost]
        return within, [each for each in lines if each not in within]

    def around(self, line: int) -> ScopeRead:
        """What the code in scope at line reaches."""
        blocks = self._around[line - 1]
        if blocks not in self._read:
            self._read[blocks] = self._scope(blocks)
        return self._read[blocks]

    @cached_property
    def _around(self) -> list[frozenset[int]]:
        """The blocks around each line, each by its place among the file's blocks."""
        around: list[set[int]] = [set() for _line in self._held]
        for at, span in enumerate(self._blocks):
            for line in span:
                if line <= len(around):
                    around[line - 1].add(at)
        return [frozenset(each) for each in around]

    def _scope(self, blocks: frozenset[int]) -> ScopeRead:
        code = self._code(self._lines_around(blocks))
        return ScopeRead(self._held, code, self._file.reach_of(CodeSpan(code, before=self._innermost_first(blocks))))

    def _lines_around(self, blocks: frozenset[int]) -> frozenset[int]:
        return frozenset(line for line in range(1, len(self._held) + 1) if self.holds(line) and self._around[line - 1] <= blocks)

    def _innermost_first(self, blocks: frozenset[int]) -> str:
        """The code in scope within blocks, each block's own before that of the one around it: a name is read as the
        first code that gives it a value does, and the innermost block that sets it is the one that counts."""
        lines = self._lines_around(blocks)
        owners = sorted({self._around[line - 1] for line in lines}, key=len, reverse=True)
        return "\n".join(self._code(frozenset(line for line in lines if self._around[line - 1] == owner)) for owner in owners)

    def _code(self, lines: frozenset[int]) -> str:
        """The code of lines alone, each where it is in the file."""
        return CodeSpan.code_of("".join(text if line in lines else "\n" for line, text in enumerate(self._held, 1)))
