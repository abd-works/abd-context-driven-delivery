"""BlockLinks. The links a block of a spec writes to the nodes of other practices, as the lines under its opening line:
a describe's to the class it describes, ``aligns with: [Cart](#shop/cart)``, and an `it`'s to the scenario it makes
executable, ``specifies: [Add one book](#sell-books/fill-cart/add-one-book)``; a comment in code, a plain line in a
realization. Each names its node by its path, so the edge is kept whatever either is called."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from harness.annotations.name import Name
from harness.graph.node_links import LinkText, WrittenLinks

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.moved_in_graph import MovedInGraph
    from harness.graph.persistent_node import PersistentNode

# The sign a code file opens a comment with, in any language a spec is written in.
_COMMENT = r"(?:(?:#|//)\s*)?"


class BlockLinks(WrittenLinks):
    """*BlockLinks* is how a kind of block writes its links of relation: each on a line of its own that says the
    relation's words, such as ``aligns with`` for ``alignsWith``, and the link, kept in the fact the block's reader gives
    them. The BDD schema's ``written:`` blocks name it for each relation (``BddGraphReading.link_writers``)."""

    def __init__(self, relation: str, fact: str) -> None:
        super().__init__(relation, fact)
        self.words = Name(relation).kebab.replace("-", " ")
        self._line = re.compile(rf"^\s*{_COMMENT}{self.words}:\s*(\[[^\]]+\]\(#[^)\s#]+\))\s*$")

    def line_of(self, link: str) -> str:
        """The line link is written on, with no comment sign."""
        return f"{self.words}: {link}"

    def read_on(self, line: str) -> str:
        """The link line writes; empty when it writes none of this relation."""
        found = self._line.match(line)
        return found.group(1) if found is not None else ""

    def opening(self, lines: list[str]) -> list[str]:
        """The links lines open with, one on each line, up to the first line that writes none."""
        found: list[str] = []
        for line in lines:
            link = self.read_on(line)
            if not link:
                break
            found.append(link)
        return found

    def related(self, nodes: Iterable[Node]) -> None:
        """Have each of nodes lead to the node each link it was read with names, of any practice the graph has open; a
        link whose path no node is at leads nowhere until one is."""
        for node in nodes:
            for link in node.get_fact(self.fact) or []:
                target = self._reached(node, LinkText(link).path)
                if target is not None:
                    node.practice.reading.graph.edges.relate(self.relation, node, target)

    def _reached(self, node: Node, path: str) -> Node | None:
        """The node at path, of a type the schema lets the relation lead node to; none when none is."""
        opened = node.practice.reading.graph.practices.opened.values()
        found = (practice.reading.in_graph.node_at_path(path) for practice in opened)
        return next((each for each in found if each is not None and node.schema.leads(node.type, self.relation, each)), None)


class ClassLinks(BlockLinks):
    """*ClassLinks* are a describe's links to the class it describes. A describe that writes none aligns with the class
    its words name, as a read finds it (``BddGraphReading.align_by_name``), so taking the last link out leaves that."""

    def taken(self, moved: MovedInGraph, node: PersistentNode, links: list[str]) -> None:
        super().taken(moved, node, links)
        if not links:
            node._graph_node.practice.reading.align_by_name(node._graph_node)


# How a spec's readers read each relation, as the BDD schema's written: blocks write it.
ALIGNS_WITH = ClassLinks("alignsWith", "class_links")
SPECIFIES = BlockLinks("specifies", "scenario_links")
BLOCK_LINKS = (ALIGNS_WITH, SPECIFIES)


def link_line_written(line: str) -> bool:
    """Whether line writes a link of a block, so is no code, setup or call of its own."""
    return any(links.read_on(line) for links in BLOCK_LINKS)


def links_written(block: Any) -> list[str]:
    """The lines block's links are written on, with no comment sign, in their order; none for a kind that has none."""
    return [links.line_of(link) for links in BLOCK_LINKS for link in getattr(block, links.fact, [])]


def links_read(block: Any, lines: list[str]) -> int:
    """Give block the links lines, those under its opening line, open with; the number of lines that write them."""
    for links in BLOCK_LINKS:
        if hasattr(block, links.fact):
            found = links.opening(lines)
            setattr(block, links.fact, found)
            return len(found)
    return 0
