"""The examples the story explorer's class boxes show, read only from the knowledge graph's edges, the way the class
cards are: each class a card shows holds the examples that demonstrate it (its ``demonstratedThrough`` edges), an example
a step writes beside a linked term and each row of a table that is the class's examples (the class its group heading or
first column's header links), an outline's own rows among them, one row each, from the row each example saves (its
``row`` fact), labelled by its rationale, else its name, and naming each scenario that validates it. A step group names
the rows of the examples its steps observe themselves (``observes`` with no ``through_givens`` fact), not those a Then
observes through its Givens."""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Iterable, List, Tuple

from cdd_guidance.practices.stories.model.markdown.markup import plain_words
from cdd_guidance.practices.stories.model.modelled_areas import THROUGH_GIVENS_FACT
from cdd_guidance.practices.stories.model.term_links import HEADINGS_FACT
from cdd_guidance.practices.ux.model.claude_design.class_cards import ClassCards

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The cell a saved row keeps the heading above its table in, which the scenarios reader adds to the row.
_GROUP = "group"
# The column an examples table gives each example's rationale in: why the example is there, which labels its row.
RATIONALE_COLUMN = "rationale"
# The columns an examples table names each example in, which the label stands for: a story's table's, and an outline's.
_NAME_COLUMNS = ("example", "scenario")
# The node type of a scenario, an outline among them, on the knowledge graph.
_SCENARIO = "Scenario"

class ExampleTables:
    """The example rows of each class, by the key of its card, each row as the explorer holds it: its table's title
    (``t``), the name of the story or outline the table is written in, the table's columns (``c``) and the row's values
    in them (``v``), its rationale and example columns left out, its name (``n``) and its label (``r``), its rationale,
    else its name; and, from its example's own edges, the paths of the scenarios that validate it (``s``), the node ids
    of the members it reads (``u``) and the keys of the classes a heading of its table links (``h``)."""

    def __init__(self, cards: ClassCards) -> None:
        """Rows of the examples that demonstrate the classes cards shows."""
        self._cards = cards
        self.rows: Dict[str, List[dict]] = {}
        # The id of the example each row of a class was read from, by the key of the class's card, place for place.
        self._examples: Dict[str, List[str]] = {}
        # The steps that observe each example, by the example's id, read once from each practice's observes edges.
        self._observers: Dict[str, List[Node]] = {}
        self._observed_in: set = set()
        for class_node in cards.classes():
            self._read_class(class_node)

    def named_by(self, steps: Iterable[Node]) -> Dict[str, List[int]]:
        """The rows of the examples steps observe themselves, by the key of their class, at their places: a Then also
        observes the state its Givens name, through them (``through_givens``), which a box showing what this step names
        leaves to its Givens."""
        observed = {edge.child.node_id for step in steps for edge in self._edges_of(step, "observes") if not edge.facts.get(THROUGH_GIVENS_FACT)}
        named: Dict[str, List[int]] = {}
        for key, examples in self._examples.items():
            places = [place for place, example in enumerate(examples) if example in observed]
            if places:
                named[key] = places
        return named

    def places_of(self, example: str) -> Dict[str, int]:
        """The place of the example whose node id is example among the rows of each class it demonstrates, by the key of
        the class's card."""
        return {key: examples.index(example) for key, examples in self._examples.items() if example in examples}

    def shown(self) -> Dict[str, List[dict]]:
        return {key: list(rows) for key, rows in sorted(self.rows.items())}

    def _read_class(self, class_node: Node) -> None:
        key = self._cards.key_of(class_node)
        for example in self._demonstrating(class_node):
            saved = example.get_fact("row") or {}
            columns, values = _cells({column: value for column, value in saved.items() if column != RATIONALE_COLUMN and column not in _NAME_COLUMNS})
            written_in = example.graph.edges.direct_parent(example)
            row = _row(written_in.name if written_in is not None else class_node.name, columns, values, plain_words(example.name))
            row["r"] = plain_words(str(saved.get(RATIONALE_COLUMN) or "")).strip() or row["n"]
            row["s"] = self._validating(example, written_in)
            used = self._cards.used_by(example)
            if used:
                row["u"] = used
            linked = self._heading_linked(example)
            if linked:
                row["h"] = linked
            self._add(key, example.node_id, row)

    def _heading_linked(self, example: Node) -> List[str]:
        """The keys of the classes a heading of example's table links: each class it demonstrates whose
        ``demonstratedThrough`` edge to it keeps the heading (``headings``)."""
        demonstrated = [edge.child for edge in self._edges_of(example, "demonstrates")]
        return list(dict.fromkeys(self._cards.key_of(named) for named in demonstrated
                                  if any(edge.child is example and edge.facts.get(HEADINGS_FACT) for edge in self._edges_of(named, "demonstratedThrough"))))

    def _demonstrating(self, class_node: Node) -> List[Node]:
        """The examples that demonstrate class_node, each once, an outline's own rows among them."""
        found = [edge.child for edge in self._edges_of(class_node, "demonstratedThrough") if edge.child.get_fact("row")]
        return list({example.node_id: example for example in found}.values())

    def _validating(self, example: Node, written_in: "Node | None") -> List[str]:
        """The paths of the scenarios that validate example, each once: the outline it is a run of, and each scenario
        one of whose steps observes it."""
        edges = example.graph.edges
        observing = [scenario for scenario in (edges.nearest_of_type(step, _SCENARIO) for step in self._observing(example)) if scenario is not None]
        observing.sort(key=lambda scenario: (scenario.source.file, scenario.source.start_line) if scenario.source is not None else ("", 0))
        scenarios = [written_in] if written_in is not None and written_in.type == _SCENARIO else []
        return list(dict.fromkeys(scenario.path for scenario in [*scenarios, *observing]))

    def _observing(self, example: Node) -> List[Node]:
        """The steps that observe example, read from its practice's observes edges the first time one is asked."""
        practice = example.practice
        if id(practice) not in self._observed_in:
            self._observed_in.add(id(practice))
            for edge in practice.reading.in_graph.edge_index.of("observes"):
                self._observers.setdefault(edge.child.node_id, []).append(edge.parent)
        return self._observers.get(example.node_id, [])

    def _edges_of(self, node: Node, kind: str) -> list:
        return node.graph.edges.from_parent(kind, node) if node.practice is not None else []

    def _add(self, key: str, example: str, row: dict) -> int:
        """Add row, read from the example whose id is example, to key's rows; its place among them."""
        self.rows.setdefault(key, []).append(row)
        self._examples.setdefault(key, []).append(example)
        return len(self.rows[key]) - 1


def _cells(row: dict) -> Tuple[List[str], List[str]]:
    """The columns of an example's saved row and its values in them, in plain words; its group, the heading above its
    table, is no column of the table."""
    shown = {column: value for column, value in row.items() if column != _GROUP}
    return list(shown), [plain_words(str(value)).replace("++", "").strip() for value in shown.values()]


def _row(title: str, columns: List[str], values: List[str], name: str) -> dict:
    """A row as the explorer holds it: its table's title, the table's columns, its values in them, and its name."""
    return {"t": title, "c": columns, "v": values, "n": name}
