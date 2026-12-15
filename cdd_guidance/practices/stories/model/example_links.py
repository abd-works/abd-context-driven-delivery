"""ExampleLinks. The examples a step of the Stories graph links explicitly: in markdown, an example's name written as a
link to the example's path on the knowledge graph (``[paid order](#shop/pay/pay-by-card/paid-order)``); in code, an identifier the step's body reads, which its
story file imports from the module the example is declared in. Words that spell an example's name link nothing."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.step_lines import code_words
from cdd_guidance.practices.stories.model.story_recording import imported_modules_of
from cdd_guidance.practices.stories.model.story_tree import EXAMPLE_TYPE

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# An example's name written as a link to its path on the knowledge graph, `[Grand Atlas](#shop/browse/list-books/grand-atlas)`:
# the path of the scenario whose Examples table holds its row, then its own name.
EXAMPLE_LINK = re.compile(r"\[(?P<name>[^\]\n]+)\]\(#(?P<path>[^)\s#]+)\)")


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

    def linking(self, paths: set[str], among: list["Node"] | None = None) -> dict[str, list["Node"]]:
        """Each step whose words link an example at one of paths, and each example a cell of which does, by that path:
        those of among, nodes of the Stories graph, or of the whole graph."""
        found: dict[str, list["Node"]] = {}
        if not paths:
            return found
        for node in among if among is not None else [*self.tree.every_step(), *self.tree.examples()]:
            if node.type != EXAMPLE_TYPE and not self.tree.is_step(node):
                continue
            linked = node.get_fact("example_links") or [] if node.type == EXAMPLE_TYPE else [each.group("path") for each in EXAMPLE_LINK.finditer(written_by(node))]
            for path in paths.intersection(linked):
                found.setdefault(path, []).append(node)
        return found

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
        imported = imported_modules_of(step)
        declared = self._examples_by_file.get(step.source.file, [])
        return [example for example in declared if example.name in read and (example.name in imported or example.source.file == file)]

    @cached_property
    def _examples_by_file(self) -> dict[str, list["Node"]]:
        """The examples of the Stories graph by the story file each is recorded for, read once."""
        return self.tree.examples_by_file()


class ExampleReferences:
    """The ``refersTo`` edges of the Stories practice: an example refers to each example a cell of its table links by
    path (``++[from three subscriptions](#choose-lines/apply-family-discount/from-three-subscriptions)++``), such as a
    cart whose family discount is a tier of another table, so the story explorer can show the example a cell names.
    Words that spell an example's name refer to nothing. Read from the paths every example saves with the graph
    (``example_links``), so the same whichever process holds the graph."""

    def __init__(self, tree: StoryTree) -> None:
        self.tree = tree
        self._edges = tree.stories.graph.edges
        self._examples = ExampleLinks(tree)

    def link(self) -> None:
        """Relate each example to the examples its cells link; a link to itself, or to a path no example is at, relates
        nothing."""
        for example in self.tree.examples():
            self.link_example(example)

    def link_example(self, example: "Node") -> None:
        """Relate example alone to the examples its cells link."""
        for path in example.get_fact("example_links") or []:
            for named in self._examples.at_path(path):
                if named.node_id != example.node_id:
                    self._edges.relate("refersTo", example, named)
