"""The use of a production class's operations (*CodeUse*), worked out once from the graph: whether a class is used is
worked out once for the class, not again for each of its operations, so a class of thousands of operations is judged
in time that grows with them, not with their square (Flick-2, card d754163ce4e3)."""

from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.rules import BY_SLUG
from cdd_guidance.practices.clean_engineering.rules.code_use import CodeUse
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files


def _classes_judged(operations: int) -> int:
    """How many times the use of a class is worked out while delete-unused-operations judges one class of operations
    public operations, none of which anything calls."""
    text = "class Big:\n" + "".join(f"    def step_{index}(self, board) -> None:\n        board.reread()\n\n" for index in range(operations))
    fixture = practice_from_files({"shop/big.py": text})
    judged = [0]
    is_used = CodeUse._is_used

    def counted(use, declared):
        judged[0] += 1
        return is_used(use, declared)

    CodeUse._is_used = counted
    try:
        fixture.hits(BY_SLUG["delete-unused-operations"])
    finally:
        CodeUse._is_used = is_used
    return judged[0]


with description("the use of a class of many operations"):
    with before.all:
        self.small = _classes_judged(20)
        self.large = _classes_judged(80)

    with it("should be worked out as often for four times the operations"):
        expect(self.large).to(equal(self.small))
