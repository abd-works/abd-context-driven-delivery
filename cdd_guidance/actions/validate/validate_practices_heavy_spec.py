"""BDD spec — a validate call that lists two practices' fidelities, each named a file of its own. Heavy: each call builds
its graph from the real working copy."""
import shutil
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import contain, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import ToolCall
from space.session.spec_support.throwaway_project import ThrowawayProject
from cdd_guidance.actions.validate.validate import Validate
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue

# A UX information architecture map one of whose demo controls has no story step, which the UX schema requires.
_UX_MAP = _REPO_ROOT / "cdd_guidance" / "practices" / "ux" / "model" / "_examples" / "trip" / "ordering-ux-map.json"
_UX_FILE = "ux/ux.json"
_BOUNDED_CONTEXT_FILE = ".context/bounded-context-map.md"
_BOUNDED_CONTEXT_MAP = """# Bounded Context Map — Bookshop

## Ordering | custom

### Order
Order - a customer's request for books
  OrderLine
"""


def _validated(project: ThrowawayProject, guidance: str, paths: list[str]) -> str:
    return Validate(session=ToolCall(project=project.root).session).validate(guidance=guidance, paths=paths)


with description("a validate call that lists two practices' fidelities"):
    with before.each:
        self.project = ThrowawayProject()
        (self.project.root / "ux").mkdir()
        shutil.copyfile(_UX_MAP, self.project.root / _UX_FILE)
        (self.project.root / ".context").mkdir()
        (self.project.root / _BOUNDED_CONTEXT_FILE).write_text(_BOUNDED_CONTEXT_MAP, encoding="utf-8")

    with after.each:
        self.project.close()

    with context("that names UX's map and DDD's bounded-context map"):
        with it("should report the UX schema error that validating UX alone reports"):
            report = _validated(self.project, "ux-ia ddd-bounded-context", [_UX_FILE, _BOUNDED_CONTEXT_FILE])
            expect(report).to(contain("has no bound_property relationship to Property"))
