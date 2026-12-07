"""ExampleLinks. The examples a step of the Stories graph links explicitly: in markdown, an example's name written as a
link to the example's path on the knowledge graph (``[paid order](#shop/pay/pay-by-card/paid-order)``); in code, an identifier the step's body reads, which its
story file imports from the module the example is declared in. Words that spell an example's name link nothing."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.step_lines import code_words
from cdd_guidance.practices.stories.model.story_tree import EXAMPLE_TYPE

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# An example's name written as a link to its path on the knowledge graph, `[Grand Atlas](#shop/browse/list-books/grand-atlas)`:
# the path of the scenario whose Examples table holds its row, then its own name.
EXAMPLE_LINK = re.compile(r"\[[^\]\n]+\]\(#(?P<path>[^)\s#]+)\)")


def written_by(step: "Node") -> str:
    """What a step writes its links in: its words with the links they carry (``written_text``), which every step saves
    with the graph; its name for a step read with none. Never the lines around it, which may hold the steps after it."""
    return step.get_fact("written_text") or step.name


class ExampleLinks:
    """The examples each step of the tree links, found by path or by the identifiers its code reads."""

    def __init__(self, tree: StoryTree) -> None:
        self.tree = tree
        self._in_graph = tree.stories.in_graph

    def of(self, step: "Node") -> list["Node"]:
        """The examples step links, in the order it links them: those its words link, then those its code reads."""
        found = {example.node_id: example for example in [*self.linked_in(written_by(step)), *self._read_by(step)]}
        return list(found.values())

    def linked_in(self, written: str) -> list["Node"]:
        """The examples written links by their paths, in its order."""
        return [example for found in EXAMPLE_LINK.finditer(written) for example in self.at_path(found.group("path"))]

    def at_path(self, path: str) -> list["Node"]:
        """The example at path; none when no example is there."""
        node = self._in_graph.node_at_path(path)
        return [node] if node is not None and node.type == EXAMPLE_TYPE else []

    def _read_by(self, step: "Node") -> list["Node"]:
        """The examples of step's own story file whose identifier its body reads as code, never in a comment or a
        string, each one its story file imports, from its examples module, or declares itself."""
        body = step.get_fact("body_text") or ""
        if not body:
            return []
        file = step.get_fact("code_file") or step.source.file
        read = code_words(body, PurePosixPath(file).suffix.lower())
        imported = step.get_fact("imported_modules") or {}
        declared = self._examples_by_file.get(step.source.file, [])
        return [example for example in declared if example.name in read and (example.name in imported or example.source.file == file)]

    @cached_property
    def _examples_by_file(self) -> dict[str, list["Node"]]:
        """The examples of the Stories graph by the story file each is recorded for, read once."""
        return self.tree.examples_by_file()
