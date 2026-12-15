"""An edit of a class's code written whole or not at all: a member moved before another, or handed to another class, and a
class moved to another file, each on files whose classes stand close together, and an edit whose result its language
could not read (card c482c64b2805)."""

import ast
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass, UnreadableSource
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import ShopOnGraph, refused_with
from cdd_guidance.practices.clean_engineering.model.code_names import unclosed_bracket
from harness.graph.file_texts import FileTexts

_CARD = "shop/.context/shop-model.md"
_CARDS = """# shop

## Ledger

Keeps what was sold.

------
+ balance: int
----
+ record(): None
+ close(): None

## Entry

------
+ amount: int
----
"""
# A class whose last operation is followed, one blank line on, by a class shorter than that operation: a read of the
# lines the first class had before the operation was taken out ends inside the second.
_PYTHON = """class Ledger:
    balance: int

    def record(self) -> None:
        self.balance = 1

    def close(self) -> None:
        self.balance = 0

class Entry:
    amount: int
"""
_TYPESCRIPT = """export class Ledger {
  balance: number;

  record(): void {
    this.balance = 1;
  }

  close(): void {
    this.balance = 0;
  }
}
export class Entry {
  amount: number;
}
"""
_CODE = {"shop/ledger.py": _PYTHON, "shop/ledger.ts": _TYPESCRIPT, "shop/ledger.js": _TYPESCRIPT.replace(": number", "").replace(": void", "")}
_LEDGER, _ENTRY = "shop/ledger", "shop/entry"
_MOVES = {
    "the last operation before the first": (_LEDGER, "move_member_before", {"member": f"{_LEDGER}/close", "other": f"{_LEDGER}/record"}),
    "an operation to the class below": (_LEDGER, "move_member_to", {"member": f"{_LEDGER}/close", "to": _ENTRY}),
    "a field to the class above": (_ENTRY, "move_member_to", {"member": f"{_ENTRY}/amount", "to": _LEDGER}),
}


def _is_readable(file: str, text: str) -> bool:
    if not file.endswith(".py"):
        return unclosed_bracket(text.split("\n")) == 0
    try:
        ast.parse(text)
    except SyntaxError:
        return False
    return True


def _lost_in(code: str, named_by: str, move: tuple) -> tuple[list[str], bool, int]:
    """The lines of code the move lost, whether its language reads what is left, and how many times the file was written."""
    path, tool, arguments = move
    shop = ShopOnGraph({code: _CODE[code], _CARD: _CARDS})
    written = []
    shop.practice.reading.graph.file_texts._written = written.append
    try:
        shop.edited(OoadClass, path, named_by, tool, arguments)
        after = shop.text_of(code)
    finally:
        shop.removed()
    lost = [line for line in _CODE[code].split("\n") if line.strip() and line not in after.split("\n")]
    return lost, _is_readable(code, after), sum(Path(each).name == Path(code).name for each in written)


with description("an edit of a class's code"):
    with context("that moves a member, in each language, named by the class's card and by its code"):
        with before.all:
            self.made = {(says, code, named_by): _lost_in(code, named_by, move) for code in _CODE for named_by in (_CARD, code) for says, move in _MOVES.items()}

        with it("should lose no line and leave a file its language reads"):
            expect({made: left[:2] for made, left in self.made.items() if left[:2] != ([], True)}).to(equal({}))

        with it("should write the file once for a member moved before another"):
            expect({made: left[2] for made, left in self.made.items() if made[0].startswith("the last") and left[2] != 1}).to(equal({}))

    with context("that its language could not read once written"):
        with before.all:
            self.refused, self.is_as_it_was = refused_with("rename_member", _LEDGER, "shop/ledger.py", {"shop/ledger.py": _PYTHON}, member=f"{_LEDGER}/close", name="class")

        with it("should be refused, naming the file and the line, with the file as it was"):
            expect((type(self.refused), self.is_as_it_was)).to(equal((UnreadableSource, True)))
            expect(str(self.refused)).to(contain("shop/ledger.py is left as it was: Python would not load the edit at line 7"))

        with it("should be refused where Python parses it and would not load it"):
            refused, _is_as_it_was = refused_with("edit_member", _LEDGER, "shop/ledger.py", {"shop/ledger.py": _PYTHON}, member=f"{_LEDGER}/close", declaration="close(sold: int, sold: int)")
            expect(str(refused)).to(contain("duplicate argument 'sold'"))

    with context("that moves the class to a file that cannot be written"):
        with before.all:
            self.shop = ShopOnGraph({"shop/ledger.py": _PYTHON, _CARD: _CARDS})
            texts: FileTexts = self.shop.practice.reading.graph.file_texts
            write = texts.write

            def refused_there(path, lines):
                if Path(path).name == "book.py":
                    raise OSError("the disk is full")
                write(path, lines)

            texts.write = refused_there
            try:
                self.shop.edited(OoadClass, _LEDGER, "shop/ledger.py", "move_to", {"to": "shop/book.py"})
            except OSError as failed:
                self.failed = str(failed)

        with after.all:
            self.shop.removed()

        with it("should leave the class in the file it was in"):
            expect((self.failed, self.shop.text_of("shop/ledger.py") == _PYTHON)).to(equal(("the disk is full", True)))
