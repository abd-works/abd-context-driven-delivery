"""A joined text checked before it is written: one that no longer works, though both texts did, is a conflict (card
8821c7a75dd6)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import context, description, it

from harness.graph.join_checked import JoinChecked
from harness.graph.text_join import JoinedText

_LEDGER = "class Ledger:\n    def record(self, what: str, on: str) -> None:\n        pass\n\n    def close(self) -> None:\n        pass\n"
_MAP = "# Map\n\n## (E) Cart\n\n### (S) Shopper --> Add Book\n\n## (E) Pay\n\n### (S) Shopper --> Pay By Card\n"
_STEPS = "#### Scenario: Add one book\n\n*Given* an empty cart\n*When* a book is added\n"
_CARD = "## Ledger\n\n------\n----\n+ record(what: str): None\n"


def _why_not(file: str, beginning: str, tools: str, files: str) -> str:
    joined = JoinedText.of(beginning, tools, files)
    assert joined is not None, "the two texts changed the same line, which no check is asked of"
    return JoinChecked(Path(file), joined).why_not


def _operation(name: str) -> str:
    return f"\n    @property\n    def {name}(\n        self,\n    ) -> int:\n        return 1\n"


with description("a joined text") as self:
    with context("whose sides changed things apart"):
        with it("should be one to write, in each format"):
            expect(_why_not("ledger.py", _LEDGER, _LEDGER.replace("record", "keep"), _LEDGER.replace("close", "shut"))).to(equal(""))
            expect(_why_not("map.md", _MAP, _MAP.replace("Add Book", "Add Novel"), _MAP.replace("By Card", "By Cash"))).to(equal(""))
            expect(_why_not("ux.json", '{\n"a": 1,\n"b": 2,\n"c": 3\n}', '{\n"a": 0,\n"b": 2,\n"c": 3\n}', '{\n"a": 1,\n"b": 2,\n"c": 4\n}')).to(equal(""))

    with context("that Python does not load"):
        with it("should be a conflict, also where only a compile tells"):
            lines = "def record(\n    what,\n    on,\n    by,\n):\n    pass\n"
            expect(_why_not("ledger.py", lines, lines.replace("what", "by_whom"), lines.replace("by,", "by_whom,"))).to(contain("could not be read", "by_whom"))

    with context("in which both gave one parent a part of one name"):
        with it("should be a conflict for two operations of a class"):
            expect(_why_not("ledger.py", _LEDGER, _LEDGER.replace("    def close", "    def audit(self) -> None:\n        pass\n\n    def close"), _LEDGER + "\n    def audit(self) -> int:\n        return 1\n")).to(equal("both added audit"))

        with it("should be a conflict for two stories of an epic, whoever does each"):
            expect(_why_not("map.md", _MAP, _MAP.replace("### (S) Shopper --> Add", "### (S) Clerk --> Return Book\n\n### (S) Shopper --> Add"), _MAP.replace("\n## (E) Pay", "\n### (S) Shopper --> Return Book\n\n## (E) Pay"))).to(equal("both added Return Book"))

        with it("should be a conflict for two members of a card"):
            expect(_why_not("model.md", _CARD, _CARD.replace("+ record", "+ audit(): int\n+ record"), _CARD + "+ audit(): None\n")).to(equal("both added audit"))

        with it("should be no conflict under two parents, or where the file held both before"):
            story = "### (S) Shopper --> Leave\n\n"
            expect(_why_not("map.md", _MAP, _MAP.replace("### (S) Shopper --> Add", story + "### (S) Shopper --> Add"), _MAP + "\n" + story)).to(equal(""))
            held = _LEDGER + "\n    def close(self) -> None:\n        pass\n"
            expect(_why_not("ledger.py", held, held.replace("record", "keep"), held + "\n    def open(self) -> None:\n        pass\n")).to(equal(""))

    with context("with both sides' lines added at one place"):
        with it("should be one to write when each added whole stories or operations"):
            expect(_why_not("map.md", _MAP, _MAP + "\n### (S) Shopper --> Leave\n", _MAP + "\n### (S) Shopper --> Return Book\n\nBrings it back.\n\n#### Scenario: Return one\n")).to(equal(""))
            expect(_why_not("ledger.py", _LEDGER, _LEDGER + _operation("total"), _LEDGER + _operation("count"))).to(equal(""))

        with it("should be a conflict for steps, for lines of one operation, and for parts of two depths"):
            twice = "both added lines at one place"
            expect(_why_not("story.md", _STEPS, _STEPS + "*Then* it holds one\n", _STEPS + "*And* another\n")).to(equal(twice))
            expect(_why_not("ledger.py", _LEDGER, _LEDGER + "        return None\n", _LEDGER + "        print(1)\n")).to(equal(twice))
            expect(_why_not("map.md", _MAP, _MAP + "\n### (S) Shopper --> Leave\n", _MAP + "\n## (E) Return\n")).to(equal(twice))

        with it("should be a conflict for two methods of a class written with braces"):
            till = "export class Till {\n  open(): void {\n    if (this.a) {\n    }\n  }\n\n  close(): void {\n  }\n}\n"
            expect(_why_not("till.ts", till, till.replace("  open(", "  count(): number {\n    return 1;\n  }\n\n  open("), till.replace("  }\n}\n", "  }\n\n  count(): string {\n    return '';\n  }\n}\n"))).to(equal("both added count"))
            expect(_why_not("till.ts", till, till.replace("open", "start"), till.replace("close", "stop"))).to(equal(""))

        with it("should be a conflict in a format whose parts are not told"):
            expect(_why_not("till.ts", "export {}\n", "export {}\nclass A {}\n", "export {}\nclass B {}\n")).to(equal("both added lines at one place"))
