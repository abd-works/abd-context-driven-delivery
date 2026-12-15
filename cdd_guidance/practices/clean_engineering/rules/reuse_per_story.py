"""Clean Engineering: the code grows more slowly than the stories it delivers, because each new story reuses what is
already there. Two facts measure it, read from the whole graph: the stories the story map holds for every thousand lines
of production code, and the stories for every module. Both should rise as stories are added; a change that lowers
either added code or modules that existing ones could have carried."""

from __future__ import annotations

import weakref
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.earlier_reads import EarlierReads
from harness.graph.practice_rule import SCOPE_ALL, PracticeGraphRule
from harness.graph.violation import Finding

from cdd_guidance.practices.source_code import CODE_LANGUAGES

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.graph import Graph
    from harness.graph.rule_context import RuleCheckContext
    from harness.graph.rule_reach import ChangeSoFar
    from harness.guidance.guidance import PracticeGuidance

LINES_PER_MEASURE = 1000
_CODE_SUFFIXES = frozenset(suffix for language in CODE_LANGUAGES for suffix in language.suffixes)


@dataclass(frozen=True)
class ReusePerStory:
    """How much code and how many modules the stories cost: the reuse facts a change should raise, never lower."""

    stories: int
    code_lines: int
    modules: int

    @property
    def stories_per_thousand_lines(self) -> float:
        return round(self.stories * LINES_PER_MEASURE / self.code_lines, 2) if self.code_lines else 0.0

    @property
    def stories_per_module(self) -> float:
        return round(self.stories / self.modules, 2) if self.modules else 0.0

    def said(self) -> str:
        return (
            f"{self.stories} stories over {self.code_lines} lines of production code and {self.modules} modules: "
            f"{self.stories_per_thousand_lines:g} stories per thousand lines, {self.stories_per_module:g} stories per module."
        )


class IncreaseReusePerStory(PracticeGraphRule):
    """Lists the reuse facts once, on the first module, as a candidate: whether a change lowered them takes a
    comparison with the same facts before the change, which a judge reads from the graph of the branch's base."""

    slug = "increase-reuse-per-story"
    node_types = ("Module",)
    requires_judge = True
    # Stated at the code fidelity alone, as the module measures are: it counts the lines bodies hold.
    code_fidelity_only = True
    scope = SCOPE_ALL
    # It reads the lines of the practice's operations, and counts the stories of every practice (``changed_by``).
    reads = EarlierReads(frozenset({"line_count"}))

    def __init__(self) -> None:
        # The stories each practice was last checked with, by the practice.
        self._stories_checked: weakref.WeakKeyDictionary[PracticeGuidance, int] = weakref.WeakKeyDictionary()

    def changed_by(self, change: "ChangeSoFar", practice: "PracticeGuidance") -> bool:
        """Whether a refresh changed the lines it counts (``reads``), or the stories the graph holds since it last ran."""
        return self._stories_checked.get(practice) != self._stories(practice.reading.graph) or super().changed_by(change, practice)

    def check_practice(self, context: "RuleCheckContext") -> list[Finding]:
        modules = sorted(context.nodes("Module"), key=lambda module: module.source.file or module.name)
        stories = self._stories_checked[context.practice] = self._stories(context.graph)
        if not modules or not stories:
            return []
        measured = ReusePerStory(stories, self._code_lines(context), len(modules))
        said = (
            f"{measured.said()} Compare both with the same facts before this change. If either went down, look for the "
            "reuse it missed: an existing class, module, tool or library that could carry the new story, an abstraction "
            "two stories now share, and code the new code replaces that can be removed."
        )
        return [Finding(modules[0], said, candidate=True)]

    def _stories(self, graph: "Graph | None") -> int:
        if graph is None:
            return 0
        return sum(len(practice.reading.in_graph.nodes("Story")) for practice in graph.practices.opened.values())

    def _code_lines(self, context: "RuleCheckContext") -> int:
        """The lines of the operations read from production code files, not from a model document or a test."""
        operations: list["Node"] = context.nodes("Operation")
        # Each file is weighed once: the graph holds tens of thousands of operations in a few thousand files.
        files = {operation.source.file or "" for operation in operations}
        production = {file for file in files if self._is_production_code(context, file)}
        return sum(operation.get_fact("line_count", 0) or 0 for operation in operations if (operation.source.file or "") in production)

    def _is_production_code(self, context: "RuleCheckContext", file: str) -> bool:
        return Path(file).suffix in _CODE_SUFFIXES and context.practice.is_production_code(file)
