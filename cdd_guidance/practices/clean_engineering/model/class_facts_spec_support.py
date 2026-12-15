"""Spec support for the tools of a class and a module: *ShopOnGraph*, one small example read into a knowledge graph of
its own, written as module cards, model documents, Python and TypeScript, which holds every fact those tools edit, and
*Fact*, one line of a table of edits made on it. A new fact is one more line of the table, not an example of its own."""

from __future__ import annotations

import inspect
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cdd_guidance.practices.clean_engineering.model.base_class_model import Module, OoadClass
from harness.graph.declared_kinds_spec_support import FileOnGraph
from harness.graph.persistent_node import OwnLinesNotWritten, PersistentNode
from harness.markdown.format import Format
from space.session.spec_support.spec_folders import SPEC_FOLDERS

DESK_CARD = "desk/.context/desk-model.md"
DESK = "desk/desk.py"
SHOP_CARD = "shop/.context/shop-model.md"
SHOP_MODULE = "shop/.context/module-context.md"
TILL_CARD = "till/.context/till-model.md"
LEDGER = "shop/ledger.py"
TILL = "till/till.ts"

FILES = {
    "shop/.context/module-context.md": "# shop\n\n- **Purpose:** Keep what was sold.\n- **Seam (terms):** Ledger\n- **Dependencies (one-way):** none\n\n## Constraint\n\nOne ledger for a shop.\n",
    "till/.context/module-context.md": "# till\n\n- **Purpose:** Take the money.\n- **Seam (terms):** Till\n- **Dependencies (one-way):** `shop`\n\n## Constraint\n\nOne sale at a time.\n",
    SHOP_CARD: """# shop

## Ledger

Keeps what was sold.

------
+ entries: list[str]
+ total: int
----
+ record(entry: str): str
\tappend(entry)
\t// an entry is kept once
+ close(): None
+ reopen(): None
+ {static} empty(): Ledger

## Journal

------
+ pages: int
----
+ turn(): None

## Shelf

------
----
""",
    LEDGER: '''"""The shop's ledger."""

from dataclasses import dataclass


class Ledger:
    """Keeps what was sold."""

    entries: list[str]
    # << composition >>
    # 1
    total: int = 0

    def __init__(self, entries: list[str]) -> None:
        self.entries = entries

    # Kept once.
    @logged
    async def record(self, entry: str, *, loud: bool = False, **rest: int) -> str:
        """Keep entry."""
        # an entry is kept once
        self.entries.append(entry)

        return entry

    def close(
        self,
    ) -> None:
        self.entries = []

    def reopen(self) -> None: ...

    @staticmethod
    def empty() -> "Ledger":
        return Ledger([])


class Journal:
    pages: int = 0

    def turn(self) -> None:
        self.pages += 1


class Shelf:
    pass


def audit(ledger: Ledger) -> int:
    return len(ledger.entries)
''',
    "desk/.context/module-context.md": "# desk\n\n- **Purpose:** Hand lines over.\n- **Seam (terms):** Desk\n",
    DESK_CARD: """# desk

## Desk

Where lines are handed over.

+ Desk(lines: list[Line])
------
+ lines: list[Line]
+ taken: int
----
+ count(): int
+ take(amount: int): None
	// the amount is never negative

## Line

------
+ price: int
	// in pence
----

## Runner

------
----
+ run(): None
	---<<raises>>--> Line
+ stop(): None
---<<asks>>--> Desk
---<<tells>>--> Desk

## Tray

Where the lines wait.

- **Emptying.** The Tray is emptied at the end of the day.
- **Holding the Lines.** The Tray holds each line until it is taken.

------

// Emptying
+ empty(): None

// Holding the Lines
+ lines: list[Line]
+ hold(line: Line): None
""",
    DESK: '''from dataclasses import dataclass


class Desk:
    """Where lines are handed over."""

    lines: list["Line"]
    taken: int = 0

    def __init__(self, lines: list["Line"]) -> None:
        self.lines = lines

    @property
    def count(self) -> int:
        return len(self.lines)

    async def take(self, amount: int, *, loud: bool = False) -> None:
        # the amount is never negative
        assert amount >= 0

        self.taken += amount


@dataclass
class Line:
    price: int = 0


class Runner:
    def run(self) -> None:
        """Run."""


class Tray:
    """Where the lines wait."""

    lines: list["Line"]

    def empty(self) -> None:
        self.lines = []

    def hold(self, line: "Line") -> None:
        self.lines.append(line)
''',
    TILL_CARD: """# till

## Till

------
+ owner: string
+ count: number
----
+ sell(item: string, price: number): number
+ close(): void

## Drawer

------
+ notes: number
----
+ open(): void
	-> Till.close
	// opened once a sale
""",
    TILL: """/** Takes the money. */
export class Till {
  // << composition >>
  private readonly owner: string;
  count: number = 0;

  constructor(owner: string) {
    this.owner = owner;
  }

  /** Sell one item. */
  @logged()
  async sell(item: string, price: number = 1): Promise<number> {
    this.count += price;

    return price;
  }

  public close(
    loud?: boolean,
  ): void {
    this.count = 0;
  }
}

export class Drawer {
  notes = 0;

  open(): void {
    // opened once a sale
    this.notes = 1;
  }
}
""",
}


