"""The examples the story explorer's class boxes show, read from the knowledge graph the way the class cards are: each
class a card shows holds the examples that demonstrate it (its ``demonstratedThrough`` edges) and every row of a story's
examples table headed by the class's name or a term the steps name it by, wherever a step names that row, one row each,
from the row each example saves (its ``row`` fact), named by the example's name. A step group names the rows of the examples its
Then steps observe (``observes``); an outline's own rows are added for the classes its steps name when its steps fill
their placeholders."""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Iterable, List, Tuple

from cdd_guidance.practices.stories.model.markdown.markup import plain_words
from cdd_guidance.practices.stories.model.story_map import Examples
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.ux.model.claude_design.class_cards import ClassCards

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The cell a saved row keeps the heading above its table in, which the scenarios reader adds to the row.
_GROUP = "group"

class ExampleTables:
    """The example rows of each class, by the key of its card, each row as the explorer holds it: its table's title
    (``t``), the class's name for a class's examples and the outline's for an outline's rows, the table's columns (``c``),
    the row's values in them (``v``) and its name (``n``)."""

    def __init__(self, cards: ClassCards) -> None:
        """Rows of the examples that demonstrate the classes cards shows."""
        self._cards = cards
        self.rows: Dict[str, List[dict]] = {}
        # The id of the example each row of a class was read from, by the key of the class's card, place for place.
        self._examples: Dict[str, List[str]] = {}
        self._outlines: Dict[tuple, List[int]] = {}
        for class_node in cards.classes():
            self._read_class(class_node)

    def named_by(self, steps: Iterable[Node]) -> Dict[str, List[int]]:
        """The rows of the examples steps observe and their own words say, by the key of their class, at their places: a
        Then observes the state its Givens name too, which a box showing what this step names leaves to its Givens."""
        observed = {edge.child.node_id for step in steps for edge in self._edges_of(step, "observes") if _says(step, edge.child)}
        named: Dict[str, List[int]] = {}
        for key, examples in self._examples.items():
            places = [place for place, example in enumerate(examples) if example in observed]
            if places:
                named[key] = places
        return named

    def outline(self, key: str, title: str, rows: Examples) -> List[int]:
        """An outline's own rows, its table titled by its name, among key's rows, added once; their places."""
        if (key, title) not in self._outlines:
            self._outlines[(key, title)] = [self._add(key, "", _row(title, *_cells(example.table_cells), plain_words(example.name))) for example in rows.values()]
        return list(self._outlines[(key, title)])

    def shown(self) -> Dict[str, List[dict]]:
        return {key: list(rows) for key, rows in sorted(self.rows.items())}

    def _read_class(self, class_node: Node) -> None:
        key = self._cards.key_of(class_node)
        for example in self._demonstrating(class_node):
            columns, values = _cells(example.get_fact("row") or {})
            self._add(key, example.node_id, _row(class_node.name, columns, values, plain_words(example.name)))

    def _demonstrating(self, class_node: Node) -> List[Node]:
        """The examples that demonstrate class_node, and the rows of each table headed by a name of the class, each once,
        leaving out an outline's own rows."""
        found = {edge.child.node_id: edge.child for edge in self._edges_of(class_node, "demonstratedThrough")}
        for example in self._story_examples(class_node):
            if self._heads_table_of(str((example.get_fact("row") or {}).get(_GROUP, "")), class_node):
                found.setdefault(example.node_id, example)
        return [example for example in found.values() if example.get_fact("row") and not example.get_fact("outline_row")]

    def _heads_table_of(self, heading: str, class_node: Node) -> bool:
        """Whether heading, the heading above an examples table, names class_node: its name, or a term a step names it by."""
        named = heading.strip()
        return bool(named) and (named.casefold() == class_node.name.casefold() or self._cards.terms_in(named).get(named) == self._cards.key_of(class_node))

    def _story_examples(self, class_node: Node) -> List[Node]:
        """Every example the stories on class_node's graph hold; none on a graph that reads no stories."""
        tree = StoryTree.of_graph(class_node.graph)
        return tree.examples() if tree is not None else []

    def _edges_of(self, node: Node, kind: str) -> list:
        return node.graph.edges.from_parent(kind, node) if node.practice is not None else []

    def _add(self, key: str, example: str, row: dict) -> int:
        """Add row, read from the example whose id is example, to key's rows; its place among them."""
        self.rows.setdefault(key, []).append(row)
        self._examples.setdefault(key, []).append(example)
        return len(self.rows[key]) - 1


def _says(step: Node, example: Node) -> bool:
    """Whether step's own words say example's name, in plain words (``paid order`` for ``paid_order``)."""
    return example.name.replace("_", " ").casefold() in plain_words(step.name).replace("++", "").casefold()


def _cells(row: dict) -> Tuple[List[str], List[str]]:
    """The columns of an example's saved row and its values in them, in plain words; its group, the heading above its
    table, is no column of the table."""
    shown = {column: value for column, value in row.items() if column != _GROUP}
    return list(shown), [plain_words(str(value)).replace("++", "").strip() for value in shown.values()]


def _row(title: str, columns: List[str], values: List[str], name: str) -> dict:
    """A row as the explorer holds it: its table's title, the table's columns, its values in them, and its name."""
    return {"t": title, "c": columns, "v": values, "n": name}
