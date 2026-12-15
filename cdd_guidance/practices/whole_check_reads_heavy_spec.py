"""Each check over a whole practice that declares what it reads (``PracticeGraphRule.reads``) reads of the practice no more
than it declares, so a refresh that changed none of that may keep what it found, at the lines its nodes moved to (card
2f5349326f11). The checks of how code is used are held to theirs by code_use_reads_heavy_spec, which also sets apart
what the project's ways reach."""
import shutil
from pathlib import Path

from expects import be_empty, equal, expect
from mamba import after, before, describe, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.rules.code_use_rules import CODE_USE_RULES
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from harness.graph.earlier_reads_recorder import EarlierReadsRecorder
from harness.graph.graph import Graph
from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.rule_context import RuleCheckContext
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

# A TypeScript working copy every practice reads: code, a story test with its examples, and a server spec.
_SAMPLE = Path(__file__).resolve().parents[2] / "harness" / "graph" / "_examples" / "input"
_EVERY_PRACTICE = ("stories", "ddd", "ux", "clean_engineering", "bdd")
# A Python shop: a module with a card naming a seam term it lacks, a class built on each call, a parameter handed
# down, and two operations whose bodies are the same.
_BODY = "        total = 0\n        for line in lines:\n            total += line.price * line.quantity - line.discount\n        return total\n"
_SHOP = {
    "shop/.context/module-context.md": "# shop\n*Shop* sells.\n\n- **Seam (terms):** Cart, Basket\n- **Dependencies (one-way):** *(none)*\n",
    "shop/price_list.py": f"class PriceList:\n    def total(self, lines: list) -> int:\n{_BODY}\n    def sum_of(self, lines: list) -> int:\n{_BODY}",
    "shop/cart.py": (
        "from shop.price_list import PriceList\n\n\n"
        "class Cart:\n    def total(self, lines: list) -> int:\n        return PriceList().total(lines)\n\n"
        "    def place(self, order, lines: list) -> int:\n        return order.till.charge(order, lines)\n"
    ),
}
_CODE_USE = frozenset(check.slug for check in CODE_USE_RULES)


def _declaring(practice) -> list[PracticeGraphRule]:
    """The practice's checks over the whole practice that declare what they read, the checks of how code is used aside."""
    return [
        check for check in practice.reading.checks().values()
        if type(check).check_practice is not PracticeGraphRule.check_practice and check.reads is not None and check.slug not in _CODE_USE
    ]


def _reads_beyond(practice) -> dict[str, list[str]]:
    """What each declaring check reads of practice beyond what it declares, by the practice's key and the check's slug,
    only those that read beyond it."""
    found: dict[str, list[str]] = {}
    for check in _declaring(practice):
        with EarlierReadsRecorder([practice], everything=True) as recorder:
            check.check_practice(RuleCheckContext(practice))
        beyond = recorder.reads[practice.key].beyond(check.reads)
        if beyond:
            found[f"{practice.key} {check.slug}"] = beyond
    return found


with describe("a check over a whole practice that declares what it reads"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made()) / "input"
        copy_tree(_SAMPLE, self.root)
        graph = Graph()
        graph.load_working_copy(str(self.root), {key: "." for key in _EVERY_PRACTICE}, force=True)
        self.opened = list(graph.practices.opened.values())
        self.typescript = {key: beyond for practice in self.opened for key, beyond in _reads_beyond(practice).items()}
        self.python = _reads_beyond(practice_from_files(_SHOP).practice)

    with after.all:
        shutil.rmtree(self.root.parent, ignore_errors=True)

    with it("should be found in every practice"):
        expect(sorted(practice.key for practice in self.opened if _declaring(practice))).to(equal(sorted(_EVERY_PRACTICE)))

    with it("reads of a TypeScript working copy no more than it declares"):
        expect(self.typescript).to(be_empty)

    with it("reads of Python code no more than it declares"):
        expect(self.python).to(be_empty)
