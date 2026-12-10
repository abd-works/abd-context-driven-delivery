"""One describe edit, written in a realization and the code spec it draws, within a second on a real graph."""

import json
import time

from expects import be_below, contain, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns a graph applies as overlays
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.mcp.mcp_server import ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject

SESSION = "describe-edit"
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.bdd.model.bdd_model:BddModel",
    "cdd_guidance.practices.bdd.model.nodes:Description",
    "cdd_guidance.practices.bdd.model.nodes:Context",
    "cdd_guidance.practices.bdd.model.nodes:Observation",
)
# The budget one node edit has to show and write every active format in.
SECOND = 1.0

REALIZATION = ".context/change-log-bdd-realization.md"
REALIZATION_TEXT = """# BDD Realization — change log

Fidelity: realization

## behavior driven development:

<!-- spec: harness/graph/change_log_spec.py -->

### the change log a graph keeps its edits in

#### that an edit is appended

```
-> ChangeLog.append(change)
it should give the change the next position
```
"""
SPEC_CODE = "harness/graph/change_log_spec.py"
SPEC_CODE_TEXT = """from expects import equal, expect
from mamba import describe, it

from harness.graph.change_log import ChangeLog


with describe("the change log a graph keeps its edits in"):
    with describe("that an edit is appended"):
        with it("should give the change the next position"):
            expect(ChangeLog().append(1)).to(equal(1))
"""
APPENDED = "change-log/the-change-log-a-graph-keeps-its-edits-in/that-an-edit-is-appended"


def _project() -> tuple:
    """A throwaway project holding the realization and the code spec it draws, its graph read by a first call, with
    markdown on for the realization and python for development."""
    root = ThrowawayProject().root
    (root / ".git").mkdir()
    session = root / ".sessions" / SESSION
    session.mkdir(parents=True)
    (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
    for path, written in ((REALIZATION, REALIZATION_TEXT), (SPEC_CODE, SPEC_CODE_TEXT)):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(written, encoding="utf-8")
    server = ProjectToolsets(project=root)
    server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
    server.invoke("sessions.switch", {"name": SESSION, "create": True})
    for fidelity, format in (("realization", "markdown"), ("development", "python")):
        server.invoke("fidelity-session-output.choose_format", {"session": f".sessions/{SESSION}/session.json", "practice": "bdd", "fidelity": fidelity, "format": format, "is_chosen": True})
    return root, server


def _called(root, server, tool: str, **arguments) -> None:
    server.answer(tool, ToolCall(arguments, root, ToolRequest(tool=tool, answers_a_chat=True)))


with description("a context of a realization drawing its code spec"):
    with context("that is renamed through its node tool on a graph already read"):
        with before.all:
            self.root, self.server = _project()
            # The first rename is the warm-up: it reads the graph and starts the formats, which the budget leaves out.
            _called(self.root, self.server, "context.rename", file=REALIZATION, read_path=APPENDED, name="that an edit is added")
            self.first = ((self.root / REALIZATION).read_text(encoding="utf-8"), (self.root / SPEC_CODE).read_text(encoding="utf-8"))
            started = time.perf_counter()
            _called(self.root, self.server, "context.rename", file=REALIZATION, read_path=APPENDED.replace("appended", "added"), name="that an edit is logged")
            self.took = time.perf_counter() - started

        with it("should write the first rename in the realization and the code spec"):
            expect(self.first).to(equal((REALIZATION_TEXT.replace("that an edit is appended", "that an edit is added"), SPEC_CODE_TEXT.replace("that an edit is appended", "that an edit is added"))))

        with it("should write the timed rename in the realization"):
            expect((self.root / REALIZATION).read_text(encoding="utf-8")).to(contain("#### that an edit is logged"))

        with it("should write the timed rename in the code spec"):
            expect((self.root / SPEC_CODE).read_text(encoding="utf-8")).to(contain('with describe("that an edit is logged"):'))

        with it("should write the timed rename in the realization and the code spec within a second"):
            expect(self.took).to(be_below(SECOND))
