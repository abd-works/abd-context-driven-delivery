"""The use of a production class's operations (*CodeUse*), worked out once from the graph: whether a class is used is
worked out once for the class, not again for each of its operations, so a class of thousands of operations is judged
in time that grows with them, not with their square (Flick-2, card d754163ce4e3)."""

import gc
from pathlib import Path
import sys
import time

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_below, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.rules import BY_SLUG
from cdd_guidance.practices.clean_engineering.rules.code_use import CodeUse
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files

# How many subclasses the timed example's family holds, and how much longer it may take than a family a quarter of its
# size: time that grows with the classes takes about four times as long, time that grows with their square sixteen times.
_GROWN = 200
_ABOUT_FOUR_TIMES = 8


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


def _family_of(subclasses: int):
    """The context of a base and subclasses classes that each override its one operation, which nothing calls."""
    text = "class Step:\n    def run(self, board) -> None:\n        board.reread()\n\n\n" + "".join(
        f"class Step{index}(Step):\n    def run(self, board) -> None:\n        board.reread()\n\n\n" for index in range(subclasses))
    return practice_from_files({"shop/steps.py": text}).context


def _judged(context) -> None:
    """Ask, as delete-unused-operations and check-use-the-graph-cannot-see do, which operations nothing calls."""
    use = CodeUse(context)
    use.unused_operations()
    use.operations_unseen_calls_may_reach()


def _fastest(judge, times: int = 3) -> float:
    """The fewest seconds judge takes in times runs, with Python's collection of other examples' objects held off."""
    took = []
    gc.disable()
    try:
        for _ in range(times):
            start = time.perf_counter()
            judge()
            took.append(time.perf_counter() - start)
    finally:
        gc.enable()
    return min(took)


# Card 3010252d6928 (#187): each operation followed its class's family again, once for each rule that asks whether it
# is called, so a family of many classes overriding one operation was judged in time that grew with its square, and the
# code-use rules took about 9 s of each refresh of this repository. A family is worked out once for every class in it:
# time that grows with the classes takes about four times as long for four times the classes, with their square sixteen.
with description("the use of an operation many classes of one family override"):
    with before.all:
        self.families = {count: _family_of(count) for count in (_GROWN, _GROWN // 4)}

    with it("should be judged for four times the classes in about four times the time"):
        took = lambda count: _fastest(lambda: _judged(self.families[count]))
        expect(took(_GROWN) / took(_GROWN // 4)).to(be_below(_ABOUT_FOUR_TIMES))


# Seed: an aggregate's client for the mid tier, the stub a test wires in its place, and the stub transformer that feeds
# the stub a story's examples; only a spec calls the transformer, and the client's factory builds the stub.
_MID_TIER = """
import { SimMidTierStub } from './sim-mid-tier-stub';

export class SimMidTier {
  static configured(): SimMidTier {
    return new SimMidTierStub({ held: [] });
  }

  async checkIccid(iccid: string): Promise<boolean> {
    return iccid.length > 0;
  }
}
"""
_STUB = """
import { SimMidTier } from './sim-mid-tier';

export class SimMidTierStub extends SimMidTier {
  constructor(private readonly feed: { held: string[] }) {
    super();
  }

  async checkIccid(iccid: string): Promise<boolean> {
    return this.feed.held.includes(iccid);
  }
}
"""
_TRANSFORMER = """
export function simFeed(iccids: string[], extra: string[] = []): { held: string[] } {
  const held = [...iccids, ...extra];
  return { held };
}
"""
_SPEC = """
import { simFeed } from './sim-stub-transformer';
import { SimMidTierStub } from './sim-mid-tier-stub';

describe('the sim mid tier', () => {
  it('holds the ICCID it was fed', async () => {
    expect(await new SimMidTierStub(simFeed(['8901'])).checkIccid('8901')).toBe(true);
  });
});
"""


with description("the use of a stub transformer only specs call"):
    with before.all:
        self.reported = practice_from_files({
            "sim/mid-tier/sim-mid-tier.ts": _MID_TIER,
            "sim/mid-tier/sim-mid-tier-stub.ts": _STUB,
            "sim/mid-tier/sim-stub-transformer.ts": _TRANSFORMER,
            "sim/mid-tier/sim-mid-tier.spec.ts": _SPEC,
        }).hits(BY_SLUG["delete-unused-operations"])

    with it("should not report the transformer unused, since feeding a stub for a test is what it is for"):
        expect([message for message in self.reported if "simFeed" in message]).to(equal([]))