class ShopOnGraph(FileOnGraph):
    """The example's files, read into a knowledge graph of their own, with an edit made by a class's or a module's tool
    in the file that names it and then written in each other format that holds it, as the change log has it written."""

    def __init__(self, files: dict[str, str] = FILES) -> None:
        self.root = Path(SPEC_FOLDERS.made())
        self._key = "clean_engineering"
        # A spec's blocks, which a class's tools write too, are BDD's nodes.
        self._beside = ["bdd"] if any(file.endswith("_spec.py") for file in files) else []
        for relative, text in files.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8", newline="\n")
        self.practice = self._read()

    def _read(self) -> Any:
        from harness.graph.graph import Graph

        graph = Graph()
        files = sorted(path.relative_to(self.root).as_posix() for path in self.root.rglob("*") if path.is_file())
        graph.load_files(str(self.root), [*self._beside, self._key], files)
        return graph.practices.named(self._key)

    def read(self) -> Any:
        """The practice of a graph that reads the files as they are now."""
        return self._read()

    def text_of(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8") if (self.root / file).is_file() else ""

    def edited(self, kind: type[PersistentNode], path: str, file: str, tool: str, arguments: dict[str, Any]) -> Any:
        """Make tool's edit, named by file, of the node at path, then write it in each other format holding the node."""
        node = kind.from_graph_node(self.node(path), self.practice, file)
        if not hasattr(getattr(kind, tool), "__wrapped__"):
            # The tool only says what another of the node's tools is to write, the one the change log keeps.
            node.edit_member = lambda member, declaration: self.edited(kind, path, file, "edit_member", {"member": member, "declaration": declaration})
            return getattr(node, tool)(**arguments)
        change = node.change(tool, {name: value if isinstance(value, str) else json.dumps(value) for name, value in arguments.items()})
        change.named_before.update(node.names_before_edit(tool, change.arguments) if hasattr(node, "names_before_edit") else {})
        # Marked as the change log does, so an edit that calls its base's own is one edit.
        with node.persisted_on.changes.making():
            answered = inspect.unwrap(getattr(kind, tool))(node, **arguments)
        # A module's folder, which the graph reads it from, is written in no format.
        others = [format for format, place in node._graph_node.places.items() if format not in (node.lines_format, "graph")]
        # A code file that writes the edit on its own lines as it is made, as it does a rename, has it written already.
        written_after = Format(node.lines_format).is_code and not node._writes_own_lines(tool)
        for format in [*([node.lines_format] if written_after else []), *others]:
            assert node.lines_written_in(format, change), f"{format} was not written"
        answered.written_everywhere(change)
        for declaring, path in answered.__dict__.pop("_overrides_left", []):
            override = self.practice.reading.graph.node(declaring)
            self.edited(OoadClass, override.path, override.source.file, "rename_override", {"member": path, "name": arguments["name"]})
        return answered


def held_of(practice: Any) -> list[tuple]:
    """What the graph holds of each class, member and module: its path, its lines, where else it is written, what its
    card says of it, and the fields a class holds."""
    nodes = [node for node in practice.reading.in_graph.nodes() if node.type != "File" and node.source is not None]
    return sorted((node.path, node.type, node.source.file, node.source.start_line, node.source.end_line, *_said_of(node)) for node in nodes)


def _said_of(node: Any) -> tuple[str, ...]:
    facts = ("held_fields", "stereotypes", "bases", "card_purpose", "card_seam_terms", "card_dependencies", "names_seam", "names_constraint", "child_parent_in_context") if node.type in ("OoadClass", "Module") else ("card_line", "card_notes", "concept", "return_type", "value_type", "type_hint", "body_fingerprint")
    places = sorted((format, place.file, place.line) for format, place in node.places.items())
    held = [node.get_fact(fact) if node.has_fact(fact) else "" for fact in facts]
    return (str(places), *(str(sorted(each.items()) if isinstance(each, dict) else each) for each in held))


@dataclass(frozen=True)
class Fact:
    """One edit of one fact of the example: what it is, the tool that makes it with its arguments, on the node at path,
    and the lines each file then writes, or writes no more."""

    says: str
    path: str
    tool: str
    arguments: dict[str, Any]
    writes: dict[str, str]
    writes_no_more: dict[str, str] = field(default_factory=dict)
    kind: type[PersistentNode] = OoadClass

    def unwritten(self, shop: ShopOnGraph) -> list[str]:
        """What each file should write once the edit is made and does not, or still writes and should not."""
        missing = [f"{file} lacks {text!r}" for file, text in self.writes.items() if text not in shop.text_of(file)]
        return [*missing, *(f"{file} still writes {text!r}" for file, text in self.writes_no_more.items() if text in shop.text_of(file))]


class FactsEdited:
    """Each edit of a table made in turn on one example, named by the files of one kind, the classes' cards or their
    code: ``unwritten``, by each edit a file did not write, what it lacks, or why the edit was refused; and what the
    graph held at the end (``held``) beside what a read of the files then gives (``read_afresh``); the example's files,
or those given."""

    def __init__(self, facts: tuple[Fact, ...], named_by: dict[str, str], files: dict[str, str] = FILES) -> None:
        self.unwritten: dict[str, list[str]] = {}
        shop = ShopOnGraph(files)
        for fact in facts:
            try:
                shop.edited(fact.kind, fact.path, named_by[fact.path.split("/")[0]], fact.tool, fact.arguments)
                lacks = fact.unwritten(shop)
            except (ValueError, AssertionError, OwnLinesNotWritten) as refused:
                lacks = [f"{type(refused).__name__}: {refused}"]
            if lacks:
                self.unwritten[fact.says] = lacks
        self.held, self.read_afresh = held_of(shop.practice), held_of(shop.read())
        shop.removed()


def refusal_of(tool: str, path: str, file: str, files: dict[str, str] = FILES, by_hand: dict[str, str] | None = None, **arguments: Any) -> tuple[str, bool]:
    """The name of the failure tool refuses arguments with, on the class at path of the example's files, or those
    given, and whether each file is as it was (``refused_with``)."""
    refused, is_as_it_was = refused_with(tool, path, file, files, by_hand, **arguments)
    return (type(refused).__name__, is_as_it_was) if refused is not None else ("", False)


def refused_with(tool: str, path: str, file: str, files: dict[str, str] = FILES, by_hand: dict[str, str] | None = None, node_kind: type[PersistentNode] = OoadClass, **arguments: Any) -> tuple[Exception | None, bool]:
    """The failure tool refuses arguments with, on the class, or the node of node_kind, at path of files, once each file of
    by_hand is written by hand after the graph read them, and whether each file is as it was; no failure when the edit is made."""
    shop = ShopOnGraph(files)
    for changed, text in (by_hand or {}).items():
        (shop.root / changed).write_text(text, encoding="utf-8", newline="\n")
    try:
        shop.edited(node_kind, path, file, tool, arguments)
    except Exception as refused:  # noqa: BLE001 - the spec asks which failure it is
        return refused, all(shop.text_of(file) == text for file, text in {**files, **(by_hand or {})}.items())
    finally:
        shop.removed()
    return None, False
