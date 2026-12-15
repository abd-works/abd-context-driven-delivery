"""The explorer names the practice, file, and rule while a working copy loads."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SAMPLE = Path(__file__).resolve().parent / "_examples" / "input"
_PRACTICES = ["clean_engineering", "stories", "ddd", "bdd", "ux"]


with description("a working copy load"):
    with context("that the explorer is watching"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.graph = Graph()
            self.messages = []
            roots = {name: str(_SAMPLE) for name in _PRACTICES}
            with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=self.messages.append)):
                self.graph.load_working_copy(str(_SAMPLE), roots, database=SPEC_FOLDERS.made(prefix="graph-spec-"), force=True)

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should name the saved-graph check first"):
            expect(self.messages[0]).to(equal("Checking the saved graph"))

        with it("should name each source file as it is read"):
            named = [message for message in self.messages if ".ts" in message and "/" in message]
            expect(bool(named)).to(equal(True))

        with it("should name each rule as it runs"):
            named = [message for message in self.messages if " rule " in message]
            expect(bool(named)).to(equal(True))
