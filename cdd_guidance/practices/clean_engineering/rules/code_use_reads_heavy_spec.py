"""Each check of how code is used reads of the code no more than it declares (``_CodeUseRule.reads``), so a refresh that
changed none of that, and left what the project's ways reach as it was, may keep what it found (card 2f5349326f11)."""
import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, describe, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.rules.code_use_rules import CODE_USE_RULES
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from cdd_guidance.practices.source_code.code_reach import CodeReach
from harness.graph.earlier_reads_recorder import EarlierReadsRecorder
from harness.graph.graph import Graph
from harness.graph.rule_context import RuleCheckContext
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

# A TypeScript working copy every practice reads: code, a story test with its examples, and a server spec.
_SAMPLE = Path(__file__).resolve().parents[4] / "harness" / "graph" / "_examples" / "input"
# A Python shop: a package of one class, a module whose card shows one class, a property with a setter, a class that
# extends another, one that holds another, a call on a value no type says, and a class nothing uses.
_SHOP = {
    "shop/.context/module-context.md": "# shop\n*Shop* sells.\n\n- **Seam (terms):** Cart\n- **Dependencies (one-way):** *(none)*\n",
    "shop/price_list.py": "class PriceList:\n    def price(self, sku: str) -> int:\n        return len(sku)\n",
    "shop/cart.py": (
        "from shop.price_list import PriceList\n\n\n"
        "class Basket:\n    def size(self) -> int:\n        return 0\n\n\n"
        "class Cart(Basket):\n"
        "    def __init__(self, prices: PriceList) -> None:\n        self.prices = prices\n        self._owner = ''\n\n"
        "    @property\n    def owner(self) -> str:\n        return self._owner\n\n"
        "    @owner.setter\n    def owner(self, name: str) -> None:\n        self._owner = name\n\n"
        "    def total(self, sku: str, anything) -> int:\n        anything.tally()\n        return self.prices.price(sku)\n"
    ),
    "shop/books/ledger.py": "class Ledger:\n    def record(self, day):\n        return day\n",
}


def _reads_beyond(practice) -> dict[str, list[str]]:
    """What each check of how code is used reads of practice beyond what it declares, by the check's slug, with what the
    project's ways reach left out: ``CodeReach.reaches_as_before`` weighs that apart."""
    found: dict[str, list[str]] = {}
    reached_in, classes = CodeReach.reached_in, CodeReach.classes
    for check in CODE_USE_RULES:
        context = RuleCheckContext(practice)
        with EarlierReadsRecorder([practice], everything=True) as recorder:
            CodeReach.reached_in = lambda reach, nodes: _paused(recorder, reached_in, reach, nodes)
            CodeReach.classes = lambda reach, held: _paused(recorder, classes, reach, held)
            try:
                check.check_practice(context)
            finally:
                CodeReach.reached_in, CodeReach.classes = reached_in, classes
        found[check.slug] = recorder.reads[practice.key].beyond(check.reads)
    return found


def _paused(recorder: EarlierReadsRecorder, asked, *arguments):
    with recorder.paused():
        return asked(*arguments)


def _nothing_beyond() -> dict[str, list[str]]:
    return {check.slug: [] for check in CODE_USE_RULES}


with describe("a check of how code is used"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made()) / "input"
        copy_tree(_SAMPLE, self.root)
        graph = Graph()
        graph.load_working_copy(str(self.root), {"clean_engineering": "."}, force=True)
        self.typescript = _reads_beyond(graph.practices.named("clean_engineering"))
        self.python = _reads_beyond(practice_from_files(_SHOP).practice)

    with after.all:
        shutil.rmtree(self.root.parent, ignore_errors=True)

    with it("reads of TypeScript code no more than it declares"):
        expect(self.typescript).to(equal(_nothing_beyond()))

    with it("reads of Python code no more than it declares"):
        expect(self.python).to(equal(_nothing_beyond()))
