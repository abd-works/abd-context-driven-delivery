"""Every fact a class's and a module's node tools edit, one line of a table each, made on one example written as cards,
Python and TypeScript: an edit named by a class's card, or by the code that declares it, is written in both, every other
line as a person wrote it, and leaves the knowledge graph holding what a read of the files then gives."""

import importlib
import sys
from pathlib import Path
from typing import Any

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import Module, OoadClass
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import DESK, DESK_CARD, LEDGER, SHOP_CARD, SHOP_MODULE, TILL, TILL_CARD, Fact, FILES, FactsEdited, ShopOnGraph, refusal_of, refused_with
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject
from cdd_guidance.practices.clean_engineering.reading.card_drift import SEAM_TERM_MISSING
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_LEDGER, _SHELF, _JOURNAL = "shop/ledger", "shop/shelf", "shop/journal"
_DESK = "desk/desk"
_TRAY = "desk/tray"
_LINE = "desk/line"
_TILL, _DRAWER = "till/till", "till/drawer"

# Each member declared again, moved, handed over, added, renamed and removed, in the order they are made.
MEMBERS = (
    Fact("an operation declared again", _LEDGER, "edit_member", {"member": f"{_LEDGER}/record", "declaration": "record(entry: str, loud: bool, at: int = 0): int", "description": "Keep entry at at."},
         {SHOP_CARD: "+ record(entry: str, loud: bool, at: int = 0): int\n\t// Keep entry at at.\n\tappend(entry)\n\t// an entry is kept once\n",
          LEDGER: '    # Kept once.\n    @logged\n    async def record(self, entry: str, *, loud: bool = False, at: int = 0, **rest: int) -> int:\n        """Keep entry at at."""\n        # an entry is kept once\n        self.entries.append(entry)\n\n        return entry\n'}),
    Fact("a property declared again under another name", _LEDGER, "edit_member", {"member": f"{_LEDGER}/total", "declaration": "sum: float"},
         {SHOP_CARD: "+ sum: float\n", LEDGER: "    # << composition >>\n    # 1\n    sum: float = 0\n"}),
    Fact("a default taken off and a doc comment written", _LEDGER, "edit_member", {"member": f"{_LEDGER}/sum", "declaration": "sum: float =", "description": "What was taken."},
         {LEDGER: "    # << composition >>\n    # 1\n    # What was taken.\n    sum: float\n"}),
    Fact("a property its constructor sets", _LEDGER, "edit_member", {"member": f"{_LEDGER}/entries", "declaration": "lines: list[Line]"},
         {SHOP_CARD: "+ lines: list[Line]\n", LEDGER: "    def __init__(self, lines: list[Line]) -> None:\n        self.lines = lines\n"}),
    Fact("a static operation made a class method", _LEDGER, "edit_member", {"member": f"{_LEDGER}/empty", "declaration": "{classmethod} empty(at: int): Ledger"},
         {SHOP_CARD: "+ {static} empty(at: int): Ledger\n", LEDGER: '    @classmethod\n    def empty(cls, at: int) -> "Ledger":\n        return Ledger([])\n'}),
    Fact("an operation made a property", _LEDGER, "edit_member", {"member": f"{_LEDGER}/close", "declaration": "{property} is_open: bool"},
         {SHOP_CARD: "+ is_open: bool\n----\n", LEDGER: "    @property\n    def is_open(\n        self,\n    ) -> bool:\n        self.entries = []\n"}),
    Fact("an operation moved before another", _LEDGER, "move_member_before", {"member": f"{_LEDGER}/empty", "other": f"{_LEDGER}/reopen"},
         {SHOP_CARD: "+ {static} empty(at: int): Ledger\n+ reopen(): None\n", LEDGER: "        return Ledger([])\n\n    def reopen(self) -> None: ...\n\n\nclass Journal"}),
    Fact("a property moved before another", _LEDGER, "move_member_before", {"member": f"{_LEDGER}/sum", "other": f"{_LEDGER}/lines"},
         {SHOP_CARD: "------\n+ sum: float\n\t// What was taken.\n+ lines: list[Line]\n+ is_open: bool\n----\n", LEDGER: "    sum: float\n    lines: list[Line]\n\n    def __init__"}),
    Fact("an operation renamed", _LEDGER, "rename_member", {"member": f"{_LEDGER}/reopen", "name": "open_again"},
         {SHOP_CARD: "+ open_again(): None\n", LEDGER: "    def open_again(self) -> None: ...\n"}),
    Fact("an operation handed to a class with none", _LEDGER, "move_member_to", {"member": f"{_LEDGER}/open-again", "to": _SHELF},
         {SHOP_CARD: "## Shelf\n\n------\n----\n+ open_again(): None\n", LEDGER: "class Shelf:\n    def open_again(self) -> None: ...\n\n\ndef audit"}),
    Fact("a constructor added to a card with none", _JOURNAL, "new_member", {"declaration": "Journal(pages: int)"},
         {SHOP_CARD: "## Journal\n\n+ Journal(pages: int)\n------\n+ pages: int\n----\n+ turn(): None\n\n## Shelf", LEDGER: "    def __init__(self, pages: int) -> None:\n        self.pages = pages\n"}),
    Fact("an operation removed", _JOURNAL, "remove_member", {"member": f"{_JOURNAL}/turn"}, {}, {SHOP_CARD: "+ turn", LEDGER: "def turn"}),
    Fact("a property its constructor sets removed", _JOURNAL, "remove_member", {"member": f"{_JOURNAL}/pages"},
         {LEDGER: "class Journal:\n    def __init__(self) -> None:\n        pass\n\n\nclass Shelf"}, {SHOP_CARD: "pages", LEDGER: "pages"}),
    Fact("a TypeScript operation declared again", _TILL, "edit_member", {"member": f"{_TILL}/sell", "declaration": "sell(item: string, at: Date): Sale", "description": "Sell item at at."},
         {TILL_CARD: "+ sell(item: string, at: Date): Sale\n", TILL: "  /** Sell item at at. */\n  @logged()\n  async sell(item: string, at: Date): Promise<Sale> {\n    this.count += price;\n\n    return price;\n"}),
    Fact("a TypeScript parameter added before another", _TILL, "new_parameter", {"member": f"{_TILL}/sell", "declaration": "price?: number", "before": "at"},
         {TILL_CARD: "+ sell(item: string, price?: number, at: Date): Sale\n", TILL: "  async sell(item: string, price?: number, at: Date): Promise<Sale> {\n"}),
    Fact("a TypeScript parameter removed", _TILL, "remove_parameter", {"member": f"{_TILL}/sell", "parameter": "at"},
         {TILL_CARD: "+ sell(item: string, price?: number): Sale\n", TILL: "  async sell(item: string, price?: number): Promise<Sale> {\n"}),
    Fact("a TypeScript operation made static and private", _TILL, "edit_member", {"member": f"{_TILL}/close", "declaration": "- {static} close(loud?: boolean, now: boolean = true): void"},
         {TILL_CARD: "+ {static} close(loud?: boolean, now: boolean = true): void\n", TILL: "  private static close(\n    loud?: boolean,\n    now: boolean = true,\n  ): void {\n    this.count = 0;\n"}),
    Fact("a TypeScript field its constructor sets", _TILL, "edit_member", {"member": f"{_TILL}/owner", "declaration": "keeper: Person"},
         {TILL_CARD: "+ keeper: Person\n", TILL: "  private readonly keeper: Person;\n  count: number = 0;\n\n  constructor(keeper: Person) {\n    this.keeper = keeper;\n  }\n"}),
    Fact("a TypeScript operation moved before another", _TILL, "move_member_before", {"member": f"{_TILL}/close", "other": f"{_TILL}/sell"},
         {TILL_CARD: "----\n+ {static} close(loud?: boolean, now: boolean = true): void\n+ sell(", TILL: "    this.count = 0;\n  }\n\n  /** Sell item at at. */\n"}),
    Fact("a TypeScript field handed to another class", _TILL, "move_member_to", {"member": f"{_TILL}/count", "to": _DRAWER},
         {TILL_CARD: "+ notes: number\n+ count: number\n----\n", TILL: "  notes = 0;\n  count: number = 0;\n\n  open"}),
    Fact("a TypeScript field its constructor sets removed", _TILL, "remove_member", {"member": f"{_TILL}/keeper"}, {TILL: "  constructor() {\n  }\n"}, {TILL_CARD: "keeper", TILL: "keeper"}),
)

