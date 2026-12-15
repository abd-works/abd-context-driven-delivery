"""A Python story file as its blocks: `with story`, `with background`, `with scenario`, and step blocks."""

from __future__ import annotations

import ast
import re
from typing import List, Optional, Sequence, Tuple

from cdd_guidance.practices.source_code import CodeBody, CodeLanguage, InsideLines, WrittenBlock
from cdd_guidance.practices.stories.model.story_file import BlockStoryFile, StoryBlock

_STEP_CALLS = frozenset({"given", "when", "then", "and_", "but_"})
# Comments the scenario writes for itself; they are not code the scenario holds.
_OWN_COMMENT = re.compile(r"^\s*#\s*(?:background|background-step|examples):")


class PythonStoryFile(BlockStoryFile):
    """One Python story file, parsed once: its `with story(...)` blocks and the blocks inside each."""

    def story_blocks(self) -> Optional[List[StoryBlock]]:
        """Each `with story(...)` block of the file, one in a function of it among them, as a shared story file writes
        each story for a tier to call with its world (``def add_book_to_cart(world):``); None for a file Python cannot
        parse, whose stories are read from its text."""
        try:
            tree = ast.parse(self.text)
        except SyntaxError:
            return None
        written = [inside for item in tree.body for inside in (item.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) else [item])]
        return [block for block in (PythonBlock(self, item) for item in written) if block.call == "story"]


class PythonBlock(StoryBlock):
    """One `with` block in a Python story file."""

    def __init__(self, file: PythonStoryFile, node: ast.With) -> None:
        self.file = file
        self.node = node

    @property
    def call(self) -> str:
        """The block's call: story, scenario, given, ... ; background for `with background.<scope>`; empty for a
        statement that is no `with` block of a story file."""
        if not isinstance(self.node, ast.With) or not self.node.items:
            return ""
        expression = self.node.items[0].context_expr
        if isinstance(expression, ast.Attribute) and isinstance(expression.value, ast.Name):
            return "background" if expression.value.id == "background" else ""
        if isinstance(expression, ast.Call) and isinstance(expression.func, ast.Name):
            return expression.func.id
        return ""

    @property
    def name(self) -> str:
        expression = self.node.items[0].context_expr
        if isinstance(expression, ast.Call) and expression.args and isinstance(expression.args[0], ast.Constant):
            return str(expression.args[0].value)
        return ""

    @property
    def line_span(self) -> Tuple[int, int]:
        return self.node.lineno - 1, self.node.end_lineno - 1

    @property
    def opening_line(self) -> int:
        """The line, counted from 0, its ``with`` is written on."""
        return self.node.lineno - 1

    is_chained = False
    """A Python step is a block of its own, never chained onto the step before it."""

    @property
    def inside_lines(self) -> List[str]:
        return self.file.lines[slice(*self._inside)]

    @property
    def body(self) -> CodeBody:
        return CodeBody(self.body_text, self.file.language)

    @property
    def language(self) -> CodeLanguage:
        return self.file.language

    @property
    def body_text(self) -> str:
        return "\n".join(self.inside_lines)

    @property
    def text(self) -> str:
        return "\n".join(self.file.lines[self.node.lineno - 1 : self.node.end_lineno])

    def written(self, lead: List[str]) -> WrittenBlock:
        heading = self.file.lines[self.node.lineno - 1 : self._inside[0]]
        written = WrittenBlock(self.file.language, None, heading)
        written.lead = lead
        return written

    def split_inside(self, children: Sequence[StoryBlock]) -> Tuple[List[str], List[List[str]], List[str]]:
        return InsideLines(self.file.lines, self._inside).split([child.line_span for child in children])

    def scenarios(self) -> List[StoryBlock]:
        return self._within("scenario")

    def backgrounds(self, scenarios: Sequence[StoryBlock]) -> List[StoryBlock]:
        return [item for item in self._within("background") if not item._is_inside(scenarios)]

    def steps(self, skip: Sequence[StoryBlock]) -> List[StoryBlock]:
        found = [block for block in self._walked() if block.call in _STEP_CALLS]
        return [item for item in found if not item._is_inside(skip)]

    def setup(self, children: Sequence[StoryBlock]) -> CodeBody:
        """The lines in the block that are no child and none of the comments a scenario writes for itself."""
        first, last = self._inside
        covered = {line for child in children for line in range(child.line_span[0], child.line_span[1] + 1)}
        lines = self.file.lines
        kept = [lines[index] for index in range(first, last) if index not in covered and not _OWN_COMMENT.match(lines[index])]
        return CodeBody("\n".join(kept), self.file.language)

    def _walked(self) -> List["PythonBlock"]:
        """Every statement at or under this block, each as the block it would be."""
        return [PythonBlock(self.file, item) for item in ast.walk(self.node)]

    def _within(self, call: str) -> List["PythonBlock"]:
        """The blocks of one kind inside this block, outermost first and in file order."""
        found = [block for block in self._walked() if block.node is not self.node and block.call == call]
        found.sort(key=lambda item: item.node.lineno)
        return [item for item in found if not item._is_inside([other for other in found if other is not item])]

    def _is_inside(self, blocks: Sequence[StoryBlock]) -> bool:
        return any(block.node.lineno < self.node.lineno <= block.node.end_lineno for block in blocks)

    @property
    def _inside(self) -> Tuple[int, int]:
        """The lines below the `with ...:` opening; comments and blank lines below it belong inside."""
        lines = self.file.lines
        index = self.node.body[0].lineno - 2
        while index > self.node.lineno - 1 and (not lines[index].strip() or lines[index].strip().startswith("#")):
            index -= 1
        return index + 1, self.node.end_lineno
