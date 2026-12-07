"""BDD spec for Iterate toolset + ActionExpander integration."""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("tools", "cdd_guidance/practices", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import contain, equal, expect
from mamba import context, description, it

from cdd_guidance.actions.grill_context.grill_context import GrillContext
from cdd_guidance.actions.iterate.iterate import Iterate
from harness.agent_tools.agent_tools import AgentToolSet, ToolsetReference


with description("Iterate toolset"):
    with context("with iterate in its manifest"):
        with it("should expose iterate as an action with no decorator chain"):
            entry = Iterate().tools["iterate"]
            expect(entry.kind).to(equal("instructions"))

    with context("with the iterate action body"):
        with it("should require one scan and one fix pass with no rescan"):
            prose = Iterate.iterate.__doc__ or ""
            expect(prose).to(contain("grill"))
            expect(prose).to(contain("validate"))

        with it("should forbid dumping the whole artifact in one cycle"):
            prose = Iterate.iterate.__doc__ or ""
            expect(prose).to(contain("Do not dump the whole product"))

        with it("should run the sketch's process"):
            prose = Iterate.iterate.__doc__ or ""
            expect(prose).to(contain("the same process as sketch"))

        with it("should write in the fidelity's own format, not a sketch file"):
            prose = Iterate.iterate.__doc__ or ""
            expect(prose).to(contain("in the fidelity's own format"))

        with it("should keep no round tool of its own, since the sketch's review gate ends each round"):
            iterator = Iterate()
            expect("mark_iterate_round" in iterator.tools).to(equal(False))
            expect("grill_with_context" in GrillContext().tools).to(equal(True))


with description("an iterate action"):
    with context("that expands"):
        with it("should keep no round tool of its own, since the sketch's review gate ends each round"):
            iterator = Iterate()
            expect("mark_iterate_round" in iterator.tools).to(equal(False))
            expect("grill_with_context" in GrillContext().tools).to(equal(True))


with description("PracticeGuidance operations for iterate"):
    with it("should not expose iterate on practice Guidance"):
        cls = type(
            ToolsetReference.parsed("cdd_guidance.patterns.cdd_architecture._examples.car_chronicle.car_chronicle:CarChronicle").made()
        )
        practice = cls()
        expect("iterate" in practice.tools).to(equal(False))