# What the class says of its members besides declaring them, and the classes it acts on.
PARTS = (
    Fact("a property marked a relationship", _DESK, "new_relationship", {"member": f"{_DESK}/lines", "kind": "composition", "cardinality": "1..*"},
         {DESK_CARD: "+ << composition >> lines: list[Line]\n\t// 1..*\n", DESK: '    # << composition >>\n    # 1..*\n    lines: list["Line"]\n'}),
    Fact("a relationship of another kind", _DESK, "edit_relationship", {"member": f"{_DESK}/lines", "kind": "aggregation"},
         {DESK_CARD: "+ << aggregation >> lines: list[Line]\n\t// 1..*\n", DESK: '    # << aggregation >>\n    # 1..*\n    lines: list["Line"]\n'}),
    Fact("an invariant of a property added", _DESK, "new_invariant", {"member": f"{_DESK}/lines", "text": "a line is handed over once"},
         {DESK_CARD: "\t// 1..*\n\t// a line is handed over once\n", DESK: '    # 1..*\n    # a line is handed over once\n    lines: list["Line"]\n'}),
    Fact("a relationship taken off", _DESK, "remove_relationship", {"member": f"{_DESK}/lines"},
         {DESK_CARD: "+ lines: list[Line]\n\t// a line is handed over once\n", DESK: '    # a line is handed over once\n    lines: list["Line"]\n'}),
    Fact("an invariant reworded", _DESK, "edit_invariant", {"member": f"{_DESK}/lines", "invariant": "a line is handed over once", "text": "a line is handed over whole"},
         {DESK_CARD: "\t// a line is handed over whole\n", DESK: "    # a line is handed over whole\n"}, {DESK_CARD: "over once", DESK: "over once"}),
    Fact("an invariant of an operation added", _DESK, "new_invariant", {"member": f"{_DESK}/take", "text": "the till is open"},
         {DESK_CARD: "\t// the amount is never negative\n\t// the till is open\n"}, {DESK: "the till is open"}),
    Fact("an invariant of an operation reworded", _DESK, "edit_invariant", {"member": f"{_DESK}/take", "invariant": "the amount is never negative", "text": "the amount is over zero"},
         {DESK_CARD: "\t// the amount is over zero\n\t// the till is open\n", DESK: "        # the amount is over zero\n        assert amount >= 0\n\n        self.taken"}, {DESK_CARD: "never negative", DESK: "never negative"}),
    Fact("an invariant of an operation taken off", _DESK, "remove_invariant", {"member": f"{_DESK}/take", "invariant": "the amount is over zero"},
         {DESK_CARD: "+ take(amount: int): None\n\t// the till is open\n", DESK: "loud: bool = False) -> None:\n        assert amount"}, {DESK_CARD: "over zero", DESK: "over zero"}),
    Fact("an invariant of a property only its card writes", _LINE, "edit_invariant", {"member": f"{_LINE}/price", "invariant": "in pence", "text": "in whole pence"},
         {DESK_CARD: "\t// in whole pence\n", DESK: "class Line:\n    price: int = 0\n"}),
    Fact("that invariant taken off", _LINE, "remove_invariant", {"member": f"{_LINE}/price", "invariant": "in whole pence"}, {DESK_CARD: "+ price: int\n----\n"}, {DESK_CARD: "pence"}),
    Fact("an invariant of a TypeScript operation reworded", _DRAWER, "edit_invariant", {"member": f"{_DRAWER}/open", "invariant": "opened once a sale", "text": "opened for a sale"},
         {TILL_CARD: "+ open(): void\n\t-> Till.close\n\t// opened for a sale\n", TILL: "  open(): void {\n    // opened for a sale\n    this.notes = 1;\n"}, {TILL: "once a sale"}),
    Fact("the first concepts of a class", _DESK, "new_concept", {"name": "Money", "members": [f"{_DESK}/taken", f"{_DESK}/take"], "rest": "Lines"},
         {DESK_CARD: "// Lines\n+ lines: list[Line]\n\t// a line is handed over whole\n+ count(): int\n\n// Money\n+ taken: int\n+ take(amount: int): None\n", DESK: "    # concept: Money\n    taken: int = 0\n"}),
    Fact("a concept renamed", _DESK, "rename_concept", {"concept": f"{_DESK}/money", "name": "Takings"}, {DESK_CARD: "// Takings\n+ taken", DESK: "# concept: Takings\n"}, {DESK_CARD: "// Money", DESK: "concept: Money"}),
    Fact("a member moved to another concept", _DESK, "group_member", {"concept": "Takings", "member": f"{_DESK}/count"}, {DESK_CARD: "// Takings\n+ taken: int\n+ count(): int\n+ take("}),
    Fact("a concept taken off", _DESK, "remove_concept", {"concept": f"{_DESK}/takings"}, {DESK_CARD: "+ taken: int\n----\n+ count(): int\n"}, {DESK_CARD: "Takings", DESK: "concept:"}),
    Fact("a concept renamed that the code does not name", _TRAY, "rename_concept", {"concept": f"{_TRAY}/emptying", "name": "Clearing the Tray"},
         {DESK_CARD: "- **Clearing the Tray.** The Tray is emptied at the end of the day.\n- **Holding the Lines.** The Tray holds each line until it is taken.\n\n------\n\n// Clearing the Tray\n+ empty(): None\n\n// Holding the Lines\n+ lines"}, {DESK_CARD: "Emptying", DESK: "concept: Clearing"}),
    Fact("a concept added to a class whose code names none", _TRAY, "new_concept", {"name": "Taking a Line In", "members": [f"{_TRAY}/hold"]},
         {DESK_CARD: "+ lines: list[Line]\n\n// Taking a Line In\n+ hold(line: Line): None\n"}, {DESK: "concept: Taking"}),
    Fact("a member moved to a concept the code does not name", _TRAY, "group_member", {"concept": f"{_TRAY}/holding-the-lines", "member": f"{_TRAY}/empty"},
         {DESK_CARD: "// Holding the Lines\n+ lines: list[Line]\n+ empty(): None\n\n// Taking a Line In\n+ hold("}, {DESK: "concept: Holding"}),
    Fact("a concept taken off a class whose code names none", _TRAY, "remove_concept", {"concept": f"{_TRAY}/taking-a-line-in"}, {DESK_CARD: "+ lines: list[Line]\n----\n+ empty(): None\n+ hold("}, {DESK_CARD: "// Taking"}),
    Fact("a dependency added", _DESK, "link", {"relation": "dependsOn", "target": "[hands over through](#desk/runner)"}, {DESK_CARD: "---<<hands over through>>--> Runner\n"}),
    Fact("a dependency said another way", _DESK, "relink", {"relation": "dependsOn", "old": "desk/runner", "new": "[hands lines to](#desk/runner)"}, {DESK_CARD: "---<<hands lines to>>--> Runner\n"}, {DESK_CARD: "---<<hands over"}),
    Fact("an invariant of an operation below one that writes an arrow", "desk/runner", "new_invariant", {"member": "desk/runner/stop", "text": "once a day"},
         {DESK_CARD: "+ run(): None\n\t---<<raises>>--> Line\n+ stop(): None\n\t// once a day\n---<<asks>>--> Desk\n"}),
    Fact("an arrow under an operation taken off", "desk/runner", "unlink", {"relation": "dependsOn", "target": _LINE},
         {DESK_CARD: "+ run(): None\n+ stop(): None\n\t// once a day\n---<<asks>>--> Desk\n"}, {DESK_CARD: "<<raises>>"}),
    Fact("a dependency of a class with two on another", "desk/runner", "link", {"relation": "dependsOn", "target": "desk/line"}, {DESK_CARD: "---<<asks>>--> Desk\n---<<tells>>--> Desk\n---<<uses>>--> Line\n"}),
    Fact("one of two dependencies on a class taken off", "desk/runner", "unlink", {"relation": "dependsOn", "target": f"[asks](#{_DESK})"},
         {DESK_CARD: "+ stop(): None\n\t// once a day\n---<<tells>>--> Desk\n---<<uses>>--> Line\n"}, {DESK_CARD: "---<<asks>>"}),
    Fact("a second dependency on a class", "desk/runner", "link", {"relation": "dependsOn", "target": f"[waits for](#{_DESK})"},
         {DESK_CARD: "---<<tells>>--> Desk\n---<<uses>>--> Line\n---<<waits for>>--> Desk\n"}),
    Fact("one of two dependencies on a class said another way", "desk/runner", "relink", {"relation": "dependsOn", "old": f"[tells](#{_DESK})", "new": f"[calls](#{_DESK})"},
         {DESK_CARD: "---<<calls>>--> Desk\n---<<uses>>--> Line\n---<<waits for>>--> Desk\n"}, {DESK_CARD: "---<<tells>>"}),
    Fact("a dependency on another class", _DESK, "relink", {"relation": "dependsOn", "old": "desk/runner", "new": _SHELF}, {DESK_CARD: "---<<uses>>--> Shelf\n"}, {DESK_CARD: "---<<hands"}),
    Fact("a dependency taken off", _DESK, "unlink", {"relation": "dependsOn", "target": _SHELF}, {}, {DESK_CARD: "---<<uses>>--> Shelf"}),
)

# Members added, each of a kind its declaration names in braces before its name or after its type.
ADDED = (
    Fact("a property shown by a getter", _DESK, "new_member", {"declaration": "first_line(): Line {property}"},
         {DESK_CARD: "+ first_line: Line\n", DESK: '    @property\n    def first_line(self) -> "Line":\n        raise NotImplementedError\n'}),
    Fact("a relationship of a property shown by a getter, kept on its card alone", _DESK, "new_relationship", {"member": f"{_DESK}/first-line", "kind": "aggregation", "cardinality": "1"},
         {DESK_CARD: "+ << aggregation >> first_line: Line\n\t// 1\n", DESK: '    @property\n    def first_line(self) -> "Line":\n'}, {DESK: "<< aggregation >>"}),
    Fact("a property shown by a getter, written without brackets", _DESK, "new_member", {"declaration": "{property} last_line: Line"},
         {DESK_CARD: "+ last_line: Line\n", DESK: '    @property\n    def last_line(self) -> "Line":\n        raise NotImplementedError\n'}),
    Fact("an operation its class is handed", _DESK, "new_member", {"declaration": "opened(lines: list[Line]): Desk {classmethod}"},
         {DESK_CARD: "+ {static} opened(lines: list[Line]): Desk\n", DESK: '    @classmethod\n    def opened(cls, lines: "list[Line]") -> "Desk":\n        raise NotImplementedError\n'}),
    Fact("an operation its class answers", _DESK, "new_member", {"declaration": "{static} empty(): Desk"},
         {DESK_CARD: "+ {static} empty(): Desk\n", DESK: '    @staticmethod\n    def empty() -> "Desk":\n        raise NotImplementedError\n'}),
    Fact("a private operation", _DESK, "new_member", {"declaration": "- tidy(): None"}, {DESK: "    def _tidy(self) -> None:\n        raise NotImplementedError\n"}),
    # Card dea1ebf31dac: ooad-class.new_member put MemberLines.put_after after the private _end, since a Python class
    # marks its private members by name alone.
    Fact("a public operation added to a class with a private one", _DESK, "new_member", {"declaration": "tally(): int"},
         {DESK: "    def tally(self) -> int:\n        raise NotImplementedError\n\n    def _tidy(self) -> None:\n"}),
    Fact("the operation just added declared again", _DESK, "edit_member", {"member": f"{_DESK}/opened", "declaration": "opened(count: int): Desk"},
         {DESK_CARD: "+ {static} opened(count: int): Desk\n", DESK: "    def opened(cls, count: int)"}),
    Fact("a TypeScript property shown by a getter", _DRAWER, "new_member", {"declaration": "isOpen: boolean {property}"},
         {TILL_CARD: "+ isOpen: boolean\n", TILL: "  get isOpen(): boolean {\n"}),
    Fact("a TypeScript operation its class answers", _DRAWER, "new_member", {"declaration": "{static} empty(): Drawer"},
         {TILL_CARD: "+ {static} empty(): Drawer\n", TILL: "  static empty(): Drawer {\n"}),
)

FACTS = (*MEMBERS, *PARTS, *ADDED)

with description("the facts of a class's card and its code"):
    with context("each edited by its tool, named by the class's card"):
        with before.all:
            self.edited = FactsEdited(FACTS, {"shop": SHOP_CARD, "till": TILL_CARD, "desk": DESK_CARD})

        with it("should each be written on the card and in the code"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of the files gives"):
            expect(self.edited.held).to(equal(self.edited.read_afresh))

    with context("each edited by its tool, named by the code that declares the class"):
        with before.all:
            self.edited = FactsEdited(FACTS, {"shop": LEDGER, "till": TILL, "desk": DESK})

        with it("should each be written in the code and on the card"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of the files gives"):
            expect(self.edited.held).to(equal(self.edited.read_afresh))

# A file whose class Counter another file can extend, and one that reaches desk/desk.py back through it, as it loads.
_COUNTER = "class Counter:\n    def counted(self) -> int:\n        return 0\n"
_COUNTER_LOADING_DESK = {**FILES, "desk/lines.py": "import desk.desk\n", "shop/counter.py": f"from desk.lines import desk\n\n\n{_COUNTER}"}
_COUNTER_NAMING_DESK = {**FILES, "shop/counter.py": f"from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    from desk.desk import Desk\n\n\n{_COUNTER}"}
_RUNNER = "desk/runner"
# Runner extending Counter, declared in a file of its own, whose operation Runner inherits (issue 270: a member added as a
# stub hid the one its class inherits).
_COUNTING_RUNNER = {
    **FILES,
    "shop/counter.py": _COUNTER,
    DESK: FILES[DESK].replace("from dataclasses import dataclass\n", "from dataclasses import dataclass\n\nfrom shop.counter import Counter\n").replace("class Runner:", "class Runner(Counter):"),
}

with description("the bases of a class whose code does not import them"):
    with context("declared in a file that names this one only in its type annotations"):
        with before.all:
            self.edited = FactsEdited((Fact("a base", _RUNNER, "set_bases", {"bases": ["Counter"]}, {DESK: "from shop.counter import Counter\n\n\nclass Desk:"}),), {"desk": DESK}, _COUNTER_NAMING_DESK)

        with it("should be imported"):
            expect(self.edited.unwritten).to(equal({}))

    with context("declared in a file that loads this one first, through another"):
        with before.all:
            self.refused, self.is_as_it_was = refused_with("set_bases", _RUNNER, DESK, _COUNTER_LOADING_DESK, bases=["Counter"])

        with it("should be refused, naming each file on the way round, with every file as it was"):
            expect((str(self.refused), self.is_as_it_was)).to(equal((
                "Runner cannot be given the base Counter: shop/counter.py, which declares it, loads desk/desk.py (shop/counter.py, desk/lines.py, desk/desk.py), so neither file would load once desk/desk.py imports it", True)))

    with context("given to a class whose file was left half written by hand"):
        with before.all:
            broken = {DESK: f"{FILES[DESK]}\n\ndef opened(:\n"}
            self.refused, self.is_as_it_was = refused_with("set_bases", _RUNNER, DESK, _COUNTER_NAMING_DESK, broken, bases=["Counter"])

        with it("should be refused, naming the file and the line"):
            expect((type(self.refused).__name__, str(self.refused), self.is_as_it_was)).to(equal(("UnreadableSource", f"{DESK} is not valid Python at line {len(FILES[DESK].splitlines()) + 3}: invalid syntax", True)))

# Card 0a1680370efc: ooad-class.set_stereotypes(["Agent Toolset"]) on CddGuidancePattern wrote `@agent_toolset` and no
# import of it, so the patterns package stopped importing.
_MARKS = "def agent_toolset(cls):\n    return cls\n"
_MARKED_ELSEWHERE = {**FILES, "shop/marks.py": _MARKS, "shop/marked.py": "from shop.marks import agent_toolset\n\n\n@agent_toolset\nclass Marked:\n    pass\n"}

with description("the stereotypes of a class whose code does not import their decorators"):
    with context("a decorator the project's other files import from one module"):
        with before.all:
            self.edited = FactsEdited((Fact("a stereotype", _RUNNER, "set_stereotypes", {"stereotypes": ["Agent Toolset"]}, {DESK: "from shop.marks import agent_toolset\n"}),), {"desk": DESK}, _MARKED_ELSEWHERE)

        with it("should import it from that module"):
            expect(self.edited.unwritten).to(equal({}))

with description("a member added to a class"):
    with context("whose card lists it and whose code does not declare it"):
        with before.all:
            self.edited = FactsEdited((Fact("a member of the card", _RUNNER, "new_member", {"declaration": "stop(): None"}, {DESK: "    def stop(self) -> None:\n        raise NotImplementedError\n"}),), {"desk": DESK})

        with it("should be declared in the code"):
            expect(self.edited.unwritten).to(equal({}))

    with context("that declares it already"):
        with before.all:
            self.refused, self.is_as_it_was = refused_with("new_member", _DESK, DESK, declaration="take(count: int): None")

        with it("should be refused, naming the line that declares it, with every file as it was"):
            line = FILES[DESK].splitlines().index("    async def take(self, amount: int, *, loud: bool = False) -> None:") + 1
            expect((str(self.refused), self.is_as_it_was)).to(equal((f"Desk already holds take, at {DESK}:{line}, so nothing was written: declare it again with edit_member", True)))

    with context("whose card lists it already, named by the card"):
        with before.all:
            self.refused, self.is_as_it_was = refused_with("new_member", _DESK, DESK_CARD, declaration="take(count: int): None")

        with it("should be refused, with every file as it was"):
            expect((type(self.refused).__name__, self.is_as_it_was)).to(equal(("MemberAlreadyHeld", True)))

    with context("that a class it extends declares, in a file of its own, named by the card"):
        with before.all:
            self.refused, self.is_as_it_was = refused_with("new_member", _RUNNER, DESK_CARD, _COUNTING_RUNNER, declaration="counted(): int")

        with it("should be refused, naming the class that declares it and its line, with every file as it was"):
            expect((str(self.refused), self.is_as_it_was)).to(equal((
                "Runner inherits counted from Counter, at shop/counter.py:2, so nothing was written: a member added to Runner would hide it; change it on Counter, or write the override with its body by hand", True)))

    with context("that a class it extends declares, named by the code"):
        with before.all:
            self.refused, self.is_as_it_was = refused_with("new_member", _RUNNER, DESK, _COUNTING_RUNNER, declaration="counted(): int")

        with it("should be refused, with every file as it was"):
            expect((type(self.refused).__name__, self.is_as_it_was)).to(equal(("MemberInherited", True)))

    # Card 0a1680370efc: `builds_on = ("cdd_tool",)` on CddGuidancePattern, a value given to a field Pattern declares, was
    # refused as MemberInherited, though it has no body to lose: it is the class's own value of the field.
    with context("a field a class it extends declares, given a value of its own"):
        with before.all:
            valued = {**_COUNTING_RUNNER, "shop/counter.py": f'class Counter:\n    kind: str = ""\n\n    def counted(self) -> int:\n        return 0\n'}
            self.edited = FactsEdited((Fact("a value of an inherited field", _RUNNER, "new_member", {"declaration": 'kind: str = "runner"'}, {DESK: 'class Runner(Counter):\n    kind: str = "runner"\n'}),), {"desk": DESK}, valued)

        with it("should be declared with that value"):
            expect(self.edited.unwritten).to(equal({}))

    with context("a field a class it extends declares, given no value"):
        with before.all:
            valued = {**_COUNTING_RUNNER, "shop/counter.py": f'class Counter:\n    kind: str = ""\n\n    def counted(self) -> int:\n        return 0\n'}
            self.refused, self.is_as_it_was = refused_with("new_member", _RUNNER, DESK, valued, declaration="kind: str")

        with it("should be refused, with every file as it was"):
            expect((type(self.refused).__name__, self.is_as_it_was)).to(equal(("MemberInherited", True)))

# A class whose code sets its properties in its constructor alone, as most classes of this repository do, so its code
# declares none of the members a concept of its properties gathers.
_PORTER = "desk/porter"
_PORTER_CODE = "\n\nclass Porter:\n    def __init__(self, name: str) -> None:\n        self.name = name\n        self.load = 0\n\n    def carry(self) -> None:\n        pass\n"
_SET_IN_CONSTRUCTOR = {**FILES, DESK_CARD: f"{FILES[DESK_CARD]}\n## Porter\n\n------\n+ name: str\n+ load: int\n----\n+ carry(): None\n", DESK: f"{FILES[DESK]}{_PORTER_CODE}"}
_PORTER_CONCEPTS = (
    Fact("the first concepts of a class over properties its code sets in its constructor alone", _PORTER, "new_concept", {"name": "Who Carries", "members": [f"{_PORTER}/name", f"{_PORTER}/load"], "rest": "Carrying"},
         {DESK_CARD: "// Who Carries\n+ name: str\n+ load: int\n", DESK: _PORTER_CODE}, {DESK: "concept:"}),
    Fact("a member added once the code took no concept", _PORTER, "new_member", {"declaration": "rest(): None"}, {DESK: "    def rest(self) -> None:\n        raise NotImplementedError\n"}),
)

with description("the first concepts of a class over properties its code sets in its constructor alone"):
    with context("named by the class's card"):
        with before.all:
            self.edited = FactsEdited(_PORTER_CONCEPTS, {"desk": DESK_CARD}, _SET_IN_CONSTRUCTOR)

        with it("should be written on the card, the code left as it is, and every later edit written in both"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of the files gives"):
            expect(self.edited.held).to(equal(self.edited.read_afresh))

    with context("named by the code that declares the class"):
        with before.all:
            self.edited = FactsEdited(_PORTER_CONCEPTS, {"desk": DESK}, _SET_IN_CONSTRUCTOR)

        with it("should be written on the card, the code left as it is, and every later edit written in both"):
            expect(self.edited.unwritten).to(equal({}))

# A class whose file imports nothing, the classes its members are typed with in files of their own, one of them in a file
# that loads the class's own first, and one that two files declare.
_CLERK, _CLERK_FILE = "desk/clerk", "desk/clerk.py"
_TYPED = {
    _CLERK_FILE: '"""Who hands lines over."""\n\n\nclass Clerk:\n    """Hands lines over."""\n\n    def open(self) -> None:\n        pass\n\n\nclass Badge:\n    pass\n',
    "shop/price.py": "from pathlib import Path\n\n\nclass Price:\n    def kept_in(self, folder: Path) -> None:\n        pass\n",
    "shop/order.py": "from desk.clerk import Clerk\n\n_LIMIT = 3\n\n\nclass Order(Clerk):\n    def is_full(self) -> bool:\n        return _LIMIT > 2\n",
    "shop/till.py": "import json as written\nfrom typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    from shop.price import Price\n\nCOUNT = 2\n\n\nclass Till:\n    def counted(self, price: \"Price\") -> str:\n        lines = [price]\n        return written.dumps(COUNT * len([line for line in lines]))\n",
    "shop/stamp.py": "class Stamp:\n    pass\n",
    "till/stamp.py": "from shop.order import opened_at, price\n\n\nclass Stamp:\n    pass\n",
}
_TYPED_BY = {"desk": _CLERK_FILE, "shop": "shop/till.py"}
TYPED = (
    Fact("an operation typed with a class of another file", _CLERK, "new_member", {"declaration": "priced(price: Price): list[Price]"},
         {_CLERK_FILE: "from shop.price import Price\n\n\nclass Clerk:"}),
    Fact("a parameter typed with a name the project imports elsewhere", _CLERK, "new_parameter", {"member": f"{_CLERK}/open", "declaration": "folder: Path"},
         {_CLERK_FILE: "from pathlib import Path\n"}),
    Fact("an operation answering a name of typing", _CLERK, "new_member", {"declaration": "kept(): Optional[Price]"}, {_CLERK_FILE: "from typing import Optional\n"}),
    Fact("an operation typed with a class whose file loads this one first", _CLERK, "new_member", {"declaration": "taken(order: Order): None"},
         {_CLERK_FILE: "if TYPE_CHECKING:\n    from shop.order import Order\n"}),
    Fact("an operation moved from another file, with what it names there", "shop/till", "move_member_to", {"member": "shop/till/counted", "to": _CLERK},
         {_CLERK_FILE: "import json as written\n", "shop/till.py": "class Till:\n    pass\n"}, {"shop/till.py": "counted", _CLERK_FILE: "import price"}),
    Fact("a property by a name another file imports", _CLERK, "new_member", {"declaration": "opened_at: Optional[str]"},
         {_CLERK_FILE: "    opened_at: Optional[str]"}, {_CLERK_FILE: "import opened_at"}),
    Fact("an operation typed with its own class and one declared below it", _CLERK, "new_member", {"declaration": "relieved(by: Clerk, badge: Badge): Clerk"},
         {_CLERK_FILE: '    def relieved(self, by: "Clerk", badge: "Badge") -> "Clerk":\n'}),
)


def _loaded(facts: tuple[Fact, ...], run: str) -> tuple[str, object]:
    """What stopped the class's file, or the one that loads it, from loading first once facts are made, or nothing; and
    what run, a call on the class, then answers."""
    shop = ShopOnGraph(_TYPED)
    for fact in facts:
        shop.edited(fact.kind, fact.path, _TYPED_BY[fact.path.split("/")[0]], fact.tool, fact.arguments)
    path, loaded = list(sys.path), set(sys.modules)
    sys.path.insert(0, str(shop.root))
    try:
        for module in ("shop.order", "desk.clerk"):
            for name in set(sys.modules) - loaded:
                del sys.modules[name]
            clerk = importlib.import_module(module)
        return "", eval(run, vars(clerk))
    except Exception as failed:  # noqa: BLE001 - whatever stopped a file from loading is what the example reads
        return f"{type(failed).__name__}: {failed}", None
    finally:
        sys.path[:] = path
        for name in set(sys.modules) - loaded:
            del sys.modules[name]
        shop.removed()


with description("a member whose types its class's file does not have"):
    with context("declared by the class's tools, one after another"):
        with before.all:
            self.edited = FactsEdited(TYPED, _TYPED_BY, _TYPED)
            self.loaded = _loaded(TYPED, "Clerk().counted(None)")

        with it("should have each imported, or written as text when the file cannot import it as it loads"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of the files gives"):
            expect(self.edited.held).to(equal(self.edited.read_afresh))

        with it("should leave a file that loads, before the one that imports it or after, and runs the member moved to it"):
            expect(self.loaded).to(equal(("", "2")))

    with context("that two other files declare"):
        with before.all:
            self.refused, self.is_as_it_was = refused_with("new_member", _CLERK, _CLERK_FILE, _TYPED, declaration="stamped(): Stamp")

        with it("should be refused, naming both, with every file as it was"):
            expect((str(self.refused), self.is_as_it_was)).to(equal((
                "Clerk cannot be given the type Stamp: the project declares a class of that name in each of shop/stamp.py, till/stamp.py, so no one import names it; import the one it means first", True)))

    with context("that runs a name of the file it leaves, which loads the one it goes to"):
        with before.all:
            self.refused, self.is_as_it_was = refused_with("move_member_to", "shop/order", "shop/order.py", _TYPED, member="shop/order/is-full", to=_CLERK)

        with it("should be refused, naming the files on the way round, with every file as it was"):
            expect((str(self.refused), self.is_as_it_was)).to(equal((
                "Clerk cannot be given the name _LIMIT: shop/order.py, which gives it, loads desk/clerk.py (shop/order.py, desk/clerk.py), so neither file would load once desk/clerk.py imports it", True)))

# Each fact a module's card says of it, in the order they are edited.
MODULES = tuple(
    Fact(says, "shop", "edit_field", {"field": name, "text": text}, {SHOP_MODULE: writes}, {SHOP_MODULE: gone} if gone else {}, Module)
    for says, name, text, writes, gone in (
        ("its language", "language", "*Ledger* is the book of the shop.\n\nA sale is written once.",
         "# shop\n\n*Ledger* is the book of the shop.\n\nA sale is written once.\n\n- **Purpose:** Keep what was sold.\n", ""),
        ("its language written again", "language", "The book of the shop.", "# shop\n\nThe book of the shop.\n\n- **Purpose:** Keep what was sold.\n- **Seam", "A sale"),
        ("its seam, in words", "seam", "Ledger (`shop.ledger`: opens the book), Journal", "- **Seam (terms):** Ledger (`shop.ledger`: opens the book), Journal\n- **Dep", ""),
        ("the terms of its seam", "seam_terms", '["Ledger", "Shelf"]', "- **Seam (terms):** Ledger, Shelf\n- **Dependencies", "Journal"),
        ("its seam taken off", "seam", "", "- **Purpose:** Keep what was sold.\n- **Dependencies (one-way):** none\n", "Seam"),
        ("a seam it had none of", "seam_terms", '["Ledger"]', "- **Dependencies (one-way):** none\n- **Seam (terms):** Ledger\n\n## Constraint", ""),
        ("its constraint", "constraint", "One ledger for a shop.\n\n- Never two.", "## Constraint\n\nOne ledger for a shop.\n\n- Never two.\n", ""),
        ("its constraint taken off", "constraint", "", "- **Seam (terms):** Ledger\n", "onstraint"),
        ("a constraint it had none of", "constraint", "Close the book each night.", "- **Seam (terms):** Ledger\n\n## Constraint\n\nClose the book each night.\n", ""),
        ("its language taken off", "language", "", "# shop\n\n- **Purpose:** Keep what was sold.\n", "The book"),
    )
)


with description("the facts of a module's card"):
    with before.all:
        self.edited = FactsEdited(MODULES, {"shop": SHOP_MODULE})

    with it("should each be written on the card, every other line as it was"):
        expect(self.edited.unwritten).to(equal({}))

    with it("should leave the graph holding what a read of the files gives"):
        expect(self.edited.held).to(equal(self.edited.read_afresh))


with description("a class a model document is given a card of, that code declares already"):
    with before.all:
        shop = ShopOnGraph({**FILES, "shop/books/page.py": "class Page:\n    def turn(self) -> None:\n        pass\n"})
        added = shop.edited(OoadClass, _LEDGER, SHOP_CARD, "new_class_after", {"name": "Page", "description": "A page."})
        self.answered = added.path
        self.held, self.read_afresh = ([(node.path, sorted(node.places)) for node in practice.reading.in_graph.nodes("OoadClass") if node.name == "Page"] for practice in (shop.practice, shop.read()))
        shop.removed()

    with it("should be held once, by its code and its card, and answered at the path its code gives it"):
        expect((self.answered, self.held)).to(equal(("shop/books/page", [("shop/books/page", ["markdown", "python"])])))

    with it("should be held as a read of the files gives it"):
        expect(self.held).to(equal(self.read_afresh))


def _card_compared_after(field: str, text: str) -> tuple[list, list]:
    """How the shop's card differs from its code, as the graph holds it once field of the card is edited and the card is
    read again, and as a fresh read of the files gives it."""
    shop = ShopOnGraph()
    shop.edited(Module, "shop", SHOP_MODULE, "edit_field", {"field": field, "text": text})
    graph = shop.practice.reading.graph
    # The drift of a card is read by the rules alone, so a refresh that runs none leaves it to the next one that does.
    graph.reads.refresh([str(shop.root / SHOP_MODULE)])
    held, fresh = (
        next(node for node in practice.reading.in_graph.nodes("Module") if node.path == "shop").get_fact("card_drift")
        for practice in (graph.practices.named("clean_engineering"), shop.read())
    )
    shop.removed()
    return held, fresh


with description("a module's card whose seam names a class its code does not declare, by an edit"):
    with before.all:
        self.held, self.fresh = _card_compared_after("seam_terms", '["Ledger", "Absent"]')

    with it("should say the code declares no such class, as a fresh read does"):
        expect((self.fresh, self.held)).to(equal(([[SEAM_TERM_MISSING, "Absent"]], self.fresh)))


with description("an edit of a module's card it cannot take"):
    with before.all:
        self.refused = [
            refused_with("edit_field", "shop", SHOP_MODULE, node_kind=Module, field=name, text=text)
            for name, text in (
                ("purpose", "Keep."),
                ("seam_terms", "Ledger"),
                ("seam_terms", '["Ledger, the book"]'),
                ("constraint", "One ledger.\n\n## Journal\n\nAnother section."),
                ("language", "The book.\n\n- **Purpose:** Another purpose."),
            )
        ]

    with it("should be refused by name, with the card as it was"):
        expect([(type(refused).__name__, is_as_it_was) for refused, is_as_it_was in self.refused]).to(equal([
            ("FieldNotEditable", True), ("FieldTextUnreadable", True), *[("ModuleFactNotWritable", True)] * 3]))

    with it("should name the tool that writes the module's purpose"):
        expect(str(self.refused[0][0])).to(contain("edit_description"))

    with it("should name the field edited and what to write in it instead"):
        told = ((str(refused).split(" of module")[0], str(refused).split(". ")[-1].split(",")[0].split(" (")[0]) for refused, _ in self.refused[2:])
        expect(list(told)).to(equal([
            ("the seam_terms", "Give each term with no comma in it"),
            ("the constraint", "Give it text with no line that opens a section"),
            ("the language", "Give it text with no line that opens a section"),
        ]))


_RULE, _RULE_FILE, _RULE_CARD = "till/rule", "till/rule.py", "till/.context/till-model.md"
# A class whose operation takes a number, beside two that hold one and one operation each.
_RETYPED = {
    "till/line.py": "class Line:\n    def __init__(self, n: int) -> None:\n        self.n = n\n\n\nclass Coin:\n    def __init__(self, n: int) -> None:\n        self.n = n\n",
    _RULE_FILE: "from till.line import Coin, Line\n\n\nclass Rule:\n    def holds(self, line: int) -> int:\n        return line\n",
    _RULE_CARD: "# Till\n\n**module:** till\n\n## Rule\n\n------\n----\n+ holds(line: int): int\n",
}


def _retyped_from(file: str) -> tuple[list, list]:
    """What the graph holds of Rule, an operation of it given a parameter and a return of other classes, one after
    another, by its tool named by file, once the file is read again, and what a fresh read of the files gives."""
    shop = ShopOnGraph(_RETYPED)
    for declaration in ("holds(line: Line): Line", "holds(coin: Coin): int"):
        shop.edited(OoadClass, _RULE, file, "edit_member", {"member": f"{_RULE}/holds", "declaration": declaration})
    graph = shop.practice.reading.graph
    graph.reads.refresh([str(shop.root / _RULE_FILE)], checks=False)
    held = [_compared(practice) for practice in (graph.practices.named("clean_engineering"), shop.read())]
    shop.removed()
    return held[0], held[1]


def _compared(practice: Any) -> list:
    """The data bags Rule takes, and each node it, its members and their parameters lead to, by the kind of edge."""
    in_graph = practice.reading.in_graph
    rule = next(node for node in in_graph.nodes_at_path(_RULE) if node.type == "OoadClass")
    written = [node for node in in_graph.nodes() if node.source is not None and node.source.file == _RULE_FILE and node.type != "File"]
    return [rule.get_fact("data_bags_taken"), sorted((edge.kind, edge.parent.name, edge.child.path) for node in written for edge in in_graph.edge_index.leaving(node))]


with description("an operation given a parameter of another class"):
    with before.all:
        self.from_code, self.from_card = _retyped_from(_RULE_FILE), _retyped_from(_RULE_CARD)

    with it("should tell the data its class takes, and what it leads to, as a fresh read of the code tells them"):
        held, fresh = self.from_code
        expect((fresh[0], held)).to(equal((["Coin"], fresh)))

    with it("should tell them so when its card named the edit"):
        held, fresh = self.from_card
        expect((fresh[0], held)).to(equal((["Coin"], fresh)))


with description("an edit of a member a class cannot take"):
    with before.all:
        self.refused = {
            "a field declared as an operation": refusal_of("edit_member", _LEDGER, LEDGER, member=f"{_LEDGER}/total", declaration="total(): int"),
            "a member declared under another's name": refusal_of("edit_member", _LEDGER, LEDGER, member=f"{_LEDGER}/close", declaration="reopen(): None"),
            "a property moved before an operation": refusal_of("move_member_before", _LEDGER, LEDGER, member=f"{_LEDGER}/total", other=f"{_LEDGER}/close"),
            "a member handed to no class": refusal_of("move_member_to", _LEDGER, SHOP_CARD, member=f"{_LEDGER}/close", to="shop/nothing"),
            "a member its card lists already": refusal_of("new_member", _DESK, DESK_CARD, declaration="count(): int"),
            "a field only its constructor assigns": refusal_of("new_member", _DESK, DESK, {**FILES, DESK: FILES[DESK].replace("        self.lines = lines\n", "        self.lines = lines\n        self.opened = False\n")}, declaration="opened: bool"),
            "a constructor added to a class with one": refusal_of("new_member", _DESK, DESK, declaration="Desk(count: int)"),
            "a setter added": refusal_of("new_member", _DESK, DESK, declaration="{setter} taken(amount: int): None"),
            "a field added as a class method": refusal_of("new_member", _DESK, DESK_CARD, declaration="opened: int {classmethod}"),
            "a property added with parameters": refusal_of("new_member", _DESK, DESK, declaration="first(at: int): Line {property}"),
            "a member renamed to another's name": refusal_of("rename_member", _LEDGER, LEDGER, member=f"{_LEDGER}/close", name="record"),
            "a member renamed on the card to another's name": refusal_of("rename_member", _LEDGER, SHOP_CARD, member=f"{_LEDGER}/close", name="total"),
            "an invariant of an operation the card lists not": refusal_of("new_invariant", _TRAY, DESK, {**FILES, DESK_CARD: FILES[DESK_CARD].replace("+ empty(): None\n", "+ emptied: int\n")}, member=f"{_TRAY}/empty", text="once a day"),
            "an invariant an operation does not keep": refusal_of("edit_invariant", _DESK, DESK, member=f"{_DESK}/take", invariant="once a day", text="twice a day"),
            "one of two dependencies on a class, named by the class alone": refusal_of("unlink", "desk/runner", DESK_CARD, relation="dependsOn", target=_DESK),
            "a dependency in words the class does not write": refusal_of("unlink", "desk/runner", DESK_CARD, relation="dependsOn", target=f"[calls](#{_DESK})"),
            "a relationship of a property shown by a getter, with no card": refusal_of("new_relationship", _DESK, DESK, {file: text for file, text in FILES.items() if file != DESK_CARD}, member=f"{_DESK}/count", kind="composition"),
            "a member handed to a class of another language": refusal_of("move_member_to", _LEDGER, SHOP_CARD, member=f"{_LEDGER}/empty", to=_TILL),
        }

    with it("should be refused by name, with every file as it was"):
        redeclared, moved, unwritten = ("MemberNotRedeclarable", True), ("MemberNotMovable", True), ("NoMemberWritten", True)
        held, renamed = ("MemberAlreadyHeld", True), ("MemberNotRenamable", True)
        no_rule = ("ClassPartNotEditable", True)
        expect(list(self.refused.values())).to(equal([redeclared, redeclared, moved, moved, held, held, held, unwritten, unwritten, unwritten, renamed, renamed, no_rule, no_rule, ("SeveralLinksHeld", True), ("LinkNotHeld", True), no_rule, moved]))


# Card 4f2106e4bc60: a concept called by the name another concept of its class has would leave the class two concepts at
# one path, so the rename is refused, naming the concept already there.
with description("a concept renamed to the name of another concept of its class"):
    with before.all:
        self.refused, self.is_as_it_was = refused_with("rename_concept", _TRAY, DESK_CARD, concept=f"{_TRAY}/emptying", name="Holding the Lines")

    with it("should be refused, naming the concept already there"):
        expect(str(self.refused)).to(contain("already has the concept 'Holding the Lines'"))

    with it("should leave every file as it was"):
        expect(self.is_as_it_was).to(equal(True))


# Card 216e8e8cf16c: a concept edit its class could not take was kept in the change log before it was refused, so a
# change kept behind an earlier one waited there to be refused at its replay, and the log moved for an edit nobody made.
with description("a concept edit its class cannot take, made by its tool as a chat makes it"):
    with before.all:
        project = EditedProject(FILES)
        edits = {
            "a concept called by a name the class has": dict(tool="ooad-class.rename_concept", concept=f"{_TRAY}/emptying", name="Holding the Lines"),
            "a concept added to a class with none, naming none for its other members": dict(tool="ooad-class.new_concept", name="Counting", members=[f"{_DESK}/count"]),
            "a member grouped under a concept the class has not": dict(tool="ooad-class.group_member", concept="Counting", member=f"{_TRAY}/empty"),
            "an invariant an operation does not keep": dict(tool="ooad-class.edit_invariant", path=_DESK, member=f"{_DESK}/take", invariant="once a day", text="twice a day"),
            "a relationship of a property that has none": dict(tool="ooad-class.edit_relationship", path=_DESK, member=f"{_DESK}/taken", kind="aggregation"),
        }
        self.refused, self.positions = {}, {}
        for case, arguments in edits.items():
            tool, path = arguments.pop("tool"), arguments.pop("path", _DESK if "members" in arguments else _TRAY)
            before = project.graph.changes.last_position
            try:
                project.call(tool, file=DESK_CARD, read_path=path, **arguments)
                self.refused[case] = ""
            except Exception as refused:  # noqa: BLE001 - the example asks which failure it is
                self.refused[case] = type(refused).__name__
            self.positions[case] = project.graph.changes.last_position - before

    with it("should be refused by name"):
        expect(self.refused).to(equal({case: "ClassPartNotEditable" for case in self.refused}))

    with it("should give the change log no change"):
        expect(self.positions).to(equal({case: 0 for case in self.positions}))


# Card 8e895d62f399: the check made before an edit is logged read the class's lines from a file changed by hand since
# the graph read it, and failed the edit with the write's bare refusal, where the edit's own write reads the hand edit in.
with description("a concept, an invariant and a relationship edit of a class whose card was changed by hand, made by its tool as a chat makes it"):
    with before.all:
        self.project = EditedProject(FILES)
        by_hand = FILES[DESK_CARD].replace("Where the lines wait.", "Where the lines wait, as a person wrote it.")
        (self.project.root / DESK_CARD).write_text(by_hand, encoding="utf-8", newline="\n")
        edits = {
            "a concept renamed": dict(tool="ooad-class.rename_concept", read_path=_TRAY, concept=f"{_TRAY}/emptying", name="Clearing the Tray"),
            "an invariant added": dict(tool="ooad-class.new_invariant", read_path=_DESK, member=f"{_DESK}/take", text="the till is open"),
            "a relationship added": dict(tool="ooad-class.new_relationship", read_path=_DESK, member=f"{_DESK}/lines", kind="composition", cardinality="1..*"),
        }
        self.refused = {case: self.project.refusal(arguments.pop("tool"), file=DESK_CARD, **arguments) for case, arguments in edits.items()}
        self.card = self.project.texts[DESK_CARD]

    with it("should make each, refusing none"):
        expect(self.refused).to(equal({case: "" for case in self.refused}))

    with it("should keep the hand edit"):
        expect(self.card).to(contain("Where the lines wait, as a person wrote it."))

    with it("should write each edit on top of it"):
        expect([text in self.card for text in ("// Clearing the Tray", "the till is open", "1..*")]).to(equal([True, True, True]))


# Card adbdfb982e64: a move into a class checked the classes it extends, not those that extend it, and only those a graph
# opened by names had read, so a member of the moved one's name on a class in another file was overridden unseen.
_STACK, _STACK_FILE = "desk/stack", "desk/stack.py"
_STACKED = {
    **FILES,
    _STACK_FILE: '''class Stack:
    """Lines kept in order."""


class Shelf:
    """Where lines are set down."""

    def hold(self) -> None:
        pass
''',
    DESK: FILES[DESK].replace("from dataclasses import dataclass\n", "from dataclasses import dataclass\n\nfrom desk.stack import Stack\n").replace("class Tray:", "class Tray(Stack):"),
}

with description("a member moved to a class that a class of another file extends, which holds a member of its name"):
    with context("in a graph that has read only the file of the class moved to"):
        with before.all:
            self.project = EditedProject(_STACKED, is_read=False)
            self.refused = self.project.refusal("ooad-class.move_member_to", file=_STACK_FILE, read_path="desk/shelf", member="desk/shelf/hold", to=_STACK)

        with it("should refuse the move, naming the class that extends it"):
            expect(self.refused).to(contain("Tray, which extends Stack, holds a member of that name already"))

        with it("should leave the class moved to as it was"):
            expect(self.project.texts[_STACK_FILE]).to(equal(_STACKED[_STACK_FILE]))


# Card b0935af8c9d9: a graph opened by names read every file whose text named the class, a comment or a string among
# them, to find the classes extending it; it reads those whose imports bring the class in from the file declaring it.
_EXTENDED = {
    "shop/.context/module-context.md": "# Shop\n",
    "shop/counter.py": "class Counter:\n    def counted(self) -> int:\n        return 0\n",
    "desk/runner.py": "from shop.counter import Counter\n\n\nclass Runner(Counter):\n    pass\n",
    "desk/crate.py": "from shop.counter import Counter as Kept\n\n\nclass Crate(Kept):\n    pass\n",
    "desk/notes.py": "# A Counter counts.\nSAID = 'Counter'\n\n\nclass Note:\n    pass\n",
    "desk/till.py": "from shop.counter import Counter\n\n\nclass Till:\n    def __init__(self, counter: Counter) -> None:\n        self.counter = Counter()\n",
    # A test whose fixture text declares a class extending Counter, as a story test's example code does.
    "desk/fixture.py": 'from shop.counter import Counter\n\nEXAMPLE = """\nclass Ledger(Counter):\n    pass\n"""\n\n\nclass Fixture:\n    counter = Counter()\n',
}

with description("the classes extending a class, in a graph opened by names that has read only its file"):
    with before.all:
        self.made = SPEC_FOLDERS.temporary()
        root = Path(self.made.name).resolve()
        for file, text in _EXTENDED.items():
            (root / file).parent.mkdir(parents=True, exist_ok=True)
            (root / file).write_text(text, encoding="utf-8", newline="\n")
        graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        graph.reads.open_names(root)
        graph.reads.open_files([root / "shop/counter.py"])
        practice = graph.practices.named("clean_engineering")
        counter = next(node for node in practice.reading.in_graph.nodes("OoadClass") if node.name == "Counter")
        self.extending = sorted(each.name for each in OoadClass.from_graph_node(counter, practice, "shop/counter.py").references.classes_extending(counter))
        self.notes_read = graph.reads.has_read(root / "desk/notes.py")
        self.till_read = graph.reads.has_read(root / "desk/till.py")
        self.fixture_read = graph.reads.has_read(root / "desk/fixture.py")

    with after.all:
        self.made.cleanup()

    with it("should find each class whose file imports it, under its own name or another"):
        expect(self.extending).to(equal(["Crate", "Runner"]))

    with it("should not read a file that names it only in a comment or a string"):
        expect(self.notes_read).to(equal(False))

    # Card 6016e7e26b03: every file importing the class was read, every story test importing it among them, and a story
    # test read makes Stories read it and the story map beside it: 9 s of an ooad-class.new_member of 10 s.
    with it("should not read a file that imports it but declares no class extending it"):
        expect(self.till_read).to(equal(False))

    # Card 6016e7e26b03: a story test whose example code, a string, declares a class extending ChangeLog was read for an
    # ooad-class.new_member of ChangeLog, and a story test read first makes Stories read every story file: 18 s of 19 s.
    with it("should not read a file that declares a class extending it only in a string"):
        expect(self.fixture_read).to(equal(False))


_STOCK = "shop/stock.py"
_STOCKED = {**FILES, _STOCK: '''"""The shop's stock."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from shop.ledger import Ledger

if TYPE_CHECKING:
    from shop.ledger import Journal


class Stock:
    """What the shop holds."""

    def kept(self) -> Ledger:
        return Ledger([])


class Crate:
    """A box of goods, kept in a room. It is opened once."""

    def opened(self, at: Path) -> Journal:
        raise NotImplementedError
'''}


# Card dea1ebf31dac: ooad-class.move_to MemberPlace from class_move.py to member_place.py left the imports only it read in
# class_move.py, and wrote member_place.py with `from typing import TYPE_CHECKING` after the project's own imports and
# no doc comment of its own.
with description("a class moved to a file of its own, from a file whose other class reads less"):
    with before.all:
        shop = ShopOnGraph(_STOCKED)
        shop.edited(OoadClass, "shop/crate", _STOCK, "move_to", {"to": "shop/crate.py"})
        self.left, self.moved = shop.text_of(_STOCK), shop.text_of("shop/crate.py")
        shop.removed()

    with it("should take out of the file it left each import only the class read"):
        expect(self.left).to(equal('''"""The shop's stock."""

from __future__ import annotations

from shop.ledger import Ledger


class Stock:
    """What the shop holds."""

    def kept(self) -> Ledger:
        return Ledger([])
'''))

    with it("should open its new file with a doc comment, then the standard library's imports before the project's"):
        expect(self.moved).to(equal('''"""Crate. A box of goods, kept in a room."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shop.ledger import Journal


class Crate:
    """A box of goods, kept in a room. It is opened once."""

    def opened(self, at: Path) -> Journal:
        raise NotImplementedError
'''))
